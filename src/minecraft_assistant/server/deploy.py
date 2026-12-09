"""Planning and deploying a server.

``plan`` says what a deploy would change, finds hand edits in the running
server's package (drift), and says what blocks a deploy. It depends only on
the blueprint, the deployed revision and the server's files, so it never
includes who is online: ``status`` says that, and deploy asks it again
just before starting. ``deploy`` follows
the signed-off steps: snapshot, stop, write the revision, deploy the package,
start, check. Each step is recorded in the history before it starts. A
failure stops the server and names the snapshot to restore.
"""

from __future__ import annotations

import re

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from importlib.metadata import version as package_version
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML

from minecraft_assistant import containers, modrinth
from minecraft_assistant.messages import message
from minecraft_assistant import settings as settings_file
from minecraft_assistant.server import external, package, revisions
from minecraft_assistant.server.blueprint import BLUEPRINT, INSTANCE, Blueprint, Instance
from minecraft_assistant.machine import machine_file, network_name, this_machine
from minecraft_assistant.server.localhost import COMPOSE, DriverFailed, Localhost
from minecraft_assistant.server.manual import Manual
from minecraft_assistant.server.pack import installed
from minecraft_assistant.world import java, records, snapshot
from minecraft_assistant.world.evidence import Record
from minecraft_assistant.world.loadtest import NEW_WORLD, READY, UnsupportedVersion, parse_version

BUILT_IN = ("localhost", "manual")
Driver = Localhost | external.ExternalDriver | Manual
WORLD_CREATION = ("level-seed", "level-type", "generator-settings")  # read only when a world is made


@dataclass
class Context:
    repo: Path
    folder: Path
    blueprint: Blueprint
    driver_name: str | None
    driver: Driver | None
    world: Path | None
    world_problem: str | None
    eula: bool
    snapshots: Path
    instance: Instance | None = None
    driver_problem: str | None = None
    data: Path = Path()


def context(
    repo: Path, folder: Path, blueprint: Blueprint, driver_flag: str | None,
    config: settings_file.Settings, env: Mapping[str, str],
) -> Context:
    instance = None
    if (folder / INSTANCE).is_file():
        instance = Instance.model_validate(YAML(typ="safe").load((folder / INSTANCE).read_text(encoding="utf-8")))
    name = driver_flag or (instance.driver if instance else None)
    world, problem = None, None
    profile_path = records.record_path(repo, blueprint.world)
    profile = records.load(profile_path) if profile_path.is_file() else None
    root = records.storage_root(None, env, config.storage)
    if profile is None:
        problem = f"there's no world profile named {blueprint.world}"
    elif profile.location is None:
        problem = f"the world profile {blueprint.world} doesn't say where its files are"
    elif root is None:
        problem = "no storage folder is set, so the world's files can't be found"
    else:
        world = root / profile.location
    snapshots = config.path(config.snapshots_dir) or settings_file.data_dir(env) / "snapshots"
    server_settings = dict(instance.driver_settings) if instance else {}
    driver: Driver | None = None
    driver_problem = None
    if name == "localhost":
        driver = Localhost(blueprint.id, server_settings, env, world, snapshots)
    elif name == "manual":
        problem = None  # the world is on the server's machine, where the person reaches it
        driver = Manual(blueprint.id, server_settings, env)
    elif name is not None:
        problem = None  # the world is where the driver keeps it, not in this computer's storage folder
        try:
            program = external.find(name, config.drivers, env)
        except external.DriverNotFound as error:
            driver_problem = str(error)
        else:
            machine = config.drivers.get(name)
            driver = external.ExternalDriver(external.External(
                name, program, blueprint.id, dict(machine.settings) if machine else {}, server_settings,
                on_progress=lambda line: print(f"  {line}", file=sys.stderr),
            ))
    return Context(repo, folder, blueprint, name, driver, world, problem, config.minecraft_eula == "accepted",
                   snapshots, instance, driver_problem, settings_file.data_dir(env))


def _level(driver: Driver) -> java.Level | None:
    """The world's level.dat, read through the driver; None when there's no world yet."""
    data = driver.read_world_file("level.dat")
    if data is None:
        return None
    with tempfile.TemporaryDirectory(prefix="minecraft-assistant-level-") as scratch:
        (Path(scratch) / "level.dat").write_bytes(data)
        return java.read_level(Path(scratch))


def _contents(ctx: Context, rid: str) -> tuple[Blueprint, Path]:
    contents = ctx.folder / revisions.REVISIONS / rid / revisions.CONTENTS
    raw = YAML(typ="safe").load((contents / BLUEPRINT).read_text(encoding="utf-8"))
    return Blueprint.model_validate(raw), contents


def _mods(blueprint: Blueprint, folder: Path) -> dict[str, tuple[str | None, str]]:
    if not blueprint.pack or not (folder / blueprint.pack).is_dir():
        return {}
    return {m.slug: (m.version_id, m.side) for m in installed(folder / blueprint.pack) if m.file.parent.name == "mods"}


def _numbers(version_ids: list[str]) -> dict[str, str]:
    try:
        return {vid: r.version_number for vid, r in modrinth.releases(version_ids).items()}
    except (modrinth.ModrinthUnavailable, modrinth.ProjectNotFound):
        return {}


def _config_hashes(folder: Path) -> dict[str, str]:
    root = folder / "config"
    if not root.is_dir():
        return {}
    return {
        p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(root.rglob("*")) if p.is_file()
    }


def _loader(b: Blueprint | None) -> str | None:
    loader = b.minecraft.mod_loader if b else None
    return f"{loader.type} {loader.version}" if loader else None


