"""Which entities survived a conversion: match them by position, then sort the losses.

Bedrock and Java name some entities differently (villager_v2, villager), so
entities are matched by dimension and position, not by id: first to an
entity of the same id within DISTANCE blocks, then to any entity within
RENAME_DISTANCE. A match with a different id is a type change. Named mobs are matched first,
then tamed ones, so a crowd can't take their place.

Unnamed, untamed losses are acceptable when their id is in
data/acceptable-losses.yaml: projectiles, effects and the like. That list is
short and fails safe, since a type missing from it is reported as
unexplained; it records the versions it was checked against, so a newer
world says it may be out of date.

For mobs that were kept, the comparison also checks that a leashed mob is
still leashed: Java keeps the leash on the mob, so a lost leash knot is
fine, but a mob that lost its leash is free to wander.

Only ids, positions, custom names, tamed state, leashes and riders are read;
those fields have been stable for years (ADR-0017). The report format is
documented in the architecture and was signed off by the owner (ADR-0016).
"""

from __future__ import annotations

import functools
import json
import math
import struct
from collections import Counter, defaultdict
from collections.abc import Mapping
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path
from typing import Any

from pynbt import TAG_Compound
from ruamel.yaml import YAML

from minecraft_assistant.world import bedrock, bedrock_db, java, loadtest

DISTANCE = 2.0
RENAME_DISTANCE = 0.5  # converters keep a renamed entity where it was; a wider gap pairs neighbours
LIMIT = 10
LABELS = {"minecraft:overworld": None, "minecraft:the_nether": "Nether", "minecraft:the_end": "End"}
GROUPS = {"projectile", "fireball", "effect", "stored on the mob", "tiny value"}


class CannotCompare(Exception):
    pass


@dataclass(frozen=True)
class Entity:
    id: str
    dimension: str
    position: tuple[float, float, float] | None
    name: str | None = None
    tamed: bool = False
    unbuilt: bool = False  # in a chunk Bedrock hasn't built
    leashed: bool = False
    uid: str | None = None  # Bedrock UniqueID or Java UUID, for following one entity across runs of the same world


@dataclass(frozen=True)
class AcceptableLosses:
    date: str
    java: str
    bedrock: str
    entities: dict[str, str]  # id: group


@functools.cache
def acceptable_losses() -> AcceptableLosses:
    text = resources.files("minecraft_assistant").joinpath("data/acceptable-losses.yaml").read_text(encoding="utf-8")
    data = YAML(typ="safe").load(text)
    checked, listed = data["checked"], data["entities"]
    unknown = set(listed.values()) - GROUPS
    if unknown:
        raise ValueError(f"acceptable-losses.yaml: unknown groups {sorted(unknown)}")
    return AcceptableLosses(str(checked["date"]), str(checked["java"]), str(checked["bedrock"]), dict(listed))


def stale_note(*worlds: tuple[str, str | None]) -> str | None:
    """A note when a world, given as (edition, version), is newer than the list was checked against."""
    listed = acceptable_losses()
    newer = []
    for edition, version in worlds:
        checked = listed.bedrock if edition == "bedrock" else listed.java
        try:
            name = f"{'Bedrock' if edition == 'bedrock' else 'Java'} {version}"
            if version and loadtest.parse_version(version) > loadtest.parse_version(checked) and name not in newer:
                newer.append(name)
        except loadtest.UnsupportedVersion:
            continue
    if not newer:
        return None
    return (
        f"the list of acceptable losses was checked against Java {listed.java} and Bedrock {listed.bedrock}; "
        f"{' and '.join(newer)} {'are' if len(newer) > 1 else 'is'} newer, so new projectile types may show as unexplained"
    )


