"""What is stored in each chunk of an area, for debugging. Read-only.

For Java, a chunk's generation status, how many sections hold blocks, and the
ids of its block entities and entities. For Bedrock, which records the chunk
has, its finalized state, and the ids of its block entities and the entities
it lists. Block contents beyond "air or not" are never read (ADR-0017). The
output format is documented in the architecture and was signed off by the
owner (ADR-0016).
"""

from __future__ import annotations

import struct
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from pynbt import NBTFile

from minecraft_assistant.world import bedrock, bedrock_db, java

State = Literal["built", "empty", "generating", "unreadable"]
DIMENSIONS = {"overworld": "minecraft:overworld", "nether": "minecraft:the_nether", "end": "minecraft:the_end"}
BEDROCK_DIMENSIONS = {name: number for number, name in bedrock_db.DIMENSIONS.items()}
AIR = {"minecraft:air", "minecraft:cave_air", "minecraft:void_air"}
FINALIZED = {0: "needs ticking", 1: "needs population", 2: "done"}
MAP_MARKS = {"built": "#", "generating": "+", "empty": "o", "unreadable": "?"}
LEGEND = "# built  + still generating (Java)  o stored, no blocks  ? unreadable  . not stored  @ the chunk asked about"


@dataclass
class Chunk:
    x: int
    z: int
    state: State
    details: dict[str, Any] = field(default_factory=dict)

    def to_json(self) -> dict[str, Any]:
        return {"x": self.x, "z": self.z, "state": self.state, **self.details}


@dataclass
class Area:
    world: Path
    edition: str
    dimension: str
    center: tuple[int, int]
    radius: int
    chunks: dict[tuple[int, int], Chunk]

    def to_json(self) -> dict[str, Any]:
        return {
            "world": str(self.world),
            "edition": self.edition,
            "dimension": self.dimension,
            "center": {"chunk_x": self.center[0], "chunk_z": self.center[1]},
            "radius": self.radius,
            "chunks": [chunk.to_json() for _, chunk in sorted(self.chunks.items(), key=lambda item: (item[0][1], item[0][0]))],
        }

    def map(self) -> list[str]:
        cx, cz = self.center
        rows = []
        for z in range(cz - self.radius, cz + self.radius + 1):
            row = ""
            for x in range(cx - self.radius, cx + self.radius + 1):
                chunk = self.chunks.get((x, z))
                row += "@" if (x, z) == self.center else MAP_MARKS[chunk.state] if chunk else "."
            rows.append(row)
        return rows


def read_area(world: Path, edition: str, dimension: str, center: tuple[int, int], radius: int) -> Area:
    """Read every stored chunk within ``radius`` chunks of ``center`` (a square)."""
    name = DIMENSIONS[dimension]
    if edition == "bedrock":
        found = _bedrock_area(world, BEDROCK_DIMENSIONS[name], center, radius)
    else:
        found = _java_area(world, name, center, radius)
    return Area(world, edition, name, center, radius, found)


def _in_area(x: int, z: int, center: tuple[int, int], radius: int) -> bool:
    return abs(x - center[0]) <= radius and abs(z - center[1]) <= radius


def _java_area(world: Path, name: str, center: tuple[int, int], radius: int) -> dict[tuple[int, int], Chunk]:
    folder = next((d.path for d in java.find_dimensions(world) if d.name == name), None)
    found: dict[tuple[int, int], Chunk] = {}
    if folder is None:
        return found
    entities: dict[tuple[int, int], Counter[str]] = {}
    for region in java.region_files(folder / "entities"):
        for (x, z), chunk in _region_chunks(region, center, radius):
            if chunk is not None:
                entities[(x, z)] = _riders_too(_list(chunk, "Entities"))
    for region in java.region_files(folder / "region"):
        for (x, z), chunk in _region_chunks(region, center, radius):
            if chunk is None:
                found[(x, z)] = Chunk(x, z, "unreadable")
                continue
            root = chunk["Level"] if "Level" in chunk else chunk
            status = str(root["Status"].value) if "Status" in root else "unknown"
            sections = _list(root, "sections") or _list(root, "Sections")
            with_blocks = sum(1 for section in sections if _has_blocks(section))
            full = status.removeprefix("minecraft:") in ("full", "postprocessed")
            state: State = "generating" if not full else "built" if with_blocks else "empty"
            held = entities.get((x, z), Counter()) + _riders_too(_list(root, "Entities"))
            found[(x, z)] = Chunk(
                x, z, state,
                {
                    "status": status,
                    "sections_with_blocks": with_blocks,
                    "block_entities": dict(_ids(_list(root, "block_entities") + _list(root, "TileEntities"))),
                    "entities": dict(held),
                },
            )
    return found


def _region_chunks(region: Path, center: tuple[int, int], radius: int) -> list[tuple[tuple[int, int], NBTFile | None]]:
    rx, rz = (int(part) for part in region.name.split(".")[1:3])
    overlaps_x = rx * 32 <= center[0] + radius and center[0] - radius <= rx * 32 + 31
    overlaps_z = rz * 32 <= center[1] + radius and center[1] - radius <= rz * 32 + 31
    if not (overlaps_x and overlaps_z):
        return []
    result = []
    for index, chunk in java.indexed_chunks(region):
        x, z = rx * 32 + index % 32, rz * 32 + index // 32
        if _in_area(x, z, center, radius):
            result.append(((x, z), chunk))
    return result


