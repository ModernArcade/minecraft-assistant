"""Bedrock Edition worlds: level.dat, and chunk and entity counts.

Bedrock's level.dat is an 8-byte header (storage version, payload length),
then little-endian NBT. Chunk and entity data live in the world's LevelDB
database, which bedrock_db reads.

Since 1.18.30 each entity is its own record (actorprefix + id), and each
chunk lists the ids of its entities in a digp record. Bedrock loads only the
entities a chunk lists; records no chunk lists are left over and never
loaded, so they are reported, not counted. Older worlds keep a chunk's
entities inside the chunk (record type Entity), and worlds upgraded from
then may hold both kinds. Players are stored separately and not counted.
"""

from __future__ import annotations

import io
import struct
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from pynbt import NBTFile

from minecraft_assistant.world import bedrock_db

ACTOR_PREFIX = b"actorprefix"
CHUNK_ENTITY_LIST = b"digp"
VERSION_RECORDS = (0x2C, 0x76)  # Version, LegacyVersion: the chunk has been built
ENTITY_RECORD = 0x32

HEADER = struct.Struct("<ii")


@dataclass(frozen=True)
class Level:
    name: str | None
    version: str | None
    storage_version: int
    last_played_s: int | None
    version_parts: tuple[int, ...] = ()  # all of lastOpenedWithVersion, such as (1, 20, 51, 1, 0)


def read_level(world: Path) -> Level:
    raw = (world / "level.dat").read_bytes()
    storage_version, length = HEADER.unpack_from(raw)
    root = NBTFile(io.BytesIO(raw[HEADER.size : HEADER.size + length]), little_endian=True)
    name = root["LevelName"].value if "LevelName" in root else None
    version = None
    parts: list[int] = []
    if "lastOpenedWithVersion" in root:
        parts = [tag.value for tag in root["lastOpenedWithVersion"].value]
        version = ".".join(str(part) for part in parts[:3])
    last_played = root["LastPlayed"].value if "LastPlayed" in root else None
    return Level(
        name=name, version=version, storage_version=storage_version, last_played_s=last_played,
        version_parts=tuple(parts),
    )


@dataclass
class Counts:
    chunks: Counter[int] = field(default_factory=Counter)  # built chunks, by dimension
    entities: dict[int, Counter[str]] = field(default_factory=dict)  # by dimension, then id
    unlisted_entities: int = 0


def count(world: Path) -> Counts:
    """Count built chunks and loaded entities per dimension. Raises bedrock_db.UnreadableDatabase."""
    records = bedrock_db.read_records(world / "db")
    counts = Counts()
    built: set[tuple[int, int, int]] = set()
    listed: dict[bytes, int] = {}

    def tally(dimension: int, entity: dict[str, object]) -> None:
        identifier = entity.get("identifier")
        counts.entities.setdefault(dimension, Counter())[identifier if isinstance(identifier, str) else "unknown"] += 1

    for key, value in records.items():
        if key.startswith(CHUNK_ENTITY_LIST) and len(key) in (12, 16):
            dimension = struct.unpack_from("<i", key, 12)[0] if len(key) == 16 else 0
            for i in range(0, len(value) - 7, 8):
                listed[value[i : i + 8]] = dimension
            continue
        chunk = bedrock_db.chunk_key(key)
        if chunk is None:
            continue
        if chunk.record_type in VERSION_RECORDS:
            built.add((chunk.dimension, chunk.x, chunk.z))
        elif chunk.record_type == ENTITY_RECORD:
            for entity in bedrock_db.read_nbt(value):
                tally(chunk.dimension, entity)
    for key, value in records.items():
        if not key.startswith(ACTOR_PREFIX):
            continue
        dimension = listed.get(key[len(ACTOR_PREFIX) :])
        if dimension is None:
            counts.unlisted_entities += 1
            continue
        for entity in bedrock_db.read_nbt(value):
            tally(dimension, entity)
    counts.chunks.update(dimension for dimension, _, _ in built)
    return counts