@dataclass
class Changes:
    kept: int = 0
    changed_type: Counter[tuple[str, str]] = field(default_factory=Counter)
    leashes_kept: int = 0
    leashes_lost: int = 0
    lost_named: list[Entity] = field(default_factory=list)
    lost_tamed: list[Entity] = field(default_factory=list)
    lost_unbuilt: Counter[str] = field(default_factory=Counter)
    lost_acceptable: Counter[str] = field(default_factory=Counter)
    lost_unexplained: Counter[str] = field(default_factory=Counter)
    added: Counter[str] = field(default_factory=Counter)

    def to_json(self) -> dict[str, Any]:
        return {
            "kept": self.kept,
            "changed_type": [
                {"from": a, "to": b, "count": n}
                for (a, b), n in sorted(self.changed_type.items(), key=lambda item: (-item[1], item[0]))
            ],
            "leashes": {"kept": self.leashes_kept, "lost": self.leashes_lost},
            "lost_named": [
                {"name": e.name, "type": e.id, "tamed": e.tamed, "unbuilt": e.unbuilt, "dimension": e.dimension, **_xyz(e)}
                for e in sorted(self.lost_named, key=lambda e: (e.name or "", e.id))
            ],
            "lost_tamed": [
                {"type": e.id, "unbuilt": e.unbuilt, "dimension": e.dimension, **_xyz(e)}
                for e in sorted(self.lost_tamed, key=lambda e: (e.id, e.dimension, _xyz(e)["x"] or 0, _xyz(e)["z"] or 0))
            ],
            "lost_unbuilt": _by_count(self.lost_unbuilt),
            "lost_acceptable": _by_count(self.lost_acceptable),
            "lost_unexplained": _by_count(self.lost_unexplained),
            "added": _by_count(self.added),
        }


def read(world: Path, edition: str) -> list[Entity]:
    """Every entity the game loads. Raises CannotCompare or bedrock_db.UnreadableDatabase."""
    return bedrock_entities(world) if edition == "bedrock" else java_entities(world)


def bedrock_entities(world: Path) -> list[Entity]:
    """Entities chunks list, plus those older worlds keep inside chunks (see bedrock.count)."""
    records = bedrock_db.read_records(world / "db")
    built: set[tuple[int, int, int]] = set()
    listed: dict[bytes, tuple[int, int, int]] = {}
    in_chunks: list[tuple[tuple[int, int, int], bytes]] = []
    for key, value in records.items():
        if key.startswith(bedrock.CHUNK_ENTITY_LIST) and len(key) in (12, 16):
            x, z = struct.unpack_from("<ii", key, 4)
            dimension = struct.unpack_from("<i", key, 12)[0] if len(key) == 16 else 0
            for i in range(0, len(value) - 7, 8):
                listed[value[i : i + 8]] = (dimension, x, z)
            continue
        chunk = bedrock_db.chunk_key(key)
        if chunk is None:
            continue
        if chunk.record_type in bedrock.VERSION_RECORDS:
            built.add((chunk.dimension, chunk.x, chunk.z))
        elif chunk.record_type == bedrock.ENTITY_RECORD:
            in_chunks.append(((chunk.dimension, chunk.x, chunk.z), value))
    for key, value in records.items():
        if key.startswith(bedrock.ACTOR_PREFIX) and (where := listed.get(key[len(bedrock.ACTOR_PREFIX) :])):
            in_chunks.append((where, value))
    return [
        _bedrock_entity(tag, where, where in built)
        for where, value in in_chunks
        for tag in bedrock_db.read_nbt(value)
    ]


def _bedrock_entity(tag: dict[str, Any], where: tuple[int, int, int], built: bool) -> Entity:
    identifier = tag.get("identifier")
    position = tag.get("Pos")
    name = tag.get("CustomName")
    return Entity(
        id=identifier if isinstance(identifier, str) else "unknown",
        dimension=bedrock_db.DIMENSIONS.get(where[0], f"bedrock:{where[0]}"),
        position=tuple(float(p) for p in position[:3]) if isinstance(position, list) and len(position) >= 3 else None,  # type: ignore[arg-type]
        name=name if isinstance(name, str) and name else None,
        tamed=tag.get("IsTamed") == 1,
        unbuilt=not built,
        leashed=isinstance(tag.get("LeasherID"), int) and tag["LeasherID"] != -1,
        uid=str(tag["UniqueID"]) if isinstance(tag.get("UniqueID"), int) else None,
    )


def java_entities(world: Path) -> list[Entity]:
    """Entities in each dimension's entities/ folder, riders included."""
    level = java.read_level(world)
    if level.data_version is None or level.data_version < java.ENTITY_FOLDER_DATA_VERSION:
        raise CannotCompare("worlds saved before Minecraft 1.17 store entities inside chunks, which isn't supported")
    found: list[Entity] = []
    for dimension in java.find_dimensions(world):
        for region in java.region_files(dimension.path / "entities"):
            for chunk in java.iter_chunk_nbt(region):
                for tag in _list(chunk, "Entities"):
                    _java_entity(tag, dimension.name, found)
    return found


