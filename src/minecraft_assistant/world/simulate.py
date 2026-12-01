"""Run a copy of a world on a server with nobody playing, then show what changed.

The copy is opened on a disposable server at the world's own version, with
mob spawning off, while chosen chunks are kept loaded: force-loaded on Java,
ticking areas on Bedrock. On Bedrock that builds chunks it hadn't built yet,
which saves mobs stranded in them before a conversion; on either edition it
shows what the game removes on its own. Entities are followed by their own
ids, so a mob that walks away is still recognised. The output format was
signed off by the owner (ADR-0016).
"""

from __future__ import annotations

import math
import re
import secrets
import shutil
import subprocess
import tempfile
import time
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from minecraft_assistant import containers
from minecraft_assistant.world import bedrock, bedrock_db, entities, java, loadtest, snapshot

BEDROCK_IMAGE = f"itzg/minecraft-bedrock-server:{loadtest.IMAGE_RELEASE}"
BEDROCK_READY = re.compile(r"Server started\.")
BEDROCK_VERSION = re.compile(r"INFO\] Version:? ([\d.]+)")
BEDROCK_AREAS = 10  # Bedrock allows 10 ticking areas
BEDROCK_AREA_CHUNKS = 100  # of at most 100 chunks each
WORLD = {"java": "/data/world", "bedrock": "/data/worlds/simulated"}
EXECUTE_IN = {
    "minecraft:overworld": ("overworld", "minecraft:overworld"),
    "minecraft:the_nether": ("nether", "minecraft:the_nether"),
    "minecraft:the_end": ("the_end", "minecraft:the_end"),
}

Chunk = tuple[str, int, int]  # dimension, chunk x, chunk z


class CannotSimulate(Exception):
    def __init__(self, message: str, details: Sequence[str] = (), log_tail: str = "") -> None:
        super().__init__(message)
        self.details = list(details)
        self.log_tail = log_tail


class Docker(loadtest.DockerCLI):
    def run_command(self, name: str, edition: str, command: str) -> str:
        tool = "send-command" if edition == "bedrock" else "rcon-cli"
        done = subprocess.run(["docker", "exec", name, tool, command], capture_output=True, text=True)
        return done.stdout + done.stderr

    def stop(self, name: str, edition: str, timeout: float = 120) -> None:
        """Stop cleanly, so the server saves the world, then remove the container."""
        if edition == "java":
            self.run_command(name, edition, "save-all flush")
            subprocess.run(["docker", "stop", "--time", str(int(timeout)), name], capture_output=True)
        else:
            self.run_command(name, edition, "stop")
            deadline = time.monotonic() + timeout
            while self.running(name) and time.monotonic() < deadline:
                time.sleep(1)
        self.remove(name)


@dataclass
class Simulation:
    source: dict[str, Any]
    output: dict[str, Any]
    server: dict[str, Any]
    kept_loaded: list[Chunk]
    watched: list[dict[str, Any]] = field(default_factory=list)
    chunks_built: int | None = None
    gone: Counter[str] = field(default_factory=Counter)

    @property
    def lost(self) -> int:
        return sum(1 for w in self.watched if w["after"] is None)

    def to_json(self) -> dict[str, Any]:
        return {
            "format": 1,
            "kind": "world-simulation",
            "source": self.source,
            "output": self.output,
            "server": self.server,
            "kept_loaded": [{"dimension": d, "x": x, "z": z} for d, x, z in self.kept_loaded],
            "watched": self.watched,
            **({"chunks_built": self.chunks_built} if self.chunks_built is not None else {}),
            "gone": dict(sorted(self.gone.items(), key=lambda item: (-item[1], item[0]))),
        }


def chunk_of(entity: entities.Entity) -> Chunk | None:
    if entity.position is None:
        return None
    return entity.dimension, math.floor(entity.position[0]) >> 4, math.floor(entity.position[2]) >> 4


def precious(entity: entities.Entity, edition: str) -> bool:
    """Named or tamed; on Bedrock, only those in chunks it hasn't built, which converters skip."""
    return bool(entity.name or entity.tamed) and (edition != "bedrock" or entity.unbuilt)


def choose_chunks(
    found: Sequence[entities.Entity], edition: str, extra: Sequence[Chunk], limit: int
) -> list[Chunk]:
    chunks = {c for e in found if precious(e, edition) and (c := chunk_of(e))} | set(extra)
    if not chunks:
        raise CannotSimulate(
            "Nothing to keep loaded",
            ["no named or tamed mobs need it" + (" in chunks Bedrock hasn't built" if edition == "bedrock" else "")],
        )
    if len(chunks) > limit:
        raise CannotSimulate(
            f"Too many chunks to keep loaded: {len(chunks):,}",
            [f"the most is {limit:,}, set by max_forced_chunks in the settings file"],
        )
    return sorted(chunks)