def _memory(b: Blueprint | None) -> str | None:
    if b is None:
        return None
    return b.recommends.memory if b.recommends and b.recommends.memory else b.expects.memory


def _properties(text: str | None) -> dict[str, str]:
    return dict(line.split("=", 1) for line in (text or "").splitlines() if "=" in line)


def describe_changes(found: list[dict[str, Any]], limit: int = 4) -> str:
    """Changes in a few words for people: "removed chunky 1.4.27; view-distance 10 → 12"."""
    names = {"minecraft": "Minecraft", "mod_loader": "mod loader"}
    parts = []
    for c in found[:limit]:
        subject = c.get("key") or names.get(c["kind"], c["kind"])
        if c["action"] == "change":
            verb = "updated " if c["kind"] == "mod" else ""
            parts.append(f"{verb}{subject} {c['from']} → {c['to']}")
        else:
            value = c.get("version", c.get("to" if c["action"] == "add" else "from"))
            verb = "added" if c["action"] == "add" else "removed"
            parts.append(f"{verb} {subject}" + (f" {value}" if value not in (None, "") else ""))
    more = f" and {len(found) - limit} more" if len(found) > limit else ""
    return "; ".join(parts) + more


def changes(old: Blueprint | None, old_folder: Path | None, new: Blueprint, new_folder: Path) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []

    def compare(kind: str, key: str | None, before: Any, after: Any, **extra: Any) -> None:
        if before == after:
            return
        action = "add" if before is None else "remove" if after is None else "change"
        entry: dict[str, Any] = {"kind": kind, "action": action}
        if key is not None:
            entry["key"] = key
        if action != "add":
            entry["from"] = before
        if action != "remove":
            entry["to"] = after
        found.append({**entry, **extra})

    compare("minecraft", None, old.minecraft.version if old else None, new.minecraft.version)
    compare("mod_loader", None, _loader(old), _loader(new))
    before_mods = _mods(old, old_folder) if old and old_folder else {}
    after_mods = _mods(new, new_folder)
    numbers = _numbers([v for v, _ in [*before_mods.values(), *after_mods.values()] if v])
    for slug in sorted(set(before_mods) | set(after_mods)):
        b, a = before_mods.get(slug), after_mods.get(slug)
        if b == a:
            continue
        side = (a or b)[1]  # type: ignore[index]
        entry: dict[str, Any] = {"kind": "mod", "key": slug, "side": side}
        if b is None:
            found.append({"kind": "mod", "action": "add", "key": slug, "version": numbers.get(a[0] or "", a[0]), "side": side})  # type: ignore[index]
        elif a is None:
            found.append({"kind": "mod", "action": "remove", "key": slug, "version": numbers.get(b[0] or "", b[0]), "side": side})
        else:
            entry.update(action="change", **{"from": numbers.get(b[0] or "", b[0]), "to": numbers.get(a[0] or "", a[0])})
            found.append(entry)
    old_settings = old.settings if old else {}
    for key in sorted(set(old_settings) | set(new.settings)):
        compare("setting", key, old_settings.get(key), new.settings.get(key))
    compare("memory", None, _memory(old), _memory(new))
    old_config = _config_hashes(old_folder) if old_folder else {}
    new_config = _config_hashes(new_folder)
    for path in sorted(set(old_config) | set(new_config)):
        if old_config.get(path) != new_config.get(path):
            action = "add" if path not in old_config else "remove" if path not in new_config else "change"
            found.append({"kind": "config", "action": action, "key": path})
    return found


def _by_project(listing: str | None) -> dict[str, str]:
    """MODRINTH_PROJECTS lines, project:version, as {project id: version id}."""
    return dict((line.split(":", 1) + [""])[:2] for line in (listing or "").splitlines() if line.strip())


def _mod_drift(expected: dict[str, str], found: dict[str, str], pack: Path | None) -> list[dict[str, Any]]:
    changed = sorted(pid for pid in set(expected) | set(found) if expected.get(pid) != found.get(pid))
    if not changed:
        return []
    keys = {m.provider_project_id: m.slug for m in installed(pack) if m.provider_project_id} if pack and pack.is_dir() else {}
    versions = [v for pid in changed for v in (expected.get(pid), found.get(pid)) if v]
    try:
        numbers = {vid: r.version_number for vid, r in modrinth.releases(versions).items()}
    except (modrinth.ModrinthUnavailable, modrinth.ProjectNotFound):
        numbers = {}
    entries = []
    for pid in changed:
        key = keys.get(pid)
        if key is None:
            try:
                key = modrinth.project(pid).slug
            except (modrinth.ModrinthUnavailable, modrinth.ProjectNotFound):
                key = pid
        before, after = expected.get(pid), found.get(pid)
        entries.append({"kind": "mod", "key": key,
                        "expected": numbers.get(before, before) if before else None,
                        "found": numbers.get(after, after) if after else None})
    return entries


DRIFT_KIND = {"VERSION": "minecraft", "TYPE": "mod_loader", **{k: "mod_loader" for k in package.LOADER_VERSION_KEY.values()}}


