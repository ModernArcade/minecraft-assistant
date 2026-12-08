"""Coordinates, world records, snapshots, and working copies."""

from __future__ import annotations

import json

import io
import tarfile
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import pytest
from worldgen import make_java_world

from minecraft_assistant.cli import run
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, EXIT_FAILED, EXIT_OK
from minecraft_assistant.world import records, snapshot
from minecraft_assistant.world.coords import ChunkBox, block_to_chunk, chunks_covering

# --- coordinates -----------------------------------------------------------


@pytest.mark.parametrize(
    ("block", "chunk"), [(0, 0), (15, 0), (16, 1), (-1, -1), (-16, -1), (-17, -2)]
)
def test_block_to_chunk_floors_negative_coordinates(block: int, chunk: int) -> None:
    assert block_to_chunk(block) == chunk


def test_chunks_covering_spans_the_origin() -> None:
    assert chunks_covering((-1, -1), (0, 0)) == ChunkBox(-1, -1, 0, 0)


def test_corners_in_any_order_give_the_same_box() -> None:
    assert chunks_covering((100, -40), (-20, 70)) == chunks_covering((-20, 70), (100, -40))


def test_buffer_widens_every_side() -> None:
    box = chunks_covering((0, 0), (15, 15), buffer_blocks=1)
    assert box == ChunkBox(-1, -1, 1, 1)
    assert box.chunk_count == 9


def test_negative_buffer_is_refused() -> None:
    with pytest.raises(ValueError):
        chunks_covering((0, 0), (1, 1), buffer_blocks=-1)


def test_box_across_region_boundary_lists_both_regions() -> None:
    assert chunks_covering((-16, 0), (16, 0)).regions() == {(-1, 0), (0, 0)}


def test_protected_region_converts_to_chunks(tmp_path: Path) -> None:
    region = records.ProtectedRegion(id="town", corner_a=(-500, -500), corner_b=(500, 500), buffer_blocks=32)
    chunks = region.chunks(tmp_path, default_buffer_blocks=0)
    assert min(x for x, _ in chunks) == -34 and max(x for x, _ in chunks) == 33
    assert (0, 0) in chunks and (34, 0) not in chunks


def test_area_buffer_wins_over_the_default(tmp_path: Path) -> None:
    tight = records.ProtectedRegion(id="cliff", corner_a=(0, 0), corner_b=(15, 15), buffer_blocks=0)
    loose = records.ProtectedRegion(id="town", corner_a=(0, 0), corner_b=(15, 15))
    assert tight.chunks(tmp_path, default_buffer_blocks=32) == {(0, 0)}
    assert len(loose.chunks(tmp_path, default_buffer_blocks=32)) == 25


@pytest.mark.parametrize(
    "fields",
    [{}, {"corner_a": (0, 0)}, {"corner_a": (0, 0), "corner_b": (1, 1), "selection": "protected/x.csv"}],
)
def test_area_needs_corners_or_selection_not_both(fields: dict[str, object]) -> None:
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        records.ProtectedRegion(id="town", **fields)  # type: ignore[arg-type]


def test_painted_selection_is_read_and_widened(tmp_path: Path) -> None:
    (tmp_path / "protected").mkdir()
    (tmp_path / "protected" / "rail.csv").write_text("0;0;5;5\n-1;0;-1;3\n")
    area = records.ProtectedRegion(id="rail", selection="protected/rail.csv", buffer_blocks=16)
    chunks = area.chunks(tmp_path, default_buffer_blocks=0)
    assert {(5, 5), (-1, 3), (4, 4), (6, 6), (-2, 2), (0, 4)} <= chunks
    assert len(chunks) == 18


def test_selection_cannot_escape_the_record_folder(tmp_path: Path) -> None:
    from minecraft_assistant.paths import PathEscape

    area = records.ProtectedRegion(id="x", selection="../../etc/passwd")
    with pytest.raises(PathEscape):
        area.chunks(tmp_path, default_buffer_blocks=0)


# --- snapshots and copies --------------------------------------------------


@pytest.fixture
def world(tmp_path: Path) -> Path:
    return make_java_world(tmp_path / "worlds" / "family-survival", entities={"": ["minecraft:cat"]})


def test_snapshot_round_trip_verifies(world: Path, tmp_path: Path) -> None:
    made = snapshot.create(world, tmp_path / "snapshots", now=datetime(2026, 11, 30, tzinfo=UTC))
    assert made.archive.name == "family-survival-20261130T000000Z.tar.gz"
    assert made.files == len(snapshot.world_files(world))
    result = snapshot.verify(made.archive)
    assert result.ok and result.checked == made.files


