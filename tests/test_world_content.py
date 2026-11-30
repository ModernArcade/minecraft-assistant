from __future__ import annotations

import gzip
from pathlib import Path

from pynbt import TAG_Compound, TAG_Int, TAG_List, TAG_String
from worldgen import make_java_world, nbt_bytes

from minecraft_assistant.world import content


def with_packs(root: Path, enabled: list[str]) -> Path:
    world = make_java_world(root)
    level = nbt_bytes({"Data": TAG_Compound({
        "DataVersion": TAG_Int(3955),
        "DataPacks": TAG_Compound({"Enabled": TAG_List(TAG_String, enabled), "Disabled": TAG_List(TAG_String, [])}),
    })})
    (world / "level.dat").write_bytes(gzip.compress(level))
    return world


def test_vanilla_world_has_no_mod_packs(tmp_path: Path) -> None:
    assert content.mod_packs(with_packs(tmp_path / "a", ["vanilla"])) == []


def test_fabric_and_worldedit_leave_only_fabric_packs(tmp_path: Path) -> None:
    # Observed live on 2026-11-30: Fabric + WorldEdit adds exactly these.
    assert content.mod_packs(with_packs(tmp_path / "b", ["vanilla", "fabric", "fabric-convention-tags-v2"])) == []


def test_content_mods_are_reported(tmp_path: Path) -> None:
    # Observed live on 2026-11-30: Biomes O' Plenty adds these two.
    world = with_packs(tmp_path / "c", ["vanilla", "fabric", "biomesoplenty", "fabric-convention-tags-v2", "terrablender"])
    assert content.mod_packs(world) == ["biomesoplenty", "terrablender"]


def test_neoforge_mods_and_user_packs(tmp_path: Path) -> None:
    world = with_packs(tmp_path / "d", ["vanilla", "mod:neoforge", "mod:create", "file/our-welcome"])
    assert content.mod_packs(world) == ["mod:neoforge", "mod:create"]


def test_unknown_names_are_reported_unless_allowed(tmp_path: Path) -> None:
    world = with_packs(tmp_path / "e", ["vanilla", "some_new_feature"])
    assert content.mod_packs(world) == ["some_new_feature"]
    assert content.mod_packs(world, allowed={"some_new_feature"}) == []