def drift(
    expected: dict[str, str], found: dict[str, str], pack: Path | None = None,
) -> list[dict[str, Any]]:
    """Hand edits in Minecraft Assistant's lane. A Modrinth mod is named by its key in the pack (or on
    Modrinth) with version numbers, falling back to Modrinth's ids when they can't be looked up."""
    entries: list[dict[str, Any]] = []
    for key in package.LANE_KEYS:
        e, f = expected.get(key), found.get(key)
        if e == f:
            continue
        if key == "CUSTOM_SERVER_PROPERTIES":
            pe, pf = _properties(e), _properties(f)
            defaults = package.property_defaults()
            for name in sorted(set(pe) | set(pf)):
                if name not in pe and pf.get(name) == defaults.get(name):
                    continue  # a setting reset to its default when it left the blueprint
                if pe.get(name) != pf.get(name):
                    entries.append({"kind": "setting", "key": name, "expected": pe.get(name), "found": pf.get(name)})
        elif key == "MODRINTH_PROJECTS":
            entries += _mod_drift(_by_project(e), _by_project(f), pack)
        elif key == "MODS":
            le, lf = set((e or "").splitlines()), set((f or "").splitlines())
            for item in sorted(le ^ lf):
                entries.append({"kind": "mod", "key": item, "expected": item if item in le else None, "found": item if item in lf else None})
        else:
            entries.append({"kind": DRIFT_KIND.get(key, "package"), "key": key, "expected": e, "found": f})
    return entries


@dataclass
class Plan:
    data: dict[str, Any]
    service: str = package.SERVICE


def plan(ctx: Context, overwrite_hand_edits: bool = False, redeploy: bool = False, world_replaced: bool = False) -> Plan:
    """``world_replaced``: a rollback is putting another copy of the world in place, so the current one's version doesn't matter."""
    history = revisions.read(ctx.folder)
    current = history.current()
    old, old_folder = _contents(ctx, current) if current else (None, None)
    found_changes = changes(old, old_folder, ctx.blueprint, ctx.folder)
    blocked: list[str] = []
    found_drift: list[dict[str, Any]] = []
    service = package.SERVICE
    if ctx.driver_name is None:
        blocked.append("no driver chosen: deploy with --driver localhost")
    elif ctx.driver is None:
        blocked.append(ctx.driver_problem or f"there's no {ctx.driver_name} driver")
    elif (elsewhere := ctx.driver.wrong_machine()) is not None:
        me = this_machine()
        blocked.append(
            f"this server runs on another computer ({elsewhere}), not on this one ({me}). If this is the same "
            f"computer, put id: {elsewhere} back in {machine_file()}, or set machine: {me.id} in "
            f"servers/{ctx.blueprint.id}/instance.yaml"
        )
    else:
        text = ctx.driver.read_package()
        if text is not None:
            service = package.our_service(YAML(typ="safe").load(text))[0]
            # Compare with the revision that wrote the package, which after a failed deploy isn't the current one.
            packaged = history.last_packaged()
            if packaged and (ctx.folder / revisions.REVISIONS / packaged / revisions.REVISION_FILE).is_file():
                base, base_folder = _contents(ctx, packaged)
                found_drift = drift(package.lane_environment(base, base_folder), package.lane(text)["environment"],
                                    base_folder / base.pack if base.pack else None)
            elif old is not None and old_folder is not None:
                found_drift = drift(package.lane_environment(old, old_folder), package.lane(text)["environment"],
                                    old_folder / old.pack if old.pack else None)
    if found_drift and not overwrite_hand_edits:
        blocked.append(
            "the server's package was edited by hand: put the edits in the blueprint, "
            "or deploy with --overwrite-hand-edits"
        )
    if not ctx.eula:
        blocked.append("the Minecraft EULA isn't accepted: set minecraft_eula: accepted in the settings file")
    if ctx.world_problem:
        blocked.append(ctx.world_problem)
    readable, level = _world_state(ctx)
    if not world_replaced and (older := _older_than_world(ctx, level)) is not None:
        blocked.append(older)
    if isinstance(ctx.driver, Manual) and not ctx.driver.world_path:
        blocked.append("the manual driver needs world_path in instance.yaml's driver_settings: "
                       "where the world folder is on the server's machine")
    if current and not found_changes and not found_drift and not redeploy:
        blocked.append(f"nothing to deploy: the server already runs revision {current}")
    # Client-only: only mods changed, and the server's own mod list and settings come out the same.
    # A side changed from both to client isn't: the server must drop that mod.
    client_only = (
        bool(found_changes) and all(c["kind"] == "mod" for c in found_changes)
        and old is not None and old_folder is not None
        and package.lane_environment(old, old_folder) == package.lane_environment(ctx.blueprint, ctx.folder)
    )
    touches_world = bool(found_changes or found_drift) and not client_only
    new_world = readable and level is None
    snapshot_choice = "client_only" if client_only else "new_world" if new_world else "take"
    messages = [message("warning", "the manual driver can't see the server's files, so hand edits there "
                        "aren't checked, nor who is online: make sure nobody is playing")] if isinstance(ctx.driver, Manual) else []
    if _named_machine(ctx):
        messages.append(message("warning", "instance.yaml names this computer by its network name; deploying "
                                "replaces that with this computer's id, which reveals nothing about it"))
    defaults = package.property_defaults()
    for c in found_changes:
        if c["kind"] == "setting" and c["action"] == "remove":
            messages.append(message("warning", (
                f"{c['key']} leaves the blueprint, so it goes back to Minecraft's default ({defaults[c['key']] or 'empty'}), "
                "not necessarily to what it was before" if c["key"] in defaults else
                f"{c['key']} leaves the blueprint but its default isn't known, so it stays as it is on the server")))
    messages += [
        message("warning", f"{c['key']} has no effect: the world already exists and keeps its own "
                + ("seed" if c["key"] == "level-seed" else "world generation"))
        for c in found_changes
        if c["kind"] == "setting" and c["key"] in WORLD_CREATION and not new_world
    ]
    data = {
        "current_revision": current,
        "driver": ctx.driver_name,
        "changes": found_changes,
        "drift": found_drift,
        "touches_world": touches_world,
        "snapshot": snapshot_choice,
        "test_run": _matching_test_run(ctx),
        "messages": messages,
        "blocked": blocked,
    }
    return Plan(data, service)


