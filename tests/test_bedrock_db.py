"""Reading Bedrock world databases, on small synthetic LevelDB databases."""

from __future__ import annotations

import struct
from pathlib import Path

import pytest
from pynbt import TAG_Int, TAG_String
from worldgen import nbt_bytes, write_leveldb

from minecraft_assistant.world import bedrock_db, snapshot
from minecraft_assistant.world.bedrock_db import ChunkKey, UnreadableDatabase, chunk_key


def test_the_newest_value_wins_and_deletions_hide_keys(tmp_path: Path) -> None:
    db = write_leveldb(
        tmp_path / "db",
        tables=[[(b"a", 1, b"old"), (b"b", 2, b"kept")], [(b"c", 3, b"deleted later")]],
        log=[[(b"a", 10, b"new"), (b"c", 11, None)], [(b"d", 12, b"from the log")]],
    )
    assert bedrock_db.read_records(db) == {b"a": b"new", b"b": b"kept", b"d": b"from the log"}


def test_files_that_are_no_longer_live_are_ignored(tmp_path: Path) -> None:
    db = write_leveldb(
        tmp_path / "db",
        tables=[[(b"a", 1, b"live")]],
        stale_table=[(b"gone", 2, b"compacted away")],
        old_log=[[(b"old", 3, b"already in a table")]],
    )
    assert bedrock_db.read_records(db) == {b"a": b"live"}


@pytest.mark.parametrize("compression", [0, 2, 4])
def test_every_compression_bedrock_uses_is_read(tmp_path: Path, compression: int) -> None:
    db = write_leveldb(tmp_path / "db", tables=[[(b"a", 1, b"value" * 100)]], compression=compression)
    assert bedrock_db.read_records(db) == {b"a": b"value" * 100}


def test_unsupported_compression_is_refused(tmp_path: Path) -> None:
    db = write_leveldb(tmp_path / "db", tables=[[(b"a", 1, b"v")]], compression=1)
    with pytest.raises(UnreadableDatabase, match="000005.ldb uses unsupported block compression 1"):
        bedrock_db.read_records(db)


def test_a_record_split_across_log_blocks_is_joined(tmp_path: Path) -> None:
    big = bytes(range(256)) * 300  # about 75 KiB, so three log blocks
    db = write_leveldb(tmp_path / "db", log=[[(b"big", 1, big)], [(b"after", 2, b"x")]])
    assert bedrock_db.read_records(db) == {b"big": big, b"after": b"x"}


def test_a_torn_record_at_the_end_of_the_log_is_ignored(tmp_path: Path) -> None:
    db = write_leveldb(tmp_path / "db", log=[[(b"a", 1, b"complete")]])
    with (db / "000020.log").open("ab") as log:
        log.write(b"\0\0\0\0" + struct.pack("<HB", 500, 1) + b"only part of it")
    assert bedrock_db.read_records(db) == {b"a": b"complete"}


def test_a_database_without_current_is_refused(tmp_path: Path) -> None:
    (tmp_path / "db").mkdir()
    with pytest.raises(UnreadableDatabase, match="no CURRENT file"):
        bedrock_db.read_records(tmp_path / "db")


def test_reading_never_changes_the_database(tmp_path: Path) -> None:
    db = write_leveldb(tmp_path / "db", tables=[[(b"a", 1, b"v")]], log=[[(b"b", 2, b"w")]])
    before = snapshot.fingerprint_folder(db)
    bedrock_db.read_records(db)
    assert snapshot.fingerprint_folder(db) == before


def key(x: int, z: int, record_type: int, dimension: int = 0, subchunk: int | None = None) -> bytes:
    out = struct.pack("<ii", x, z) + (struct.pack("<i", dimension) if dimension else b"")
    return out + bytes([record_type]) + (struct.pack("<b", subchunk) if subchunk is not None else b"")


