from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

from minecraft_assistant.server.blueprint import check_servers

VANILLA = """\
schema_version: 1
id: family-survival
name: Family Survival
minecraft:
  edition: java
  version: "1.21.1"
settings:
  difficulty: normal
  view-distance: 10
world: family-survival
expects:
  memory: 3G
  ports:
    - port: 25565
      protocol: tcp
      label: game
"""

MODDED = VANILLA.replace(
    'version: "1.21.1"\n',
    'version: "1.21.1"\n  mod_loader:\n    type: fabric\n    version: "0.16.14"\n',
) + "pack: pack/\n"

INSTANCE = """\
schema_version: 1
driver: localhost
driver_settings:
  machine: family-pc
test_run_mode: ask
test_run_location: localhost
"""


@pytest.fixture
def repo(make_worlds_repo: Callable[..., Path]) -> Path:
    root = make_worlds_repo()
    world = root / "worlds" / "family-survival"
    world.mkdir(parents=True)
    (world / "world.yaml").write_text("schema_version: 1\nid: family-survival\nedition: java\n", encoding="utf-8")
    return root


def server(repo: Path, blueprint: str, folder: str = "family-survival", instance: str | None = None) -> Path:
    path = repo / "servers" / folder
    path.mkdir(parents=True)
    (path / "blueprint.yaml").write_text(blueprint, encoding="utf-8")
    if instance is not None:
        (path / "instance.yaml").write_text(instance, encoding="utf-8")
    return path


def test_a_vanilla_server_with_an_instance_is_clean(repo: Path) -> None:
    server(repo, VANILLA, instance=INSTANCE)
    result = check_servers(repo)
    assert (result.problems, result.warnings) == ([], [])


def test_a_modded_server_needs_its_pack(repo: Path) -> None:
    folder = server(repo, MODDED)
    assert check_servers(repo).problems == [
        "servers/family-survival/blueprint.yaml: pack: pack/ has no pack.toml"
    ]
    (folder / "pack").mkdir()
    (folder / "pack" / "pack.toml").write_text('name = "Family Survival"\n', encoding="utf-8")
    assert check_servers(repo).problems == []


def test_a_repository_without_servers_is_clean(repo: Path) -> None:
    result = check_servers(repo)
    assert (result.problems, result.warnings) == ([], [])


@pytest.mark.parametrize(
    ("change", "warning"),
    [
        ("recomends:\n  memory: 4G\n", "recomends: unknown field"),
        ("expects:\n  memory: 3G\n  memroy: 4G\n  ports:\n    - {port: 25565, protocol: tcp}\n", "expects.memroy: unknown field"),
    ],
)
def test_unknown_fields_are_warnings(repo: Path, change: str, warning: str) -> None:
    blueprint = VANILLA if change.startswith("recomends") else VANILLA.split("expects:")[0]
    server(repo, blueprint + change)
    result = check_servers(repo)
    assert result.problems == []
    assert result.warnings == [f"servers/family-survival/blueprint.yaml: {warning}"]


@pytest.mark.parametrize(
    ("key", "reason"),
    [
        ("server-port", "ports go in expects.ports; exposing them is the infrastructure's job"),
        ("rcon.password", "console access is the driver's job, and passwords never go in these files"),
        ("level-name", "the world is chosen by world"),
    ],
)
def test_settings_owned_elsewhere_are_refused(repo: Path, key: str, reason: str) -> None:
    server(repo, VANILLA.replace("  view-distance: 10\n", f"  view-distance: 10\n  {key}: x\n"))
    assert check_servers(repo).problems == [
        f"servers/family-survival/blueprint.yaml: settings: {key} can't be set here: {reason}"
    ]


def test_unknown_settings_pass_through(repo: Path) -> None:
    server(repo, VANILLA.replace("  view-distance: 10\n", "  view-distanse: 10\n"))
    result = check_servers(repo)
    assert (result.problems, result.warnings) == ([], [])


def test_mod_loader_and_pack_come_together(repo: Path) -> None:
    server(repo, VANILLA + "pack: pack/\n")
    assert check_servers(repo).problems == [
        "servers/family-survival/blueprint.yaml: a modded server has both minecraft.mod_loader and pack; "
        "a vanilla server has neither",
        "servers/family-survival/blueprint.yaml: pack: pack/ has no pack.toml",
    ]


def test_the_pack_stays_inside_the_servers_folder(repo: Path) -> None:
    server(repo, MODDED.replace("pack: pack/", "pack: ../elsewhere"))
    assert check_servers(repo).problems == [
        "servers/family-survival/blueprint.yaml: pack: ../elsewhere is outside the server's folder"
    ]


def test_the_world_must_have_a_profile(repo: Path) -> None:
    server(repo, VANILLA.replace("world: family-survival", "world: creative-build"))
    assert check_servers(repo).problems == [
        "servers/family-survival/blueprint.yaml: world: no world profile named creative-build"
    ]


def test_an_unquoted_version_explains_how_to_fix_it(repo: Path) -> None:
    server(repo, VANILLA.replace('version: "1.21.1"', "version: 1.21"))
    assert check_servers(repo).problems == [
        'servers/family-survival/blueprint.yaml: minecraft.version: must be quoted text, such as "1.21.1"'
    ]


def test_a_renamed_folder_is_a_warning(repo: Path) -> None:
    server(repo, VANILLA, folder="survival")
    result = check_servers(repo)
    assert result.problems == []
    assert result.warnings == [
        "servers/survival/blueprint.yaml: the folder is survival but the id is family-survival"
    ]


def test_a_copied_server_needs_its_own_id(repo: Path) -> None:
    server(repo, VANILLA)
    server(repo, VANILLA, folder="family-survival-copy")
    result = check_servers(repo)
    assert result.problems == [
        "servers/family-survival-copy/blueprint.yaml: id family-survival is also used by "
        "servers/family-survival; give each server its own id",
        "servers/family-survival-copy/blueprint.yaml: world family-survival is also played by "
        "servers/family-survival; two servers on one world save over each other's changes, so give each its own world",
    ]


def test_an_instance_with_a_bad_choice_is_a_problem(repo: Path) -> None:
    server(repo, VANILLA, instance=INSTANCE.replace("test_run_mode: ask", "test_run_mode: sometimes"))
    [problem] = check_servers(repo).problems
    assert problem.startswith("servers/family-survival/instance.yaml: test_run_mode: ")


def test_a_newer_schema_version_is_refused(repo: Path) -> None:
    server(repo, VANILLA.replace("schema_version: 1", "schema_version: 2"))
    assert check_servers(repo).problems == [
        "servers/family-survival/blueprint.yaml: schema_version 2: this version of minecraft-assistant reads 1"
    ]
