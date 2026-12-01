"""Find items a Java world holds that its Minecraft version doesn't know, and fix the obvious ones.

The list of known items is the item registry of the official server jar for
that version, read from the jar's built-in data report. The jar comes from
Mojang's version manifest and is checked against Mojang's SHA-1. The report
runs in the pinned server image, and its result is cached per version, so
nothing about items is maintained here (ADR-0017).

An item stack is any compound with a string ``id`` and a ``count`` (or the
older ``Count``), wherever it is: in block entities, entities, players and
nested containers. Only the id is read or changed. Formats are documented in
the architecture and were signed off by the owner (ADR-0016).
"""

from __future__ import annotations

import gzip
import hashlib
import io
import json
import shutil
import subprocess
import tempfile
import urllib.request
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from pynbt import NBTFile, TAG_Compound, TAG_List

from minecraft_assistant import containers, tools
from minecraft_assistant.world import java, loadtest, snapshot
from minecraft_assistant.world.evidence import Record
from minecraft_assistant.world.inspection import WorldReport, inspect

VERSION_MANIFEST = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"
ITEM_REGISTRY = "minecraft:item"

# Bedrock stores some items under their block's name. Each maps to the item
# Java uses. Anything else unknown is reported and left alone.
FIXES = {
    "minecraft:wall_torch": "minecraft:torch",
    "minecraft:soul_wall_torch": "minecraft:soul_torch",
    "minecraft:redstone_wall_torch": "minecraft:redstone_torch",
}

FIX_CHECKS = [
    ("source-snapshot", "source snapshot verified"),
    ("items-fixed", "fixable items replaced"),
    ("output-items-known", "no fixable unknown items remain"),
    ("output-loads", "fixed world loads"),
]


class RegistryUnavailable(Exception):
    """The item registry for a version could not be obtained; the message says why."""


class Runner(Protocol):
    def __call__(self, args: list[str]) -> subprocess.CompletedProcess[str]: ...


def run_process(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, capture_output=True, text=True)


@dataclass(frozen=True)
class Registry:
    ids: frozenset[str]
    server_sha1: str

    def to_json(self) -> dict[str, Any]:
        return {"count": len(self.ids), "server_sha1": self.server_sha1}


def registry(minecraft_version: str, *, runner: Runner = run_process) -> Registry:
    """The item registry of this Minecraft version's server, from the cache or the server jar."""
    cached = tools.cache_dir() / "item-registry" / f"{minecraft_version}.json"
    if cached.is_file():
        data = json.loads(cached.read_text())
        return Registry(frozenset(data["items"]), data["server_sha1"])
    if runner is run_process:
        try:
            containers.require_docker()
        except containers.DockerUnavailable as error:
            raise RegistryUnavailable(f"Docker is needed to read the server's item list: {error}") from error
    jar, sha1 = server_jar(minecraft_version)
    with tempfile.TemporaryDirectory(prefix="minecraft-assistant-items-") as work:
        reports = Path(work)
        shutil.copy(jar, reports / "server.jar")
        args = containers.run_args(
            loadtest.image_for(minecraft_version),
            ["-DbundlerMainClass=net.minecraft.data.Main", "-jar", "server.jar", "--reports", "--output", "out"],
            [containers.Mount(reports, "/work", read_only=False)],
            workdir="/work",
            entrypoint="java",
        )
        done = runner(args)
        report = reports / "out" / "reports" / "registries.json"
        if done.returncode != 0 or not report.is_file():
            raise RegistryUnavailable(f"the {minecraft_version} server's data report failed (exit {done.returncode})")
        ids = sorted(json.loads(report.read_text())[ITEM_REGISTRY]["entries"])
    cached.parent.mkdir(parents=True, exist_ok=True)
    cached.write_text(json.dumps({"server_sha1": sha1, "items": ids}, indent=1) + "\n")
    return Registry(frozenset(ids), sha1)


