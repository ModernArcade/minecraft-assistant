"""Bedrock world databases (db/): read-only access to records (ADR-0020).

A Bedrock world keeps its chunks, entities and other data in Google's
LevelDB, with Mojang's zlib compression. This reads that storage: the
MANIFEST names the live table files (.ldb) and the write-ahead logs (.log);
each key's value is the one with the highest sequence number, and a deletion
hides the key. Files are only ever opened for reading.

Chunk record keys are the chunk's x and z (little-endian int32), the
dimension for anything but the Overworld, a record type byte, and a
sub-chunk index for block storage. Values are returned as stored; NBT
values can be decoded with read_nbt, into plain Python values. Bedrock's NBT
strings are UTF-8 and may hold any character, including NUL, so a Java NBT
library can't decode them. Block storage, block states, items and biomes are
not interpreted: those change with Minecraft releases.

Block checksums are not verified, and a torn record at the end of a log is
ignored, as LevelDB itself does.
"""

from __future__ import annotations

import struct
import zlib
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

TABLE_MAGIC = 0xDB4775248B80FB57
FOOTER_SIZE = 48
LOG_BLOCK = 32768
LOG_HEADER = 7

# Block compression: LevelDB's own types, plus Mojang's zlib variants.
COMPRESSION_NONE = 0
COMPRESSION_ZLIB = 2
COMPRESSION_RAW_ZLIB = 4

# Log record types.
FULL, FIRST, MIDDLE, LAST = 1, 2, 3, 4

# VersionEdit tags in the MANIFEST.
EDIT_COMPARATOR, EDIT_LOG_NUMBER, EDIT_NEXT_FILE, EDIT_LAST_SEQUENCE = 1, 2, 3, 4
EDIT_COMPACT_POINTER, EDIT_DELETED_FILE, EDIT_NEW_FILE, EDIT_PREV_LOG_NUMBER = 5, 6, 7, 9

# Chunk record types, from the Minecraft Wiki's Bedrock level format page.
RECORD_TYPES = {
    0x2B: "Data3D",
    0x2C: "Version",
    0x2D: "Data2D",
    0x2E: "Data2DLegacy",
    0x2F: "SubChunkPrefix",
    0x30: "LegacyTerrain",
    0x31: "BlockEntity",
    0x32: "Entity",
    0x33: "PendingTicks",
    0x34: "LegacyBlockExtraData",
    0x35: "BiomeState",
    0x36: "FinalizedState",
    0x37: "ConversionData",
    0x38: "BorderBlocks",
    0x39: "HardcodedSpawners",
    0x3A: "RandomTicks",
    0x3B: "Checksums",
    0x3D: "MetaDataHash",
    0x3E: "GeneratedPreCavesAndCliffsBlending",
    0x3F: "BlendingBiomeHeight",
    0x40: "BlendingData",
    0x41: "ActorDigestVersion",
    0x76: "LegacyVersion",
}
DIMENSIONS = {0: "minecraft:overworld", 1: "minecraft:the_nether", 2: "minecraft:the_end"}


class UnreadableDatabase(Exception):
    pass


@dataclass(frozen=True)
class ChunkKey:
    x: int
    z: int
    dimension: int
    record_type: int
    subchunk: int | None = None

    @property
    def record_name(self) -> str:
        return RECORD_TYPES.get(self.record_type, f"0x{self.record_type:02x}")


def read_records(db: Path) -> dict[bytes, bytes]:
    """Every live key in the database and its current value."""
    live_tables, log_number = _read_manifest(db)
    newest: dict[bytes, tuple[int, bytes | None]] = {}

    def keep(key: bytes, sequence: int, value: bytes | None) -> None:
        if key not in newest or newest[key][0] < sequence:
            newest[key] = (sequence, value)

    for number in sorted(live_tables):
        for key, sequence, value in _read_table(db / f"{number:06d}.ldb"):
            keep(key, sequence, value)
    for log in sorted(db.glob("*.log")):
        if _file_number(log) >= log_number:
            for key, sequence, value in _read_log(log):
                keep(key, sequence, value)
    return {key: value for key, (_, value) in newest.items() if value is not None}