def status(ctx: Context, service: str = package.SERVICE) -> dict[str, Any]:
    """What the server is doing right now: running, and who is online. ``None`` when the driver can't tell."""
    running: bool | None = None
    players: list[str] | None = None
    if ctx.driver is not None and ctx.driver.wrong_machine() is None:
        try:
            running = ctx.driver.running()  # a server never deployed isn't running
        except DriverFailed:
            running = None
        else:
            players = ctx.driver.players(service) if running else []
    return {"checked_at": revisions.timestamp(), "running": running, "players_online": players}


def _world_state(ctx: Context) -> tuple[bool, java.Level | None]:
    """(whether the world can be looked at through the driver, its level.dat), from one read."""
    if ctx.driver is None or ctx.world_problem is not None or ctx.driver.wrong_machine() is not None:
        return False, None
    try:
        return True, _level(ctx.driver)
    except DriverFailed:
        return False, None


def _world_level(ctx: Context) -> java.Level | None:
    return _world_state(ctx)[1]


def _older_than_world(ctx: Context, level: java.Level | None) -> str | None:
    """A Minecraft version older than the one that last saved the world: the game can't go back."""
    if level is None:
        return None
    saved = level.version
    try:
        older = saved is not None and parse_version(ctx.blueprint.minecraft.version) < parse_version(saved)
    except UnsupportedVersion:
        return None
    if not older:
        return None
    return (f"the world was last saved by Minecraft {saved}, and this blueprint's {ctx.blueprint.minecraft.version} "
            "is older: a world can't be opened in an older version")


def _matching_test_run(ctx: Context) -> dict[str, str] | None:
    """The newest test run of exactly what would be deployed, from servers/<id>/test-runs/."""
    from minecraft_assistant.server.testrun import latest_matching  # testrun builds on this module

    return latest_matching(ctx.folder, revisions.fingerprint(ctx.folder, ctx.blueprint))


def _reset(found_changes: list[dict[str, Any]]) -> dict[str, str]:
    """Settings leaving the blueprint, at Minecraft's defaults, to send once."""
    defaults = package.property_defaults()
    removed = [c["key"] for c in found_changes if c["kind"] == "setting" and c["action"] == "remove"]
    return {key: defaults[key] for key in removed if key in defaults}


class Blocked(Exception):
    def __init__(self, reasons: list[str]) -> None:
        super().__init__("; ".join(reasons))
        self.reasons = reasons


class PlayersOnline(Exception):
    def __init__(self, status: dict[str, Any]) -> None:
        super().__init__(", ".join(status["players_online"]))
        self.status = status


CHECKS = [("server-ready", "server ready"), ("world-loaded", "existing world was loaded"), ("mods-loaded", "expected mods loaded")]


@dataclass
class Deployed:
    report: dict[str, Any]
    passed: bool
    steps: list[dict[str, str]] = field(default_factory=list)
    waiting: Any = None  # the Waiting a deploy stopped at, for the person to do

    @property
    def result(self) -> str:
        return str(self.report["result"])


def _named_machine(ctx: Context) -> bool:
    """Whether instance.yaml still names this computer by its network name, as earlier versions wrote it."""
    machine = ctx.instance.driver_settings.get("machine") if ctx.instance is not None else None
    return isinstance(ctx.driver, Localhost) and str(machine) == network_name()


def _save_instance(ctx: Context) -> None:
    if _named_machine(ctx):
        path = ctx.folder / INSTANCE
        text = path.read_text(encoding="utf-8")
        path.write_text(re.sub(rf"(?m)^([ \t]*machine:[ \t]*){re.escape(network_name())}[ \t]*$",
                               lambda m: m.group(1) + this_machine().id, text), encoding="utf-8")
    if ctx.instance is None and ctx.driver is not None:
        settings = f"driver_settings:\n  machine: {this_machine().id}\n" if ctx.driver.name == "localhost" else ""
        (ctx.folder / INSTANCE).write_text(f"schema_version: 1\ndriver: {ctx.driver.name}\n{settings}", encoding="utf-8")


def _passed(data: dict[str, Any]) -> str | None:
    found = data.get("test_run")
    return found["id"] if found and found["result"] == "passed" else None


def _client_only(
    ctx: Context, driver: Driver, rid: str, previous: str, description: str, text: str, contents_from: str | None,
    planned_data: dict[str, Any],
) -> Deployed:
    """Only client mods changed: record the revision and touch nothing the server runs.

    No snapshot, stop or start, so players online don't matter. The image isn't
    pulled again, since a pull could pin a different image from the one running:
    the previous lock carries over. Only compose.yaml is rewritten, for its
    revision label; config/ stays, as replacing it would break the running
    server's mount.
    """
    lock = dict(revisions.read_revision(ctx.folder, previous)["lock"])
    steps: list[dict[str, str]] = []
    evidence: Record = Record.with_checks()
    revisions.append(ctx.folder, "deploying", rid, description=description,
                     **({"contents_from": contents_from} if contents_from else {}), changes=planned_data["changes"])
    try:
        revisions.write_revision(ctx.folder, ctx.blueprint, rid, revisions.Revision(
            ctx.blueprint.id, description, package_version("minecraft-assistant"), driver.name, lock,
            previous, None, "client_only", contents_from, test_run=_passed(planned_data),
        ))
        revisions.append(ctx.folder, "step", rid, step="deploy_package")
        driver.deploy_package(text, None, rid)
        revisions.prune(ctx.folder, previous)
        steps.append({"step": "deploy_package", "outcome": "done"})
        revisions.append(ctx.folder, "deployed", rid)
        passed = True
    except (DriverFailed, OSError) as error:
        kind = error.kind if isinstance(error, DriverFailed) else "failed"
        steps.append({"step": "deploy_package", "outcome": "failed", "kind": kind, "message": str(error)})
        revisions.append(ctx.folder, "failed", rid, step="deploy_package", kind=kind, message=str(error))
        passed = False
    body: dict[str, Any] = {
        "format": 1, "kind": "server-deploy", "assistant_version": package_version("minecraft-assistant"),
        "result": "passed" if passed else "failed", "server": ctx.blueprint.id, "revision": rid,
        "previous": previous, **({"contents_from": contents_from} if contents_from else {}),
        "snapshot_skipped": "client_only", "steps": steps, **evidence.tail(),
    }
    return Deployed(body, passed, steps)


