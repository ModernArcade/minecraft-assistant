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
    assert [tag["id"].value for tag in bedrock_db.read_nbt(value)] == ["Chest", "MobSpawner"]
