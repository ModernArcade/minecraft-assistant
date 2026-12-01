"""world chunks: what is stored around a spot, on synthetic Java and Bedrock worlds."""

from __future__ import annotations

import json
import struct
from collections.abc import Sequence
from pathlib import Path

import pytest
from pynbt import TAG_Byte, TAG_Compound, TAG_List, TAG_String
from worldgen import bedrock_chunk_with_entities, make_bedrock_world, make_java_world, nbt_bytes, write_region

from minecraft_assistant.cli import run as cli
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, EXIT_OK
from minecraft_assistant.world import chunks, snapshot


def section(*names: str) -> TAG_Compound:
    palette = [TAG_Compound({"Name": TAG_String(n)}) for n in names]
    return TAG_Compound({"Y": TAG_Byte(0), "block_states": TAG_Compound({"palette": TAG_List(TAG_Compound, palette)})})


def java_chunk(status: str, sections: list[TAG_Compound], block_entities: Sequence[str] = ()) -> bytes:
    return nbt_bytes(
        {
            "Status": TAG_String(status),
            "sections": TAG_List(TAG_Compound, sections),
            "block_entities": TAG_List(TAG_Compound, [TAG_Compound({"id": TAG_String(i)}) for i in block_entities]),
        }
    )


def java_world(root: Path) -> Path:
    """Around chunk (1, 1): a built chunk with two chests, a cow, and a cow in
    a boat; a hole, a chunk still generating, an unreadable chunk, and one far away."""
    world = make_java_world(root, chunks={"": 0})
    region = {
        (1, 1): java_chunk("minecraft:full", [section("minecraft:stone", "minecraft:air"), section("minecraft:air")], ["minecraft:chest"] * 2),
        (2, 1): java_chunk("minecraft:full", []),
        (1, 2): java_chunk("minecraft:structure_starts", [section("minecraft:air")]),
        (20, 20): java_chunk("minecraft:full", [section("minecraft:stone")]),
    }
    write_region(world / "region" / "r.0.0.mca", region)
    with (world / "region" / "r.0.0.mca").open("r+b") as handle:  # chunk (0, 1) points past the end: unreadable
        handle.seek((0 + 1 * 32) * 4)
        handle.write(struct.pack(">I", (900 << 8) | 1))
    cow = TAG_Compound({"id": TAG_String("minecraft:cow")})
    boat = TAG_Compound({"id": TAG_String("minecraft:oak_boat"), "Passengers": TAG_List(TAG_Compound, [cow])})
    write_region(world / "entities" / "r.0.0.mca", {(1, 1): nbt_bytes({"Entities": TAG_List(TAG_Compound, [cow, boat])})})
    return world


def test_java_area(tmp_path: Path) -> None:
    area = chunks.read_area(java_world(tmp_path / "w"), "java", "overworld", (1, 1), 1)
    assert area.to_json()["chunks"] == [
        {"x": 0, "z": 1, "state": "unreadable"},
        {"x": 1, "z": 1, "state": "built", "status": "minecraft:full", "sections_with_blocks": 1,
         "block_entities": {"minecraft:chest": 2}, "entities": {"minecraft:cow": 2, "minecraft:oak_boat": 1}},
        {"x": 2, "z": 1, "state": "empty", "status": "minecraft:full", "sections_with_blocks": 0,
         "block_entities": {}, "entities": {}},
        {"x": 1, "z": 2, "state": "generating", "status": "minecraft:structure_starts", "sections_with_blocks": 0,
         "block_entities": {}, "entities": {}},
    ]
    assert area.map() == ["...", "?@o", ".+."]


def bedrock_world(root: Path) -> Path:
    """Chunk (0, 0) built, with a cow and a chest; chunk (1, 0) only a leftover
    spawner record; a Nether chunk at (0, 0) that the Overworld must not show."""
    chest = nbt_bytes({"id": TAG_String("Chest")}, little_endian=True)
    spawner = nbt_bytes({"id": TAG_String("MobSpawner")}, little_endian=True)
    records = bedrock_chunk_with_entities(["minecraft:cow"])
    records += [
        (struct.pack("<ii", 0, 0) + b"\x31", 20, chest * 2),
        (struct.pack("<ii", 0, 0) + b"\x36", 21, struct.pack("<i", 2)),
        (struct.pack("<ii", 0, 0) + b"\x2f\x04", 22, b""),
        (struct.pack("<ii", 0, 0) + b"\x2f\x05", 23, b""),
        (struct.pack("<ii", 1, 0) + b"\x31", 24, spawner),
        (struct.pack("<iii", 0, 0, 1) + b"\x2c", 25, b"\x28"),
    ]
    return make_bedrock_world(root, tables=[records])