class Waiting(Exception):
    """A step the person does by hand: deploy stops, and ``--resume`` carries on."""

    def __init__(self, step: str, instructions: list[str]) -> None:
        super().__init__(step)
        self.step, self.instructions = step, instructions


STEP_ORDER = ["snapshot", "stop", "restore_world", "deploy_package", "start", "check"]
STATE = "deploying.json"


def _state_path(ctx: Context) -> Path:
    return ctx.data / "servers" / ctx.blueprint.id / STATE


def _save_state(ctx: Context, state: dict[str, Any]) -> None:
    path = _state_path(ctx)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2), encoding="utf-8")


def _world_path(ctx: Context) -> str:
    driver = ctx.driver
    assert driver is not None
    try:
        return str(driver.placement().world_path)
    except DriverFailed:
        return "the world folder"


def _by_hand(ctx: Context, state: dict[str, Any], step: str, log_wanted: bool = False) -> Waiting:
    """What the person does for a step the driver can't, exactly."""
    world = _world_path(ctx)
    rid = state["rid"]
    if step == "snapshot":
        copy = f"{world}-before-{rid}"
        state["snap"] = {"driver": ctx.driver.name if ctx.driver else "manual", "id": copy}
        return Waiting(step, [
            "Pause saving: in the server's console, type save-off, then save-all flush.",
            f"Copy the world folder {world} to {copy}, and keep the copy until you're sure the change worked.",
            "Turn saving back on: type save-on.",
        ])
    if step == "stop":
        return Waiting(step, [
            "Make sure nobody is playing.",
            "Stop the server: type stop in its console, and wait until it has shut down.",
        ])
    if step == "restore_world":
        return Waiting(step, [
            f"Move the world folder {world} aside, to {world}-replaced-{rid}.",
            f"Copy {state['world_from']['id']} back as {world}.",
        ])
    if step == "deploy_package":
        from minecraft_assistant.server.manual import handed_over

        folder = handed_over(ctx.data, ctx.blueprint.id)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / COMPOSE).write_text(state["text"], encoding="utf-8")
        shutil.rmtree(folder / "config", ignore_errors=True)
        if (ctx.folder / "config").is_dir():
            shutil.copytree(ctx.folder / "config", folder / "config")
        else:
            (folder / "config").mkdir()
        return Waiting(step, [
            f"Copy {folder / COMPOSE} into the server's folder, replacing the one there.",
            f"Replace the server's config folder with {folder / 'config'}.",
        ])
    if step == "start":
        return Waiting(step, ["Start the server."])
    return Waiting(step, [
        'Wait until the server\'s log says Done (…)! For help, type "help", or that it stopped.',
        "Save the server's log to a file, from the moment it started.",
        f"Then resume with --log <file>.",
    ])