def server_jar(minecraft_version: str) -> tuple[Path, str]:
    """Download (or reuse) the official server jar, checked against Mojang's SHA-1."""
    try:
        versions = _fetch_json(VERSION_MANIFEST)["versions"]
        entry = next((v for v in versions if v["id"] == minecraft_version), None)
        if entry is None:
            raise RegistryUnavailable(f"Mojang lists no Minecraft {minecraft_version}")
        download = _fetch_json(entry["url"])["downloads"]["server"]
    except (OSError, KeyError, ValueError) as error:
        raise RegistryUnavailable(f"could not read Mojang's version manifest: {error}") from error
    sha1 = download["sha1"]
    path = tools.cache_dir() / "minecraft-server" / minecraft_version / "server.jar"
    if path.is_file() and _sha1(path) == sha1:
        return path, sha1
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(".download")
    try:
        urllib.request.urlretrieve(download["url"], partial)
    except OSError as error:
        raise RegistryUnavailable(f"could not download the {minecraft_version} server: {error}") from error
    if _sha1(partial) != sha1:
        partial.unlink(missing_ok=True)
        raise RegistryUnavailable(f"the {minecraft_version} server download does not match Mojang's checksum")
    partial.replace(path)
    return path, sha1


def _fetch_json(url: str) -> Any:
    with urllib.request.urlopen(url, timeout=30) as response:
        return json.load(response)


def _sha1(path: Path) -> str:
    digest = hashlib.sha1()
    with path.open("rb") as handle:
        while block := handle.read(1024 * 1024):
            digest.update(block)
    return digest.hexdigest()


@dataclass
class Unknown:
    id: str
    stacks: int = 0
    count: int = 0
    fix: str | None = None
    locations: list[dict[str, Any]] = field(default_factory=list)

    def to_json(self) -> dict[str, Any]:
        return {"id": self.id, "stacks": self.stacks, "count": self.count, "fix": self.fix, "locations": self.locations}


@dataclass
class Scan:
    unknown: dict[str, Unknown] = field(default_factory=dict)
    unreadable_chunks: int = 0

    @property
    def fixable(self) -> list[Unknown]:
        return [u for u in self.unknown.values() if u.fix]

    def summary(self) -> str:
        stacks = sum(u.stacks for u in self.unknown.values())
        fixable = " (fixable)" if self.unknown and all(u.fix for u in self.unknown.values()) else ""
        names = ", ".join(self.unknown)
        kinds = "item" if len(self.unknown) == 1 else "items"
        return f"{stacks:,} stack{'' if stacks == 1 else 's'} of {len(self.unknown)} unknown {kinds}: {names}{fixable}"


# A visitor is told about each item stack and its location; it returns the
# replacement id, or None to leave the stack alone.
Visitor = Callable[[TAG_Compound, dict[str, Any]], str | None]


def scan(world: Path, known: frozenset[str]) -> Scan:
    found = Scan()

    def visit(stack: TAG_Compound, location: dict[str, Any]) -> None:
        identifier = stack["id"].value
        if identifier in known:
            return None
        fix = FIXES.get(identifier)
        entry = found.unknown.setdefault(identifier, Unknown(identifier, fix=fix if fix in known else None))
        entry.stacks += 1
        entry.count += _count(stack)
        if location not in entry.locations:
            entry.locations.append(location)
        return None

    found.unreadable_chunks = _walk_world(world, visit, write=False)
    found.unknown = dict(sorted(found.unknown.items(), key=lambda item: (-item[1].stacks, item[0])))
    return found


def fix(world: Path, known: frozenset[str]) -> dict[str, int]:
    """Replace fixable unknown item ids in place, in a copy; return stacks replaced by old id."""
    replaced: dict[str, int] = {}

    def visit(stack: TAG_Compound, location: dict[str, Any]) -> str | None:
        identifier = stack["id"].value
        target = FIXES.get(identifier)
        if identifier in known or target not in known:
            return None
        replaced[identifier] = replaced.get(identifier, 0) + 1
        return target

    _walk_world(world, visit, write=True)
    return replaced


