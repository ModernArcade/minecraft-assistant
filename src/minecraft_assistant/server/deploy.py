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

import hashlib
import subprocess
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from importlib.metadata import version as package_version
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML

from minecraft_assistant import containers, modrinth
from minecraft_assistant.messages import message
from minecraft_assistant import settings as settings_file
from minecraft_assistant.server import package, revisions
from minecraft_assistant.server.blueprint import BLUEPRINT, INSTANCE, Blueprint, Instance
from minecraft_assistant.server.localhost import COMPOSE, DriverFailed, Localhost, this_machine
from minecraft_assistant.server.pack import installed
from minecraft_assistant.world import java, records, snapshot
from minecraft_assistant.world.evidence import Record
from minecraft_assistant.world.loadtest import NEW_WORLD, READY

DRIVERS = ("localhost",)
WORLD_CREATION = ("level-seed", "level-type", "generator-settings")  # read only when a world is made


@dataclass
class Context:
    repo: Path
    folder: Path
    blueprint: Blueprint
    driver_name: str | None
    driver: Localhost | None
    world: Path | None
    world_problem: str | None
    eula: bool
    snapshots: Path
    instance: Instance | None = None


def context(
    repo: Path, folder: Path, blueprint: Blueprint, driver_flag: str | None,
    config: settings_file.Settings, env: Mapping[str, str],
) -> Context:
    instance = None
    if (folder / INSTANCE).is_file():
        instance = Instance.model_validate(YAML(typ="safe").load((folder / INSTANCE).read_text(encoding="utf-8")))
    name = driver_flag or (instance.driver if instance else None)
    driver = Localhost(blueprint.id, instance.driver_settings if instance else {}, env) if name == "localhost" else None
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
    return Context(repo, folder, blueprint, name, driver, world, problem, config.minecraft_eula == "accepted", snapshots, instance)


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
        entry: dict[str, Any] = {"kind": "mod", "project": slug, "side": side}
        if b is None:
            found.append({"kind": "mod", "action": "add", "project": slug, "version": numbers.get(a[0] or "", a[0]), "side": side})  # type: ignore[index]
        elif a is None:
            found.append({"kind": "mod", "action": "remove", "project": slug, "version": numbers.get(b[0] or "", b[0]), "side": side})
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


DRIFT_KIND = {"VERSION": "minecraft", "TYPE": "mod_loader", **{k: "mod_loader" for k in package.LOADER_VERSION_KEY.values()}}


def drift(expected: dict[str, str], found: dict[str, str]) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for key in package.LANE_KEYS:
        e, f = expected.get(key), found.get(key)
        if e == f:
            continue
        if key == "CUSTOM_SERVER_PROPERTIES":
            pe, pf = _properties(e), _properties(f)
            for name in sorted(set(pe) | set(pf)):
                if pe.get(name) != pf.get(name):
                    entries.append({"kind": "setting", "key": name, "expected": pe.get(name), "found": pf.get(name)})
        elif key in ("MODRINTH_PROJECTS", "MODS"):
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


def plan(ctx: Context, overwrite_hand_edits: bool = False) -> Plan:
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
        blocked.append(f"there's no {ctx.driver_name} driver; only localhost exists so far")
    elif (elsewhere := ctx.driver.wrong_machine()) is not None:
        blocked.append(f"this server runs on {elsewhere}, not on this computer ({this_machine()})")
    else:
        text = ctx.driver.read_package()
        if text is not None:
            service = package.our_service(YAML(typ="safe").load(text))[0]
            if old is not None and old_folder is not None:
                found_drift = drift(package.lane_environment(old, old_folder), package.lane(text)["environment"])
    if found_drift and not overwrite_hand_edits:
        blocked.append(
            "the server's package was edited by hand: put the edits in the blueprint, "
            "or deploy with --overwrite-hand-edits"
        )
    if not ctx.eula:
        blocked.append("the Minecraft EULA isn't accepted: set minecraft_eula: accepted in the settings file")
    if ctx.world_problem:
        blocked.append(ctx.world_problem)
    if current and not found_changes and not found_drift:
        blocked.append(f"nothing to deploy: the server already runs revision {current}")
    # Client-only: only mods changed, and the server's own mod list and settings come out the same.
    # A side changed from both to client isn't: the server must drop that mod.
    client_only = (
        bool(found_changes) and all(c["kind"] == "mod" for c in found_changes)
        and old is not None and old_folder is not None
        and package.lane_environment(old, old_folder) == package.lane_environment(ctx.blueprint, ctx.folder)
    )
    touches_world = bool(found_changes or found_drift) and not client_only
    new_world = ctx.world is not None and (not ctx.world.is_dir() or not any(ctx.world.iterdir()))
    snapshot_choice = "client_only" if client_only else "new_world" if new_world else "take"
    messages = [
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
        "messages": messages,
        "blocked": blocked,
    }
    return Plan(data, service)