def deploy(
    ctx: Context, description: str, players_ok: bool = False, overwrite_hand_edits: bool = False,
    timeout: float = 600, sleep: Callable[[float], None] = time.sleep,
    contents_from: str | None = None, world_from: dict[str, str] | None = None, world_revision: str | None = None,
    resume: bool = False, log_file: Path | None = None,
) -> Deployed:
    """Deploy the blueprint. A rollback passes the revision it copies, and the snapshot to put the world back from.

    A step the driver can't do waits for the person (exit code 3); ``resume`` carries on from the step
    after it, or repeats a step a crash interrupted, from the state kept in ``deploying.json``."""
    driver = ctx.driver
    if resume:
        path = _state_path(ctx)
        history = revisions.read(ctx.folder)
        if not path.is_file():
            raise Blocked(["there's no deploy to resume"])
        saved: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        state = saved
        last = [e for e in history.events if e["revision"] == state["rid"] and e["event"] != "test_run"]
        if not last or last[-1]["event"] not in ("step", "waiting"):
            path.unlink()
            raise Blocked(["there's no deploy to resume"])
        if driver is None:
            raise Blocked([ctx.driver_problem or "no driver chosen"])
        done_step = last[-1]["step"]
        # After a wait the person did the step, so carry on from the next; the check is the exception:
        # its wait asks for the log, and the check itself still has to run.
        by_person = last[-1]["event"] == "waiting" and done_step != "check"
        first = STEP_ORDER.index(done_step) + (1 if by_person else 0)
        if by_person:
            state["steps"].append({"step": done_step, "outcome": "done", "by": "you"})
        return _run(ctx, state, first, players_ok, timeout, sleep, log_file)

    planned = plan(ctx, overwrite_hand_edits, redeploy=contents_from is not None, world_replaced=world_from is not None)
    data = planned.data
    if data["blocked"]:
        raise Blocked(data["blocked"])
    assert driver is not None
    service = planned.service
    _save_instance(ctx)
    revisions.ensure_union_merge(ctx.repo)
    history = revisions.read(ctx.folder)
    if (waiting := history.waiting()) is not None:
        raise Blocked([f"revision {waiting[0]} is waiting for you to {waiting[1].replace('_', ' ')}: "
                       "finish it, then run with --resume"])
    if (stuck := history.interrupted()) is not None:
        revisions.append(ctx.folder, "failed", stuck[0], step=stuck[1], kind="failed",
                         message=f"interrupted at the {stuck[1]} step; a new deploy replaced it")
    rid = revisions.unique_revision_id(ctx.folder)
    previous = data["current_revision"]
    existing = driver.read_package()
    reset = _reset(data["changes"])
    text = (
        package.update(existing, ctx.blueprint, ctx.folder, rid, reset) if existing
        else package.render(ctx.blueprint, ctx.folder, rid, driver.placement(), reset)
    )
    if data["snapshot"] == "client_only" and not data["drift"] and existing and previous and world_from is None:
        return _client_only(ctx, driver, rid, previous, description, text, contents_from, data)
    image = str(package.lane(text)["image"])
    digest = "unknown"
    if isinstance(driver, Localhost):  # on this computer the host is here: pull now, before anything stops
        pulled = subprocess.run(["docker", "pull", image], capture_output=True, text=True)
        if pulled.returncode != 0:
            raise Blocked([f"the server image {image} couldn't be downloaded"])
        digest = containers.image_digest(image) or "unknown"
    now = status(ctx, service)  # asked after the download, the slow part, so it's as fresh as it can be
    if now["players_online"] and not players_ok:
        raise PlayersOnline(now)
    revisions.append(ctx.folder, "deploying", rid, description=description,
                     **({"contents_from": contents_from} if contents_from else {}), changes=data["changes"],
                     **({"world_from": world_revision} if world_from and world_revision else {}))
    state = {
        "rid": rid, "previous": previous, "description": description, "contents_from": contents_from,
        "world_from": world_from, "text": text, "lock": {"image": image, "image_digest": digest},
        "snapshot_choice": data["snapshot"], "test_run": _passed(data), "service": service,
        "running": now["running"], "snap": None, "seed_before": None, "paused": False, "started_at": "",
        "replaced": False, "steps": [],
    }
    return _run(ctx, state, 0, players_ok, timeout, sleep, log_file)


def _run(
    ctx: Context, state: dict[str, Any], first: int, players_ok: bool, timeout: float,
    sleep: Callable[[float], None], log_file: Path | None,
) -> Deployed:
    driver = ctx.driver
    assert driver is not None
    rid, service = state["rid"], state["service"]
    evidence: Record = Record.with_checks(*CHECKS)
    readable, _ = _world_state(ctx)

    def report(result: str, waiting: Waiting | None = None) -> Deployed:
        body: dict[str, Any] = {
            "format": 1, "kind": "server-deploy", "assistant_version": package_version("minecraft-assistant"),
            "result": result, "server": ctx.blueprint.id, "revision": rid, "previous": state["previous"],
        }
        if state["contents_from"]:
            body["contents_from"] = state["contents_from"]
        if state["snap"]:
            body["snapshot"] = state["snap"]
        else:
            body["snapshot_skipped"] = state["snapshot_choice"]
        if state["world_from"]:
            body["world_from"] = state["world_from"]
        body["steps"] = state["steps"]
        if waiting is not None:
            body["waiting"] = {"step": waiting.step, "instructions": waiting.instructions}
        body.update(evidence.tail())
        return Deployed(body, result == "passed", state["steps"], waiting)

    def fail(step: str, kind: str, message: str) -> Deployed:
        state["steps"].append({"step": step, "outcome": "failed", "kind": kind, "message": message})
        revisions.append(ctx.folder, "failed", rid, step=step, kind=kind, message=message)
        try:
            driver.stop()
        except DriverFailed:
            pass
        _state_path(ctx).unlink(missing_ok=True)
        return report("failed")

    def write_revision() -> None:
        if not (ctx.folder / revisions.REVISIONS / rid / revisions.REVISION_FILE).is_file():
            snap = state["snap"]
            revisions.write_revision(ctx.folder, ctx.blueprint, rid, revisions.Revision(
                ctx.blueprint.id, state["description"], package_version("minecraft-assistant"), driver.name,
                state["lock"], state["previous"], snap, None if snap else state["snapshot_choice"],
                state["contents_from"], state["world_from"], state["test_run"],
            ))
            revisions.prune(ctx.folder, state["previous"])

    steps = [s for s in STEP_ORDER if s != "restore_world" or state["world_from"]]
    step = steps[0]
    try:
        for step in steps:
            if STEP_ORDER.index(step) < first:
                continue
            if step == "start":
                write_revision()
            revisions.append(ctx.folder, "step", rid, step=step)
            _save_state(ctx, state)
            try:
                if step == "check":
                    return _check(ctx, state, evidence, readable, timeout, sleep, log_file, report, fail)
                _do(ctx, state, step, players_ok, readable)
            except DriverFailed as error:
                if error.kind != "not_supported":
                    raise
                raise _by_hand(ctx, state, step) from error
            state["steps"].append({"step": step, "outcome": "done"})
    except Waiting as waiting:
        revisions.append(ctx.folder, "waiting", rid, step=waiting.step)
        _save_state(ctx, state)
        return report("waiting", waiting)
    except DriverFailed as error:
        return fail(step, error.kind, str(error))
    except OSError as error:
        return fail(step, "failed", str(error))
    raise AssertionError("the check step always returns")


