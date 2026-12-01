"""Java Edition worlds: level.dat and Anvil region files.

A region file starts with a 4 KiB table of 1,024 chunk locations. A non-zero
entry means the chunk exists. Each chunk's data is a 4-byte length, a
1-byte compression type, then NBT.
"""

from __future__ import annotations

import gzip
import io
import struct
import zlib
from collections import Counter
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pynbt import NBTFile

SECTOR = 4096
CHUNKS_PER_REGION = 1024

# 1.17 (data version 2724) moved entities out of region files into entities/.
ENTITY_FOLDER_DATA_VERSION = 2724

COMPRESSION_GZIP = 1
COMPRESSION_ZLIB = 2
COMPRESSION_NONE = 3
COMPRESSION_LZ4 = 4
EXTERNAL_FLAG = 0x80

# Folders holding each dimension's region/ and entities/. Worlds saved before
# Minecraft 26.1 use the root and DIM-1/DIM1; 26.x uses dimensions/<ns>/<name>/,
# which find_dimensions also uses for datapack dimensions.
VANILLA_DIMENSIONS = {
    "minecraft:overworld": Path("."),
    "minecraft:the_nether": Path("DIM-1"),
    "minecraft:the_end": Path("DIM1"),
}


@dataclass(frozen=True)
class Level:
    name: str | None
    version: str | None
    data_version: int | None
    last_played_ms: int | None
    seed: int | None


@dataclass
class Dimension:
    name: str
    path: Path
    region_files: int = 0
    chunks: int = 0
    entities: Counter[str] = field(default_factory=Counter)
    unreadable_chunks: int = 0


def read_level(world: Path) -> Level:
    with gzip.open(world / "level.dat", "rb") as handle:
        root = NBTFile(io.BytesIO(handle.read()))
    data = _get(root, "Data")
    return Level(
        name=_value(data, "LevelName"),
        version=_value(_get(data, "Version"), "Name"),
        data_version=_value(data, "DataVersion"),
        last_played_ms=_value(data, "LastPlayed"),
        seed=_value(_get(data, "WorldGenSettings"), "seed")
        or _value(data, "RandomSeed")
        or _seed_from_world_gen_settings(world),
    )


def _seed_from_world_gen_settings(world: Path) -> int | None:
    """Minecraft 26.x moved the seed out of level.dat into this file."""
    path = world / "data" / "minecraft" / "world_gen_settings.dat"
    if not path.is_file():
        return None
    raw = path.read_bytes()
    root = NBTFile(io.BytesIO(gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw))
    seed: int | None = _value(_get(root, "data"), "seed")
    return seed


def find_dimensions(world: Path) -> list[Dimension]:
    """List dimensions that have region data, vanilla first, then custom ones."""
    found = [
        Dimension(name, world / relative)
        for name, relative in VANILLA_DIMENSIONS.items()
        if (world / relative / "region").is_dir()
    ]
    known = {dimension.path.resolve() for dimension in found}
    custom_root = world / "dimensions"
    if custom_root.is_dir():
        for region in sorted(custom_root.glob("*/*/region")):
            folder = region.parent
            if folder.resolve() not in known:
                found.append(Dimension(f"{folder.parent.name}:{folder.name}", folder))
    return found


def region_files(folder: Path) -> list[Path]:
    return sorted(folder.glob("r.*.*.mca")) if folder.is_dir() else []


def count_chunks(region: Path) -> int:
    with region.open("rb") as handle:
        header = handle.read(SECTOR)
    if len(header) < SECTOR:
        return 0
    locations = struct.unpack(f">{CHUNKS_PER_REGION}I", header)
    return sum(1 for location in locations if location)


def iter_chunk_nbt(region: Path) -> Iterator[NBTFile | None]:
    """Yield each stored chunk's NBT, or None for a chunk that can't be decoded."""
    for _, chunk in _iter_indexed_chunks(region):
        yield chunk


def _iter_indexed_chunks(region: Path) -> Iterator[tuple[int, NBTFile | None]]:
    """Yield (index in the region's location table, NBT or None) for each stored chunk."""
    with region.open("rb") as handle:
        data = handle.read()
    if len(data) < SECTOR:
        return
    for index, location in enumerate(struct.unpack(f">{CHUNKS_PER_REGION}I", data[:SECTOR])):
        if not location:
            continue
        start = (location >> 8) * SECTOR
        if start + 5 > len(data):
            yield index, None
            continue
        length, compression = struct.unpack(">IB", data[start : start + 5])
        payload = data[start + 5 : start + 4 + length]
        if compression & EXTERNAL_FLAG:
            yield index, None
            continue
        try:
            yield index, NBTFile(io.BytesIO(_decompress(compression, payload)))
        except Exception:
            yield index, None


