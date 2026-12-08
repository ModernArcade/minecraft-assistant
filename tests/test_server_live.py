"""Server management against the real packwiz and Modrinth. Runs only when enabled."""

from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import Path

import pytest

from minecraft_assistant import tools
from minecraft_assistant.server import mods
from minecraft_assistant.server.blueprint import check_servers, find
from minecraft_assistant.server.create import create
from minecraft_assistant.server.pack import Packwiz, installed

live = pytest.mark.skipif(
    os.environ.get("MINECRAFT_ASSISTANT_LIVE_TESTS") != "1", reason="set MINECRAFT_ASSISTANT_LIVE_TESTS=1"
)


@live
def test_live_pack_with_real_packwiz_and_modrinth(make_worlds_repo: Callable[..., Path]) -> None:
    repo = make_worlds_repo()
    world = repo / "worlds" / "family-survival"
    world.mkdir(parents=True)
    (world / "world.yaml").write_text("schema_version: 1\nid: family-survival\nedition: java\n")
    create(repo, "family-survival", "family-survival", "1.21.1", "3G", "fabric", "0.16.14")
    folder, blueprint = find(repo, "family-survival")
    packwiz = Packwiz(folder / "pack", tools.ensure_packwiz())
    added = mods.add_mod(blueprint, packwiz, "modmenu")
    assert [m["project"] for m in added.added][:2] == ["modmenu", "fabric-api"]
    assert {m.slug: m.side for m in installed(packwiz.pack)}["modmenu"] == "client"
    with pytest.raises(mods.StillNeeded):
        mods.remove_mod(blueprint, packwiz, "fabric-api")
    assert mods.remove_mod(blueprint, packwiz, "modmenu")["project"] == "modmenu"
    assert check_servers(repo).messages == []