def _do(ctx: Context, state: dict[str, Any], step: str, players_ok: bool, readable: bool) -> None:
    driver = ctx.driver
    assert driver is not None
    service, rid = state["service"], state["rid"]
    if step == "snapshot":
        # Putting a world back always snapshots the one it replaces first, whatever else changed.
        if state["snapshot_choice"] != "take" and not state["world_from"]:
            return
        before = _level(driver) if readable else None
        if readable and before is None:
            return  # nothing to protect yet
        state["seed_before"] = before.seed if before else None
        if state["running"]:
            driver.console(service, "save-off")
            state["paused"] = True
            driver.console(service, "save-all flush")
        state["snap"] = driver.snapshot(state["description"], rid)
    elif step == "stop":
        if state["running"] and not players_ok:
            now = status(ctx, service)  # people may have joined while the snapshot was taken
            if now["players_online"]:
                if state["paused"]:
                    driver.console(service, "save-on")
                revisions.append(ctx.folder, "failed", rid, step="stop", kind="players_online",
                                 message="players joined during the snapshot: " + ", ".join(now["players_online"]))
                _state_path(ctx).unlink(missing_ok=True)
                raise PlayersOnline(now)
        driver.stop()
    elif step == "restore_world":
        driver.restore(state["world_from"]["id"], rid)
        restored = _level(driver) if readable else None
        state["seed_before"] = restored.seed if restored else None
        state["replaced"] = True
    elif step == "deploy_package":
        digest = driver.deploy_package(state["text"], ctx.folder / "config", rid)
        if digest:
            state["lock"]["image_digest"] = digest
    elif step == "start":
        state["started_at"] = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        driver.start()


def _check(
    ctx: Context, state: dict[str, Any], evidence: Record, readable: bool, timeout: float,
    sleep: Callable[[float], None], log_file: Path | None,
    report: Callable[..., Deployed], fail: Callable[[str, str, str], Deployed],
) -> Deployed:
    driver = ctx.driver
    assert driver is not None
    service, rid = state["service"], state["rid"]
    log, ready = "", None
    try:
        log = driver.logs(service, state["started_at"])
        from_driver = True
    except DriverFailed as error:
        if error.kind != "not_supported":
            raise
        from_driver = False
    if not from_driver:
        if log_file is None:
            raise _by_hand(ctx, state, "check")
        log = log_file.read_text(encoding="utf-8", errors="replace")
        match = READY.search(log)
        ready = match.group(0) if match else None
    else:
        deadline = time.monotonic() + timeout
        while True:
            match = READY.search(log)
            if match:
                ready = match.group(0)
                break
            if not driver.running() or time.monotonic() > deadline:
                break
            sleep(3)
            log = driver.logs(service, state["started_at"])
    if ready is None:
        if not from_driver:
            reason = "the log you gave doesn't show the server getting ready"
        else:
            reason = "the server stopped before it was ready" if not driver.running() else f"not ready after {timeout:.0f} seconds"
        evidence.check("server-ready").record("failed", reason)
    else:
        evidence.check("server-ready").record("passed", ready)
        before_ready = log[: log.find(ready)]
        world_from, seed_before = state["world_from"], state["seed_before"]
        if world_from:
            evidence.check("world-loaded").name = "restored world was loaded"
        if state["snapshot_choice"] == "new_world" and not world_from:
            evidence.check("world-loaded").name = "new world was created"
            created = _level(driver) if readable else None
            if readable and created is None:
                evidence.check("world-loaded").record("failed", "the server didn't write a world")
            elif created is None:
                evidence.check("world-loaded").record("passed", "the server got ready; its world can't be read through this driver")
            else:
                evidence.check("world-loaded").record("passed", f'level "{created.name}"')
        elif not readable:
            if NEW_WORLD.search(before_ready):
                evidence.check("world-loaded").record("failed", "the server generated a new world instead")
            else:
                evidence.check("world-loaded").record("passed", "no new world was generated, per the log")
        else:
            after = _level(driver)
            if NEW_WORLD.search(before_ready) or after is None or (seed_before is not None and after.seed != seed_before):
                evidence.check("world-loaded").record("failed", "the server generated a new world instead")
            else:
                evidence.check("world-loaded").record("passed", f'level "{after.name}", seed unchanged')
        expected = {m.filename for m in installed(ctx.folder / ctx.blueprint.pack) if m.file.parent.name == "mods" and m.side != "client"} if ctx.blueprint.pack else set()
        present = driver.installed_mods()
        if present is None:
            _mods_from_log(evidence, ctx, log)
        else:
            missing = sorted(expected - present)
            if missing:
                evidence.check("mods-loaded").record("failed", f"{len(missing)} of {len(expected)} mods missing: {', '.join(missing)}")
            else:
                evidence.check("mods-loaded").record("passed", f"{len(expected)} of {len(expected)} mods installed; the server started")
    if evidence.result != "passed":
        failed = next(c for c in evidence.checks if c.result == "failed")
        return fail("check", "failed", f"{failed.name}: {failed.detail}")
    state["steps"].append({"step": "check", "outcome": "done"})
    revisions.append(ctx.folder, "deployed", rid)
    if state["replaced"]:  # the world it replaced is safe in this deploy's verified snapshot
        driver.forget_replaced()
    _state_path(ctx).unlink(missing_ok=True)
    return report("passed")


