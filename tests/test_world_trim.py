"""Trim plan and apply, with a fake MCA Selector. A live test runs only when enabled."""

from __future__ import annotations

import json
import os
import re
import struct
from pathlib import Path

import pytest
from worldgen import make_java_world

from minecraft_assistant import containers, tools
from minecraft_assistant.world import java, loadtest, records, selection, snapshot, trim
from minecraft_assistant.world.inspection import WorldReport, inspect

LIVE = os.environ.get("MINECRAFT_ASSISTANT_LIVE_TESTS") == "1"


class FakeMca(trim.McaSelector):
    """Answers InhabitedTime queries from the synthetic world; deletes by clearing headers."""

    def __init__(self, unreadable: set[tuple[int, int]] | None = None, leave: bool = False) -> None:
        self.unreadable = unreadable or set()
        self.leave = leave
        self.queries: list[str] = []

    def _times(self, dimension: java.Dimension) -> dict[tuple[int, int], int]:
        times = {}
        for region in java.region_files(dimension.path / "region"):
            positions = sorted(trim.chunk_positions(region), key=lambda c: (c[1], c[0]))
            for pos, chunk in zip(positions, java.iter_chunk_nbt(region)):
                if pos not in self.unreadable and chunk is not None:
                    times[pos] = chunk["InhabitedTime"].value
        return times

    def select(self, world: Path, dimension: java.Dimension, query: str, work: Path) -> set[tuple[int, int]]:
        self.queries.append(query)
        op, value = re.fullmatch(r"InhabitedTime (>=|<|>) (\d+)", query).groups()  # type: ignore[union-attr]
        test = {">=": lambda t: t >= int(value), "<": lambda t: t < int(value), ">": lambda t: t > int(value)}[op]
        return {pos for pos, t in self._times(dimension).items() if test(t)}

    def delete(self, world: Path, dimension: java.Dimension, chosen: Path) -> None:
        if self.leave:
            return
        doomed = selection.read(chosen)
        for region in java.region_files(dimension.path / "region"):
            rx, rz = (int(p) for p in region.name.split(".")[1:3])
            data = bytearray(region.read_bytes())
            header = list(struct.unpack(">1024I", data[:4096]))
            for i in range(1024):
                if (rx * 32 + i % 32, rz * 32 + i // 32) in doomed:
                    header[i] = 0
            data[:4096] = struct.pack(">1024I", *header)
            region.write_bytes(bytes(data))


@pytest.fixture(autouse=True)
def no_downloads(monkeypatch: pytest.MonkeyPatch) -> None:
    if not LIVE:
        monkeypatch.setattr(containers, "image_digest", lambda image: "sha256:" + "c" * 64)


@pytest.fixture
def world(tmp_path: Path) -> Path:
    # Chunks (0..9, 0): (0,0) and (1,0) played for 10 minutes; (9,0) for 1 tick.
    return make_java_world(tmp_path / "storage" / "family-java", chunks={"": 10}, inhabited={(0, 0): 12000, (1, 0): 12000, (9, 0): 1})


def record_with(tmp_path: Path, *areas: records.ProtectedRegion) -> tuple[records.WorldRecord, Path]:
    folder = tmp_path / "rec"
    folder.mkdir(exist_ok=True)
    return records.WorldRecord(id="family-java", edition="java", protected_regions=list(areas)), folder


def plan_for(world: Path, tmp_path: Path, minutes: float = 5, *areas: records.ProtectedRegion, tool: FakeMca | None = None) -> trim.Plan:
    record, folder = record_with(tmp_path, *areas)
    work = tmp_path / "work"
    work.mkdir(exist_ok=True)
    return trim.make_plan(world, inspect(world), record=record, record_dir=folder, min_inhabited_minutes=minutes,
                          default_buffer=0, work=work, tool=tool or FakeMca())


TOWN = records.ProtectedRegion(id="town", corner_a=(80, 0), corner_b=(95, 15), buffer_blocks=0)  # chunk (5, 0)


def test_plan_keeps_protected_and_played_chunks(world: Path, tmp_path: Path) -> None:
    plan = plan_for(world, tmp_path, 5, TOWN)
    d = plan.data["dimensions"][0]
    assert (d["chunks"], d["delete"], d["keep"], d["unevaluated"]) == (10, 7, 3, 0)
    assert d["kept_by"] == {"protected": 1, "inhabited": 2}
    assert plan.selections["minecraft:overworld"] == {(2, 0), (3, 0), (4, 0), (6, 0), (7, 0), (8, 0), (9, 0)}
    assert plan.data["rules"] == {"protected_regions": ["town"], "min_inhabited_minutes": 5}
    assert plan.data["world"]["content_sha256"] == snapshot.fingerprint_folder(world)


def test_threshold_is_converted_to_ticks(world: Path, tmp_path: Path) -> None:
    tool = FakeMca()
    plan_for(world, tmp_path, 0.5, TOWN, tool=tool)
    assert "InhabitedTime >= 600" in tool.queries


def test_unreadable_chunks_are_kept(world: Path, tmp_path: Path) -> None:
    plan = plan_for(world, tmp_path, 5, TOWN, tool=FakeMca(unreadable={(7, 0), (8, 0)}))
    d = plan.data["dimensions"][0]
    assert (d["delete"], d["unevaluated"]) == (5, 2)
    assert not {(7, 0), (8, 0)} & plan.selections["minecraft:overworld"]


def test_no_time_data_turns_the_time_rule_off(tmp_path: Path) -> None:
    unplayed = make_java_world(tmp_path / "unplayed", chunks={"": 4})
    plan = plan_for(unplayed, tmp_path, 5, records.ProtectedRegion(id="town", corner_a=(0, 0), corner_b=(15, 15), buffer_blocks=0))
    assert plan.data["rules"]["min_inhabited_minutes"] == 0
    assert "no chunk in this world has recorded play time" in plan.data["messages"][0]["text"]
    assert plan.data["dimensions"][0]["delete"] == 3


def test_plan_that_keeps_nothing_is_refused(tmp_path: Path) -> None:
    unplayed = make_java_world(tmp_path / "unplayed", chunks={"": 4})
    with pytest.raises(trim.TrimRefused, match="keep nothing"):
        plan_for(unplayed, tmp_path, 5)


def test_plan_files(world: Path, tmp_path: Path) -> None:
    plan = plan_for(world, tmp_path, 5, TOWN)
    folder = tmp_path / "plan"
    folder.mkdir()
    trim.write_plan(plan, folder)
    data, selections, digest = trim.read_plan(folder)
    assert data == plan.data and selections == plan.selections and len(digest) == 64
    assert (folder / "minecraft_overworld.csv").exists()


# --- apply -----------------------------------------------------------------


def passing_load_test(path: Path, report: WorldReport) -> loadtest.Evidence:
    evidence: loadtest.Evidence = loadtest.Evidence.with_checks(*loadtest.CHECKS)
    for check in evidence.checks:
        check.record("passed")
    return evidence


def prepared(world: Path, tmp_path: Path) -> tuple[Path, Path, records.WorldRecord, Path]:
    record, folder = record_with(tmp_path, TOWN)
    plan_dir = tmp_path / "plan"
    plan_dir.mkdir()
    work = tmp_path / "work"
    work.mkdir()
    trim.write_plan(trim.make_plan(world, inspect(world), record=record, record_dir=folder, min_inhabited_minutes=5,
                                   default_buffer=0, work=work, tool=FakeMca()), plan_dir)
    snap = snapshot.create(world, tmp_path / "snaps").archive
    return plan_dir, snap, record, folder


def apply(world: Path, tmp_path: Path, plan_dir: Path, snap: Path, record: records.WorldRecord, folder: Path, tool: FakeMca | None = None) -> trim.TrimRecord:
    return trim.apply_plan(world, inspect(world), plan_dir, snap, tmp_path / "out", record=record, record_dir=folder,
                           default_buffer=0, tool=tool or FakeMca(), load_test=passing_load_test)


def test_apply_trims_a_copy_and_records_everything(world: Path, tmp_path: Path) -> None:
    plan_dir, snap, record, folder = prepared(world, tmp_path)
    before = snapshot.fingerprint_folder(world)
    result = apply(world, tmp_path, plan_dir, snap, record, folder)
    payload = result.to_json()
    assert payload["result"] == "passed", payload["checks"]
    assert list(payload) == ["format", "kind", "assistant_version", "result", "source", "output", "plan", "dimensions", "tool", "checks", "messages"]
    assert payload["dimensions"] == [{"name": "minecraft:overworld", "chunks_before": 10, "deleted": 7, "chunks_after": 3}]
    assert result.check("deleted").detail == "7 chunks"
    assert snapshot.fingerprint_folder(world) == before, "the source must never change"


def test_apply_refuses_a_changed_world(world: Path, tmp_path: Path) -> None:
    plan_dir, _, record, folder = prepared(world, tmp_path)
    (world / "level.dat").write_bytes((world / "level.dat").read_bytes() + b"")
    (world / "extra.txt").write_text("played since")
    snap = snapshot.create(world, tmp_path / "snaps2").archive
    result = apply(world, tmp_path, plan_dir, snap, record, folder)
    assert result.check("plan-current").detail == "the world has changed since the plan was made"
    assert not (tmp_path / "out").exists()


def test_apply_refuses_a_plan_that_deletes_protected_chunks(world: Path, tmp_path: Path) -> None:
    plan_dir, snap, record, folder = prepared(world, tmp_path)
    selection.write(plan_dir / "minecraft_overworld.csv", selection.read(plan_dir / "minecraft_overworld.csv") | {(5, 0)})
    result = apply(world, tmp_path, plan_dir, snap, record, folder)
    assert result.check("plan-current").detail == "the plan would delete 1 protected chunks"


def test_apply_notices_chunks_the_tool_left_behind(world: Path, tmp_path: Path) -> None:
    plan_dir, snap, record, folder = prepared(world, tmp_path)
    result = apply(world, tmp_path, plan_dir, snap, record, folder, tool=FakeMca(leave=True))
    assert result.check("deleted").detail == "7 planned chunks are still present"
    assert result.result == "failed"


def test_apply_requires_a_current_snapshot(world: Path, tmp_path: Path) -> None:
    plan_dir, snap, record, folder = prepared(world, tmp_path)
    snap.write_bytes(snap.read_bytes()[:-3])
    assert apply(world, tmp_path, plan_dir, snap, record, folder).check("source-snapshot").result == "failed"


# --- live ---------------------------------------------------------------------


@pytest.mark.skipif(not LIVE, reason="set MINECRAFT_ASSISTANT_LIVE_TESTS=1 to run against real Docker")
def test_live_trim_of_a_real_world(tmp_path: Path) -> None:
    from test_world_loadtest import generate_real_world

    world = generate_real_world(tmp_path / "gen", "1.21.1")
    area = records.ProtectedRegion(id="spawn", corner_a=(-16, -16), corner_b=(15, 15), buffer_blocks=0)
    record, folder = record_with(tmp_path, area)
    work = tmp_path / "work"
    work.mkdir()
    plan = trim.make_plan(world, inspect(world), record=record, record_dir=folder, min_inhabited_minutes=5, default_buffer=0, work=work)
    assert plan.data["rules"]["min_inhabited_minutes"] == 0, "no player ever joined, so there is no time data"
    plan_dir = tmp_path / "plan"
    plan_dir.mkdir()
    trim.write_plan(plan, plan_dir)
    snap = snapshot.create(world, tmp_path / "snaps").archive
    before = snapshot.fingerprint_folder(world)
    result = trim.apply_plan(world, inspect(world), plan_dir, snap, tmp_path / "out", record=record, record_dir=folder, default_buffer=0)
    payload = result.to_json()
    assert payload["result"] == "passed", json.dumps(payload["checks"], indent=1)
    assert payload["dimensions"][0]["chunks_after"] < payload["dimensions"][0]["chunks_before"]
    assert snapshot.fingerprint_folder(world) == before


# --- CLI ---------------------------------------------------------------------

from collections.abc import Callable  # noqa: E402

from worldgen import make_bedrock_world  # noqa: E402

from minecraft_assistant.cli import run  # noqa: E402
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, EXIT_FAILED, EXIT_OK  # noqa: E402


def cli(capsys: pytest.CaptureFixture[str], *args: str) -> tuple[int, str, str]:
    code = run(list(args))
    out, err = capsys.readouterr()
    return code, out, err


@pytest.fixture
def wired(monkeypatch: pytest.MonkeyPatch, world: Path, make_worlds_repo: Callable[..., Path]) -> Path:
    """A recorded world with a protected town, a fake MCA Selector, and no Docker."""
    repo = make_worlds_repo()
    monkeypatch.setenv("MINECRAFT_WORLDS", str(repo))
    monkeypatch.setenv("MINECRAFT_STORAGE", str(world.parent))
    monkeypatch.setattr("minecraft_assistant.cli.world.require_tools", lambda: None)
    monkeypatch.setattr(trim, "McaSelector", FakeMca)
    real_run = loadtest.run
    monkeypatch.setattr(loadtest, "run", lambda path, report, version, **k: passing_load_test(path, report))
    del real_run
    assert run(["world", "add", str(world), "--id", "family-java"]) == EXIT_OK
    assert run(["world", "protect", "family-java", "--name", "town", "--from", "80,0", "--to", "95,15", "--buffer-blocks", "0"]) == EXIT_OK
    return repo


def test_cli_plan_then_apply_records_the_trimmed_world(
    capsys: pytest.CaptureFixture[str], wired: Path, world: Path, tmp_path: Path
) -> None:
    capsys.readouterr()
    code, _, err = cli(capsys, "world", "trim", "plan", str(world), "--output", str(tmp_path / "plan"))
    assert code == EXIT_OK, err
    assert err.splitlines()[0] == "Trim planned; nothing has been deleted"
    assert "delete 7, keep 3" in err
    code, out, err = cli(
        capsys, "world", "trim", "apply", str(world), "--plan", str(tmp_path / "plan"),
        "--output", str(world.parent / "family-java-trimmed"), "--snapshot-dir", str(tmp_path / "snaps"),
        "--accept-eula", "--id", "family-java-trimmed", "--json",
    )
    assert code == EXIT_OK, err
    payload = json.loads(out)
    assert payload["source"]["record"] == "family-java"
    assert payload["output"]["record"] == "family-java-trimmed"
    trimmed = records.load(records.record_path(wired, "family-java-trimmed"))
    assert (trimmed.parent, trimmed.location) == ("family-java", "family-java-trimmed")


def test_cli_plan_refuses_bedrock(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    code, _, err = cli(capsys, "world", "trim", "plan", str(make_bedrock_world(tmp_path / "b")), "--output", str(tmp_path / "p"))
    assert code == EXIT_CANNOT_RUN and err.startswith("Only Java worlds can be trimmed")


def test_cli_plan_refuses_keeping_nothing(capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    unplayed = make_java_world(tmp_path / "unplayed", chunks={"": 3})
    monkeypatch.setattr("minecraft_assistant.cli.world.require_tools", lambda: None)
    monkeypatch.setattr(trim, "McaSelector", FakeMca)
    code, _, err = cli(capsys, "world", "trim", "plan", str(unplayed), "--output", str(tmp_path / "p"))
    assert code == EXIT_FAILED
    assert err.splitlines()[:2] == ["Trim plan refused", "  this plan would keep nothing"]


def test_cli_apply_snapshots_into_the_default_folder(capsys: pytest.CaptureFixture[str], wired: Path, world: Path, tmp_path: Path) -> None:
    capsys.readouterr()
    cli(capsys, "world", "trim", "plan", str(world), "--output", str(tmp_path / "plan"))
    code, _, err = cli(capsys, "world", "trim", "apply", str(world), "--plan", str(tmp_path / "plan"), "--output", str(tmp_path / "o"), "--accept-eula")
    assert code == EXIT_OK, err
    assert list((tmp_path / "data" / "minecraft-assistant" / "snapshots").glob("*.tar.gz"))


def test_cli_apply_refuses_two_snapshot_sources(capsys: pytest.CaptureFixture[str], world: Path, tmp_path: Path) -> None:
    (tmp_path / "p").mkdir()
    (tmp_path / "p" / trim.PLAN_FILE).write_text("{}")
    code, _, err = cli(capsys, "world", "trim", "apply", str(world), "--plan", str(tmp_path / "p"), "--output", str(tmp_path / "o"),
                       "--accept-eula", "--snapshot", str(tmp_path / "a.tar.gz"), "--snapshot-dir", str(tmp_path / "s"))
    assert (code, err.splitlines()[0]) == (EXIT_CANNOT_RUN, "Give --snapshot or --snapshot-dir, not both")


def test_cli_apply_needs_a_plan(capsys: pytest.CaptureFixture[str], world: Path, tmp_path: Path) -> None:
    code, _, err = cli(capsys, "world", "trim", "apply", str(world), "--plan", str(tmp_path / "none"), "--output", str(tmp_path / "o"), "--accept-eula", "--snapshot-dir", str(tmp_path / "s"))
    assert code == EXIT_CANNOT_RUN and err.startswith("No trim plan found")
