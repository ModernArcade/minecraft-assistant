from __future__ import annotations

import hashlib
import json
import os
import stat
import struct
from pathlib import Path

import pytest
from pynbt import TAG_Byte, TAG_Compound, TAG_Int, TAG_List, TAG_String
from worldgen import make_bedrock_world, make_java_world, nbt_bytes, write_region

from minecraft_assistant.cli import run
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, EXIT_OK
from minecraft_assistant.world import java
from minecraft_assistant.world.inspection import NotAWorld, inspect


def test_java_world_metadata_and_chunks(tmp_path: Path) -> None:
    world = make_java_world(tmp_path / "w", chunks={"": 5, "DIM-1": 2})
    report = inspect(world)
    assert (report.edition, report.name, report.version, report.data_version) == (
        "java",
        "Test World",
        "1.21.1",
        3955,
    )
    assert [(d.name, d.region_files, d.chunks) for d in report.dimensions] == [
        ("minecraft:overworld", 1, 5),
        ("minecraft:the_nether", 1, 2),
    ]
    assert report.size_bytes > 0
    assert report.last_played == "2026-11-30T00:53:20Z"
    assert report.last_modified is not None


def test_last_modified_is_the_newest_file(tmp_path: Path) -> None:
    world = make_java_world(tmp_path / "w")
    os.utime(world / "level.dat", (1_700_000_000, 1_700_000_000))
    os.utime(world / "region" / "r.0.0.mca", (1_800_000_000, 1_800_000_000))
    assert inspect(world).last_modified == "2027-01-15T08:00:00Z"


def test_custom_dimension_is_listed(tmp_path: Path) -> None:
    world = make_java_world(tmp_path / "w", chunks={"": 1, "dimensions/example/mining": 4})
    names = [(d.name, d.chunks) for d in inspect(world).dimensions]
    assert names == [("minecraft:overworld", 1), ("example:mining", 4)]


def test_entities_are_counted_including_passengers(tmp_path: Path) -> None:
    world = make_java_world(
        tmp_path / "w",
        entities={
            "": [
                "minecraft:villager",
                "minecraft:villager",
                ("minecraft:boat", ["minecraft:wolf"]),
            ]
        },
    )
    report = inspect(world)
    assert report.entity_totals == {
        "minecraft:villager": 2,
        "minecraft:boat": 1,
        "minecraft:wolf": 1,
    }
    assert report.not_counted == []


def test_pre_1_17_entities_are_reported_as_not_counted(tmp_path: Path) -> None:
    world = make_java_world(tmp_path / "w", version="1.16.5", data_version=2586)
    report = inspect(world)
    assert all(d.entities is None for d in report.dimensions)
    assert any("before Minecraft 1.17" in item for item in report.not_counted)


def test_unsupported_chunk_compression_is_reported(tmp_path: Path) -> None:
    world = make_java_world(tmp_path / "w")
    write_region(world / "entities" / "r.0.0.mca", {(0, 0): b"lz4 data"}, compression=4)
    report = inspect(world)
    assert report.dimensions[0].unreadable_chunks == 1
    assert any("LZ4" in item for item in report.not_counted)


def test_bedrock_world_metadata(tmp_path: Path) -> None:
    report = inspect(make_bedrock_world(tmp_path / "b"))
    assert (report.edition, report.name, report.version) == ("bedrock", "Bedrock World", "1.21.50")
    assert report.last_played == "2026-11-30T00:53:20Z"
    assert report.dimensions == []
    assert report.not_counted == []


def bedrock_key(x: int, z: int, record_type: int, dimension: int = 0) -> bytes:
    return struct.pack("<ii", x, z) + (struct.pack("<i", dimension) if dimension else b"") + bytes([record_type])


def actor(identifier: str) -> bytes:
    return nbt_bytes({"identifier": TAG_String(identifier)}, little_endian=True)