def _walk_world(world: Path, visit: Callable[[TAG_Compound, dict[str, Any]], str | None], *, write: bool) -> int:
    """Visit every item stack in the world; return how many chunks couldn't be read."""
    unreadable = 0
    for dimension in java.find_dimensions(world):
        for folder in ("region", "entities"):
            for region in java.region_files(dimension.path / folder):
                if write:
                    java.rewrite_chunks(region, lambda chunk: _walk_chunk(chunk, dimension.name, visit))
                else:
                    for chunk in java.iter_chunk_nbt(region):
                        if chunk is None:
                            unreadable += 1
                        else:
                            _walk_chunk(chunk, dimension.name, visit)
    players = [(world / "level.dat", "level.dat")]
    players += [(p, f"playerdata/{p.name}") for p in sorted((world / "playerdata").glob("*.dat"))]
    for path, name in players:
        root = NBTFile(io.BytesIO(gzip.decompress(path.read_bytes())))
        if name == "level.dat":
            # Single-player worlds keep the host player in level.dat.
            if "Data" not in root or "Player" not in root["Data"]:
                continue
            target = root["Data"]["Player"]
        else:
            target = root
        if _walk_tag(target, {"player": name}, visit) and write:
            buffer = io.BytesIO()
            root.save(buffer)
            path.write_bytes(gzip.compress(buffer.getvalue()))
    return unreadable


def _walk_chunk(chunk: NBTFile, dimension: str, visit: Callable[[TAG_Compound, dict[str, Any]], str | None]) -> bool:
    root = chunk["Level"] if "Level" in chunk else chunk
    changed = False
    for key in ("block_entities", "TileEntities"):
        for holder in root[key].value if key in root else []:
            location = {"dimension": dimension, "x": _int(holder, "x"), "y": _int(holder, "y"), "z": _int(holder, "z")}
            changed |= _walk_tag(holder, {**location, "holder": _id(holder)}, visit)
    for key in ("Entities",):  # entities/ files, and chunks saved before 1.17
        for holder in root[key].value if key in root else []:
            changed |= _walk_tag(holder, _entity_location(holder, dimension), visit)
    return changed


def _walk_tag(tag: Any, location: dict[str, Any], visit: Callable[[TAG_Compound, dict[str, Any]], str | None]) -> bool:
    changed = False
    for stack in _stacks(tag):
        target = visit(stack, location)
        if target is not None:
            stack["id"].value = target
            changed = True
    return changed


def _stacks(tag: Any) -> Iterator[TAG_Compound]:
    if isinstance(tag, TAG_Compound):
        identifier = tag.get("id")
        if identifier is not None and isinstance(identifier.value, str) and ("count" in tag or "Count" in tag):
            yield tag
        for child in tag.values():
            yield from _stacks(child)
    elif isinstance(tag, TAG_List):
        for child in tag.value:
            yield from _stacks(child)


