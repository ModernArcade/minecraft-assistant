from __future__ import annotations

from pathlib import Path

import pytest

from minecraft_assistant.paths import OutputNotEmpty, PathEscape, prepare_output_dir, resolve_within


def test_relative_path_inside_root_resolves(tmp_path: Path) -> None:
    assert resolve_within(tmp_path, "servers/family-survival") == (
        tmp_path / "servers" / "family-survival"
    ).resolve()


def test_parent_traversal_is_refused(tmp_path: Path) -> None:
    with pytest.raises(PathEscape):
        resolve_within(tmp_path / "root", "../outside")


def test_absolute_path_outside_root_is_refused(tmp_path: Path) -> None:
    with pytest.raises(PathEscape):
        resolve_within(tmp_path / "root", "/etc")


def test_symlink_pointing_outside_is_refused(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    (tmp_path / "outside").mkdir()
    (root / "link").symlink_to(tmp_path / "outside")
    with pytest.raises(PathEscape):
        resolve_within(root, "link/file")


def test_output_dir_is_created(tmp_path: Path) -> None:
    out = prepare_output_dir(tmp_path / "new" / "output")
    assert out.is_dir()


def test_existing_empty_output_dir_is_accepted(tmp_path: Path) -> None:
    assert prepare_output_dir(tmp_path) == tmp_path.resolve()


def test_output_dir_with_content_is_refused(tmp_path: Path) -> None:
    (tmp_path / "world").mkdir()
    with pytest.raises(OutputNotEmpty):
        prepare_output_dir(tmp_path)