def chunk_key(key: bytes) -> ChunkKey | None:
    """Parse a chunk record key, or None for any other key."""
    if len(key) in (9, 10):
        x, z = struct.unpack_from("<ii", key)
        dimension, rest = 0, key[8:]
    elif len(key) in (13, 14):
        x, z, dimension = struct.unpack_from("<iii", key)
        rest = key[12:]
        if dimension not in (1, 2):
            return None
    else:
        return None
    record_type = rest[0]
    if record_type not in RECORD_TYPES and not 0x2B <= record_type <= 0x41:
        return None
    if len(rest) == 2:
        if record_type != 0x2F:
            return None
        return ChunkKey(x, z, dimension, record_type, struct.unpack("<b", rest[1:])[0])
    return ChunkKey(x, z, dimension, record_type)


def read_nbt(value: bytes) -> list[dict[str, Any]]:
    """Decode a value holding one or more little-endian NBT compounds in a row.

    Compounds become dicts, lists become lists, numbers become int or float,
    and strings become str. Byte, int and long arrays become lists of int.
    """
    found = []
    i = 0
    try:
        while i < len(value):
            tag = value[i]
            name_length = struct.unpack_from("<H", value, i + 1)[0]
            i += 3 + name_length
            if tag != NBT_COMPOUND:
                raise UnreadableDatabase(f"NBT value starts with tag {tag}, not a compound")
            compound, i = _nbt_payload(value, i, NBT_COMPOUND)
            found.append(compound)
    except (struct.error, IndexError) as error:
        raise UnreadableDatabase(f"NBT value is cut short: {error}") from error
    return found


NBT_END, NBT_BYTE, NBT_SHORT, NBT_INT, NBT_LONG, NBT_FLOAT, NBT_DOUBLE = 0, 1, 2, 3, 4, 5, 6
NBT_BYTE_ARRAY, NBT_STRING, NBT_LIST, NBT_COMPOUND, NBT_INT_ARRAY, NBT_LONG_ARRAY = 7, 8, 9, 10, 11, 12
_NBT_NUMBERS = {NBT_BYTE: "<b", NBT_SHORT: "<h", NBT_INT: "<i", NBT_LONG: "<q", NBT_FLOAT: "<f", NBT_DOUBLE: "<d"}
_NBT_ARRAYS = {NBT_BYTE_ARRAY: "b", NBT_INT_ARRAY: "i", NBT_LONG_ARRAY: "q"}


def _nbt_payload(data: bytes, i: int, tag: int) -> tuple[Any, int]:
    if tag in _NBT_NUMBERS:
        fmt = _NBT_NUMBERS[tag]
        return struct.unpack_from(fmt, data, i)[0], i + struct.calcsize(fmt)
    if tag == NBT_STRING:
        length = struct.unpack_from("<H", data, i)[0]
        end = i + 2 + length
        if end > len(data):
            raise IndexError("string runs past the end")
        return data[i + 2 : end].decode("utf-8", errors="replace"), end
    if tag in _NBT_ARRAYS:
        count = struct.unpack_from("<i", data, i)[0]
        fmt = f"<{count}{_NBT_ARRAYS[tag]}"
        return list(struct.unpack_from(fmt, data, i + 4)), i + 4 + struct.calcsize(fmt)
    if tag == NBT_LIST:
        item_tag = data[i]
        count = struct.unpack_from("<i", data, i + 1)[0]
        i += 5
        items = []
        for _ in range(max(count, 0)):
            item, i = _nbt_payload(data, i, item_tag)
            items.append(item)
        return items, i
    if tag == NBT_COMPOUND:
        compound: dict[str, Any] = {}
        while True:
            child = data[i]
            if child == NBT_END:
                return compound, i + 1
            name_length = struct.unpack_from("<H", data, i + 1)[0]
            name = data[i + 3 : i + 3 + name_length].decode("utf-8", errors="replace")
            compound[name], i = _nbt_payload(data, i + 3 + name_length, child)
    raise UnreadableDatabase(f"unknown NBT tag {tag}")


def _read_manifest(db: Path) -> tuple[set[int], int]:
    try:
        name = (db / "CURRENT").read_text().strip()
    except OSError as error:
        raise UnreadableDatabase("no CURRENT file") from error
    live: set[int] = set()
    log_number = 0
    if not (db / name).is_file():
        raise UnreadableDatabase(f"CURRENT names {name}, which is missing")
    for record in _log_records(db / name):
        i = 0
        while i < len(record):
            tag, i = _varint(record, i)
            if tag in (EDIT_LOG_NUMBER, EDIT_NEXT_FILE, EDIT_LAST_SEQUENCE, EDIT_PREV_LOG_NUMBER):
                number, i = _varint(record, i)
                if tag == EDIT_LOG_NUMBER:
                    log_number = number
            elif tag == EDIT_COMPARATOR:
                i = _skip_bytes(record, i)
            elif tag == EDIT_COMPACT_POINTER:
                _, i = _varint(record, i)
                i = _skip_bytes(record, i)
            elif tag == EDIT_DELETED_FILE:
                _, i = _varint(record, i)
                number, i = _varint(record, i)
                live.discard(number)
            elif tag == EDIT_NEW_FILE:
                _, i = _varint(record, i)
                number, i = _varint(record, i)
                _, i = _varint(record, i)  # file size
                i = _skip_bytes(record, _skip_bytes(record, i))  # smallest, largest key
                live.add(number)
            else:
                raise UnreadableDatabase(f"unknown MANIFEST field {tag}")
    return live, log_number