def _entity_location(entity: TAG_Compound, dimension: str) -> dict[str, Any]:
    position = [int(p.value // 1) for p in entity["Pos"].value] if "Pos" in entity else [None, None, None]
    return {"dimension": dimension, "x": position[0], "y": position[1], "z": position[2], "holder": _id(entity)}


def _id(tag: TAG_Compound) -> str | None:
    return tag["id"].value if "id" in tag and isinstance(tag["id"].value, str) else None


def _int(tag: TAG_Compound, key: str) -> int | None:
    return int(tag[key].value) if key in tag else None


def _count(stack: TAG_Compound) -> int:
    for key in ("count", "Count"):
        if key in stack:
            return int(stack[key].value)
    return 0


def check_report(world: Path, minecraft_version: str, found: Registry, result: Scan) -> dict[str, Any]:
    """The `world items check --json` shape."""
    return {
        "world": str(world),
        "minecraft_version": minecraft_version,
        "item_registry": found.to_json(),
        "unknown_items": [u.to_json() for u in result.unknown.values()],
    }


def describe(unknown: Unknown, limit: int = 10) -> str:
    """One warning line: the id, how many stacks, and up to ``limit`` places."""
    places = [_place(location) for location in unknown.locations[:limit]]
    more = len(unknown.locations) - limit
    if more > 0:
        places.append(f"and {more:,} more")
    stacks = f"{unknown.stacks:,} stack{'' if unknown.stacks == 1 else 's'}"
    return f"{unknown.id} ×{stacks}: {'; '.join(places)}"


def _place(location: dict[str, Any]) -> str:
    if "player" in location:
        return f"player ({location['player']})"
    holder = (location.get("holder") or "something").removeprefix("minecraft:").replace("_", " ")
    dimension = location["dimension"].removeprefix("minecraft:").replace("the_", "")
    return f"{holder} at {dimension} {location['x']} {location['y']} {location['z']}"


@dataclass
class ItemsFixRecord(Record):
    source: dict[str, Any] = field(default_factory=dict)
    output: dict[str, Any] = field(default_factory=dict)
    fixed_items: list[dict[str, Any]] = field(default_factory=list)
    unfixed_items: list[dict[str, Any]] = field(default_factory=list)

    def to_json(self) -> dict[str, Any]:
        return {
            **self.header("world-items-fix"),
            "source": self.source,
            "output": self.output,
            "fixed": self.fixed_items,
            "unfixed": self.unfixed_items,
            **self.tail(),
        }


def fix_world(
    source: Path,
    report: WorldReport,
    snapshot_archive: Path,
    output: Path,
    found: Registry,
    *,
    source_record: str | None = None,
    output_record: str | None = None,
    load_test: Callable[[Path, WorldReport], loadtest.Evidence] | None = None,
) -> ItemsFixRecord:
    record: ItemsFixRecord = ItemsFixRecord.with_checks(*FIX_CHECKS)
    current = snapshot.fingerprint_folder(source)
    record.source = {
        **({"record": source_record} if source_record else {}),
        "edition": report.edition,
        "version": report.version,
        "data_version": report.data_version,
        "last_played": report.last_played,
        "last_modified": report.last_modified,
        "content_sha256": current,
        "snapshot_sha256": None,
    }
    verified = snapshot.verify(snapshot_archive)
    manifest = snapshot.read_manifest(snapshot_archive)
    if not verified.ok or manifest.get("content_sha256") != current:
        detail = "; ".join(verified.problems) or "the snapshot is not of the world as it is now"
        record.check("source-snapshot").record("failed", detail)
        return record
    record.source["snapshot_sha256"] = manifest["archive_sha256"]
    record.check("source-snapshot").record("passed", snapshot_archive.name)

    snapshot.copy(source, output)
    replaced = fix(output, found.ids)
    record.fixed_items = [
        {"from": old, "to": FIXES[old], "stacks": count} for old, count in sorted(replaced.items())
    ]
    total = sum(replaced.values())
    record.check("items-fixed").record("passed", f"{total:,} stack{'' if total == 1 else 's'}")

    after = scan(output, found.ids)
    record.unfixed_items = [{"id": u.id, "stacks": u.stacks} for u in after.unknown.values() if not u.fix]
    remaining = sum(u.stacks for u in after.fixable)
    if remaining:
        record.check("output-items-known").record("failed", f"{remaining:,} fixable stacks remain")
        return record
    record.check("output-items-known").record("passed")

    output_report = inspect(output)
    record.output = {
        **({"record": output_record} if output_record else {}),
        "edition": output_report.edition,
        "version": output_report.version,
        "data_version": output_report.data_version,
        "content_sha256": snapshot.fingerprint_folder(output),
    }
    version = output_report.version or ""
    if load_test is None:
        def load_test(path: Path, world: WorldReport) -> loadtest.Evidence:
            return loadtest.run(path, world, version)
    evidence = load_test(output, output_report)
    passed = sum(1 for c in evidence.checks if c.result == "passed")
    for entry in evidence.messages:
        record.message(entry["level"], entry["source"], entry["text"], check="output-loads")  # type: ignore[arg-type]
    record.check("output-loads").record(
        "passed" if evidence.result == "passed" else "failed",
        f"{passed} of {len(evidence.checks)} load checks passed on Minecraft {version}",
    )
    return record