def bedrock_with_entities(root: Path) -> Path:
    uid = [struct.pack("<q", n) for n in range(4)]
    records = [
        (bedrock_key(0, 0, 0x2C), 1, b"\x28"),
        (bedrock_key(1, 0, 0x2C), 2, b"\x28"),
        (b"digp" + struct.pack("<ii", 0, 0), 3, uid[0] + uid[1]),
        (b"actorprefix" + uid[0], 4, actor("minecraft:villager_v2")),
        (b"actorprefix" + uid[1], 5, actor("minecraft:cow")),
        (b"actorprefix" + uid[2], 6, actor("minecraft:iron_golem")),  # no chunk lists it
        (bedrock_key(2, 0, 0x31), 7, b""),  # a record for a chunk that was never built
        (bedrock_key(0, 0, 0x76, dimension=1), 8, b"\x07"),
        (bedrock_key(0, 0, 0x32, dimension=1), 9, actor("minecraft:zombie_pigman") * 2),
        (b"~local_player", 10, nbt_bytes({"identifier": TAG_String("minecraft:player")}, little_endian=True)),
    ]
    return make_bedrock_world(root, tables=[records])


def test_bedrock_chunks_and_listed_entities_are_counted(tmp_path: Path) -> None:
    report = inspect(bedrock_with_entities(tmp_path / "b"))
    assert [(d.name, d.region_files, d.chunks, d.entities) for d in report.dimensions] == [
        ("minecraft:overworld", None, 2, {"minecraft:villager_v2": 1, "minecraft:cow": 1}),
        ("minecraft:the_nether", None, 1, {"minecraft:zombie_pigman": 2}),
    ]
    assert report.not_counted == ["1 entity record no chunk lists; Bedrock never loads them"]


