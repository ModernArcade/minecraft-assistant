"""Bedrock Edition worlds: level.dat only.

Bedrock's level.dat is an 8-byte header (storage version, payload length),
then little-endian NBT. Chunk and entity data live in a LevelDB database
using Mojang's compression, which no permissively licensed Python library
reads; counting them is deferred (see the roadmap).
"""

from __future__ import annotations

import io
import struct
from dataclasses import dataclass
from pathlib import Path

from pynbt import NBTFile

HEADER = struct.Struct("<ii")


@dataclass(frozen=True)
class Level:
    name: str | None
    version: str | None
    storage_version: int
    last_played_s: int | None


def read_level(world: Path) -> Level:
    raw = (world / "level.dat").read_bytes()
    storage_version, length = HEADER.unpack_from(raw)
    root = NBTFile(io.BytesIO(raw[HEADER.size : HEADER.size + length]), little_endian=True)
    name = root["LevelName"].value if "LevelName" in root else None
    version = None
    if "lastOpenedWithVersion" in root:
        parts = [tag.value for tag in root["lastOpenedWithVersion"].value]
        version = ".".join(str(part) for part in parts[:3])
    last_played = root["LastPlayed"].value if "LastPlayed" in root else None
    return Level(
        name=name, version=version, storage_version=storage_version, last_played_s=last_played
    )