def _has_blocks(section: Any) -> bool:
    states = section["block_states"] if "block_states" in section else section
    palette = states["palette"].value if "palette" in states else states["Palette"].value if "Palette" in states else []
    return any(entry["Name"].value not in AIR for entry in palette)


def _list(tag: Any, key: str) -> list[Any]:
    return list(tag[key].value) if key in tag else []


def _ids(tags: list[Any]) -> Counter[str]:
    return Counter(str(tag["id"].value) for tag in tags if "id" in tag)


def _riders_too(tags: list[Any]) -> Counter[str]:
    """Count entities by id, including riders, which Java stores inside their vehicle."""
    counts = _ids(tags)
    for tag in tags:
        counts += _riders_too(_list(tag, "Passengers"))
    return counts


def _bedrock_area(world: Path, dimension: int, center: tuple[int, int], radius: int) -> dict[tuple[int, int], Chunk]:
    records = bedrock_db.read_records(world / "db")
    by_chunk: dict[tuple[int, int], dict[int, list[bytes]]] = {}
    listed: dict[tuple[int, int], list[bytes]] = {}
    for key, value in records.items():
        if key.startswith(bedrock.CHUNK_ENTITY_LIST) and len(key) in (12, 16):
            x, z = struct.unpack_from("<ii", key, 4)
            number = struct.unpack_from("<i", key, 12)[0] if len(key) == 16 else 0
            if number == dimension and _in_area(x, z, center, radius):
                listed[(x, z)] = [value[i : i + 8] for i in range(0, len(value) - 7, 8)]
            continue
        chunk = bedrock_db.chunk_key(key)
        if chunk and chunk.dimension == dimension and _in_area(chunk.x, chunk.z, center, radius):
            by_chunk.setdefault((chunk.x, chunk.z), {}).setdefault(chunk.record_type, []).append(value)
    found: dict[tuple[int, int], Chunk] = {}
    for (x, z) in by_chunk.keys() | listed.keys():
        kinds = by_chunk.get((x, z), {})
        entities: Counter[str] = Counter()
        try:
            for value in kinds.get(bedrock.ENTITY_RECORD, []):
                entities.update(str(e.get("identifier", "unknown")) for e in bedrock_db.read_nbt(value))
            for uid in listed.get((x, z), []):
                actor = records.get(bedrock.ACTOR_PREFIX + uid)
                if actor is not None:
                    entities.update(str(e.get("identifier", "unknown")) for e in bedrock_db.read_nbt(actor))
            block_entities: Counter[str] = Counter()
            for value in kinds.get(0x31, []):
                block_entities.update(str(e.get("id", "unknown")) for e in bedrock_db.read_nbt(value))
        except bedrock_db.UnreadableDatabase:
            found[(x, z)] = Chunk(x, z, "unreadable")
            continue
        finalized = kinds.get(0x36)
        state: State = "built" if any(k in kinds for k in bedrock.VERSION_RECORDS) else "empty"
        found[(x, z)] = Chunk(
            x, z, state,
            {
                "records": {bedrock_db.RECORD_TYPES.get(k, f"0x{k:02x}"): len(v) for k, v in sorted(kinds.items())},
                "finalized": FINALIZED.get(struct.unpack_from("<i", finalized[0])[0]) if finalized and len(finalized[0]) >= 4 else None,
                "block_entities": dict(block_entities),
                "entities": dict(entities),
            },
        )
    return found


def describe(area: Area, chunk: Chunk | None, position: tuple[int, int]) -> list[str]:
    """Report lines for one chunk: a heading, then what it holds."""
    x, z = position
    where = f"Chunk {x}, {z} (blocks {x * 16}..{x * 16 + 15}, {z * 16}..{z * 16 + 15})"
    label = area.dimension.removeprefix("minecraft:").replace("the_", "").capitalize()
    if chunk is None:
        return [f"{where}, {label}: not stored"]
    state = {"built": "built", "empty": "stored, no blocks", "generating": "still generating", "unreadable": "unreadable"}[chunk.state]
    lines = [f"{where}, {label}: {state}"]
    details = chunk.details
    if "records" in details:
        records = ", ".join(
            name + (f" ({details['finalized']})" if name == "FinalizedState" and details["finalized"] else "") + (f" ×{n}" if n > 1 else "")
            for name, n in details["records"].items()
        )
        lines.append(f"  records: {records}")
        if chunk.state == "empty":
            lines.append("  no Version record, so Bedrock hasn't built this chunk")
    elif "status" in details:
        lines.append(f"  status: {details['status']}, {details['sections_with_blocks']} sections with blocks")
    for key, title in (("block_entities", "block entities"), ("entities", "entities")):
        if details.get(key):
            lines.append(f"  {title}: " + ", ".join(f"{n}" + (f" ×{c}" if c > 1 else "") for n, c in sorted(details[key].items(), key=lambda i: (-i[1], i[0]))))
    return lines