def status(ctx: Context, service: str = package.SERVICE) -> dict[str, Any]:
    """What the server is doing right now: running, and who is online. ``None`` when the driver can't tell."""
    running: bool | None = None
    players: list[str] | None = None
    if ctx.driver is not None and ctx.driver.wrong_machine() is None:
        if ctx.driver.read_package() is None:
            running, players = False, []
        else:
            running = ctx.driver.running()
            players = ctx.driver.players(service) if running else []
    return {"checked_at": revisions.timestamp(), "running": running, "players_online": players}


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


def _save_instance(ctx: Context) -> None:
    if ctx.instance is None and ctx.driver is not None:
        (ctx.folder / INSTANCE).write_text(
            f"schema_version: 1\ndriver: {ctx.driver.name}\ndriver_settings:\n  machine: {this_machine()}\n",
            encoding="utf-8",
        )


def _client_only(ctx: Context, driver: Localhost, rid: str, previous: str, description: str, text: str) -> Deployed:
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
    revisions.append(ctx.folder, "deploying", rid, description=description)
    try:
        revisions.write_revision(ctx.folder, ctx.blueprint, rid, revisions.Revision(
            ctx.blueprint.id, description, package_version("minecraft-assistant"), driver.name, lock,
            previous, None, "client_only",
        ))
        revisions.append(ctx.folder, "step", rid, step="deploy_package")
        driver.write_compose(text)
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
        "previous": previous, "snapshot_skipped": "client_only", "steps": steps, **evidence.tail(),
    }
    return Deployed(body, passed, steps)