def _java_entity(tag: Any, dimension: str, found: list[Entity]) -> None:
    position = [p.value for p in _list(tag, "Pos")]
    found.append(
        Entity(
            id=str(tag["id"].value) if "id" in tag else "unknown",
            dimension=dimension,
            position=(position[0], position[1], position[2]) if len(position) >= 3 else None,
            name=_java_name(tag["CustomName"]) if "CustomName" in tag else None,
            # Horses and llamas say Tame; wolves, cats and parrots have an owner and can sit. Arrows and
            # dropped items also store an Owner, so an owner alone doesn't mean tamed.
            tamed=bool("Tame" in tag and tag["Tame"].value) or (("Owner" in tag or "OwnerUUID" in tag) and "Sitting" in tag),
            leashed="leash" in tag or "Leash" in tag,  # renamed in 1.21
            uid=_java_uuid(tag),
        )
    )
    for rider in _list(tag, "Passengers"):
        _java_entity(rider, dimension, found)


def _java_uuid(tag: Any) -> str | None:
    """The UUID as four ints (1.16+), or as two longs in older worlds."""
    if "UUID" in tag:
        return "".join(f"{part & 0xFFFFFFFF:08x}" for part in tag["UUID"].value)
    if "UUIDMost" in tag and "UUIDLeast" in tag:
        return f"{tag['UUIDMost'].value & (2**64 - 1):016x}{tag['UUIDLeast'].value & (2**64 - 1):016x}"
    return None


def _java_name(tag: Any) -> str | None:
    """A custom name: a text component, stored as JSON before 1.21.5 and as NBT since."""
    if isinstance(tag, TAG_Compound):
        return str(tag["text"].value) or None if "text" in tag else None
    text = str(tag.value)
    try:
        parsed = json.loads(text)
    except ValueError:
        return text or None
    if isinstance(parsed, dict):
        return str(parsed.get("text", "")) or None
    return str(parsed) or None


def _list(tag: Any, key: str) -> list[Any]:
    return list(tag[key].value) if tag is not None and key in tag else []


def compare(
    source: list[Entity],
    output: list[Entity],
    distance: float = DISTANCE,
    rename_distance: float = RENAME_DISTANCE,
    acceptable: Mapping[str, str] | None = None,
) -> Changes:
    acceptable = acceptable_losses().entities if acceptable is None else acceptable
    cells: dict[tuple[str, int, int], list[int]] = defaultdict(list)
    for m, entity in enumerate(output):
        if entity.position:
            cells[_cell(entity, distance)].append(m)
    matched: dict[int, int] = {}
    used: set[int] = set()
    order = sorted(range(len(source)), key=lambda n: (source[n].name is None, not source[n].tamed))
    for same_id, limit in ((True, distance), (False, rename_distance)):
        for n in order:
            entity = source[n]
            if n in matched or entity.position is None:
                continue
            dimension, cx, cz = _cell(entity, distance)
            best: tuple[float, int] | None = None
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for m in cells.get((dimension, cx + dx, cz + dz), ()):
                        other = output[m]
                        if m in used or (same_id and other.id != entity.id):
                            continue
                        gap = math.dist(entity.position, other.position)  # type: ignore[arg-type]
                        if gap <= limit and (best is None or (gap, m) < best):
                            best = (gap, m)
            if best:
                matched[n] = best[1]
                used.add(best[1])
    changes = Changes()
    for n, entity in enumerate(source):
        if n in matched:
            changes.kept += 1
            other = output[matched[n]]
            if other.id != entity.id:
                changes.changed_type[(entity.id, other.id)] += 1
            if entity.leashed:
                if other.leashed:
                    changes.leashes_kept += 1
                else:
                    changes.leashes_lost += 1
        elif entity.name:
            changes.lost_named.append(entity)
        elif entity.tamed:
            changes.lost_tamed.append(entity)
        elif entity.unbuilt:
            changes.lost_unbuilt[entity.id] += 1
        elif entity.id in acceptable:
            changes.lost_acceptable[entity.id] += 1
        else:
            changes.lost_unexplained[entity.id] += 1
    changes.added.update(entity.id for m, entity in enumerate(output) if m not in used)
    return changes


def _cell(entity: Entity, distance: float) -> tuple[str, int, int]:
    assert entity.position
    return entity.dimension, math.floor(entity.position[0] / distance), math.floor(entity.position[2] / distance)


def _xyz(entity: Entity) -> dict[str, int | None]:
    if entity.position is None:
        return {"x": None, "y": None, "z": None}
    return dict(zip("xyz", (math.floor(p) for p in entity.position), strict=True))