def ticking_areas(chunks: Sequence[Chunk]) -> list[tuple[str, int, int, int, int]]:
    """Group chunks into at most 10 rectangles of at most 100 chunks: (dimension, x1, z1, x2, z2)."""
    areas = [(d, x, z, x, z) for d, x, z in chunks]

    def size(a: tuple[str, int, int, int, int]) -> int:
        return (a[3] - a[1] + 1) * (a[4] - a[2] + 1)

    def merged(a: tuple[str, int, int, int, int], b: tuple[str, int, int, int, int]) -> tuple[str, int, int, int, int]:
        return a[0], min(a[1], b[1]), min(a[2], b[2]), max(a[3], b[3]), max(a[4], b[4])

    while len(areas) > BEDROCK_AREAS:
        pairs = [
            (size(merged(a, b)), i, j)
            for i, a in enumerate(areas)
            for j, b in enumerate(areas[i + 1 :], i + 1)
            if a[0] == b[0] and size(merged(a, b)) <= BEDROCK_AREA_CHUNKS
        ]
        if not pairs:
            raise CannotSimulate(
                "The chunks are too spread out for Bedrock",
                [f"Bedrock keeps at most {BEDROCK_AREAS} areas of {BEDROCK_AREA_CHUNKS} chunks loaded"],
            )
        _, i, j = min(pairs)
        areas[i] = merged(areas[i], areas[j])
        del areas[j]
    return areas


def commands(edition: str, chunks: Sequence[Chunk]) -> list[str]:
    """Server commands that turn mob spawning off and keep the chunks loaded."""
    if edition == "bedrock":
        lines = ["gamerule domobspawning false"]
        for n, (dimension, x1, z1, x2, z2) in enumerate(ticking_areas(chunks)):
            where = EXECUTE_IN[dimension][0]
            lines.append(
                f"execute in {where} run tickingarea add {x1 * 16} 0 {z1 * 16} {x2 * 16 + 15} 0 {z2 * 16 + 15} simulate{n} true"
            )
        return lines
    lines = ["gamerule doMobSpawning false"]
    lines += [f"execute in {EXECUTE_IN[d][1]} run forceload add {x * 16} {z * 16}" for d, x, z in chunks]
    return lines


def bedrock_server_version(parts: Sequence[int]) -> str:
    """lastOpenedWithVersion as the server download names it: (1, 20, 51, 1) is 1.20.51.01."""
    if len(parts) < 4:
        raise CannotSimulate("The Bedrock world's version is unknown", ["level.dat has no full lastOpenedWithVersion"])
    return f"{parts[0]}.{parts[1]}.{parts[2]}.{parts[3]:02d}"


def bedrock_built(world: Path) -> set[Chunk]:
    built = set()
    for key in bedrock_db.read_records(world / "db"):
        chunk = bedrock_db.chunk_key(key)
        if chunk and chunk.record_type in bedrock.VERSION_RECORDS:
            built.add((bedrock_db.DIMENSIONS.get(chunk.dimension, f"bedrock:{chunk.dimension}"), chunk.x, chunk.z))
    return built


def watch(before: Sequence[entities.Entity], after: Sequence[entities.Entity], kept: set[Chunk]) -> tuple[list[dict[str, Any]], Counter[str]]:
    now = {e.uid: e for e in after if e.uid}
    watched, gone = [], Counter[str]()
    for entity in before:
        if chunk_of(entity) not in kept:
            continue
        later = now.get(entity.uid) if entity.uid else None
        if entity.name or entity.tamed:
            watched.append({
                "name": entity.name,
                "type": entity.id,
                "tamed": entity.tamed,
                "dimension": entity.dimension,
                "before": _xyz(entity),
                "after": {**_xyz(later), **({"dimension": later.dimension} if later.dimension != entity.dimension else {})} if later else None,
            })
        elif later is None:
            gone[entity.id] += 1
    return watched, gone


def _xyz(entity: entities.Entity) -> dict[str, int]:
    assert entity.position
    return dict(zip("xyz", (math.floor(p) for p in entity.position), strict=True))


