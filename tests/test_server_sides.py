"""Sides follow requirements: a required mod goes wherever a mod that requires it goes."""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from pathlib import Path

import pytest

from minecraft_assistant import modrinth
from minecraft_assistant.server import create as create_module
from minecraft_assistant.server import importing, mods
from minecraft_assistant.server.blueprint import find
from minecraft_assistant.server.create import create
from minecraft_assistant.server.pack import installed
from test_server_import import fake_get_with_projects, old_server, storage  # noqa: F401 - fixtures
from test_server_mods import PROJECTS, VERSIONS, FakePackwiz, version


@pytest.mark.parametrize(("owner", "dep", "settled"), [
    ("both", "server", "both"), ("client", "server", "both"), ("server", "client", "both"),
    ("server", "server", "server"), ("client", "client", "client"), ("client", "both", "both"),
])
def test_a_required_mod_goes_where_its_owner_goes(owner: str, dep: str, settled: str) -> None:
    assert mods.settle_sides({"A": owner, "B": dep}, {"A": ["B"]})["B"] == settled


def test_sides_settle_along_a_chain() -> None:
    sides = mods.settle_sides({"A": "both", "B": "server", "C": "server", "D": "server"}, {"A": ["B"], "B": ["C"], "X": ["D"]})
    assert sides == {"A": "both", "B": "both", "C": "both", "D": "server"}, "D's owner isn't planned, so D stays"


@pytest.fixture
def worldgen(monkeypatch: pytest.MonkeyPatch) -> None:
    """A structure mod players install, needing a worldgen library Modrinth marks server-only."""
    monkeypatch.setitem(PROJECTS, "ST", {"id": "ST", "slug": "big-structures", "title": "Big Structures",
                                         "client_side": "required", "server_side": "required"})
    monkeypatch.setitem(PROJECTS, "WL", {"id": "WL", "slug": "worldgen-lib", "title": "Worldgen Lib",
                                         "client_side": "unsupported", "server_side": "required"})
    monkeypatch.setitem(VERSIONS, "ST", [version("st1", "ST", "2.0", [("WL", None)])])
    monkeypatch.setitem(VERSIONS, "WL", [version("wl1", "WL", "1.0")])
    monkeypatch.setattr(modrinth, "get", fake_get_with_projects)
    monkeypatch.setattr(create_module, "Packwiz", FakePackwiz)
    monkeypatch.setattr(importing, "Packwiz", FakePackwiz)
    FakePackwiz.calls = []


def test_add_mod_puts_the_library_on_both_sides(worldgen: None, make_worlds_repo: Callable[..., Path]) -> None:
    repo = make_worlds_repo()
    (repo / "worlds" / "family-survival").mkdir(parents=True)
    (repo / "worlds" / "family-survival" / "world.yaml").write_text("schema_version: 1\nid: family-survival\nedition: java\n")
    create(repo, "family-survival", "family-survival", "1.21.1", "3G", "fabric", "0.16.14")
    folder, blueprint = find(repo, "family-survival")
    added = mods.add_mod(blueprint, FakePackwiz(folder / "pack"), "big-structures")
    assert [(m["key"], m["side"], m["reason"]) for m in added.mods] == [
        ("big-structures", "both", "requested"), ("worldgen-lib", "both", "required by big-structures"),
    ]
    assert {m.slug: m.side for m in installed(folder / "pack")}["worldgen-lib"] == "both"


def test_import_puts_the_library_on_both_sides(
    worldgen: None, monkeypatch: pytest.MonkeyPatch, make_worlds_repo: Callable[..., Path], old_server: Path,  # noqa: F811
) -> None:
    for jar in (old_server / "mods").iterdir():
        jar.unlink()
    jars = {"big-structures.jar": VERSIONS["ST"][0], "worldgen-lib.jar": VERSIONS["WL"][0]}
    for name in jars:
        (old_server / "mods" / name).write_bytes(name.encode())
    by_sha = {hashlib.sha1(name.encode()).hexdigest(): v for name, v in jars.items()}
    monkeypatch.setattr(modrinth, "post", lambda path, body: {h: by_sha[h] for h in body["hashes"] if h in by_sha})
    done = importing.import_server(make_worlds_repo(), "family-survival", old_server, old_server.parent, dry_run=True)
    assert [(m["key"], m["side"]) for m in done.mods] == [("big-structures", "both"), ("worldgen-lib", "both")]
