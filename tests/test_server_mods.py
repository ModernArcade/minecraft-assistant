from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from minecraft_assistant import modrinth
from minecraft_assistant.cli import run
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, EXIT_FAILED, EXIT_OK
from minecraft_assistant.server import create as create_module
from minecraft_assistant.server import mods
from minecraft_assistant.server.blueprint import Blueprint, check_servers, find
from minecraft_assistant.server.create import InvalidServerRequest, ServerExists, create
from minecraft_assistant.server.pack import Packwiz, installed, set_side

PROJECTS = {
    "MM": {"id": "MM", "slug": "modmenu", "title": "Mod Menu", "client_side": "required", "server_side": "unsupported"},
    "FA": {"id": "FA", "slug": "fabric-api", "title": "Fabric API", "client_side": "required", "server_side": "required"},
    "PH": {"id": "PH", "slug": "placeholder-api", "title": "Placeholder API", "client_side": "optional", "server_side": "optional"},
    "CH": {"id": "CH", "slug": "chunky", "title": "Chunky", "client_side": "optional", "server_side": "required"},
    "SO": {"id": "SO", "slug": "sodium", "title": "Sodium", "client_side": "required", "server_side": "unsupported"},
}


def version(vid: str, project: str, number: str, deps: list[tuple[str | None, str | None]] = ()) -> dict[str, Any]:  # type: ignore[assignment]
    return {
        "id": vid, "project_id": project, "version_number": number, "version_type": "release",
        "date_published": "2026-11-01T00:00:00Z",
        "dependencies": [{"project_id": p, "version_id": v, "dependency_type": "required"} for p, v in deps],
    }


VERSIONS = {
    "MM": [version("mm2", "MM", "11.0.5", [("FA", None), ("PH", None)])],
    "FA": [version("fa2", "FA", "0.116.19"), version("fa1", "FA", "0.116.0")],
    "PH": [version("ph1", "PH", "2.4.2")],
    "CH": [version("ch1", "CH", "1.4.23")],
    "SO": [version("so1", "SO", "0.8.14")],
}


def fake_get(path: str, params: dict[str, str] | None = None) -> Any:
    if path == "/versions":
        wanted = json.loads((params or {})["ids"])
        return [v for vs in VERSIONS.values() for v in vs if v["id"] in wanted]
    parts = path.strip("/").split("/")
    project = next((p for p in PROJECTS.values() if parts[1] in (p["id"], p["slug"])), None)
    if project is None:
        raise modrinth.ProjectNotFound(path)
    if len(parts) == 2:
        return project
    return VERSIONS.get(project["id"], [])


class FakePackwiz(Packwiz):
    """Writes the files packwiz would, without running it."""

    calls: list[tuple[str, ...]] = []

    def run(self, *args: str) -> str:
        FakePackwiz.calls.append(args)
        return ""

    def init(self, name: str, minecraft: str, loader: str, loader_version: str | None) -> str:
        self.pack.mkdir(parents=True)
        chosen = loader_version or "0.20.1"
        (self.pack / "pack.toml").write_text(
            f'name = "{name}"\n\n[versions]\n{loader} = "{chosen}"\nminecraft = "{minecraft}"\n', encoding="utf-8"
        )
        (self.pack / "index.toml").write_text('hash-format = "sha256"\n', encoding="utf-8")
        return chosen

    def add_modrinth(self, project_id: str, version_id: str) -> None:
        project = PROJECTS[project_id]
        (self.pack / "mods").mkdir(exist_ok=True)
        (self.pack / "mods" / f"{project['slug']}.pw.toml").write_text(
            f'name = "{project["title"]}"\nfilename = "{project["slug"]}.jar"\nside = "both"\n\n'
            f'[download]\nurl = "https://cdn.example.com/{version_id}.jar"\n\n'
            f'[update]\n[update.modrinth]\nmod-id = "{project_id}"\nversion = "{version_id}"\n',
            encoding="utf-8",
        )
        FakePackwiz.calls.append(("add", project_id, version_id))

    def remove(self, slug: str) -> None:
        (self.pack / "mods" / f"{slug}.pw.toml").unlink()
        FakePackwiz.calls.append(("remove", slug))