def test_verification_detects_a_changed_file(world: Path, tmp_path: Path) -> None:
    made = snapshot.create(world, tmp_path / "snapshots")
    tampered = tmp_path / "tampered.tar.gz"
    with tarfile.open(made.archive, "r:gz") as source, tarfile.open(tampered, "w:gz") as target:
        for member in source:
            handle = source.extractfile(member)
            data = handle.read() if handle else b""
            if member.name == "level.dat":
                data = data[:-1] + bytes([data[-1] ^ 0xFF])
            member.size = len(data)
            target.addfile(member, io.BytesIO(data))
    tampered.replace(made.archive)
    problems = snapshot.verify(made.archive).problems
    assert "archive checksum does not match the manifest" in problems
    assert "changed file level.dat" in problems


def test_snapshot_fingerprint_matches_the_world_folder(world: Path, tmp_path: Path) -> None:
    made = snapshot.create(world, tmp_path / "snapshots")
    assert made.content_sha256 == snapshot.fingerprint_folder(world)
    snapshot.copy(world, tmp_path / "copy")
    assert snapshot.fingerprint_folder(tmp_path / "copy") == made.content_sha256
    (world / "level.dat").write_bytes(b"changed")
    assert snapshot.fingerprint_folder(world) != made.content_sha256


def test_cli_snapshot_manifest_records_world_times(
    capsys: pytest.CaptureFixture[str], world: Path, tmp_path: Path
) -> None:
    import json

    assert run(["world", "snapshot", str(world), "--output", str(tmp_path / "snaps")]) == EXIT_OK
    manifest = json.loads(next((tmp_path / "snaps").glob("*.manifest.json")).read_text())
    assert (manifest["version"], manifest["data_version"]) == ("1.21.1", 3955)
    assert manifest["last_played"] == "2026-11-30T00:53:20Z"
    assert manifest["last_modified"] is not None


def test_verification_without_manifest_fails(world: Path, tmp_path: Path) -> None:
    made = snapshot.create(world, tmp_path / "snapshots")
    made.manifest.unlink()
    assert not snapshot.verify(made.archive).ok


def test_snapshot_inside_the_world_is_refused(world: Path) -> None:
    with pytest.raises(snapshot.OverlappingPaths):
        snapshot.create(world, world / "snapshots")


def test_copy_matches_the_source(world: Path, tmp_path: Path) -> None:
    target = tmp_path / "work" / "copy"
    count = snapshot.copy(world, target)
    assert count == len(snapshot.world_files(world))
    assert snapshot.sha256_file(target / "level.dat") == snapshot.sha256_file(world / "level.dat")


def test_source_is_unchanged_by_snapshot_and_copy(world: Path, tmp_path: Path) -> None:
    before = {p: snapshot.sha256_file(p) for p in snapshot.world_files(world)}
    snapshot.create(world, tmp_path / "snapshots")
    snapshot.copy(world, tmp_path / "copy")
    assert {p: snapshot.sha256_file(p) for p in snapshot.world_files(world)} == before


# --- CLI -------------------------------------------------------------------


def invoke(capsys: pytest.CaptureFixture[str], *args: str) -> tuple[int, str, str]:
    code = run(list(args))
    out, err = capsys.readouterr()
    return code, out, err


def test_cli_snapshot_then_verify(capsys: pytest.CaptureFixture[str], world: Path, tmp_path: Path) -> None:
    code, out, err = invoke(capsys, "world", "snapshot", str(world), "--output", str(tmp_path / "snaps"))
    assert code == EXIT_OK and out == ""
    assert err.splitlines()[0] == "Snapshot created and verified"
    archive = next((tmp_path / "snaps").glob("*.tar.gz"))
    code, _, err = invoke(capsys, "world", "verify", str(archive))
    assert code == EXIT_OK and err.splitlines()[0] == "Snapshot matches its manifest"
    archive.write_bytes(archive.read_bytes()[:-10])
    code, _, err = invoke(capsys, "world", "verify", str(archive))
    assert code == EXIT_FAILED and err.splitlines()[0] == "Snapshot does not match its manifest"
    code, out, _ = invoke(capsys, "world", "verify", str(archive), "--json")
    assert code == EXIT_FAILED
    messages = json.loads(out)["messages"]
    assert messages and all(m["level"] == "error" and m["source"] == "minecraft-assistant" for m in messages)


