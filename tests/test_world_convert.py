"""Bedrock → Java conversion, with fake Chunker and load test. A live test runs only when enabled."""

from __future__ import annotations

import json
import os
import subprocess
import time
from collections.abc import Callable
from pathlib import Path

import pytest
from pynbt import TAG_Byte, TAG_Compound, TAG_Float, TAG_Int, TAG_List, TAG_String
from worldgen import bedrock_actors, bedrock_chunk_with_entities, make_bedrock_world, make_java_world, nbt_bytes, write_region

from minecraft_assistant import containers, tools
from minecraft_assistant.cli import run as cli
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, EXIT_FAILED, EXIT_OK
from minecraft_assistant.world import convert, items, java, loadtest, records, snapshot
from minecraft_assistant.world.inspection import WorldReport, inspect

LIVE = os.environ.get("MINECRAFT_ASSISTANT_LIVE_TESTS") == "1"


@pytest.fixture
def fake_jar(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    jar = tmp_path / "chunker.jar"
    jar.write_bytes(b"jar")
    monkeypatch.setattr(tools, "ensure", lambda tool, fetch=True: jar)
    monkeypatch.setattr(containers, "image_digest", lambda image: "sha256:" + "b" * 64)
    return jar


class FakeChunker:
    """Writes a Java world to the output mount, like Chunker would."""

    def __init__(
        self,
        *,
        returncode: int = 0,
        stderr: str = "",
        version: str = "1.21.1",
        empty_chunks: dict[str, int] | None = None,
        chest: list[str] | None = None,
    ) -> None:
        self.empty_chunks = empty_chunks
        self.chest = chest
        self.returncode = returncode
        self.stderr = stderr
        self.version = version
        self.args: list[str] = []
        self.input: Path | None = None

    def __call__(self, args: list[str]) -> subprocess.CompletedProcess[str]:
        self.args = args
        mounts = {a.split("target=")[1].split(",")[0]: a for a in args if a.startswith("type=bind")}
        self.input = Path(mounts["/input"].split("source=")[1].split(",")[0])
        output = Path(mounts["/output"].split("source=")[1].split(",")[0])
        if self.returncode == 0:
            make_java_world(
                output,
                version=self.version,
                chunks={"": 3, "DIM-1": 3, "DIM1": 3},
                entities={"": ["minecraft:item_frame"]},
                empty_chunks=self.empty_chunks,
            )
            if self.chest:
                stacks = [TAG_Compound({"id": TAG_String(i), "count": TAG_Int(1)}) for i in self.chest]
                chest = TAG_Compound({"id": TAG_String("minecraft:chest"), "x": TAG_Int(40), "y": TAG_Int(70), "z": TAG_Int(2),
                                      "Items": TAG_List(TAG_Compound, stacks)})
                chunk = {"sections": TAG_List(TAG_Compound, [TAG_Compound({"Y": TAG_Int(4)})]),
                         "block_entities": TAG_List(TAG_Compound, [chest])}
                write_region(output / "region" / "r.1.0.mca", {(0, 0): nbt_bytes(chunk)})
        return subprocess.CompletedProcess(args, self.returncode, "", self.stderr)


KNOWN_ITEMS = items.Registry(frozenset({"minecraft:torch", "minecraft:stone"}), "a" * 40)


@pytest.fixture(autouse=True)
def fake_item_registry(monkeypatch: pytest.MonkeyPatch) -> None:
    """Conversion tests never run the real server's data report."""
    monkeypatch.setattr(items, "registry", lambda version, **kwargs: KNOWN_ITEMS)


def passing_load_test(world: Path, report: WorldReport) -> loadtest.Evidence:
    evidence: loadtest.Evidence = loadtest.Evidence.with_checks(*loadtest.CHECKS)
    for check in evidence.checks:
        check.record("passed")
    return evidence


@pytest.fixture
def bedrock(tmp_path: Path) -> Path:
    return make_bedrock_world(tmp_path / "storage" / "family-bedrock", name="Family Bedrock")


@pytest.fixture
def snap(bedrock: Path, tmp_path: Path) -> Path:
    return snapshot.create(bedrock, tmp_path / "snaps").archive


def run_convert(bedrock: Path, snap: Path, out: Path, chunker: FakeChunker, **kwargs: object) -> convert.ConversionRecord:
    return convert.convert(
        bedrock, inspect(bedrock), snap, out, "1.21.1", runner=chunker, load_test=passing_load_test, **kwargs  # type: ignore[arg-type]
    )


def test_conversion_passes_and_fills_the_signed_off_record(fake_jar: Path, bedrock: Path, snap: Path, tmp_path: Path) -> None:
    out = tmp_path / "out"
    out.mkdir()
    record = run_convert(bedrock, snap, out, FakeChunker())
    payload = record.to_json()
    assert payload["result"] == "passed"
    assert list(payload) == [
        "format", "kind", "assistant_version", "result", "source", "output", "entity_changes", "tool", "checks", "messages"
    ]
    assert list(payload["source"]) == [
        "edition", "version", "last_played", "last_modified", "content_sha256", "snapshot_sha256", "entities"
    ]
    assert list(payload["output"]) == ["edition", "version", "data_version", "content_sha256", "entities"]
    assert payload["output"]["entities"] == {"minecraft:item_frame": 1}
    assert payload["entity_changes"] == {
        "kept": 0, "changed_type": [], "leashes": {"kept": 0, "lost": 0}, "lost_named": [], "lost_tamed": [],
        "lost_unbuilt": {}, "lost_acceptable": {}, "lost_unexplained": {}, "added": {"minecraft:item_frame": 1},
    }
    assert payload["tool"]["output_format"] == "JAVA_1_21_1"
    assert payload["source"]["content_sha256"] == snapshot.fingerprint_folder(bedrock)


def test_chunker_never_sees_the_source(fake_jar: Path, bedrock: Path, snap: Path, tmp_path: Path) -> None:
    before = snapshot.fingerprint_folder(bedrock)
    chunker = FakeChunker()
    run_convert(bedrock, snap, tmp_path / "out", chunker)
    assert chunker.input is not None and chunker.input != bedrock.resolve()
    assert not chunker.input.exists(), "working copy must be deleted"
    assert "--network" in chunker.args and "none" in chunker.args
    assert snapshot.fingerprint_folder(bedrock) == before


def test_stale_snapshot_is_refused(fake_jar: Path, bedrock: Path, snap: Path, tmp_path: Path) -> None:
    (bedrock / "levelname.txt").write_text("changed since the snapshot")
    chunker = FakeChunker()
    record = run_convert(bedrock, snap, tmp_path / "out", chunker)
    assert record.check("source-snapshot").result == "failed"
    assert record.check("source-snapshot").detail == "the snapshot is not of the world as it is now"
    assert chunker.args == [], "Chunker must not run"


def test_corrupt_snapshot_is_refused(fake_jar: Path, bedrock: Path, snap: Path, tmp_path: Path) -> None:
    snap.write_bytes(snap.read_bytes()[:-5])
    record = run_convert(bedrock, snap, tmp_path / "out", FakeChunker())
    assert record.check("source-snapshot").result == "failed"


def test_chunker_failure_is_recorded_with_its_output(fake_jar: Path, bedrock: Path, snap: Path, tmp_path: Path) -> None:
    record = run_convert(bedrock, snap, tmp_path / "out", FakeChunker(returncode=1, stderr="java.io.IOException: boom"))
    assert record.check("converted").result == "failed"
    assert record.check("output-loads").result == "skipped"
    assert {"level": "error", "source": "chunker", "check": "converted", "text": "java.io.IOException: boom"} in record.messages


def test_unsupported_version_is_explained(fake_jar: Path, bedrock: Path, snap: Path, tmp_path: Path) -> None:
    stderr = "Invalid value for option '--outputFormat': Invalid value 'JAVA_99_1'"
    record = run_convert(bedrock, snap, tmp_path / "out", FakeChunker(returncode=2, stderr=stderr))
    assert record.check("converted").detail == "Chunker 1.21.0 cannot write Java 1.21.1"


def test_wrong_output_version_fails_inspection(fake_jar: Path, bedrock: Path, snap: Path, tmp_path: Path) -> None:
    record = run_convert(bedrock, snap, tmp_path / "out", FakeChunker(version="1.20.1"))
    assert record.check("output-inspected").detail == "output is Java 1.20.1, not 1.21.1"


def test_source_entities_are_counted_before_chunker_runs(fake_jar: Path, tmp_path: Path) -> None:
    ids = ["minecraft:villager_v2", "minecraft:villager_v2", "minecraft:cow"]
    bedrock = make_bedrock_world(tmp_path / "storage" / "b", tables=[bedrock_chunk_with_entities(ids)])
    snap = snapshot.create(bedrock, tmp_path / "snaps").archive
    record = run_convert(bedrock, snap, tmp_path / "out", FakeChunker())
    assert record.source["entities"] == {"minecraft:villager_v2": 2, "minecraft:cow": 1}
    assert record.output["entities"] == {"minecraft:item_frame": 1}


def test_unreadable_source_database_is_a_warning(fake_jar: Path, bedrock: Path, tmp_path: Path) -> None:
    (bedrock / "db" / "CURRENT").unlink()
    snap = snapshot.create(bedrock, tmp_path / "snaps2").archive
    record = run_convert(bedrock, snap, tmp_path / "out", FakeChunker())
    assert "entities" not in record.source
    assert {"level": "warning", "source": "minecraft-assistant", "check": "converted",
            "text": "source entities not counted: no CURRENT file"} in record.messages
    assert record.result == "passed"


def test_lost_named_and_tamed_mobs_are_a_warning(fake_jar: Path, tmp_path: Path) -> None:
    wolf = {"identifier": TAG_String("minecraft:wolf"), "Pos": TAG_List(TAG_Float, [120.5, 64.0, -39.5]),
            "CustomName": TAG_String("Biscuit"), "IsTamed": TAG_Byte(1)}
    bedrock = make_bedrock_world(tmp_path / "storage" / "b", tables=[bedrock_actors([wolf])])
    snap = snapshot.create(bedrock, tmp_path / "snaps").archive
    record = run_convert(bedrock, snap, tmp_path / "out", FakeChunker())
    assert record.entity_changes is not None
    assert record.entity_changes["lost_named"] == [
        {"name": "Biscuit", "type": "minecraft:wolf", "tamed": True, "unbuilt": False, "dimension": "minecraft:overworld",
         "x": 120, "y": 64, "z": -40}
    ]
    assert {"level": "warning", "source": "minecraft-assistant", "check": "converted",
            "text": "1 named mob was lost in the conversion"} in record.messages
    assert record.result == "passed"


def test_a_source_newer_than_the_acceptable_loss_list_is_noted(fake_jar: Path, tmp_path: Path) -> None:
    bedrock = make_bedrock_world(tmp_path / "storage" / "b", version=(1, 26, 40, 1, 0))
    snap = snapshot.create(bedrock, tmp_path / "snaps").archive
    record = run_convert(bedrock, snap, tmp_path / "out", FakeChunker())
    assert {"level": "warning", "source": "minecraft-assistant", "check": "converted",
            "text": "The list of acceptable losses was checked against Java 1.21.11 and Bedrock 1.26.30; "
                    "Bedrock 1.26.40 is newer, so new projectile types may show as unexplained"} in record.messages


def test_unreadable_source_database_skips_the_comparison(fake_jar: Path, bedrock: Path, tmp_path: Path) -> None:
    (bedrock / "db" / "CURRENT").unlink()
    snap = snapshot.create(bedrock, tmp_path / "snaps2").archive
    assert "entity_changes" not in run_convert(bedrock, snap, tmp_path / "out", FakeChunker()).to_json()


def test_unknown_items_are_a_warning(fake_jar: Path, bedrock: Path, snap: Path, tmp_path: Path) -> None:
    record = run_convert(bedrock, snap, tmp_path / "out", FakeChunker(chest=["minecraft:wall_torch", "minecraft:wall_torch", "minecraft:stone"]))
    check = record.check("items-known")
    assert (check.name, check.result, check.detail) == (
        "every item is known to Java 1.21.1", "passed", "2 stacks of 1 unknown item: minecraft:wall_torch (fixable)"
    )
    assert {"level": "warning", "source": "minecraft-assistant", "check": "items-known",
            "text": "minecraft:wall_torch ×2 stacks: chest at overworld 40 70 2"} in record.messages
    assert record.fixable_items and record.result == "passed"
    assert "fixable_items" not in record.to_json()


def test_every_item_known_has_no_detail(fake_jar: Path, bedrock: Path, snap: Path, tmp_path: Path) -> None:
    record = run_convert(bedrock, snap, tmp_path / "out", FakeChunker(chest=["minecraft:stone"]))
    assert (record.check("items-known").result, record.check("items-known").detail) == ("passed", None)
    assert not record.fixable_items


def load_test_logging(*lines: str) -> Callable[[Path, WorldReport], loadtest.Evidence]:
    def run(world: Path, report: WorldReport) -> loadtest.Evidence:
        evidence = passing_load_test(world, report)
        for line in lines:
            evidence.message("error", "minecraft-server", line, check="no-load-errors")
        evidence.check("no-load-errors").record("failed", f"{len(lines)} error lines in the server log")
        return evidence

    return run


INVALID_TORCH = ("[02:08:00] [Server thread/ERROR]: Tried to load invalid item: "
                 "'Unknown registry key in ResourceKey[minecraft:root / minecraft:item]: minecraft:wall_torch'")


def test_load_errors_about_reported_items_are_warnings(fake_jar: Path, bedrock: Path, snap: Path, tmp_path: Path) -> None:
    record = convert.convert(
        bedrock, inspect(bedrock), snap, tmp_path / "out", "1.21.1",
        runner=FakeChunker(chest=["minecraft:wall_torch"]), load_test=load_test_logging(INVALID_TORCH),
    )
    check = record.check("output-loads")
    assert (check.result, check.detail) == (
        "passed", "3 of 4 load checks passed on Minecraft 1.21.1; the errors are the unknown items reported above"
    )
    assert {"level": "warning", "source": "minecraft-server", "check": "output-loads", "text": INVALID_TORCH} in record.messages
    assert record.result == "passed"


def test_other_load_errors_still_fail(fake_jar: Path, bedrock: Path, snap: Path, tmp_path: Path) -> None:
    other = "[02:08:01] [Server thread/ERROR]: Couldn't load chunk [3, 4]"
    record = convert.convert(
        bedrock, inspect(bedrock), snap, tmp_path / "out", "1.21.1",
        runner=FakeChunker(chest=["minecraft:wall_torch"]), load_test=load_test_logging(INVALID_TORCH, other),
    )
    assert record.check("output-loads").result == "failed"
    assert {"level": "error", "source": "minecraft-server", "check": "output-loads", "text": other} in record.messages


def test_unknown_item_errors_fail_when_the_check_did_not_report_them(fake_jar: Path, bedrock: Path, snap: Path, tmp_path: Path) -> None:
    record = convert.convert(
        bedrock, inspect(bedrock), snap, tmp_path / "out", "1.21.1",
        runner=FakeChunker(), load_test=load_test_logging(INVALID_TORCH),
    )
    assert record.check("output-loads").result == "failed"


def test_no_item_list_fails_the_check(fake_jar: Path, bedrock: Path, snap: Path, tmp_path: Path) -> None:
    def unavailable(version: str) -> items.Registry:
        raise items.RegistryUnavailable("Docker is needed")

    record = run_convert(bedrock, snap, tmp_path / "out", FakeChunker(), item_registry=unavailable)
    check = record.check("items-known")
    assert (check.result, check.detail) == ("failed", "the item list could not be made: Docker is needed")
    assert record.check("output-loads").result == "skipped"


def chunk_counts(world: Path) -> dict[str, int]:
    return {
        d.name: sum(java.count_chunks(r) for r in java.region_files(d.path / "region")) for d in java.find_dimensions(world)
    }


def test_empty_chunks_are_removed_except_in_the_end(fake_jar: Path, bedrock: Path, snap: Path, tmp_path: Path) -> None:
    out = tmp_path / "out"
    record = run_convert(bedrock, snap, out, FakeChunker(empty_chunks={"": 2, "DIM-1": 1, "DIM1": 4}))
    check = record.check("empty-chunks-removed")
    assert (check.result, check.detail) == ("passed", "removed 3 empty chunks (Overworld 2, Nether 1)")
    assert chunk_counts(out) == {"minecraft:overworld": 3, "minecraft:the_nether": 3, "minecraft:the_end": 7}
    assert record.output["content_sha256"] == snapshot.fingerprint_folder(out)
    assert record.result == "passed"


def test_no_empty_chunks_is_reported(fake_jar: Path, bedrock: Path, snap: Path, tmp_path: Path) -> None:
    record = run_convert(bedrock, snap, tmp_path / "out", FakeChunker())
    check = record.check("empty-chunks-removed")
    assert (check.result, check.detail) == ("passed", "no empty chunks found")


def test_failed_removal_stops_before_the_load_test(
    fake_jar: Path, bedrock: Path, snap: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(dimension: java.Dimension) -> int:
        raise PermissionError("denied")

    monkeypatch.setattr(java, "remove_empty_chunks", fail)
    record = run_convert(bedrock, snap, tmp_path / "out", FakeChunker(empty_chunks={"": 1}))
    check = record.check("empty-chunks-removed")
    assert (check.result, check.detail) == ("failed", "could not rewrite a region file: denied")
    assert record.check("output-loads").result == "skipped"


@pytest.mark.parametrize(
    ("bedrock", "java", "warns"),
    [
        ("1.26.66", "1.21.1", True),
        ("1.26.66", "26.1", False),
        ("1.26.66", "26.3", False),
        ("1.21.50", "1.21.1", False),
        ("1.21.50", "1.20.4", True),
        ("1.20.80", "1.21.1", False),
        (None, "1.21.1", False),
    ],
)
def test_older_era_warning(bedrock: str | None, java: str, warns: bool) -> None:
    assert (convert.older_era_warning(bedrock, java) is not None) is warns


def test_older_era_is_a_warning_message_not_a_failure(fake_jar: Path, bedrock: Path, snap: Path, tmp_path: Path) -> None:
    record = run_convert(bedrock, snap, tmp_path / "out", FakeChunker())
    assert record.result == "passed"
    assert record.messages == [], "1.21.50 → 1.21.1 is the same era"
    world = make_bedrock_world(tmp_path / "newer", version=(1, 26, 66, 1))
    newer_snap = snapshot.create(world, tmp_path / "snaps2").archive
    record = run_convert(world, newer_snap, tmp_path / "out2", FakeChunker())
    assert record.result == "passed"
    assert record.messages[0]["level"] == "warning"
    assert record.messages[0]["source"] == "minecraft-assistant"
    assert "older than this Bedrock 1.26.66 world's era (Java 26.x)" in record.messages[0]["text"]


def test_output_format_names() -> None:
    assert convert.output_format("1.21.1") == "JAVA_1_21_1"
    assert convert.output_format("26.1") == "JAVA_26_1"
    with pytest.raises(loadtest.UnsupportedVersion):
        convert.output_format("1.21-pre1")


# --- CLI ---------------------------------------------------------------------


def invoke(capsys: pytest.CaptureFixture[str], *args: str) -> tuple[int, str, str]:
    code = cli(list(args))
    out, err = capsys.readouterr()
    return code, out, err


def test_cli_refuses_two_snapshot_sources(capsys: pytest.CaptureFixture[str], bedrock: Path, snap: Path, tmp_path: Path) -> None:
    code, out, err = invoke(
        capsys, "world", "convert", str(bedrock), "--minecraft", "1.21.1", "--accept-eula",
        "--snapshot", str(snap), "--snapshot-dir", str(tmp_path / "s"),
    )
    assert (code, out, err.splitlines()) == (
        EXIT_CANNOT_RUN, "",
        ["Give --snapshot or --snapshot-dir, not both", "  --snapshot uses an existing snapshot; --snapshot-dir makes a new one"],
    )


def test_cli_defaults_to_the_snapshots_and_conversions_folders(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, fake_jar: Path, bedrock: Path, tmp_path: Path
) -> None:
    monkeypatch.setattr("minecraft_assistant.cli.world.require_docker", lambda: None)
    real_convert = convert.convert
    monkeypatch.setattr(
        convert, "convert", lambda *a, **k: real_convert(*a, **{**k, "runner": FakeChunker(), "load_test": passing_load_test})
    )
    code, _, err = invoke(capsys, "world", "convert", str(bedrock), "--minecraft", "1.21.1", "--accept-eula")
    assert code == EXIT_OK, err
    data = tmp_path / "data" / "minecraft-assistant"
    assert f"  output    {data / 'conversions' / 'family-bedrock-java-1.21.1'}" in err.splitlines()
    assert [p.parent for p in data.glob("snapshots/*.tar.gz")] == [data / "snapshots"]


@pytest.mark.parametrize("version", ["26.4-pre-2", "25w14a", "1.21-rc1"])
def test_cli_refuses_non_release_targets(capsys: pytest.CaptureFixture[str], bedrock: Path, tmp_path: Path, version: str) -> None:
    code, _, err = invoke(capsys, "world", "convert", str(bedrock), "--output", str(tmp_path / "o"), "--minecraft", version, "--accept-eula", "--snapshot-dir", str(tmp_path / "s"))
    assert code == EXIT_CANNOT_RUN
    assert err.splitlines()[0] == "Not a Java release version"


def test_output_version_with_trailing_zero_matches(fake_jar: Path, bedrock: Path, snap: Path, tmp_path: Path) -> None:
    record = run_convert(bedrock, snap, tmp_path / "out", FakeChunker(version="1.21.1.0"))
    assert record.check("output-inspected").result == "passed"


def test_cli_refuses_java_sources(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    java = make_java_world(tmp_path / "java")
    code, _, err = invoke(capsys, "world", "convert", str(java), "--output", str(tmp_path / "o"), "--minecraft", "1.21.1", "--accept-eula", "--snapshot-dir", str(tmp_path / "s"))
    assert code == EXIT_CANNOT_RUN and err.startswith("Only Bedrock worlds can be converted")


def test_cli_requires_eula(capsys: pytest.CaptureFixture[str], bedrock: Path, tmp_path: Path) -> None:
    code, _, err = invoke(capsys, "world", "convert", str(bedrock), "--output", str(tmp_path / "o"), "--minecraft", "1.21.1", "--snapshot-dir", str(tmp_path / "s"))
    assert code == EXIT_CANNOT_RUN and err.startswith("Minecraft EULA not accepted")


def test_cli_records_the_output_world_with_its_parent(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    fake_jar: Path,
    bedrock: Path,
    tmp_path: Path,
    make_worlds_repo: Callable[..., Path],
) -> None:
    repo = make_worlds_repo()
    storage = bedrock.parent
    assert invoke(capsys, "world", "add", str(bedrock), "--id", "family-bedrock", "--worlds", str(repo), "--storage", str(storage))[0] == EXIT_OK
    monkeypatch.setenv("MINECRAFT_WORLDS", str(repo))
    monkeypatch.setenv("MINECRAFT_STORAGE", str(storage))
    monkeypatch.setattr("minecraft_assistant.cli.world.require_docker", lambda: None)
    real_convert = convert.convert
    monkeypatch.setattr(
        convert, "convert", lambda *a, **k: real_convert(*a, **{**k, "runner": FakeChunker(), "load_test": passing_load_test})
    )
    code, out, err = invoke(
        capsys, "world", "convert", str(bedrock), "--output", str(storage / "family-java"), "--minecraft", "1.21.1",
        "--accept-eula", "--snapshot-dir", str(tmp_path / "snaps"), "--id", "family-java", "--json",
    )
    assert code == EXIT_OK, err
    payload = json.loads(out)
    assert payload["source"]["record"] == "family-bedrock"
    assert payload["output"]["record"] == "family-java"
    written = records.load(records.record_path(repo, "family-java"))
    assert (written.parent, written.location, written.edition) == ("family-bedrock", "family-java", "java")
    assert "Chunker does not convert mobs" in err


def test_cli_prints_entity_changes_before_the_checks(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, fake_jar: Path, tmp_path: Path
) -> None:
    bedrock = make_bedrock_world(tmp_path / "b", tables=[bedrock_chunk_with_entities(["minecraft:cow"] * 3)])
    monkeypatch.setattr("minecraft_assistant.cli.world.require_docker", lambda: None)
    real_convert = convert.convert
    monkeypatch.setattr(
        convert, "convert", lambda *a, **k: real_convert(*a, **{**k, "runner": FakeChunker(), "load_test": passing_load_test})
    )
    code, _, err = invoke(
        capsys, "world", "convert", str(bedrock), "--output", str(tmp_path / "out"), "--minecraft", "1.21.1",
        "--accept-eula", "--snapshot-dir", str(tmp_path / "snaps"),
    )
    assert code == EXIT_OK, err
    lines = err.splitlines()
    start = lines.index("  Entities: 3 → 1")
    assert lines[start + 1 : start + 10] == [
        "    kept: 0",
        "    lost, named: 0",
        "    lost, tamed: 0",
        "    lost, unexplained: 3",
        "      cow ×3",
        "    new in Java: 1",
        "      item_frame",
        "",
        "  [x] source snapshot verified  " + lines[start + 9].split("verified  ")[1],
    ]


def test_cli_does_not_record_a_failed_conversion(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    fake_jar: Path,
    bedrock: Path,
    tmp_path: Path,
    make_worlds_repo: Callable[..., Path],
) -> None:
    repo = make_worlds_repo()
    monkeypatch.setattr("minecraft_assistant.cli.world.require_docker", lambda: None)
    real_convert = convert.convert
    monkeypatch.setattr(convert, "convert", lambda *a, **k: real_convert(*a, **{**k, "runner": FakeChunker(returncode=1)}))
    code, _, _ = invoke(
        capsys, "world", "convert", str(bedrock), "--output", str(bedrock.parent / "family-java"), "--minecraft", "1.21.1",
        "--accept-eula", "--snapshot-dir", str(tmp_path / "snaps"), "--id", "family-java",
        "--worlds", str(repo), "--storage", str(bedrock.parent),
    )
    assert code == EXIT_FAILED
    assert not records.record_path(repo, "family-java").exists()


# --- Live: a real Bedrock server makes a world; real Chunker converts it -------


BEDROCK_IMAGE = "itzg/minecraft-bedrock-server:2026.11.1"


def generate_bedrock_world(data: Path) -> Path:
    docker = loadtest.DockerCLI()
    name = "minecraft-assistant-test-bedrock"
    docker.remove(name)
    data.mkdir(parents=True)
    env = {"EULA": "TRUE", "VERSION": "LATEST", "LEVEL_NAME": "bedrock-world"}
    try:
        docker.start(containers.server_args(BEDROCK_IMAGE, name, [containers.Mount(data, "/data", read_only=False)], env, purpose="world-test"))
        deadline = time.monotonic() + 600
        while "Server started" not in docker.logs(name):
            assert docker.running(name) and time.monotonic() < deadline, docker.logs(name)[-2000:]
            time.sleep(3)
        subprocess.run(["docker", "exec", name, "send-command", "stop"], capture_output=True)
        time.sleep(8)
    finally:
        docker.remove(name)
    return data / "worlds" / "bedrock-world"


@pytest.mark.skipif(not LIVE, reason="set MINECRAFT_ASSISTANT_LIVE_TESTS=1 to run against real Docker")
def test_live_bedrock_to_java(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    world = generate_bedrock_world(tmp_path / "bedrock")
    before = snapshot.fingerprint_folder(world)
    code, out, err = invoke(
        capsys, "world", "convert", str(world), "--output", str(tmp_path / "java"), "--minecraft", "26.3",
        "--accept-eula", "--snapshot-dir", str(tmp_path / "snaps"), "--json",
    )
    payload = json.loads(out)
    assert code == EXIT_OK, (err, payload)
    assert loadtest.same_version(payload["output"]["version"], "26.3")
    assert payload["messages"] == [], "same-era conversion must not warn"
    assert [c["result"] for c in payload["checks"]] == ["passed"] * 4
    assert snapshot.fingerprint_folder(world) == before