def test_bedrock_area(tmp_path: Path) -> None:
    area = chunks.read_area(bedrock_world(tmp_path / "b"), "bedrock", "overworld", (0, 0), 1)
    assert area.to_json() == {
        "world": str(tmp_path / "b"),
        "edition": "bedrock",
        "dimension": "minecraft:overworld",
        "center": {"chunk_x": 0, "chunk_z": 0},
        "radius": 1,
        "chunks": [
            {"x": 0, "z": 0, "state": "built",
             "records": {"Version": 1, "SubChunkPrefix": 2, "BlockEntity": 1, "FinalizedState": 1},
             "finalized": "done", "block_entities": {"Chest": 2}, "entities": {"minecraft:cow": 1}},
            {"x": 1, "z": 0, "state": "empty", "records": {"BlockEntity": 1}, "finalized": None,
             "block_entities": {"MobSpawner": 1}, "entities": {}},
        ],
    }
    nether = chunks.read_area(tmp_path / "b", "bedrock", "nether", (0, 0), 0)
    assert [c["records"] for c in nether.to_json()["chunks"]] == [{"Version": 1}]


def test_describe(tmp_path: Path) -> None:
    area = chunks.read_area(bedrock_world(tmp_path / "b"), "bedrock", "overworld", (0, 0), 1)
    assert chunks.describe(area, area.chunks[(0, 0)], (0, 0)) == [
        "Chunk 0, 0 (blocks 0..15, 0..15), Overworld: built",
        "  records: Version, SubChunkPrefix ×2, BlockEntity, FinalizedState (done)",
        "  block entities: Chest ×2",
        "  entities: minecraft:cow",
    ]
    assert chunks.describe(area, area.chunks[(1, 0)], (1, 0))[1:] == [
        "  records: BlockEntity",
        "  no Version record, so Bedrock hasn't built this chunk",
        "  block entities: MobSpawner",
    ]
    assert chunks.describe(area, None, (-1, -1)) == ["Chunk -1, -1 (blocks -16..-1, -16..-1), Overworld: not stored"]


def invoke(capsys: pytest.CaptureFixture[str], *args: str) -> tuple[int, str, str]:
    code = cli(list(args))
    out, err = capsys.readouterr()
    return code, out, err


def test_cli_report(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    world = java_world(tmp_path / "w")
    code, out, err = invoke(capsys, "world", "chunks", str(world), "--at", "20", "31", "--radius", "1")
    assert (code, out) == (EXIT_OK, "")
    assert err.splitlines() == [
        "Chunks within 1 of chunk 1, 1 in the Overworld",
        "  ...",
        "  ?@o",
        "  .+.",
        "",
        "  " + chunks.LEGEND,
        "",
        "  Chunk 1, 1 (blocks 16..31, 16..31), Overworld: built",
        "    status: minecraft:full, 1 sections with blocks",
        "    block entities: minecraft:chest ×2",
        "    entities: minecraft:cow ×2, minecraft:oak_boat",
        "",
        "  Chunk 0, 1 (blocks 0..15, 16..31), Overworld: unreadable",
        "",
        "  Chunk 2, 1 (blocks 32..47, 16..31), Overworld: stored, no blocks",
        "    status: minecraft:full, 0 sections with blocks",
    ]


def test_cli_negative_block_coordinates_round_down(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    world = bedrock_world(tmp_path / "b")
    code, out, _ = invoke(capsys, "world", "chunks", str(world), "--at", "-1", "-16", "--radius", "0", "--json")
    assert code == EXIT_OK
    assert json.loads(out)["center"] == {"chunk_x": -1, "chunk_z": -1}


def test_cli_lists_at_most_ten_odd_chunks(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    world = make_java_world(tmp_path / "w", chunks={"": 0})
    write_region(world / "region" / "r.0.0.mca", {(x, 0): java_chunk("minecraft:full", []) for x in range(12)})
    _, _, err = invoke(capsys, "world", "chunks", str(world), "--chunk", "0", "0", "--radius", "12")
    lines = err.splitlines()
    assert sum(1 for line in lines if line.endswith("stored, no blocks")) == 11
    assert lines[-1] == "  … 1 more stored with no blocks or unreadable, see --json"


@pytest.mark.parametrize("flags", [[], ["--at", "0", "0", "--chunk", "0", "0"]])
def test_cli_needs_one_place(capsys: pytest.CaptureFixture[str], tmp_path: Path, flags: list[str]) -> None:
    code, _, err = invoke(capsys, "world", "chunks", str(make_java_world(tmp_path / "w")), *flags)
    assert (code, err.splitlines()) == (
        EXIT_CANNOT_RUN,
        ["Say where to look", "  give block coordinates with --at <x> <z>, or a chunk with --chunk <x> <z>"],
    )


def test_cli_refuses_a_non_world(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    code, _, err = invoke(capsys, "world", "chunks", str(tmp_path), "--chunk", "0", "0")
    assert code == EXIT_CANNOT_RUN
    assert err.splitlines()[0] == "Not a Minecraft world"


def test_cli_explains_an_unreadable_database(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    world = make_bedrock_world(tmp_path / "b")
    (world / "db" / "CURRENT").unlink()
    code, _, err = invoke(capsys, "world", "chunks", str(world), "--chunk", "0", "0")
    assert (code, err.splitlines()) == (EXIT_CANNOT_RUN, ["The world database can't be read", "  no CURRENT file"])


def test_reading_never_changes_the_world(tmp_path: Path) -> None:
    for world, edition in ((java_world(tmp_path / "w"), "java"), (bedrock_world(tmp_path / "b"), "bedrock")):
        before = snapshot.fingerprint_folder(world)
        chunks.read_area(world, edition, "overworld", (0, 0), 4)
        assert snapshot.fingerprint_folder(world) == before