def test_cli_copy_refuses_a_non_empty_output(capsys: pytest.CaptureFixture[str], world: Path, tmp_path: Path) -> None:
    busy = tmp_path / "busy"
    busy.mkdir()
    (busy / "keep.txt").write_text("mine")
    code, _, err = invoke(capsys, "world", "copy", str(world), "--output", str(busy))
    assert code == EXIT_CANNOT_RUN
    assert err.splitlines()[0] == "Output folder is not empty"
    assert (busy / "keep.txt").read_text() == "mine"


def test_cli_copy_refuses_output_inside_world(capsys: pytest.CaptureFixture[str], world: Path) -> None:
    code, _, err = invoke(capsys, "world", "copy", str(world), "--output", str(world / "copy"))
    assert code == EXIT_CANNOT_RUN
    assert err.splitlines()[0] == "Output overlaps the world"


@pytest.fixture
def repo(make_worlds_repo: Callable[..., Path]) -> Path:
    return make_worlds_repo()


def add(capsys: pytest.CaptureFixture[str], repo: Path, world: Path, *extra: str) -> tuple[int, str, str]:
    return invoke(capsys, "world", "add", str(world), "--worlds", str(repo), *extra)


def test_cli_add_records_a_portable_location(
    capsys: pytest.CaptureFixture[str], repo: Path, world: Path
) -> None:
    code, _, err = add(capsys, repo, world, "--id", "family-survival", "--storage", str(world.parent))
    assert code == EXIT_OK
    assert err.splitlines()[0] == "Recorded world family-survival"
    record = records.load(repo / "worlds" / "family-survival" / "world.yaml")
    assert (record.edition, record.location) == ("java", "family-survival")
    assert str(world.parent) not in (repo / "worlds" / "family-survival" / "world.yaml").read_text()


def test_cli_add_uses_storage_from_environment(
    capsys: pytest.CaptureFixture[str], repo: Path, world: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(records.STORAGE_ENV_VAR, str(world.parent.parent))
    code, _, _ = add(capsys, repo, world, "--id", "family-survival")
    assert code == EXIT_OK
    assert records.load(records.record_path(repo, "family-survival")).location == "worlds/family-survival"


def test_cli_add_without_storage_root_names_the_fix(
    capsys: pytest.CaptureFixture[str], repo: Path, world: Path
) -> None:
    code, _, err = add(capsys, repo, world, "--id", "family-survival")
    assert code == EXIT_CANNOT_RUN
    assert err.splitlines()[0] == "No storage root"
    assert err.splitlines()[-1].endswith("--id family-survival --storage <path>")


def test_cli_add_never_overwrites(capsys: pytest.CaptureFixture[str], repo: Path, world: Path) -> None:
    args = ("--id", "family-survival", "--storage", str(world.parent))
    assert add(capsys, repo, world, *args)[0] == EXIT_OK
    record_file = records.record_path(repo, "family-survival")
    original = record_file.read_text()
    code, _, err = add(capsys, repo, world, *args, "--name", "Other")
    assert code == EXIT_FAILED
    assert err.splitlines()[0] == "World family-survival is already recorded"
    assert record_file.read_text() == original


@pytest.mark.parametrize("bad_id", ["Family", "family_survival", "-family", "a--b"])
def test_cli_add_rejects_bad_ids(capsys: pytest.CaptureFixture[str], repo: Path, world: Path, bad_id: str) -> None:
    code, _, err = add(capsys, repo, world, "--id", bad_id, "--storage", str(world.parent))
    assert code == EXIT_CANNOT_RUN
    assert err.splitlines()[0] == "Invalid world record"


def test_cli_add_requires_a_recorded_parent(capsys: pytest.CaptureFixture[str], repo: Path, world: Path) -> None:
    code, _, err = add(capsys, repo, world, "--id", "copy", "--parent", "original", "--storage", str(world.parent))
    assert code == EXIT_FAILED
    assert err.splitlines()[0] == "No recorded world original"


def test_cli_add_refuses_world_outside_storage(
    capsys: pytest.CaptureFixture[str], repo: Path, world: Path, tmp_path: Path
) -> None:
    other = tmp_path / "elsewhere"
    other.mkdir()
    code, _, err = add(capsys, repo, world, "--id", "family-survival", "--storage", str(other))
    assert code == EXIT_CANNOT_RUN
    assert err.splitlines()[0] == "World is outside the storage root"



def test_record_does_not_store_observed_state(tmp_path: Path) -> None:
    path = records.write_new(tmp_path, records.WorldRecord(id="family-survival", edition="java"))
    assert "version" not in path.read_text().replace("schema_version", "")