def _read_table(path: Path) -> Iterator[tuple[bytes, int, bytes | None]]:
    with path.open("rb") as handle:
        data = handle.read()
    if len(data) < FOOTER_SIZE or struct.unpack_from("<Q", data, len(data) - 8)[0] != TABLE_MAGIC:
        raise UnreadableDatabase(f"{path.name} is not a table file")
    footer = data[-FOOTER_SIZE:]
    _, i = _varint(footer, 0)  # metaindex offset
    _, i = _varint(footer, i)  # metaindex size
    index_offset, i = _varint(footer, i)
    index_size, i = _varint(footer, i)
    for _, handle_bytes in _block_entries(_block(data, index_offset, index_size, path)):
        offset, j = _varint(handle_bytes, 0)
        size, _ = _varint(handle_bytes, j)
        for internal_key, value in _block_entries(_block(data, offset, size, path)):
            trailer = struct.unpack("<Q", internal_key[-8:])[0]
            yield internal_key[:-8], trailer >> 8, value if trailer & 0xFF else None


def _block(data: bytes, offset: int, size: int, path: Path) -> bytes:
    raw = data[offset : offset + size]
    compression = data[offset + size]
    if compression == COMPRESSION_NONE:
        return raw
    if compression == COMPRESSION_ZLIB:
        return zlib.decompress(raw)
    if compression == COMPRESSION_RAW_ZLIB:
        return zlib.decompress(raw, -15)
    raise UnreadableDatabase(f"{path.name} uses unsupported block compression {compression}")


def _block_entries(block: bytes) -> Iterator[tuple[bytes, bytes]]:
    restarts = struct.unpack_from("<I", block, len(block) - 4)[0]
    end = len(block) - 4 - 4 * restarts
    i = 0
    key = b""
    while i < end:
        shared, i = _varint(block, i)
        unshared, i = _varint(block, i)
        value_length, i = _varint(block, i)
        key = key[:shared] + block[i : i + unshared]
        i += unshared
        yield key, block[i : i + value_length]
        i += value_length


def _read_log(path: Path) -> Iterator[tuple[bytes, int, bytes | None]]:
    for batch in _log_records(path):
        if len(batch) < 12:
            continue
        sequence, count = struct.unpack_from("<QI", batch)
        i = 12
        for n in range(count):
            kind = batch[i]
            key_length, i = _varint(batch, i + 1)
            key = batch[i : i + key_length]
            i += key_length
            value = None
            if kind == 1:
                value_length, i = _varint(batch, i)
                value = batch[i : i + value_length]
                i += value_length
            yield key, sequence + n, value


def _log_records(path: Path) -> Iterator[bytes]:
    with path.open("rb") as handle:
        data = handle.read()
    i = 0
    pending = b""
    while i + LOG_HEADER <= len(data):
        left_in_block = LOG_BLOCK - i % LOG_BLOCK
        if left_in_block < LOG_HEADER:
            i += left_in_block
            continue
        length, kind = struct.unpack_from("<HB", data, i + 4)
        payload = data[i + LOG_HEADER : i + LOG_HEADER + length]
        i += LOG_HEADER + length
        if len(payload) < length or kind == 0:
            break  # torn write or preallocated space at the end of the log
        if kind == FULL:
            yield payload
        elif kind == FIRST:
            pending = payload
        elif kind == MIDDLE:
            pending += payload
        elif kind == LAST:
            yield pending + payload
            pending = b""


def _file_number(path: Path) -> int:
    return int(path.stem) if path.stem.isdigit() else -1


def _varint(data: bytes, i: int) -> tuple[int, int]:
    result = shift = 0
    while True:
        byte = data[i]
        i += 1
        result |= (byte & 0x7F) << shift
        if byte < 0x80:
            return result, i
        shift += 7


def _skip_bytes(data: bytes, i: int) -> int:
    length, i = _varint(data, i)
    return i + length