@pytest.mark.parametrize(
    ("raw", "parsed"),
    [
        (key(3, -7, 0x2C), ChunkKey(3, -7, 0, 0x2C)),
        (key(-1, 2, 0x31, dimension=1), ChunkKey(-1, 2, 1, 0x31)),
        (key(0, 0, 0x2F, dimension=2, subchunk=-4), ChunkKey(0, 0, 2, 0x2F, -4)),
        (key(5, 5, 0x2F, subchunk=19), ChunkKey(5, 5, 0, 0x2F, 19)),
        (key(1, 1, 0x3C), ChunkKey(1, 1, 0, 0x3C)),
    ],
)
def test_chunk_keys_are_parsed(raw: bytes, parsed: ChunkKey) -> None:
    assert chunk_key(raw) == parsed


@pytest.mark.parametrize(
    "raw",
    [b"~local_player", b"Overworld", b"mobevents", b"scoreboard", b"portals", b"digp" + bytes(8), key(0, 0, 0x31, dimension=7)],
)
def test_other_keys_are_not_chunk_keys(raw: bytes) -> None:
    assert chunk_key(raw) is None


def test_record_names() -> None:
    assert ChunkKey(0, 0, 0, 0x36).record_name == "FinalizedState"
    assert ChunkKey(0, 0, 0, 0x3C).record_name == "0x3c"


def test_values_holding_several_compounds_are_all_decoded(tmp_path: Path) -> None:
    value = nbt_bytes({"id": TAG_String("Chest"), "x": TAG_Int(1)}, little_endian=True) + nbt_bytes(
        {"id": TAG_String("MobSpawner")}, little_endian=True
    )
    assert bedrock_db.read_nbt(value) == [{"id": "Chest", "x": 1}, {"id": "MobSpawner"}]


def named(tag: int, name: str, payload: bytes) -> bytes:
    raw = name.encode()
    return bytes([tag]) + struct.pack("<H", len(raw)) + raw + payload


def string(text: bytes) -> bytes:
    return struct.pack("<H", len(text)) + text


def test_every_nbt_type_and_bedrock_strings_decode() -> None:
    # Bedrock strings are plain UTF-8 and can hold NUL, which Java NBT libraries reject.
    body = b"".join(
        [
            named(1, "b", struct.pack("<b", -1)),
            named(2, "s", struct.pack("<h", 300)),
            named(3, "i", struct.pack("<i", -70000)),
            named(4, "l", struct.pack("<q", 2**40)),
            named(5, "f", struct.pack("<f", 0.5)),
            named(6, "d", struct.pack("<d", 0.25)),
            named(7, "ba", struct.pack("<i", 2) + b"\x01\xff"),
            named(8, "name", string("Bob\x00the ✨ golem".encode())),
            named(9, "list", bytes([8]) + struct.pack("<i", 2) + string(b"a") + string(b"b")),
            named(9, "empty", bytes([0]) + struct.pack("<i", 0)),
            named(10, "inner", named(3, "x", struct.pack("<i", 7)) + b"\x00"),
            named(11, "ia", struct.pack("<i", 2) + struct.pack("<2i", 1, -1)),
            named(12, "la", struct.pack("<i", 1) + struct.pack("<q", -5)),
        ]
    )
    value = named(10, "", body + b"\x00")
    assert bedrock_db.read_nbt(value) == [
        {
            "b": -1, "s": 300, "i": -70000, "l": 2**40, "f": 0.5, "d": 0.25, "ba": [1, -1],
            "name": "Bob\x00the ✨ golem", "list": ["a", "b"], "empty": [], "inner": {"x": 7},
            "ia": [1, -1], "la": [-5],
        }
    ]


def test_a_cut_short_nbt_value_is_refused() -> None:
    value = named(10, "", named(8, "id", string(b"Chest")) + b"\x00")
    with pytest.raises(UnreadableDatabase, match="NBT value is cut short"):
        bedrock_db.read_nbt(value[:-4])