def run(
    world: Path,
    edition: str,
    output: Path,
    *,
    extra: Sequence[Chunk] = (),
    minutes: float = 3,
    limit: int = 256,
    allow_upgrade: bool = False,
    docker: Docker | None = None,
    sleep: Callable[[float], None] | None = None,
    timeout: float = 600,
    work_root: Path | None = None,
) -> Simulation:
    """Copy ``world`` to ``output``, run the copy, and report. The source is only read."""
    docker = docker or Docker()
    sleep = sleep or time.sleep
    before = entities.read(world, edition)
    kept = choose_chunks(before, edition, extra, limit)
    lines = commands(edition, kept)
    if edition == "bedrock":
        level = bedrock.read_level(world)
        version, image = ("LATEST" if allow_upgrade else bedrock_server_version(level.version_parts)), BEDROCK_IMAGE
        source = {"path": str(world), "edition": edition, "version": level.version}
        env = {"EULA": "TRUE", "VERSION": version, "LEVEL_NAME": "simulated"}
        ready = BEDROCK_READY
    else:
        java_level = java.read_level(world)
        if not java_level.version:
            raise CannotSimulate("The Java world's version is unknown", ["level.dat has no Version.Name"])
        version, image = java_level.version, loadtest.image_for(java_level.version)
        source = {"path": str(world), "edition": edition, "version": java_level.version}
        env = {"EULA": "TRUE", "TYPE": "VANILLA", "VERSION": version, "LEVEL": "world", "MEMORY": "3G"}
        ready = loadtest.READY
    built_before = bedrock_built(world) if edition == "bedrock" else set()
    snapshot.copy(world, output)
    work = Path(tempfile.mkdtemp(prefix="minecraft-assistant-simulate-", dir=work_root))
    name = f"minecraft-assistant-simulate-{secrets.token_hex(4)}"
    mounts = [containers.Mount(work / "data", "/data", read_only=False), containers.Mount(output, WORLD[edition], read_only=False)]
    (work / "data").mkdir()
    try:
        try:
            docker.start(containers.server_args(image, name, mounts, env, purpose="world-simulate"))
        except subprocess.CalledProcessError as error:
            raise CannotSimulate("The server couldn't be started", [(error.stderr or "").strip().splitlines()[0] if error.stderr else f"docker run exited with {error.returncode}"]) from error
        deadline = time.monotonic() + timeout
        while not ready.search(log := docker.logs(name)):
            if not docker.running(name) or time.monotonic() > deadline:
                why = "the server stopped before it was ready" if not docker.running(name) else "the server wasn't ready in time"
                details = [why]
                if edition == "bedrock" and not allow_upgrade:
                    details.append(f"Bedrock {version} may no longer be downloadable; --allow-upgrade runs the newest version instead")
                raise CannotSimulate("The server didn't start", details, "\n".join(log.splitlines()[-15:]))
            sleep(2)
        running = BEDROCK_VERSION.search(log) if edition == "bedrock" else None
        server_version = running.group(1) if running else version
        for line in lines:
            docker.run_command(name, edition, line)
        sleep(minutes * 60)
        docker.stop(name, edition)
    finally:
        docker.remove(name)
        shutil.rmtree(work, ignore_errors=True)
    after = entities.read(output, edition)
    watched, gone = watch(before, after, set(kept))
    simulation = Simulation(
        source=source,
        output={"path": str(output), "version": _version(output, edition)},
        server={"image": image, "minecraft_version": server_version, "minutes": minutes},
        kept_loaded=kept,
        watched=watched,
        gone=gone,
    )
    if edition == "bedrock":
        built_after = bedrock_built(output)
        simulation.chunks_built = sum(1 for c in kept if c not in built_before and c in built_after)
    return simulation


def _version(world: Path, edition: str) -> str | None:
    return bedrock.read_level(world).version if edition == "bedrock" else java.read_level(world).version


LABELS = entities.LABELS


def report(simulation: Simulation, limit: int = 10) -> list[str]:
    total = len(simulation.watched)
    lines = [f"named and tamed mobs: {total - simulation.lost} of {total} still there"]
    ordered = sorted(simulation.watched, key=lambda w: (w["after"] is not None, w["name"] is None))
    for w in ordered[:limit]:
        traits = ", ".join([w["type"].removeprefix("minecraft:"), *(["tamed"] if w["tamed"] else [])])
        who = f"{w['name']} ({traits})" if w["name"] else f"{w['type'].removeprefix('minecraft:')}" + (" (tamed)" if w["tamed"] else "")
        before = _place(w["before"], w["dimension"])
        after = _place(w["after"], w["after"].get("dimension", w["dimension"])) if w["after"] else "gone"
        lines.append(f"  {who} {before} → {after}")
    if total > limit:
        lines.append(f"  … {total - limit} more, see --json")
    if simulation.chunks_built is not None:
        lines.append(f"chunks Bedrock hadn't built, now built: {simulation.chunks_built:,}")
    if simulation.gone:
        lines.append(f"gone: {sum(simulation.gone.values()):,}")
        parts = [f"{k.removeprefix('minecraft:')}" + (f" ×{n:,}" if n > 1 else "") for k, n in simulation.to_json()["gone"].items()]
        lines.append("  " + ", ".join(parts[:limit]) + (" …" if len(parts) > limit else ""))
    return lines


def _place(xyz: dict[str, int], dimension: str) -> str:
    label = LABELS.get(dimension, dimension)
    return f"[{xyz['x']} {xyz['y']} {xyz['z']}" + (f", {label}]" if label else "]")
