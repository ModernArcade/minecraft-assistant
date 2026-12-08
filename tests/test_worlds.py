from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path

import pytest

from minecraft_assistant import worlds


def test_explicit_path_wins_over_environment(make_worlds_repo: Callable[..., Path]) -> None:
    flagged = make_worlds_repo("flagged")
    from_env = make_worlds_repo("from-env")
    located = worlds.locate(str(flagged), {worlds.ENV_VAR: str(from_env)}, Path("/"))
    assert located == worlds.Located(flagged.resolve(), "flag")


def test_environment_wins_over_search(make_worlds_repo: Callable[..., Path]) -> None:
    from_env = make_worlds_repo("from-env")
    searched = make_worlds_repo("searched")
    located = worlds.locate(None, {worlds.ENV_VAR: str(from_env)}, searched)
    assert located == worlds.Located(from_env.resolve(), "env")


def test_search_finds_nearest_ancestor(make_worlds_repo: Callable[..., Path]) -> None:
    root = make_worlds_repo()
    nested = root / "servers" / "family-survival"
    nested.mkdir(parents=True)
    assert worlds.locate(None, {}, nested) == worlds.Located(root.resolve(), "search")


def test_search_without_marker_reports_where_it_started(tmp_path: Path) -> None:
    with pytest.raises(worlds.WorldsNotFound) as raised:
        worlds.locate(None, {}, tmp_path)
    assert raised.value.searched_from == tmp_path.resolve()


@pytest.mark.parametrize("missing", [True, False])
def test_explicit_path_must_be_a_worlds_repository(tmp_path: Path, missing: bool) -> None:
    path = tmp_path / "elsewhere"
    if not missing:
        path.mkdir()
    with pytest.raises(worlds.NotAWorldsRepository) as raised:
        worlds.locate(str(path), {}, tmp_path)
    assert raised.value.missing is missing
    assert raised.value.source == "flag"


def test_valid_marker_has_no_problems(make_worlds_repo: Callable[..., Path]) -> None:
    assert worlds.check(make_worlds_repo()).valid


@pytest.mark.parametrize(
    ("marker", "problem"),
    [
        ("schema_version: [1\n", "not valid YAML"),
        ("- 1\n", "must be a mapping"),
        ("{}\n", "no schema_version"),
        ("schema_version: 2\n", "schema_version 2: this version of minecraft-assistant reads 1"),
        ("schema_version: 1\ncolour: blue\n", "colour: unknown setting"),
    ],
)
def test_invalid_markers_are_reported(
    make_worlds_repo: Callable[..., Path], marker: str, problem: str
) -> None:
    result = worlds.check(make_worlds_repo(marker=marker))
    assert not result.valid
    texts = [m["text"] for m in result.messages if m["level"] == "error"]
    assert any(problem in text for text in texts), texts
    assert all(m["file"] == worlds.MARKER for m in result.messages)


def test_the_install_guide_marker_is_valid(tmp_path: Path) -> None:
    guide = (Path(__file__).resolve().parents[1] / "docs" / "install.md").read_text()
    match = re.search(r'echo "(.+)" > minecraft-worlds\.yaml', guide)
    assert match, "the install guide should show how to create the marker"
    (tmp_path / "minecraft-worlds.yaml").write_text(match.group(1) + "\n")
    assert worlds.check(tmp_path).valid