def _by_count(counts: Counter[str]) -> dict[str, int]:
    return dict(sorted(counts.items(), key=lambda item: (-item[1], item[0])))


def lost_precious(changes: dict[str, Any]) -> str | None:
    """'2 named and 1 tamed mobs were lost, and 1 leashed mob lost its leash', or None."""
    named, tamed, leashes = len(changes["lost_named"]), len(changes["lost_tamed"]), changes["leashes"]["lost"]
    sentences = []
    if named or tamed:
        parts = [f"{named} named" if named else "", f"{tamed} tamed" if tamed else ""]
        total = named + tamed
        sentences.append(f"{' and '.join(p for p in parts if p)} mob{'s' if total > 1 else ''} {'were' if total > 1 else 'was'} lost")
    if leashes:
        sentences.append(f"{leashes} leashed mob{'s' if leashes > 1 else ''} lost {'their leashes' if leashes > 1 else 'its leash'}")
    return ", and ".join(sentences) or None


def report(changes: dict[str, Any], output_edition: str = "java", limit: int = LIMIT, note: str | None = None) -> list[str]:
    """Report lines for a to_json() result: totals, what was kept, then what was lost and why."""
    lost_named, lost_tamed = changes["lost_named"], changes["lost_tamed"]
    unbuilt, acceptable, unexplained = changes["lost_unbuilt"], changes["lost_acceptable"], changes["lost_unexplained"]
    added = changes["added"]
    lost_by_type = sum(unbuilt.values()) + sum(acceptable.values()) + sum(unexplained.values())
    before = changes["kept"] + len(lost_named) + len(lost_tamed) + lost_by_type
    after = changes["kept"] + sum(added.values())
    lines = [f"Entities: {before:,} → {after:,}", f"  kept: {changes['kept']:,}"]
    if changes["changed_type"]:
        pairs = [f"{_short(c['from'])} → {_short(c['to'])}{_times(c['count'])}" for c in changes["changed_type"]]
        lines.append("    changed type: " + _joined(pairs, limit))
    leashes = changes["leashes"]
    if leashes["kept"] or leashes["lost"]:
        lines.append(f"    leashed: {leashes['kept']:,} kept their leash, {leashes['lost']:,} lost it")
    lines.append(f"  lost, named: {len(lost_named):,}")
    for entity in lost_named[:limit]:
        details = _short(entity["type"]) + (", tamed" if entity["tamed"] else "")
        lines.append(f"    {entity['name']} ({details}) {_where(entity)}")
    if len(lost_named) > limit:
        lines.append(f"    … {len(lost_named) - limit} more, see --json")
    lines.append(f"  lost, tamed: {len(lost_tamed):,}")
    for entity in lost_tamed[:limit]:
        lines.append(f"    {_short(entity['type'])} {_where(entity)}")
    if len(lost_tamed) > limit:
        lines.append(f"    … {len(lost_tamed) - limit} more, see --json")
    if unbuilt:
        lines.append(f"  lost in chunks Bedrock hasn't built: {sum(unbuilt.values()):,}, none named or tamed")
    for title, counts in (("lost, acceptable", acceptable), ("lost, unexplained", unexplained)):
        if counts:
            lines.append(f"  {title}: {sum(counts.values()):,}")
            lines.append("    " + _joined([f"{_short(k)}{_times(n)}" for k, n in counts.items()], limit))
    if added:
        lines.append(f"  new in {'Bedrock' if output_edition == 'bedrock' else 'Java'}: {sum(added.values()):,}")
        lines.append("    " + _joined([f"{_short(k)}{_times(n)}" for k, n in added.items()], limit))
    if note:
        lines.append(f"  note: {note}")
    return lines


def _short(identifier: str) -> str:
    return identifier.removeprefix("minecraft:")


def _times(count: int) -> str:
    return f" ×{count:,}" if count > 1 else ""


def _joined(parts: list[str], limit: int) -> str:
    return ", ".join(parts[:limit]) + (" …" if len(parts) > limit else "")


def _where(entity: dict[str, Any]) -> str:
    if entity["x"] is None:
        return "[position unknown]" + (" (chunk not built)" if entity["unbuilt"] else "")
    label = LABELS.get(entity["dimension"], entity["dimension"])
    place = f"[{entity['x']} {entity['y']} {entity['z']}" + (f", {label}]" if label else "]")
    return place + (" (chunk not built)" if entity["unbuilt"] else "")
