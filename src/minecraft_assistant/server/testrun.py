"""Test runs: the server as the blueprint now describes it, on a disposable copy of the world.

The copy comes from a fresh, verified snapshot, and runs on this computer with
no published ports; its container and files are always removed. The checks:
the server is ready, the same world loaded, the expected mods are in the mod
loader's own list, nothing was lost, a brand-new chunk far from anything
generated generates cleanly, and the jar scan. The record is written to
``servers/<id>/test-runs/<id>.json`` (layout signed off 2026-12-08), and the
history gets a ``test_run`` event.
"""

from __future__ import annotations

import hashlib
import io
import json
import re
import shutil
import tarfile
import tempfile
import time
import tomllib
import urllib.request
from collections import Counter
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from importlib.metadata import version as package_version
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML

from minecraft_assistant import tools
from minecraft_assistant.server import deploy, external, jarscan, package, revisions
from minecraft_assistant.server.deploy import Blocked, Context
from minecraft_assistant.server.localhost import DriverFailed, Localhost
from minecraft_assistant.world import chunks, entities, java, snapshot
from minecraft_assistant.world.evidence import Record
from minecraft_assistant.world.loadtest import LOG_ERROR, NEW_WORLD, READY, java_runtime

TEST_RUNS = "test-runs"
CHECKS = [
    ("server-ready", "server ready"),
    ("world-loaded", "existing world was loaded"),
    ("mods-loaded", "expected mods loaded"),
    ("nothing-lost", "nothing was lost"),
    ("new-chunk", "a new chunk generates"),
    ("jar-scan", "mod dependencies and conflicts"),
]
FABRIC_MOD_LINE = re.compile(r"^\t- (\S+) ")
CHUNK_WAIT = 120.0


@dataclass
class TestRun:
    id: str
    record: dict[str, Any]
    passed: bool


def _unique_id(folder: Path) -> str:
    moment = datetime.now(UTC)
    while (folder / TEST_RUNS / f"{revisions.revision_id(moment)}.json").exists():
        moment += timedelta(seconds=1)
    return revisions.revision_id(moment)


def latest_matching(folder: Path, fingerprint: str) -> dict[str, str] | None:
    """The newest test run of exactly these contents: its id and result."""
    root = folder / TEST_RUNS
    for path in sorted(root.glob("*.json"), reverse=True) if root.is_dir() else []:
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if record.get("fingerprint") == fingerprint:
            return {"id": path.stem, "result": str(record.get("result"))}
    return None


# Jars ---------------------------------------------------------------------

Download = Callable[[str], bytes]


def _download(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=60) as response:  # noqa: S310 - pack URLs, checked by hash below
        data: bytes = response.read()
        return data


def fetch_jars(pack: Path, download: Download = _download) -> list[tuple[str, str, bytes]]:
    """Every mod jar in the pack as (side, file name, bytes), cached and checked against the pack's hashes."""
    cache = tools.cache_dir() / "jars"
    found = []
    for entry in sorted((pack / "mods").glob("*.pw.toml")) if (pack / "mods").is_dir() else []:
        data = tomllib.loads(entry.read_text(encoding="utf-8"))
        info = data.get("download", {})
        algorithm, expected = str(info.get("hash-format", "sha256")), str(info.get("hash", ""))
        cached = cache / f"{algorithm}-{expected}.jar"
        if cached.is_file():
            content = cached.read_bytes()
        else:
            content = download(str(info["url"]))
            if hashlib.new(algorithm, content).hexdigest() != expected:
                raise Blocked([f"{data.get('filename', entry.name)} doesn't match the pack's {algorithm} hash"])
            cache.mkdir(parents=True, exist_ok=True)
            cached.write_bytes(content)
        found.append((str(data.get("side", "both")), str(data.get("filename", entry.name)), content))
    return found


# Checks -------------------------------------------------------------------


