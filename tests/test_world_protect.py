from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

from minecraft_assistant.cli import run
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, EXIT_FAILED, EXIT_OK
from minecraft_assistant.world import records


@pytest.fixture
def repo(make_worlds_repo: Callable[..., Path]) -> Path:
    root = make_worlds_repo()
    path = records.write_new(root, records.WorldRecord(id="family-java", edition="java", location="family-java"))
    path.write_text("# Our family world\n" + path.read_text())
    return root


def protect(capsys: pytest.CaptureFixture[str], repo: Path, *args: str) -> tuple[int, str]:
    code = run(["world", "protect", "family-java", "--worlds", str(repo), *args])
    return code, capsys.readouterr().err


def test_corners_are_added_and_comments_kept(capsys: pytest.CaptureFixture[str], repo: Path) -> None:
    code, err = protect(capsys, repo, "--name", "town", "--from", "-500,-500", "--to", "500,500", "--note", "Main village")
    assert code == EXIT_OK, err
    assert err.splitlines()[0] == "Protected town in family-java"
    assert "32 blocks (default)" in err
    text = records.record_path(repo, "family-java").read_text()
    assert text.startswith("# Our family world")
    assert "corner_a: [-500, -500]" in text
    area = records.load(records.record_path(repo, "family-java")).protected_regions[0]
    assert (area.id, area.corner_b, area.buffer_blocks, area.note) == ("town", (500, 500), None, "Main village")


def test_painted_selection_is_copied_beside_the_record(capsys: pytest.CaptureFixture[str], repo: Path, tmp_path: Path) -> None:
    painted = tmp_path / "rail.csv"
    painted.write_text("0;0;5;5\n0;0;5;6\n")
    code, err = protect(capsys, repo, "--name", "rail-line", "--selection", str(painted), "--buffer-blocks", "0")
    assert code == EXIT_OK, err
    stored = records.record_path(repo, "family-java").parent / "protected" / "rail-line.csv"
    assert stored.read_text() == painted.read_text()
    area = records.load(records.record_path(repo, "family-java")).protected_regions[0]
    assert area.selection == "protected/rail-line.csv"
    assert "2 kept" in err


def test_duplicate_name_is_refused(capsys: pytest.CaptureFixture[str], repo: Path) -> None:
    assert protect(capsys, repo, "--name", "town", "--from", "0,0", "--to", "1,1")[0] == EXIT_OK
    before = records.record_path(repo, "family-java").read_text()
    code, err = protect(capsys, repo, "--name", "town", "--from", "5,5", "--to", "9,9")
    assert code == EXIT_FAILED and err.startswith("family-java already has an area named town")
    assert records.record_path(repo, "family-java").read_text() == before


def test_unknown_world_names_the_fix(capsys: pytest.CaptureFixture[str], repo: Path) -> None:
    code = run(["world", "protect", "nope", "--worlds", str(repo), "--name", "town", "--from", "0,0", "--to", "1,1"])
    err = capsys.readouterr().err
    assert code == EXIT_FAILED and err.startswith("No recorded world nope")
    assert err.splitlines()[-1] == "  minecraft-assistant world add <path> --id nope"


@pytest.mark.parametrize(
    "args",
    [
        ("--from", "0,0"),
        ("--from", "0,0", "--to", "1,1", "--selection", "x.csv"),
        (),
    ],
)
def test_corners_or_selection_required(capsys: pytest.CaptureFixture[str], repo: Path, args: tuple[str, ...]) -> None:
    code, err = protect(capsys, repo, "--name", "town", *args)
    assert code == EXIT_CANNOT_RUN and err.startswith("Give the area as corners or as a selection")


def test_bad_coordinates_are_refused(capsys: pytest.CaptureFixture[str], repo: Path) -> None:
    code, err = protect(capsys, repo, "--name", "town", "--from", "a,b", "--to", "1,1")
    assert code == EXIT_CANNOT_RUN and err.startswith("--from needs block coordinates")


def test_inverted_selection_is_refused(capsys: pytest.CaptureFixture[str], repo: Path, tmp_path: Path) -> None:
    painted = tmp_path / "inv.csv"
    painted.write_text("inverted\n0;0;1;1\n")
    code, err = protect(capsys, repo, "--name", "rail", "--selection", str(painted))
    assert code == EXIT_CANNOT_RUN and err.startswith("Selection file can't be used")
    assert not (records.record_path(repo, "family-java").parent / "protected").exists()
