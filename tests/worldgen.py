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


def make_bedrock_world(root: Path, *, name: str = "Bedrock World", version: Sequence[int] = (1, 21, 50, 7, 0)) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "db").mkdir()
    (root / "db" / "CURRENT").write_text("MANIFEST-000001\n")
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
