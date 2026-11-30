from __future__ import annotations

from pathlib import Path

import pytest

from minecraft_assistant.world import selection


def test_round_trip(tmp_path: Path) -> None:
    chunks = {(0, 0), (31, 31), (32, 0), (-1, -1), (-33, 5)}
    selection.write(tmp_path / "s.csv", chunks)
    assert selection.read(tmp_path / "s.csv") == chunks
    assert "-1;-1;-1;-1" in (tmp_path / "s.csv").read_text().splitlines()
    assert "-2;0;-33;5" in (tmp_path / "s.csv").read_text().splitlines()


def test_whole_region_line_expands_to_1024_chunks(tmp_path: Path) -> None:
    (tmp_path / "s.csv").write_text("-1;0\n")
    chunks = selection.read(tmp_path / "s.csv")
    assert len(chunks) == 1024 and (-32, 0) in chunks and (-1, 31) in chunks


@pytest.mark.parametrize("text", ["inverted\n0;0;1;1\n", "0;0;1\n", "a;b\n", "\n"])
def test_invalid_selections_are_refused(tmp_path: Path, text: str) -> None:
    (tmp_path / "s.csv").write_text(text)
    with pytest.raises(selection.SelectionInvalid):
        selection.read(tmp_path / "s.csv")


def test_widen_rounds_up_to_whole_chunks() -> None:
    assert selection.widen({(0, 0)}, 1) == {(x, z) for x in (-1, 0, 1) for z in (-1, 0, 1)}
    assert selection.widen({(0, 0)}, 0) == {(0, 0)}