def nothing_lost(before: list[entities.Entity], after: list[entities.Entity]) -> tuple[str, str, list[str], list[str]]:
    """(result, detail, errors, warnings). Lost named, tamed or leashed mobs, or a kind of entity
    gone entirely, fail; other losses can be mobs dying while the server ran, so they're warnings."""
    detail = f"{len(before):,} entities before, {len(after):,} after"
    if all(e.uid for e in before) and all(e.uid for e in after):
        still = {e.uid for e in after}
        lost = [e for e in before if e.uid not in still]
        leashes = sum(1 for e in before if e.leashed and e.uid in still
                      and not next(a for a in after if a.uid == e.uid).leashed)
    else:  # without ids, compare named and tamed mobs by what they are, and the rest by count
        def precious(e: entities.Entity) -> tuple[str, str | None, bool]:
            return (e.id, e.name, e.tamed)

        left = Counter(precious(e) for e in after if e.name or e.tamed)
        lost = []
        for e in before:
            if e.name or e.tamed:
                if left[precious(e)]:
                    left[precious(e)] -= 1
                else:
                    lost.append(e)
        plain = Counter(e.id for e in before if not (e.name or e.tamed)) - Counter(e.id for e in after if not (e.name or e.tamed))
        lost += [entities.Entity(kind, "", None) for kind, n in plain.items() for _ in range(n)]
        leashes = max(0, sum(e.leashed for e in before) - sum(e.leashed for e in after))
    errors = [f"{e.name or 'a'} {e.id} was lost" if e.name else f"a tamed {e.id} was lost" for e in lost if e.name or e.tamed]
    if leashes:
        errors.append(f"{leashes} leashed mob{'s' if leashes > 1 else ''} lost {'their leashes' if leashes > 1 else 'its leash'}")
    remaining = Counter(e.id for e in after)
    acceptable = entities.acceptable_losses()
    gone = Counter(e.id for e in lost if not (e.name or e.tamed))
    warnings = []
    for kind, count in sorted(gone.items()):
        if remaining[kind] == 0 and kind not in acceptable:
            errors.append(f"every {kind} ({count}) is gone")
        elif kind not in acceptable:
            warnings.append(f"{count} {kind} gone; mobs can die or despawn while the server runs")
    return ("failed" if errors else "passed"), detail, errors, warnings


def loaded_fabric_mods(log: str) -> set[str] | None:
    """Mod ids from Fabric's "Loading N mods:" list, or None if the log has none."""
    lines = log.splitlines()
    start = next((i for i, line in enumerate(lines) if re.search(r"Loading \d+ mods:", line)), None)
    if start is None:
        return None
    found = set()
    for line in lines[start + 1:]:
        if not line.startswith("\t"):
            break
        match = FABRIC_MOD_LINE.match(line)
        if match:
            found.add(match.group(1))
    return found


NEOFORGE_MOD_FILE = re.compile(r'Found mod file "([^"]+)" \[locator: \{mods folder locator')


def found_neoforge_files(log: str) -> set[str] | None:
    """The mod files NeoForge found in the mods folder, or None if the log shows none. NeoForge stops
    before getting ready if a mod it found fails to load, so found, then ready, means loaded."""
    found = set(NEOFORGE_MOD_FILE.findall(log))
    return found or None


def far_chunk(world: Path) -> tuple[int, int]:
    """A chunk well beyond every region the overworld has, so it can only be generated fresh."""
    regions = list((world / "region").glob("r.*.*.mca")) + list((world / "dimensions" / "minecraft" / "overworld" / "region").glob("r.*.*.mca"))
    furthest = max((abs(int(p.name.split(".")[1])) for p in regions), default=0)
    return (furthest + 8) * 32 + 16, 16


def _chunk_ready(world: Path, chunk: tuple[int, int]) -> bool:
    try:
        found = chunks.read_area(world, "java", "overworld", chunk, 0).chunks.get(chunk)
    except Exception:  # the server may be writing the region file; try again
        return False
    return found is not None and found.state in ("built", "empty")


# The run ------------------------------------------------------------------