def rewrite_chunks(region: Path, edit: Callable[[NBTFile], bool]) -> int:
    """Call ``edit`` on every readable chunk and save the chunks it changed; return how many.

    ``edit`` returns True when it changed the chunk. A changed chunk is written
    zlib-compressed into its old sectors when it fits, otherwise at the end of
    the file, and its location is updated. Its timestamp is kept.
    """
    changed = [(index, chunk) for index, chunk in _iter_indexed_chunks(region) if chunk is not None and edit(chunk)]
    if not changed:
        return 0
    with region.open("r+b") as handle:
        for index, chunk in changed:
            buffer = io.BytesIO()
            chunk.save(buffer)
            payload = zlib.compress(buffer.getvalue())
            blob = struct.pack(">IB", len(payload) + 1, COMPRESSION_ZLIB) + payload
            blob += b"\0" * (-len(blob) % SECTOR)
            sectors = len(blob) // SECTOR
            handle.seek(index * 4)
            location = struct.unpack(">I", handle.read(4))[0]
            offset = location >> 8
            if sectors > (location & 0xFF):
                offset = (handle.seek(0, io.SEEK_END) + SECTOR - 1) // SECTOR
            handle.seek(offset * SECTOR)
            handle.write(blob)
            handle.seek(index * 4)
            handle.write(struct.pack(">I", offset << 8 | sectors))
    return len(changed)


def remove_empty_chunks(dimension: Dimension) -> int:
    """Delete chunks stored with no sections and no block entities; return how many.

    Such a chunk is marked as generated but holds nothing, so Minecraft shows a
    hole down to the void and never fills it. Without it, Minecraft generates
    the chunk afresh from the seed. Only the region's location table is
    changed: the chunk's entries in region/, entities/ and poi/ are cleared,
    and the space they used is reclaimed when Minecraft next writes the file.
    Chunks that can't be decoded, or that have no section list, are kept.
    """
    removed = 0
    for region in region_files(dimension.path / "region"):
        empty = [index for index, chunk in _iter_indexed_chunks(region) if chunk is not None and _is_empty(chunk)]
        if not empty:
            continue
        for folder in ("region", "entities", "poi"):
            _clear_locations(dimension.path / folder / region.name, empty)
        removed += len(empty)
    return removed


def _is_empty(chunk: NBTFile) -> bool:
    # Chunks saved before 1.18 wrap their data in "Level" and spell it "Sections".
    level = _get(chunk, "Level")
    root = chunk if level is None else level
    sections = _get(root, "sections")
    if sections is None:
        sections = _get(root, "Sections")
    if sections is None or sections.value:
        return False
    return not (_list(root, "block_entities") or _list(root, "TileEntities"))


def _clear_locations(region: Path, indexes: list[int]) -> None:
    if not region.is_file() or region.stat().st_size < 2 * SECTOR:
        return
    with region.open("r+b") as handle:
        for index in indexes:
            handle.seek(index * 4)
            handle.write(b"\0" * 4)
            handle.seek(SECTOR + index * 4)  # the chunk's timestamp
            handle.write(b"\0" * 4)


def count_entities(dimension: Dimension, data_version: int | None) -> bool:
    """Count entities by id. Returns False when this world's storage isn't supported."""
    if data_version is None or data_version < ENTITY_FOLDER_DATA_VERSION:
        return False
    for region in region_files(dimension.path / "entities"):
        for chunk in iter_chunk_nbt(region):
            if chunk is None:
                dimension.unreadable_chunks += 1
                continue
            for entity in _list(chunk, "Entities"):
                _tally(entity, dimension.entities)
    return True


def _tally(entity: Any, counts: Counter[str]) -> None:
    identifier = _value(entity, "id")
    if identifier:
        counts[identifier] += 1
    for passenger in _list(entity, "Passengers"):
        _tally(passenger, counts)


def _decompress(compression: int, payload: bytes) -> bytes:
    if compression == COMPRESSION_ZLIB:
        return zlib.decompress(payload)
    if compression == COMPRESSION_GZIP:
        return gzip.decompress(payload)
    if compression == COMPRESSION_NONE:
        return payload
    raise ValueError(f"unsupported chunk compression {compression}")


def _get(tag: Any, key: str) -> Any:
    try:
        return tag[key]
    except (KeyError, TypeError):
        return None


def _value(tag: Any, key: str) -> Any:
    found = _get(tag, key)
    return found.value if found is not None else None


def _list(tag: Any, key: str) -> list[Any]:
    found = _get(tag, key)
    return list(found.value) if found is not None else []


def count_inhabited(dimension: Dimension) -> int:
    """Chunks with any recorded play time (InhabitedTime > 0). Reads every chunk."""
    total = 0
    for region in region_files(dimension.path / "region"):
        for chunk in iter_chunk_nbt(region):
            if chunk is None:
                continue
            level = _get(chunk, "Level")
            ticks = _value(chunk, "InhabitedTime") or _value(level, "InhabitedTime") or 0
            if ticks > 0:
                total += 1
    return total
