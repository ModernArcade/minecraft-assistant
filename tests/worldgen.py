"""Write small synthetic worlds for tests. Never use real worlds as fixtures."""

from __future__ import annotations

import gzip
import io
import struct
import zlib
from collections.abc import Mapping, Sequence
from pathlib import Path

from pynbt import NBTFile, TAG_Compound, TAG_Int, TAG_List, TAG_Long, TAG_String

SECTOR = 4096

Entity = str | tuple[str, Sequence["Entity"]]  # id, or (id, passengers)


def nbt_bytes(value: dict[str, object], little_endian: bool = False) -> bytes:
    buffer = io.BytesIO()
    NBTFile(value=value).save(buffer, little_endian=little_endian)  # type: ignore[arg-type]
    return buffer.getvalue()


def write_region(path: Path, chunks: Mapping[tuple[int, int], bytes], compression: int = 2) -> None:
    """Write an Anvil region file whose chunks hold the given (uncompressed) NBT."""
    header = [0] * 1024
    body = bytearray()
    for (x, z), payload in chunks.items():
        data = zlib.compress(payload) if compression == 2 else payload
        blob = struct.pack(">IB", len(data) + 1, compression) + data
        blob += b"\0" * (-len(blob) % SECTOR)
        offset = 2 + len(body) // SECTOR
        header[x + z * 32] = (offset << 8) | (len(blob) // SECTOR)
        body += blob
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(struct.pack(">1024I", *header) + b"\0" * SECTOR + bytes(body))


def entity_tag(entity: Entity) -> TAG_Compound:
    identifier, passengers = (entity, ()) if isinstance(entity, str) else entity
    value: dict[str, object] = {"id": TAG_String(identifier)}
    if passengers:
        value["Passengers"] = TAG_List(TAG_Compound, [entity_tag(p) for p in passengers])
    return TAG_Compound(value)


def make_java_world(
    root: Path,
    *,
    name: str = "Test World",
    version: str = "1.21.1",
    data_version: int = 3955,
    last_played_ms: int = 1_796_000_000_000,
    seed: int = 1234,
    layout_26: bool = False,
    inhabited: Mapping[tuple[int, int], int] | None = None,
    chunks: Mapping[str, int] | None = None,
    entities: Mapping[str, Sequence[Entity]] | None = None,
    empty_chunks: Mapping[str, int] | None = None,
) -> Path:
    """Create a Java world. ``chunks`` maps a dimension folder ("", "DIM-1",
    "DIM1", or "dimensions/ns/name") to a chunk count. ``empty_chunks`` adds
    chunks with an empty section list, as Chunker writes them, from z = 1."""
    root.mkdir(parents=True, exist_ok=True)
    inhabited = inhabited or {}
    level = nbt_bytes(
        {
            "Data": TAG_Compound(
                {
                    "LevelName": TAG_String(name),
                    "DataVersion": TAG_Int(data_version),
                    "LastPlayed": TAG_Long(last_played_ms),
                    **({} if layout_26 else {"WorldGenSettings": TAG_Compound({"seed": TAG_Long(seed)})}),
                    "Version": TAG_Compound({"Name": TAG_String(version)}),
                }
            )
        }
    )
    (root / "level.dat").write_bytes(gzip.compress(level))
    if layout_26:
        settings = nbt_bytes({"data": TAG_Compound({"seed": TAG_Long(seed)})})
        (root / "data" / "minecraft").mkdir(parents=True, exist_ok=True)
        (root / "data" / "minecraft" / "world_gen_settings.dat").write_bytes(gzip.compress(settings))
    default = {"dimensions/minecraft/overworld": 3} if layout_26 else {"": 3}
    empty_chunks = empty_chunks or {}
    counts = chunks or default
    for folder in {**counts, **empty_chunks}:
        terrain = {
            (i % 32, i // 32): nbt_bytes(
                {"DataVersion": TAG_Int(data_version), "InhabitedTime": TAG_Long(inhabited.get((i % 32, i // 32), 0))}
            )
            for i in range(counts.get(folder, 0))
        }
        for i in range(empty_chunks.get(folder, 0)):
            terrain[(i, 1)] = nbt_bytes({"DataVersion": TAG_Int(data_version), "sections": TAG_List(TAG_Compound, [])})
        write_region(root / folder / "region" / "r.0.0.mca", terrain)
    for folder, listed in (entities or {}).items():
        payload = nbt_bytes(
            {"Entities": TAG_List(TAG_Compound, [entity_tag(e) for e in listed])}
        )
        write_region(root / folder / "entities" / "r.0.0.mca", {(0, 0): payload})
    return root


def make_bedrock_world(
    root: Path,
    *,
    name: str = "Bedrock World",
    version: Sequence[int] = (1, 21, 50, 7, 0),
    tables: Sequence[Sequence["Record"]] = (),
    log: Sequence[Sequence["Record"]] = (),
) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    write_leveldb(root / "db", tables=tables, log=log)
    payload = nbt_bytes(
        {
            "LevelName": TAG_String(name),
            "lastOpenedWithVersion": TAG_List(TAG_Int, list(version)),
            "LastPlayed": TAG_Long(1_796_000_000),
        },
        little_endian=True,
    )
    (root / "level.dat").write_bytes(struct.pack("<ii", 10, len(payload)) + payload)
    return root


Record = tuple[bytes, int, bytes | None]  # key, sequence number, value (None deletes)


def _varint(n: int) -> bytes:
    out = bytearray()
    while n >= 0x80:
        out.append(n & 0x7F | 0x80)
        n >>= 7
    return bytes(out + bytes([n]))


def _prefixed(data: bytes) -> bytes:
    return _varint(len(data)) + data


def _table_block(entries: Sequence[tuple[bytes, bytes]], compression: int) -> bytes:
    body = b"".join(_varint(0) + _varint(len(k)) + _varint(len(v)) + k + v for k, v in entries)
    body += struct.pack("<II", 0, 1)  # one restart point, at 0
    if compression == 2:
        body = zlib.compress(body)
    elif compression == 4:
        packer = zlib.compressobj(wbits=-15)
        body = packer.compress(body) + packer.flush()
    return body


def write_table(path: Path, records: Sequence[Record], compression: int = 4) -> None:
    """Write a LevelDB table (.ldb): one data block, an index, and a footer."""
    ordered = sorted(records, key=lambda r: (r[0], -r[1]))
    entries = [(k + struct.pack("<Q", s << 8 | (0 if v is None else 1)), v or b"") for k, s, v in ordered]
    out = bytearray()

    def add(entries: Sequence[tuple[bytes, bytes]]) -> bytes:
        block = _table_block(entries, compression)
        handle = _varint(len(out)) + _varint(len(block))
        out.extend(block + bytes([compression]) + b"\0\0\0\0")  # checksums aren't verified
        return handle

    data_handle = add(entries)
    meta_handle = add([])
    index_handle = add([(entries[-1][0], data_handle)])
    footer = meta_handle + index_handle
    out.extend(footer + b"\0" * (40 - len(footer)) + struct.pack("<Q", 0xDB4775248B80FB57))
    path.write_bytes(bytes(out))


def write_log(path: Path, payloads: Sequence[bytes]) -> None:
    """Write LevelDB log records, split across 32 KiB blocks as LevelDB does."""
    out = bytearray()
    for payload in payloads:
        first = True
        while True:
            left = 32768 - len(out) % 32768
            if left < 7:
                out.extend(b"\0" * left)
                left = 32768
            chunk, payload = payload[: left - 7], payload[left - 7 :]
            kind = (1 if not payload else 2) if first else (4 if not payload else 3)
            out.extend(b"\0\0\0\0" + struct.pack("<HB", len(chunk), kind) + chunk)
            first = False
            if not payload:
                break
    path.write_bytes(bytes(out))


def write_batch(records: Sequence[Record]) -> bytes:
    """A LevelDB write batch; records must have consecutive sequence numbers."""
    body = b"".join(
        (b"\0" + _prefixed(k)) if v is None else (b"\1" + _prefixed(k) + _prefixed(v)) for k, _, v in records
    )
    return struct.pack("<QI", records[0][1], len(records)) + body


def write_leveldb(
    db: Path,
    *,
    tables: Sequence[Sequence[Record]] = (),
    log: Sequence[Sequence[Record]] = (),
    stale_table: Sequence[Record] = (),
    old_log: Sequence[Sequence[Record]] = (),
    compression: int = 4,
) -> Path:
    """Write a LevelDB database as Bedrock does. Tables are 000005.ldb onward,
    listed in the MANIFEST; the live log is 000020.log. ``stale_table`` and
    ``old_log`` are left behind but not live, as after a compaction."""
    db.mkdir(parents=True, exist_ok=True)
    edit = bytes([1]) + _prefixed(b"leveldb.BytewiseComparator") + bytes([2]) + _varint(20)
    for number, records in enumerate(tables, start=5):
        write_table(db / f"{number:06d}.ldb", records, compression)
        edit += bytes([7]) + _varint(0) + _varint(number) + _varint(0) + _prefixed(b"a") + _prefixed(b"z")
    if stale_table:
        write_table(db / "000003.ldb", stale_table, compression)
    write_log(db / "MANIFEST-000002", [edit])
    (db / "CURRENT").write_text("MANIFEST-000002\n")
    write_log(db / "000020.log", [write_batch(batch) for batch in log])
    if old_log:
        write_log(db / "000004.log", [write_batch(batch) for batch in old_log])
    return db


def bedrock_chunk_with_entities(ids: Sequence[str], x: int = 0, z: int = 0) -> list[Record]:
    """Records for one built Overworld chunk whose entities are listed in its digp record."""
    uids = [struct.pack("<q", 1000 + n) for n in range(len(ids))]
    records: list[Record] = [
        (struct.pack("<ii", x, z) + b"\x2c", 1, b"\x28"),
        (b"digp" + struct.pack("<ii", x, z), 2, b"".join(uids)),
    ]
    records += [
        (b"actorprefix" + uid, 3 + n, nbt_bytes({"identifier": TAG_String(identifier)}, little_endian=True))
        for n, (uid, identifier) in enumerate(zip(uids, ids, strict=True))
    ]
    return records


def bedrock_actors(
    tags: Sequence[Mapping[str, object]], x: int = 0, z: int = 0, *, dimension: int = 0, built: bool = True, first: int = 5000
) -> list[Record]:
    """Records for one chunk whose entities, given as NBT tags, are listed in its digp record.
    ``first`` numbers the entity ids and sequence numbers; give each chunk its own."""
    chunk = struct.pack("<ii", x, z) + (struct.pack("<i", dimension) if dimension else b"")
    uids = [struct.pack("<q", first + n) for n in range(len(tags))]
    records: list[Record] = [(b"digp" + chunk, first, b"".join(uids))]
    if built:
        records.append((chunk + b"\x2c", first + 1, b"\x28"))
    records += [
        (b"actorprefix" + uid, first + 2 + n, nbt_bytes(dict(tag), little_endian=True))
        for n, (uid, tag) in enumerate(zip(uids, tags, strict=True))
    ]
    return records