def test_run(
    ctx: Context, timeout: float = 600, sleep: Callable[[float], None] = time.sleep,
    download: Download = _download, env: Mapping[str, str] | None = None,
) -> TestRun:
    if isinstance(ctx.driver, external.ExternalDriver):
        raise Blocked([f"test runs for servers on other hosts come later: this one runs on the {ctx.driver.name} driver"])
    planned = deploy.plan(ctx, redeploy=True)
    data = planned.data
    reasons = [r for r in data["blocked"] if not r.startswith("the server's package was edited by hand")]
    if reasons:
        raise Blocked(reasons)
    if not data["changes"]:
        raise Blocked([f"nothing to test: the server already runs revision {data['current_revision']}"])
    world = ctx.world
    assert world is not None
    if not (world / "level.dat").is_file():
        raise Blocked(["the world doesn't exist yet: a new world has nothing to protect, so it needs no test run"])
    if ctx.blueprint.minecraft.mod_loader is None and not ctx.blueprint.pack:
        loader, loader_version = None, None
    else:
        assert ctx.blueprint.minecraft.mod_loader is not None
        loader, loader_version = ctx.blueprint.minecraft.mod_loader.type, ctx.blueprint.minecraft.mod_loader.version
    tid = _unique_id(ctx.folder)
    stamp = datetime.strptime(tid, "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)
    evidence: Record = Record.with_checks(*CHECKS)
    pack = ctx.folder / ctx.blueprint.pack if ctx.blueprint.pack else None
    jars = fetch_jars(pack, download) if pack else []

    # A fresh snapshot of the world as it is, pausing saving if the real server runs.
    now = deploy.status(ctx, planned.service)
    paused = False
    try:
        if now["running"] and ctx.driver is not None:
            ctx.driver.console(planned.service, "save-off")
            paused = True
            ctx.driver.console(planned.service, "save-all flush")
        made = snapshot.create(world, ctx.snapshots, stamp)
    finally:
        if paused and ctx.driver is not None:
            ctx.driver.console(planned.service, "save-on")
    snap = {"driver": ctx.driver.name if ctx.driver else "localhost", "id": made.archive.name}

    scratch = Path(tempfile.mkdtemp(prefix="minecraft-assistant-test-run-"))
    driver = Localhost(f"{ctx.blueprint.id}-test-run", {"data_path": str(scratch / "server")}, env)
    try:
        copy = scratch / "world"
        with tarfile.open(made.archive, "r:gz") as tar:
            tar.extractall(copy, filter="data")
        seed_before = java.read_level(copy).seed
        before = entities.java_entities(copy)
        target = far_chunk(copy)

        # The jar scan needs no server.
        mods: list[jarscan.Mod] = []
        by_jar: dict[str, list[jarscan.Mod]] = {}
        for _side, name, content in jars:
            read = jarscan.read_jar(content, name)
            by_jar[name] = read
            mods += read
        built_in = {"minecraft": ctx.blueprint.minecraft.version,
                    "java": str(java_runtime(ctx.blueprint.minecraft.version))}
        if loader and loader_version:
            built_in["fabricloader" if loader == "fabric" else loader] = loader_version
        client = [m for (side, name, _), in_jar in zip(jars, by_jar.values(), strict=True) if side != "server" for m in in_jar]
        server = [m for (side, name, _), in_jar in zip(jars, by_jar.values(), strict=True) if side != "client" for m in in_jar]
        problems = jarscan.scan(client, built_in, "client") + jarscan.scan(server, built_in, "server")
        unique = list(dict.fromkeys(problems))
        for problem in unique:
            evidence.message(problem.level, "minecraft-assistant", problem.text, check="jar-scan")  # type: ignore[arg-type]
        errors = [p for p in unique if p.level == "error"]
        evidence.check("jar-scan").record(
            "failed" if errors else "passed",
            f"{len(errors)} problem{'s' if len(errors) != 1 else ''} in {len(jars)} jars" if errors
            else f"{len(jars)} jars, no problems" + (f", {len(unique)} warning{'s' if len(unique) != 1 else ''}" if unique else ""),
        )

        # The server, on the copy, with no ports.
        text = package.render(ctx.blueprint, ctx.folder, tid, package.Placement(driver.compose_project, copy, *(package.linux_ids() or (None, None))))
        yaml = YAML()
        compose = yaml.load(text)
        service = compose["services"][package.SERVICE]
        for key in ("ports", "restart"):
            service.pop(key, None)
        out = io.StringIO()
        yaml.dump(compose, out)
        driver.write_package(out.getvalue(), ctx.folder / "config")
        started_at = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        ready = None
        try:
            driver.start()
            deadline = time.monotonic() + timeout
            log = ""
            while True:
                log = driver.logs(package.SERVICE, started_at)
                match = READY.search(log)
                if match:
                    ready = match.group(0)
                    break
                if not driver.running() or time.monotonic() > deadline:
                    break
                sleep(3)
            if ready is None:
                why = "the server stopped before it was ready" if not driver.running() else f"not ready after {timeout:.0f} seconds"
                evidence.check("server-ready").record("failed", why)
            else:
                evidence.check("server-ready").record("passed", ready)
                if NEW_WORLD.search(log[: log.find(ready)]):
                    evidence.check("world-loaded").record("failed", "the server generated a new world instead")
                _mods_loaded(evidence, loader, log, jars, by_jar, driver)
                _new_chunk(evidence, driver, copy, target, sleep)
        finally:
            try:
                driver.docker("down", "--volumes", check=False)
            except DriverFailed:
                pass
        if ready is not None:
            if evidence.check("world-loaded").checked_at is None:
                seed_after = java.read_level(copy).seed
                evidence.check("world-loaded").record(
                    "passed" if seed_after == seed_before else "failed",
                    f'level "{java.read_level(copy).name}", seed unchanged' if seed_after == seed_before
                    else "the seed changed: a different world was loaded",
                )
            result, detail, lost, gone = nothing_lost(before, entities.java_entities(copy))
            evidence.check("nothing-lost").record(result, detail)  # type: ignore[arg-type]
            for text_line in lost:
                evidence.message("error", "minecraft-assistant", text_line, check="nothing-lost")
            for text_line in gone:
                evidence.message("warning", "minecraft-assistant", text_line, check="nothing-lost")
        for check in evidence.checks:
            if check.checked_at is None:
                check.record("skipped", "the server didn't get ready")
    finally:
        shutil.rmtree(scratch, ignore_errors=True)

    record: dict[str, Any] = {
        "format": 1, "kind": "server-test-run", "assistant_version": package_version("minecraft-assistant"),
        "result": evidence.result, "server": ctx.blueprint.id,
        "current_revision": data["current_revision"], "changes": data["changes"],
        "fingerprint": revisions.fingerprint(ctx.folder, ctx.blueprint), "snapshot": snap,
        **evidence.tail(),
    }
    (ctx.folder / TEST_RUNS).mkdir(exist_ok=True)
    (ctx.folder / TEST_RUNS / f"{tid}.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    revisions.append(ctx.folder, "test_run", data["current_revision"], test_run=tid, result=str(evidence.result))
    return TestRun(tid, record, evidence.result == "passed")


def _mods_loaded(
    evidence: Record, loader: str | None, log: str, jars: list[tuple[str, str, bytes]],
    by_jar: dict[str, list[jarscan.Mod]], driver: Localhost,
) -> None:
    server_jars = [name for side, name, _ in jars if side != "client"]
    if loader == "fabric":
        loaded = loaded_fabric_mods(log)
        expected = {by_jar[name][0].id for name in server_jars if by_jar[name] and by_jar[name][0].environment != "client"}
        if loaded is None:
            evidence.check("mods-loaded").record("failed", "Fabric's mod list isn't in the log")
            return
        missing = sorted(expected - loaded)
        evidence.check("mods-loaded").record(
            "failed" if missing else "passed",
            f"{len(missing)} of {len(expected)} not in the loader's list: {', '.join(missing)}" if missing
            else f"{len(expected)} of {len(expected)} mods in the loader's list",
        )
        return
    if not server_jars:
        evidence.check("mods-loaded").record("passed", "no mods: a vanilla server")
        return
    found = found_neoforge_files(log)
    if found is None:
        evidence.check("mods-loaded").record("failed", "NeoForge's list of mod files isn't in the log")
        return
    missing = sorted(set(server_jars) - found)
    evidence.check("mods-loaded").record(
        "failed" if missing else "passed",
        f"{len(missing)} of {len(server_jars)} mod files not found by NeoForge: {', '.join(missing)}" if missing
        else f"{len(server_jars)} of {len(server_jars)} mod files found by NeoForge, and the server got ready",
    )


def _new_chunk(evidence: Record, driver: Localhost, world: Path, chunk: tuple[int, int], sleep: Callable[[float], None]) -> None:
    since = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    x, z = chunk[0] * 16, chunk[1] * 16
    driver.console(package.SERVICE, f"forceload add {x} {z}")
    deadline = time.monotonic() + CHUNK_WAIT
    made = False
    while time.monotonic() < deadline:
        driver.console(package.SERVICE, "save-all flush")
        if _chunk_ready(world, chunk):
            made = True
            break
        sleep(2)
    driver.console(package.SERVICE, f"forceload remove {x} {z}")
    errors = [line for line in driver.logs(package.SERVICE, since).splitlines() if LOG_ERROR.search(line)]
    if not made:
        evidence.check("new-chunk").record("failed", f"chunk {chunk[0]}, {chunk[1]} wasn't generated within {CHUNK_WAIT:.0f} seconds")
    elif errors:
        evidence.check("new-chunk").record("failed", f"chunk {chunk[0]}, {chunk[1]} generated with errors: {errors[0].strip()}")
    else:
        evidence.check("new-chunk").record("passed", f"chunk {chunk[0]}, {chunk[1]} generated without errors")