def deploy(
    ctx: Context, description: str, players_ok: bool = False, overwrite_hand_edits: bool = False,
    timeout: float = 600, sleep: Callable[[float], None] = time.sleep,
) -> Deployed:
    planned = plan(ctx, overwrite_hand_edits)
    data = planned.data
    if data["blocked"]:
        raise Blocked(data["blocked"])
    driver, world = ctx.driver, ctx.world
    assert driver is not None and world is not None
    service = planned.service
    _save_instance(ctx)
    revisions.ensure_union_merge(ctx.repo)
    history = revisions.read(ctx.folder)
    if (stuck := history.interrupted()) is not None:
        revisions.append(ctx.folder, "failed", stuck[0], step=stuck[1], kind="failed",
                         message=f"interrupted at the {stuck[1]} step; a new deploy replaced it")
    rid = revisions.unique_revision_id(ctx.folder)
    previous = data["current_revision"]
    existing = driver.read_package()
    placement = package.Placement(driver.project, world.resolve(), package.linux_ids())
    text = (
        package.update(existing, ctx.blueprint, ctx.folder, rid) if existing
        else package.render(ctx.blueprint, ctx.folder, rid, placement)
    )
    if data["snapshot"] == "client_only" and not data["drift"] and existing and previous:
        return _client_only(ctx, driver, rid, previous, description, text)
    image = str(package.lane(text)["image"])
    pulled = subprocess.run(["docker", "pull", image], capture_output=True, text=True)  # the lock needs the exact image
    if pulled.returncode != 0:
        raise Blocked([f"the server image {image} couldn't be downloaded"])
    lock = {"image": image, "image_digest": containers.image_digest(image) or "unknown"}
    now = status(ctx, service)  # asked after the download, the slow part, so it's as fresh as it can be
    if now["players_online"] and not players_ok:
        raise PlayersOnline(now)
    revisions.append(ctx.folder, "deploying", rid, description=description)
    steps: list[dict[str, str]] = []
    evidence: Record = Record.with_checks(*CHECKS)
    snap: dict[str, str] | None = None
    started_at = ""
    seed_before: int | None = None
    paused = False

    def report(passed: bool) -> Deployed:
        body: dict[str, Any] = {
            "format": 1, "kind": "server-deploy", "assistant_version": package_version("minecraft-assistant"),
            "result": "passed" if passed else "failed", "server": ctx.blueprint.id, "revision": rid,
            "previous": previous,
        }
        if snap:
            body["snapshot"] = snap
        else:
            body["snapshot_skipped"] = data["snapshot"]
        body["steps"] = steps
        body.update(evidence.tail())
        return Deployed(body, passed, steps)

    def fail(step: str, kind: str, message: str) -> Deployed:
        steps.append({"step": step, "outcome": "failed", "kind": kind, "message": message})
        revisions.append(ctx.folder, "failed", rid, step=step, kind=kind, message=message)
        try:
            driver.stop()
        except DriverFailed:
            pass
        return report(False)

    step = "snapshot"
    try:
        revisions.append(ctx.folder, "step", rid, step="snapshot")
        if data["snapshot"] == "take":
            seed_before = java.read_level(world).seed
            if now["running"]:
                driver.console(service, "save-off")
                paused = True
                driver.console(service, "save-all flush")
            made = snapshot.create(world, ctx.snapshots, datetime.strptime(rid, "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC))
            snap = {"driver": driver.name, "id": made.archive.name}
        steps.append({"step": "snapshot", "outcome": "done"})

        step = "stop"
        if now["running"] and not players_ok:
            now = status(ctx, service)  # people may have joined while the snapshot was taken
            if now["players_online"]:
                if paused:
                    driver.console(service, "save-on")
                revisions.append(ctx.folder, "failed", rid, step="stop", kind="players_online",
                                 message="players joined during the snapshot: " + ", ".join(now["players_online"]))
                raise PlayersOnline(now)
        revisions.append(ctx.folder, "step", rid, step="stop")
        driver.stop()
        steps.append({"step": "stop", "outcome": "done"})

        revisions.write_revision(ctx.folder, ctx.blueprint, rid, revisions.Revision(
            ctx.blueprint.id, description, package_version("minecraft-assistant"), driver.name, lock,
            previous, snap, None if snap else data["snapshot"],
        ))

        step = "deploy_package"
        revisions.append(ctx.folder, "step", rid, step="deploy_package")
        world.mkdir(parents=True, exist_ok=True)
        driver.write_package(text, ctx.folder / "config")
        revisions.prune(ctx.folder, previous)
        steps.append({"step": "deploy_package", "outcome": "done"})

        step = "start"
        revisions.append(ctx.folder, "step", rid, step="start")
        started_at = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        driver.start()
        steps.append({"step": "start", "outcome": "done"})

        step = "check"
        revisions.append(ctx.folder, "step", rid, step="check")
    except DriverFailed as error:
        return fail(step, error.kind, str(error))
    except OSError as error:
        return fail(step, "failed", str(error))

    log, ready = "", None
    deadline = time.monotonic() + timeout
    while True:
        log = driver.logs(service, started_at)
        match = READY.search(log)
        if match:
            ready = match.group(0)
            break
        if not driver.running() or time.monotonic() > deadline:
            break
        sleep(3)
    if ready is None:
        reason = "the server stopped before it was ready" if not driver.running() else f"not ready after {timeout:.0f} seconds"
        evidence.check("server-ready").record("failed", reason)
    else:
        evidence.check("server-ready").record("passed", ready)
        before_ready = log[: log.find(ready)]
        if data["snapshot"] == "new_world":
            evidence.check("world-loaded").name = "new world was created"
            try:
                created = java.read_level(world).name
            except OSError:
                evidence.check("world-loaded").record("failed", "the server didn't write a world")
            else:
                evidence.check("world-loaded").record("passed", f'level "{created}"')
        else:
            seed_after = java.read_level(world).seed
            if NEW_WORLD.search(before_ready) or (seed_before is not None and seed_after != seed_before):
                evidence.check("world-loaded").record("failed", "the server generated a new world instead")
            else:
                name = java.read_level(world).name
                evidence.check("world-loaded").record("passed", f'level "{name}", seed unchanged')
        expected = {m.filename for m in installed(ctx.folder / ctx.blueprint.pack) if m.file.parent.name == "mods" and m.side != "client"} if ctx.blueprint.pack else set()
        present = {p.name for p in driver.mods_folder().glob("*.jar")} if driver.mods_folder().is_dir() else set()
        missing = sorted(expected - present)
        if missing:
            evidence.check("mods-loaded").record("failed", f"{len(missing)} of {len(expected)} mods missing: {', '.join(missing)}")
        else:
            evidence.check("mods-loaded").record("passed", f"{len(expected)} of {len(expected)} mods installed; the server started")
    if evidence.result != "passed":
        failed = next(c for c in evidence.checks if c.result == "failed")
        return fail("check", "failed", f"{failed.name}: {failed.detail}")
    steps.append({"step": "check", "outcome": "done"})
    revisions.append(ctx.folder, "deployed", rid)
    return report(True)