def _mods_from_log(evidence: Record, ctx: Context, log: str) -> None:
    """When the mod files can't be seen, the mod loader's own list in the log is the evidence."""
    from minecraft_assistant.server import jarscan, testrun  # testrun builds on this module

    loader = ctx.blueprint.minecraft.mod_loader
    if not ctx.blueprint.pack or loader is None:
        evidence.check("mods-loaded").record("passed", "no mods: a vanilla server")
        return
    if loader.type == "neoforge":
        files = {m.filename for m in installed(ctx.folder / ctx.blueprint.pack) if m.file.parent.name == "mods" and m.side != "client"}
        seen = testrun.found_neoforge_files(log)
        if seen is None:
            evidence.check("mods-loaded").record("failed", "NeoForge's list of mod files isn't in the log")
            return
        missing = sorted(files - seen)
        evidence.check("mods-loaded").record(
            "failed" if missing else "passed",
            f"{len(missing)} of {len(files)} mod files not found by NeoForge: {', '.join(missing)}" if missing
            else f"{len(files)} of {len(files)} mod files found by NeoForge, and the server got ready",
        )
        return
    if loader.type != "fabric":
        evidence.check("mods-loaded").record(
            "passed", f"the server started; {loader.type}'s mod list isn't read yet, so which mods loaded isn't checked")
        return
    expected = set()
    for side, name, content in testrun.fetch_jars(ctx.folder / ctx.blueprint.pack):
        found = jarscan.read_jar(content, name)
        if side != "client" and found and found[0].environment != "client":
            expected.add(found[0].id)
    loaded = testrun.loaded_fabric_mods(log)
    if loaded is None:
        evidence.check("mods-loaded").record("failed", "Fabric's mod list isn't in the log")
        return
    missing = sorted(expected - loaded)
    evidence.check("mods-loaded").record(
        "failed" if missing else "passed",
        f"{len(missing)} of {len(expected)} not in the loader's list: {', '.join(missing)}" if missing
        else f"{len(expected)} of {len(expected)} mods in the loader's list",
    )


class WorldChoiceNeeded(Exception):
    def __init__(self, to: str, snapshot_id: str) -> None:
        super().__init__(snapshot_id)
        self.to = to
        self.snapshot_id = snapshot_id


def _revision_ids(ctx: Context) -> list[str]:
    root = ctx.folder / revisions.REVISIONS
    return sorted(p.name for p in root.iterdir() if (p / revisions.REVISION_FILE).is_file()) if root.is_dir() else []


def rollback(
    ctx: Context, to: str, world_choice: str | None, description: str | None = None, players_ok: bool = False,
    timeout: float = 600, sleep: Callable[[float], None] = time.sleep,
) -> Deployed:
    """Deploy a new revision copying an earlier one's contents; optionally put the world back as it was then.

    Everything that could refuse is checked before the blueprint, pack and config are written back.
    """
    history = revisions.read(ctx.folder)
    deployed = {e["revision"] for e in history.events if e["event"] == "deployed"}
    ids = _revision_ids(ctx)
    if not deployed:
        raise Blocked(["it has never been deployed, so there's nothing to roll back to"])
    if to not in deployed or to not in ids:
        raise Blocked([f"{to} isn't a revision this server deployed and still keeps; see server history"])
    target, target_folder = _contents(ctx, to)
    if target.world != ctx.blueprint.world:
        raise Blocked([f"{to} played the world {target.world}, not {ctx.blueprint.world}; rolling back across worlds isn't supported"])
    latest, latest_folder = _contents(ctx, ids[-1])
    unsaved = changes(latest, latest_folder, ctx.blueprint, ctx.folder)
    if unsaved and changes(target, target_folder, ctx.blueprint, ctx.folder):  # a retried rollback has already written them back
        raise Blocked(["the blueprint or pack has changes that haven't been deployed: deploy them or undo them first"])
    if to == history.current() and ids[-1] == to:
        raise Blocked([f"nothing to roll back: the server already runs {to}"])
    since = [rid for rid in ids if rid > to and revisions.read_revision(ctx.folder, rid).get("snapshot")]
    world_from = None
    if since:
        first = revisions.read_revision(ctx.folder, since[0])["snapshot"]
        if world_choice is None:
            raise WorldChoiceNeeded(to, first["id"])
        if world_choice == "restore":
            if ctx.driver is not None and (gone := ctx.driver.check_snapshot(first["id"])) is not None:
                raise Blocked([gone])
            world_from = {"driver": first["driver"], "id": first["id"]}
    elif world_choice == "restore":
        raise Blocked([f"no deploy since {to} could have changed the world, so there's nothing to put back; leave out --world"])
    level = _world_level(ctx) if world_from is None else None
    if level is not None:
        saved = level.version
        try:
            older = saved is not None and parse_version(target.minecraft.version) < parse_version(saved)
        except UnsupportedVersion:
            older = False
        if older:
            raise Blocked([f"{to} runs Minecraft {target.minecraft.version}, older than the {saved} that last saved the world: "
                           "use --world restore to put back the world as it was then"])
    planned = plan(ctx, redeploy=True, world_replaced=world_from is not None)
    if planned.data["blocked"]:
        raise Blocked(planned.data["blocked"])

    shutil.copy2(target_folder / BLUEPRINT, ctx.folder / BLUEPRINT)
    for name in {(ctx.blueprint.pack or "").rstrip("/"), (target.pack or "").rstrip("/"), "config"} - {""}:
        if (ctx.folder / name).is_dir():
            shutil.rmtree(ctx.folder / name)  # its contents are kept in the latest revision
        if (target_folder / name).is_dir():
            shutil.copytree(target_folder / name, ctx.folder / name)
    restored = replace(ctx, blueprint=target)
    if description is None:
        what = [describe_changes(plan(restored, redeploy=True, world_replaced=world_from is not None).data["changes"])]
        what += ["world restored"] if world_from else []
        description = f"Roll back to {to}: " + "; ".join(w for w in what if w) if any(what) else f"Roll back to {to}"
    return deploy(restored, description, players_ok, timeout=timeout, sleep=sleep, contents_from=to,
                  world_from=world_from, world_revision=since[0] if world_from else None)