@pytest.fixture(autouse=True)
def offline(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(modrinth, "get", fake_get)
    monkeypatch.setattr(create_module, "Packwiz", FakePackwiz)
    monkeypatch.setattr("minecraft_assistant.cli.server.Packwiz", FakePackwiz)
    FakePackwiz.calls = []


@pytest.fixture
def repo(make_worlds_repo: Callable[..., Path]) -> Path:
    root = make_worlds_repo()
    world = root / "worlds" / "family-survival"
    world.mkdir(parents=True)
    (world / "world.yaml").write_text("schema_version: 1\nid: family-survival\nedition: java\n", encoding="utf-8")
    return root


def modded(repo: Path) -> tuple[Blueprint, FakePackwiz]:
    create(repo, "family-survival", "family-survival", "1.21.1", "3G", "fabric", "0.16.14")
    folder, blueprint = find(repo, "family-survival")
    return blueprint, FakePackwiz(folder / "pack")


def sides(pack: Path) -> dict[str, str]:
    return {m.slug: m.side for m in installed(pack)}


def test_create_writes_a_valid_vanilla_blueprint(repo: Path) -> None:
    made = create(repo, "family-survival", "family-survival", "1.21.1", "3G")
    assert made.written == ["blueprint.yaml"]
    assert FakePackwiz.calls == []
    folder, blueprint = find(repo, "family-survival")
    assert (blueprint.minecraft.mod_loader, blueprint.pack) == (None, None)
    assert blueprint.expects.memory == "3G"
    assert check_servers(repo).messages == []


def test_create_pins_the_mod_loader_the_pack_resolved(repo: Path) -> None:
    made = create(repo, "family-survival", "family-survival", "1.21.1", "3G", "fabric")
    assert made.written == ["blueprint.yaml", "pack/pack.toml", "pack/index.toml"]
    _, blueprint = find(repo, "family-survival")
    assert blueprint.minecraft.mod_loader is not None
    assert blueprint.minecraft.mod_loader.version == "0.20.1"
    assert check_servers(repo).messages == []


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (("Family", "family-survival", "1.21.1", "3G"), "Family isn't a valid id"),
        (("family-survival", "family-survival", "1.21.1", "3"), "3 isn't a memory size"),
        (("family-survival", "creative-build", "1.21.1", "3G"), "there's no world profile named creative-build"),
        (("family-survival", "family-survival", "1.21.1", "3G", None, "0.16.14"), "--mod-loader-version needs --mod-loader"),
    ],
)
def test_create_refuses_a_bad_request(repo: Path, args: tuple[Any, ...], message: str) -> None:
    with pytest.raises(InvalidServerRequest, match=message):
        create(repo, *args)
    assert not (repo / "servers").exists()


def test_create_never_overwrites(repo: Path) -> None:
    create(repo, "family-survival", "family-survival", "1.21.1", "3G")
    with pytest.raises(ServerExists):
        create(repo, "family-survival", "family-survival", "1.21.4", "4G")