def test_cli_inspect_shows_bedrock_counts(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    world = bedrock_with_entities(tmp_path / "b")
    assert run(["world", "inspect", str(world)]) == EXIT_OK
    out = capsys.readouterr().out.splitlines()
    assert "  minecraft:overworld          -          2          2" in out
    assert out[-2:] == ["Not counted:", "  1 entity record no chunk lists; Bedrock never loads them"]
    assert run(["world", "inspect", str(world), "--json"]) == EXIT_OK
    payload = json.loads(capsys.readouterr().out)
    assert payload["dimensions"][1] == {
        "name": "minecraft:the_nether", "region_files": None, "chunks": 1,
        "entities": {"minecraft:zombie_pigman": 2}, "unreadable_chunks": 0,
    }
    assert payload["entity_totals"] == {"minecraft:zombie_pigman": 2, "minecraft:cow": 1, "minecraft:villager_v2": 1}


def test_unreadable_bedrock_database_is_reported(tmp_path: Path) -> None:
    world = make_bedrock_world(tmp_path / "b")
    (world / "db" / "CURRENT").unlink()
    report = inspect(world)
    assert report.dimensions == []
    assert report.not_counted == ["chunks and entities: the world database could not be read (no CURRENT file)"]


@pytest.mark.parametrize("kind", ["missing", "file", "no-level"])
def test_not_a_world(tmp_path: Path, kind: str) -> None:
    path = tmp_path / "thing"
    if kind == "file":
        path.write_text("x")
    elif kind == "no-level":
        path.mkdir()
    with pytest.raises(NotAWorld):
        inspect(path)


def test_inspection_never_modifies_the_world(tmp_path: Path) -> None:
    world = make_java_world(
        tmp_path / "w", chunks={"": 3, "DIM1": 1}, entities={"": ["minecraft:cat"]}
    )

    def snapshot() -> dict[str, tuple[str, int]]:
        state = {}
        for file in sorted(world.rglob("*")):
            if file.is_file():
                state[str(file)] = (hashlib.sha256(file.read_bytes()).hexdigest(), file.stat().st_mtime_ns)
        return state

    before = snapshot()
    for file in world.rglob("*"):
        file.chmod(file.stat().st_mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
    try:
        inspect(world)
    finally:
        for file in world.rglob("*"):
            file.chmod(file.stat().st_mode | stat.S_IWUSR)
    assert snapshot() == before
    assert not any(name.endswith((".lock", ".tmp")) for name in os.listdir(world))


def test_cli_inspect_prints_report_to_stdout(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    world = make_java_world(tmp_path / "w", entities={"": ["minecraft:villager"]})
    code = run(["world", "inspect", str(world)])
    out, err = capsys.readouterr()
    assert code == EXIT_OK and err == ""
    lines = out.splitlines()
    assert lines[0] == "Test World"
    assert "  edition   Java" in lines
    assert any(line.split()[:2] == ["minecraft:villager", "1"] for line in lines)


def test_cli_inspect_json(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    world = make_java_world(tmp_path / "w", entities={"": ["minecraft:wolf"]})
    code = run(["world", "inspect", str(world), "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert code == EXIT_OK
    assert payload["edition"] == "java"
    assert payload["entity_totals"] == {"minecraft:wolf": 1}
    assert payload["dimensions"][0]["name"] == "minecraft:overworld"


def test_cli_inspect_refuses_a_non_world(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    code = run(["world", "inspect", str(tmp_path)])
    out, err = capsys.readouterr()
    assert code == EXIT_CANNOT_RUN and out == ""
    assert err.splitlines()[0] == "Not a Minecraft world"
    assert err.splitlines()[-1].startswith("A world folder contains level.dat")


def test_26x_layout_dimensions_and_seed(tmp_path: Path) -> None:

    world = make_java_world(
        tmp_path / "w",
        version="26.3",
        data_version=5023,
        layout_26=True,
        seed=42,
        chunks={"dimensions/minecraft/overworld": 4, "dimensions/minecraft/the_nether": 1},
        entities={"dimensions/minecraft/overworld": ["minecraft:cow"]},
    )
    report = inspect(world)
    assert [(d.name, d.chunks) for d in report.dimensions] == [
        ("minecraft:overworld", 4),
        ("minecraft:the_nether", 1),
    ]
    assert report.entity_totals == {"minecraft:cow": 1}
    assert java.read_level(world).seed == 42


def test_play_time_is_counted_only_when_asked(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    world = make_java_world(tmp_path / "w", chunks={"": 4}, inhabited={(0, 0): 6000, (1, 0): 1})
    assert inspect(world).dimensions[0].inhabited_chunks is None
    assert inspect(world, play_time=True).dimensions[0].inhabited_chunks == 2
    assert run(["world", "inspect", str(world), "--json"]) == EXIT_OK
    assert "inhabited_chunks" not in capsys.readouterr().out
    run(["world", "inspect", str(world), "--play-time", "--json"])
    assert json.loads(capsys.readouterr().out)["dimensions"][0]["inhabited_chunks"] == 2


def test_no_play_time_is_called_out(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    world = make_java_world(tmp_path / "w")
    run(["world", "inspect", str(world), "--play-time"])
    assert "no chunk has recorded play time" in capsys.readouterr().out


def test_only_chunks_with_an_empty_section_list_and_no_block_entities_are_removed(tmp_path: Path) -> None:
    empty = TAG_List(TAG_Compound, [])
    chest = TAG_List(TAG_Compound, [TAG_Compound({"id": TAG_String("minecraft:chest")})])
    world = make_java_world(tmp_path / "w", chunks={"": 0})
    chunks = {
        (0, 0): nbt_bytes({"sections": empty}),
        (1, 0): nbt_bytes({"Level": TAG_Compound({"Sections": empty})}),
        (2, 0): nbt_bytes({"sections": empty, "block_entities": chest}),
        (3, 0): nbt_bytes({"sections": TAG_List(TAG_Compound, [TAG_Compound({"Y": TAG_Byte(0)})])}),
        (4, 0): nbt_bytes({"DataVersion": TAG_Int(3955)}),
    }
    write_region(world / "region" / "r.0.0.mca", chunks)
    write_region(world / "entities" / "r.0.0.mca", {(0, 0): nbt_bytes({"Entities": empty}), (3, 0): nbt_bytes({"Entities": empty})})
    overworld = java.find_dimensions(world)[0]
    assert java.remove_empty_chunks(overworld) == 2
    assert java.count_chunks(world / "region" / "r.0.0.mca") == 3
    assert java.count_chunks(world / "entities" / "r.0.0.mca") == 1
    assert java.remove_empty_chunks(overworld) == 0