def test_a_failed_pack_leaves_no_half_made_server(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(self: FakePackwiz, *args: Any) -> str:
        self.pack.mkdir(parents=True)
        raise RuntimeError("no network")

    monkeypatch.setattr(FakePackwiz, "init", broken)
    with pytest.raises(RuntimeError):
        create(repo, "family-survival", "family-survival", "1.21.1", "3G", "fabric")
    assert not (repo / "servers" / "family-survival").exists()


def test_create_with_a_new_world_records_its_profile(repo: Path, tmp_path: Path) -> None:
    storage = tmp_path / "storage"
    made = create(repo, "creative-build", "creative-build", "1.21.1", "2G", new_world=True, storage=storage)
    assert made.written == ["blueprint.yaml", "../../worlds/creative-build/world.yaml"]
    assert (repo / "worlds" / "creative-build" / "world.yaml").read_text() == (
        "schema_version: 1\nid: creative-build\nedition: java\nlocation: creative-build\nprotected_regions: []\n"
    )
    _, blueprint = find(repo, "creative-build")
    assert blueprint.settings == {}, "random seed, normal world: nothing set"
    assert not (storage / "creative-build").exists(), "the server makes the world on its first deploy"
    assert check_servers(repo).messages == []


def test_a_chosen_seed_goes_in_the_settings(repo: Path, tmp_path: Path) -> None:
    create(repo, "creative-build", "creative-build", "1.21.1", "2G", new_world=True, seed="-4172144997902289642",
           storage=tmp_path)
    folder, blueprint = find(repo, "creative-build")
    assert blueprint.settings == {"level-seed": "-4172144997902289642"}
    assert 'level-seed: "-4172144997902289642"' in (folder / "blueprint.yaml").read_text()


@pytest.mark.parametrize(
    ("world", "seed", "storage", "message"),
    [
        ("family-survival", None, True, "a world profile named family-survival already exists: leave out --new-world"),
        ("creative-build", None, False, "no storage folder is set"),
        ("creative-build", None, "full", "already exists and isn't empty: record that world with world add"),
    ],
)
def test_a_new_world_is_never_one_that_exists(
    repo: Path, tmp_path: Path, world: str, seed: str | None, storage: bool | str, message: str
) -> None:
    root = tmp_path / "storage"
    if storage == "full":
        (root / world / "region").mkdir(parents=True)
    with pytest.raises(InvalidServerRequest, match=message):
        create(repo, "creative-build", world, "1.21.1", "2G", new_world=True, seed=seed, storage=root if storage else None)
    assert not (repo / "servers").exists() and not (repo / "worlds" / "creative-build").exists()


def test_a_seed_needs_a_new_world(repo: Path) -> None:
    with pytest.raises(InvalidServerRequest, match="--seed needs --new-world: an existing world keeps its own seed"):
        create(repo, "family-survival", "family-survival", "1.21.1", "3G", seed="1")


def test_a_failed_pack_leaves_no_world_profile(repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(FakePackwiz, "init", lambda self, *a: (_ for _ in ()).throw(RuntimeError("no network")))
    with pytest.raises(RuntimeError):
        create(repo, "creative-build", "creative-build", "1.21.1", "2G", "fabric", new_world=True, storage=tmp_path)
    assert not (repo / "worlds" / "creative-build").exists()


def test_cli_create_with_a_new_world(capsys: pytest.CaptureFixture[str], repo: Path, tmp_path: Path) -> None:
    (tmp_path / "no-config.yaml").write_text(f"storage: {tmp_path / 'storage'}\n")
    code, out, err = invoke(
        capsys, "server", "create", "creative-build", "--world", "creative-build", "--new-world", "--seed", "8675309",
        "--minecraft", "1.21.1", "--memory", "2G", "--worlds", str(repo),
    )
    assert (code, out) == (EXIT_OK, "")
    assert err.splitlines() == [
        "Server creative-build created",
        f"  folder   {repo / 'servers' / 'creative-build'}",
        "  written  blueprint.yaml, ../../worlds/creative-build/world.yaml",
        "  The world creative-build is made on the first deploy: a normal world, with seed 8675309.",
        "  Nothing is running yet; deploying it starts it.",
    ]


def test_adding_brings_required_mods_and_decides_sides(repo: Path) -> None:
    blueprint, packwiz = modded(repo)
    result = mods.add_mod(blueprint, packwiz, "modmenu")
    assert [(m["project"], m["side"], m["reason"]) for m in result.added] == [
        ("modmenu", "client", "requested"),
        ("fabric-api", "both", "required by modmenu"),
        ("placeholder-api", "both", "required by modmenu"),
    ]
    assert sides(packwiz.pack) == {"modmenu": "client", "fabric-api": "both", "placeholder-api": "both"}
    assert [c for c in FakePackwiz.calls if c[0] == "add"][-1] == ("add", "MM", "mm2")


def test_the_pack_versions_come_from_the_blueprint(repo: Path) -> None:
    blueprint, packwiz = modded(repo)
    (packwiz.pack / "pack.toml").write_text(
        'name = "x"\n\n[versions]\nfabric = "0.1"\nminecraft = "1.20"\n', encoding="utf-8"
    )
    mods.add_mod(blueprint, packwiz, "chunky")
    assert '[versions]\nfabric = "0.16.14"\nminecraft = "1.21.1"\n' in (packwiz.pack / "pack.toml").read_text()


def test_a_chosen_side_wins(repo: Path) -> None:
    blueprint, packwiz = modded(repo)
    mods.add_mod(blueprint, packwiz, "chunky", side="server")
    assert sides(packwiz.pack) == {"chunky": "server"}


def test_adding_a_mod_already_present_changes_nothing(repo: Path) -> None:
    blueprint, packwiz = modded(repo)
    packwiz.add_modrinth("FA", "fa1")
    FakePackwiz.calls = []
    result = mods.add_mod(blueprint, packwiz, "fabric-api")
    assert result.added == []
    assert result.already_present == [
        {"project": "fabric-api", "name": "Fabric API", "version": "0.116.0", "newer_available": "0.116.19"}
    ]
    assert FakePackwiz.calls == []


def test_a_dependency_needing_another_version_refuses_unless_allowed(repo: Path) -> None:
    VERSIONS["CH"] = [version("ch2", "CH", "1.5.0", [("FA", "fa2")])]
    try:
        blueprint, packwiz = modded(repo)
        packwiz.add_modrinth("FA", "fa1")
        with pytest.raises(mods.DependencyNeedsUpdate, match="chunky needs Fabric API 0.116.19; the pack has 0.116.0"):
            mods.add_mod(blueprint, packwiz, "chunky")
        assert sides(packwiz.pack) == {"fabric-api": "both"}
        result = mods.add_mod(blueprint, packwiz, "chunky", update_dependencies=True)
        assert [(m["project"], m["version"], m["reason"]) for m in result.added] == [
            ("chunky", "1.5.0", "requested"),
            ("fabric-api", "0.116.19", "required by chunky, updated"),
        ]
    finally:
        VERSIONS["CH"] = [version("ch1", "CH", "1.4.23")]


def test_no_release_for_this_server_is_refused(repo: Path) -> None:
    VERSIONS["CH"] = []
    try:
        blueprint, packwiz = modded(repo)
        with pytest.raises(modrinth.NoCompatibleVersion):
            mods.add_mod(blueprint, packwiz, "chunky")
    finally:
        VERSIONS["CH"] = [version("ch1", "CH", "1.4.23")]


def test_a_mod_still_needed_is_not_removed(repo: Path) -> None:
    blueprint, packwiz = modded(repo)
    mods.add_mod(blueprint, packwiz, "modmenu")
    with pytest.raises(mods.StillNeeded) as raised:
        mods.remove_mod(blueprint, packwiz, "fabric-api")
    assert raised.value.needed_by == ["Mod Menu"]
    assert "fabric-api" in sides(packwiz.pack)
    assert mods.remove_mod(blueprint, packwiz, "modmenu") == {"project": "modmenu", "name": "Mod Menu", "version": "11.0.5"}
    assert sorted(sides(packwiz.pack)) == ["fabric-api", "placeholder-api"]


def test_a_vanilla_server_has_no_mods(repo: Path) -> None:
    create(repo, "family-survival", "family-survival", "1.21.1", "3G")
    folder, blueprint = find(repo, "family-survival")
    with pytest.raises(mods.VanillaServer):
        mods.add_mod(blueprint, FakePackwiz(folder / "pack"), "chunky")


def invoke(capsys: pytest.CaptureFixture[str], *args: str) -> tuple[int, str, str]:
    code = run(list(args))
    out, err = capsys.readouterr()
    return code, out, err


def test_cli_create_reports_on_stderr(capsys: pytest.CaptureFixture[str], repo: Path) -> None:
    code, out, err = invoke(
        capsys, "server", "create", "family-survival", "--world", "family-survival", "--minecraft", "1.21.1",
        "--memory", "3G", "--worlds", str(repo),
    )
    assert (code, out) == (EXIT_OK, "")
    assert err.splitlines() == [
        "Server family-survival created",
        f"  folder   {repo / 'servers' / 'family-survival'}",
        "  written  blueprint.yaml",
        "  Nothing is running yet; deploying it starts it.",
    ]


def test_cli_create_json(capsys: pytest.CaptureFixture[str], repo: Path) -> None:
    code, out, err = invoke(
        capsys, "server", "create", "family-survival", "--world", "family-survival", "--minecraft", "1.21.1",
        "--memory", "3G", "--mod-loader", "fabric", "--worlds", str(repo), "--json",
    )
    assert (code, err) == (EXIT_OK, "")
    assert json.loads(out) == {
        "server": "family-survival",
        "folder": str(repo / "servers" / "family-survival"),
        "written": ["blueprint.yaml", "pack/pack.toml", "pack/index.toml"],
    }


def test_cli_create_refuses_an_existing_server(capsys: pytest.CaptureFixture[str], repo: Path) -> None:
    args = ("server", "create", "family-survival", "--world", "family-survival", "--minecraft", "1.21.1",
            "--memory", "3G", "--worlds", str(repo))
    invoke(capsys, *args)
    code, out, err = invoke(capsys, *args)
    assert (code, out) == (EXIT_CANNOT_RUN, "")
    assert err.splitlines() == [
        "That server already exists",
        f"  {repo / 'servers' / 'family-survival'}",
        "Servers are never overwritten. Choose another id.",
    ]


@pytest.mark.parametrize(
    ("project", "lines"),
    [
        ("sodium", ["added Sodium 0.8.14 (client, requested)",
                    "Only players need these: deploying records them without restarting the server."]),
        ("chunky", ["added Chunky 1.4.23 (both, requested)", "The server changes when it's deployed."]),
    ],
)
def test_cli_add_mod_says_whether_the_server_changes(
    capsys: pytest.CaptureFixture[str], repo: Path, project: str, lines: list[str]
) -> None:
    modded(repo)
    code, out, err = invoke(capsys, "server", "add-mod", "family-survival", project, "--worlds", str(repo))
    assert (code, out) == (EXIT_OK, "")
    assert err.splitlines() == ["Mods added", *[f"  {line}" for line in lines]]


def test_cli_add_mod_json(capsys: pytest.CaptureFixture[str], repo: Path) -> None:
    modded(repo)
    code, out, err = invoke(capsys, "server", "add-mod", "family-survival", "chunky", "--worlds", str(repo), "--json")
    assert (code, err) == (EXIT_OK, "")
    assert json.loads(out) == {
        "server": "family-survival",
        "added": [{"project": "chunky", "name": "Chunky", "version": "1.4.23", "side": "both",
                   "source": "modrinth", "reason": "requested"}],
        "already_present": [],
    }


def test_cli_add_mod_names_the_flag_for_updating(capsys: pytest.CaptureFixture[str], repo: Path) -> None:
    VERSIONS["CH"] = [version("ch2", "CH", "1.5.0", [("FA", "fa2")])]
    try:
        _, packwiz = modded(repo)
        packwiz.add_modrinth("FA", "fa1")
        code, out, err = invoke(capsys, "server", "add-mod", "family-survival", "chunky", "--worlds", str(repo))
    finally:
        VERSIONS["CH"] = [version("ch1", "CH", "1.4.23")]
    assert (code, out) == (EXIT_CANNOT_RUN, "")
    lines = err.splitlines()
    assert lines[:4] == [
        "A mod already in the pack would need updating",
        "  chunky needs Fabric API 0.116.19; the pack has 0.116.0",
        "  updating a mod can change what's built with it",
        "To update it as well, run:",
    ]
    assert lines[4:] == [f"  {lines[4].strip()}"]
    assert lines[4].endswith("server add-mod family-survival chunky --update-dependencies")


def test_cli_remove_mod_still_needed(capsys: pytest.CaptureFixture[str], repo: Path) -> None:
    blueprint, packwiz = modded(repo)
    mods.add_mod(blueprint, packwiz, "modmenu")
    code, out, err = invoke(capsys, "server", "remove-mod", "family-survival", "fabric-api", "--worlds", str(repo))
    assert (code, out) == (EXIT_FAILED, "")
    assert err.splitlines() == ["Not removed: other mods need it", "  Fabric API is needed by Mod Menu"]
    code, out, err = invoke(
        capsys, "server", "remove-mod", "family-survival", "fabric-api", "--worlds", str(repo), "--json"
    )
    assert (code, err) == (EXIT_FAILED, "")
    assert json.loads(out) == {"server": "family-survival", "removed": [], "still_needed_by": ["Mod Menu"]}


def test_cli_refuses_mods_on_a_vanilla_server(capsys: pytest.CaptureFixture[str], repo: Path) -> None:
    create(repo, "family-survival", "family-survival", "1.21.1", "3G")
    code, out, err = invoke(capsys, "server", "add-mod", "family-survival", "chunky", "--worlds", str(repo))
    assert (code, out) == (EXIT_CANNOT_RUN, "")
    assert err.splitlines() == [
        "A vanilla server has no mods",
        "  family-survival has no mod loader or pack",
        "Mods need a mod loader. Create a modded server with --mod-loader.",
    ]


def test_cli_unknown_server(capsys: pytest.CaptureFixture[str], repo: Path) -> None:
    code, out, err = invoke(capsys, "server", "add-mod", "creative-build", "chunky", "--worlds", str(repo))
    assert (code, out) == (EXIT_CANNOT_RUN, "")
    assert err.splitlines() == ["No such server", f"  no blueprint in {repo / 'servers'} has the id creative-build"]


def incompatible(vid: str, project: str, number: str, against: list[tuple[str, str | None]], published: str = "2026-11-01T00:00:00Z") -> dict[str, Any]:
    entry = version(vid, project, number)
    entry["date_published"] = published
    entry["dependencies"] = [{"project_id": p, "version_id": v, "dependency_type": "incompatible"} for p, v in against]
    return entry


def test_the_newest_release_is_chosen_by_date_not_order(repo: Path) -> None:
    VERSIONS["CH"] = [
        incompatible("ch1", "CH", "1.4.23", [], "2026-01-01T00:00:00Z"),
        incompatible("ch3", "CH", "1.6.0", [], "2026-11-20T00:00:00Z"),
        incompatible("ch2", "CH", "1.5.0", [], "2026-06-01T00:00:00Z"),
    ]
    try:
        blueprint, packwiz = modded(repo)
        assert mods.add_mod(blueprint, packwiz, "chunky").added[0]["version"] == "1.6.0"
    finally:
        VERSIONS["CH"] = [version("ch1", "CH", "1.4.23")]


def test_a_new_mod_incompatible_with_one_in_the_pack_is_refused(repo: Path) -> None:
    VERSIONS["CH"] = [incompatible("ch1", "CH", "1.4.23", [("PH", None)])]
    try:
        blueprint, packwiz = modded(repo)
        packwiz.add_modrinth("PH", "ph1")
        with pytest.raises(mods.Incompatible, match="Chunky can't be used with Placeholder API"):
            mods.add_mod(blueprint, packwiz, "chunky")
        assert sorted(sides(packwiz.pack)) == ["placeholder-api"]
    finally:
        VERSIONS["CH"] = [version("ch1", "CH", "1.4.23")]


def test_a_mod_in_the_pack_that_rules_out_the_new_one_is_respected(repo: Path) -> None:
    VERSIONS["PH"] = [incompatible("ph1", "PH", "2.4.2", [("CH", None)])]
    try:
        blueprint, packwiz = modded(repo)
        packwiz.add_modrinth("PH", "ph1")
        with pytest.raises(mods.Incompatible, match="Chunky can't be used with Placeholder API"):
            mods.add_mod(blueprint, packwiz, "chunky")
    finally:
        VERSIONS["PH"] = [version("ph1", "PH", "2.4.2")]


def test_an_incompatibility_with_another_version_does_not_apply(repo: Path) -> None:
    VERSIONS["CH"] = [incompatible("ch1", "CH", "1.4.23", [("PH", "ph0")])]
    try:
        blueprint, packwiz = modded(repo)
        packwiz.add_modrinth("PH", "ph1")
        assert mods.add_mod(blueprint, packwiz, "chunky").added[0]["project"] == "chunky"
    finally:
        VERSIONS["CH"] = [version("ch1", "CH", "1.4.23")]


def test_cli_refuses_incompatible_mods(capsys: pytest.CaptureFixture[str], repo: Path) -> None:
    VERSIONS["CH"] = [incompatible("ch1", "CH", "1.4.23", [("PH", None)])]
    try:
        _, packwiz = modded(repo)
        packwiz.add_modrinth("PH", "ph1")
        code, out, err = invoke(capsys, "server", "add-mod", "family-survival", "chunky", "--worlds", str(repo))
    finally:
        VERSIONS["CH"] = [version("ch1", "CH", "1.4.23")]
    assert (code, out) == (EXIT_CANNOT_RUN, "")
    assert err.splitlines() == ["Mods that can't be used together", "  Chunky can't be used with Placeholder API, says Modrinth"]


def dated(vid: str, number: str, published: str, deps: list[tuple[str | None, str | None]] = ()) -> dict[str, Any]:  # type: ignore[assignment]
    entry = version(vid, "CH", number, deps)
    entry["date_published"] = published
    return entry


@pytest.fixture
def chunky_versions() -> Any:
    VERSIONS["CH"] = [dated("ch1", "1.4.23", "2026-01-01T00:00:00Z"), dated("ch2", "1.5.0", "2026-06-01T00:00:00Z")]
    yield VERSIONS["CH"]
    VERSIONS["CH"] = [version("ch1", "CH", "1.4.23")]


def with_old_chunky(repo: Path) -> tuple[Blueprint, FakePackwiz]:
    blueprint, packwiz = modded(repo)
    packwiz.add_modrinth("CH", "ch1")
    set_side(next(m for m in installed(packwiz.pack) if m.slug == "chunky"), "server")
    return blueprint, packwiz


def test_update_takes_the_newest_release_and_keeps_the_side(repo: Path, chunky_versions: Any) -> None:
    blueprint, packwiz = with_old_chunky(repo)
    result = mods.update_mod(blueprint, packwiz, "chunky")
    assert result.updated == [{"project": "chunky", "name": "Chunky", "from": "1.4.23", "to": "1.5.0",
                               "side": "server", "reason": "requested"}]
    assert result.added == [] and result.up_to_date == []
    chunky = next(m for m in installed(packwiz.pack) if m.slug == "chunky")
    assert (chunky.version_id, chunky.side) == ("ch2", "server")


def test_update_to_a_chosen_older_release(repo: Path, chunky_versions: Any) -> None:
    blueprint, packwiz = with_old_chunky(repo)
    mods.update_mod(blueprint, packwiz, "chunky")
    result = mods.update_mod(blueprint, packwiz, "chunky", version="1.4.23")
    assert [(m["from"], m["to"]) for m in result.updated] == [("1.5.0", "1.4.23")]
    with pytest.raises(modrinth.NoCompatibleVersion):
        mods.update_mod(blueprint, packwiz, "chunky", version="9.9.9")


def test_a_mod_on_the_newest_release_is_left_alone(repo: Path) -> None:
    blueprint, packwiz = modded(repo)
    packwiz.add_modrinth("CH", "ch1")
    FakePackwiz.calls = []
    result = mods.update_mod(blueprint, packwiz, "chunky")
    assert result.up_to_date == [{"project": "chunky", "name": "Chunky", "version": "1.4.23"}]
    assert result.updated == [] and FakePackwiz.calls == []


def test_update_refuses_a_mod_not_in_the_pack(repo: Path) -> None:
    blueprint, packwiz = modded(repo)
    with pytest.raises(mods.ModNotInPack):
        mods.update_mod(blueprint, packwiz, "chunky")


def test_update_follows_dependencies(repo: Path, chunky_versions: Any) -> None:
    chunky_versions[1]["dependencies"] = [
        {"project_id": "FA", "version_id": "fa2", "dependency_type": "required"},
        {"project_id": "PH", "version_id": None, "dependency_type": "required"},
    ]
    blueprint, packwiz = with_old_chunky(repo)
    packwiz.add_modrinth("FA", "fa1")
    with pytest.raises(mods.DependencyNeedsUpdate, match="chunky needs Fabric API 0.116.19; the pack has 0.116.0"):
        mods.update_mod(blueprint, packwiz, "chunky")
    assert next(m for m in installed(packwiz.pack) if m.slug == "chunky").version_id == "ch1", "nothing changed"
    result = mods.update_mod(blueprint, packwiz, "chunky", update_dependencies=True)
    assert [(m["project"], m["from"], m["to"], m["reason"]) for m in result.updated] == [
        ("chunky", "1.4.23", "1.5.0", "requested"),
        ("fabric-api", "0.116.0", "0.116.19", "required by chunky"),
    ]
    assert [(m["project"], m["reason"]) for m in result.added] == [("placeholder-api", "required by chunky")]


def test_cli_update_mod(capsys: pytest.CaptureFixture[str], repo: Path, chunky_versions: Any) -> None:
    with_old_chunky(repo)
    code, out, err = invoke(capsys, "server", "update-mod", "family-survival", "chunky", "--worlds", str(repo))
    assert (code, out) == (EXIT_OK, "")
    assert err.splitlines() == [
        "Mod updated",
        "  updated Chunky 1.4.23 -> 1.5.0 (server, requested)",
        "  The server changes when it's deployed, after a world snapshot; server rollback undoes it.",
    ]
    code, out, err = invoke(capsys, "server", "update-mod", "family-survival", "chunky", "--worlds", str(repo), "--json")
    assert (code, err) == (EXIT_OK, "")
    assert json.loads(out) == {
        "server": "family-survival", "updated": [], "added": [],
        "up_to_date": [{"project": "chunky", "name": "Chunky", "version": "1.5.0"}],
    }
    code, out, err = invoke(capsys, "server", "update-mod", "family-survival", "chunky", "--worlds", str(repo))
    assert err.splitlines() == ["Already up to date", "  Chunky 1.5.0 is the newest release for this server"]


def test_cli_update_mod_not_in_the_pack(capsys: pytest.CaptureFixture[str], repo: Path) -> None:
    modded(repo)
    code, out, err = invoke(capsys, "server", "update-mod", "family-survival", "chunky", "--worlds", str(repo))
    assert (code, out) == (EXIT_CANNOT_RUN, "")
    assert err.splitlines() == [
        "That mod isn't in the pack", "  chunky", "To add it, run:",
        "  minecraft-assistant server add-mod family-survival chunky",
    ]


def test_update_refuses_a_release_incompatible_with_the_pack(repo: Path, chunky_versions: Any) -> None:
    chunky_versions[1]["dependencies"] = [{"project_id": "MM", "version_id": None, "dependency_type": "incompatible"}]
    blueprint, packwiz = with_old_chunky(repo)
    packwiz.add_modrinth("MM", "mm2")
    with pytest.raises(mods.Incompatible):
        mods.update_mod(blueprint, packwiz, "chunky")
    assert next(m for m in installed(packwiz.pack) if m.slug == "chunky").version_id == "ch1"
