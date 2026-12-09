"""server import: an existing server's folder, read into a blueprint, a pack and a world profile."""

from __future__ import annotations

import hashlib
import io
import json
import zipfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from ruamel.yaml import YAML

from minecraft_assistant import modrinth
from minecraft_assistant.cli import run
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, EXIT_OK
from minecraft_assistant.server import create as create_module
from minecraft_assistant.server import importing
from minecraft_assistant.server.blueprint import check_servers
from minecraft_assistant.server.pack import installed
from test_server_mods import PROJECTS, VERSIONS, FakePackwiz, fake_get, version
from worldgen import make_java_world

FABRIC_LOG = (
    "[12:00:00] [main/INFO]: Loading Minecraft 1.21.1 with Fabric Loader 0.16.14\n"
    "[12:00:02] [Server thread/INFO]: Starting minecraft server version 1.21.1\n"
)
NEOFORGE_LOG = (
    "[08Dec2026 12:09:21.404] [main/INFO] [cpw.mods.modlauncher.Launcher/MODLAUNCHER]: ModLauncher running: args "
    "[--launchTarget, forgeserver, --fml.neoForgeVersion, 21.1.244, --fml.fmlVersion, 4.0.43, --fml.mcVersion, 1.21.1, "
    "--fml.neoFormVersion, 20240808.144430]\n"
    "[08Dec2026 12:09:29.088] [Server thread/INFO]: Starting minecraft server version 1.21.1\n"
)
JARS = {"modmenu.jar": "mm2", "fabric-api.jar": "fa1", "chunky.jar": "ch1"}  # fa1: the server has an older Fabric API


def jar_bytes(name: str) -> bytes:
    return f"jar {name}".encode()


def by_file(body: dict[str, Any]) -> dict[str, Any]:
    """Modrinth's lookup by file hash, over the jars this test writes."""
    assert body["algorithm"] == "sha1"
    versions = {v["id"]: v for vs in VERSIONS.values() for v in vs}
    known = {hashlib.sha1(jar_bytes(jar)).hexdigest(): versions[vid] for jar, vid in JARS.items()}
    return {sha: known[sha] for sha in body["hashes"] if sha in known}


def fake_get_with_projects(path: str, params: dict[str, str] | None = None) -> Any:
    if path == "/projects":
        return [PROJECTS[i] for i in json.loads((params or {})["ids"])]
    return fake_get(path, params)


@pytest.fixture(autouse=True)
def offline(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(modrinth, "get", fake_get_with_projects)
    monkeypatch.setattr(modrinth, "post", lambda path, body: by_file(body) if path == "/version_files" else pytest.fail(path))
    monkeypatch.setattr(create_module, "Packwiz", FakePackwiz)
    monkeypatch.setattr(importing, "Packwiz", FakePackwiz)
    FakePackwiz.calls = []


def unknown_jar() -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as jar:
        jar.writestr("fabric.mod.json", json.dumps({"id": "customtweaks", "version": "1.0", "name": "Custom Tweaks"}))
    return out.getvalue()


@pytest.fixture
def storage(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "storage"
    root.mkdir()
    monkeypatch.setenv("MINECRAFT_STORAGE", str(root))
    return root


@pytest.fixture
def old_server(storage: Path) -> Path:
    folder = storage / "old-server"
    (folder / "logs").mkdir(parents=True)
    (folder / "logs" / "latest.log").write_text(FABRIC_LOG)
    (folder / "server.properties").write_text(
        "#Minecraft server properties\n"
        "motd=Our \\u00A7aserver\ndifficulty=hard\nview-distance=12\nlevel-name=world\nserver-port=25566\n"
        "level-seed=42\nenable-rcon=true\nrcon.password=hunter2hunter2\npvp=true\nlevel-type=minecraft\\:normal\ninitial-enabled-packs=vanilla,fabric\n"
    )
    (folder / "mods").mkdir()
    for jar in JARS:
        (folder / "mods" / jar).write_bytes(jar_bytes(jar))
    (folder / "mods" / "custom-tweaks-1.0.jar").write_bytes(unknown_jar())
    (folder / "config").mkdir()
    (folder / "config" / "chunky.json").write_text("{}")
    (folder / "user_jvm_args.txt").write_text("# memory\n-Xmx4g\n")
    make_java_world(folder / "world")
    return folder


@pytest.fixture
def repo(make_worlds_repo: Callable[..., Path]) -> Path:
    return make_worlds_repo()


def invoke(capsys: pytest.CaptureFixture[str], *args: str) -> tuple[int, str, str]:
    code = run(list(args))
    out, err = capsys.readouterr()
    return code, out, err


def test_import_reads_everything(repo: Path, storage: Path, old_server: Path) -> None:
    done = importing.import_server(repo, "family-survival", old_server, storage)
    assert (done.minecraft, done.mod_loader) == ("1.21.1", ("fabric", "0.16.14"))
    assert done.settings == {"difficulty": "hard", "motd": "Our §aserver", "view-distance": 12}, \
        "defaults, ports, RCON, the seed and level-name are left out"
    assert [(m["key"], m["to"], m["side"], m["reason"]) for m in done.mods] == [
        ("chunky", "1.4.23", "both", "found in mods/"),
        ("fabric-api", "0.116.0", "both", "found in mods/"),
        ("modmenu", "11.0.5", "client", "found in mods/"),
        ("placeholder-api", "2.4.2", "both", "required by modmenu; not in mods/"),
    ]
    assert done.unknown_jars == [{"file": "custom-tweaks-1.0.jar", "mod_id": "customtweaks"}]
    assert [m["text"] for m in done.messages] == [
        "level-seed isn't imported: the world keeps its own seed",
        "the old server uses this world too: stop it for good before deploying",
    ]

    folder = repo / "servers" / "family-survival"
    written = YAML(typ="safe").load((folder / "blueprint.yaml").read_text())
    assert written["minecraft"] == {"edition": "java", "version": "1.21.1", "mod_loader": {"type": "fabric", "version": "0.16.14"}}
    assert written["expects"] == {"memory": "4G", "ports": [{"port": 25566, "protocol": "tcp", "label": "game"}]}
    assert written["settings"] == {"difficulty": "hard", "motd": "Our §aserver", "view-distance": 12}
    assert written["world"] == "family-survival"
    assert "  ports:\n    - port: 25566\n      protocol: tcp\n" in (folder / "blueprint.yaml").read_text(), "laid out as create writes it"
    assert YAML(typ="safe").load((repo / "worlds" / "family-survival" / "world.yaml").read_text()) == {
        "schema_version": 1, "id": "family-survival", "edition": "java", "location": "old-server/world", "protected_regions": [],
    }
    assert {m.slug: m.version_id for m in installed(folder / "pack")} == {
        "chunky": "ch1", "fabric-api": "fa1", "modmenu": "mm2", "placeholder-api": "ph1",
    }, "the server's own Fabric API release, not the newest"
    adds = [c for c in FakePackwiz.calls if c[0] == "add"]
    assert adds.index(("add", "FA", "fa1")) < adds.index(("add", "MM", "mm2")), "dependencies go in first"
    assert (folder / "config" / "chunky.json").read_text() == "{}"
    assert check_servers(repo).messages == []
    assert (old_server / "server.properties").read_text().startswith("#Minecraft"), "the folder is only read"


def test_a_dry_run_writes_nothing(repo: Path, storage: Path, old_server: Path) -> None:
    done = importing.import_server(repo, "family-survival", old_server, storage, dry_run=True)
    assert done.dry_run and len(done.mods) == 4
    assert not (repo / "servers").exists() and not (repo / "worlds").exists()
    assert FakePackwiz.calls == []


def test_neoforge_comes_from_the_log_not_old_libraries(repo: Path, storage: Path, old_server: Path) -> None:
    (old_server / "logs" / "latest.log").write_text(NEOFORGE_LOG)
    for old in ("21.1.233", "21.1.244"):
        (old_server / "libraries" / "net" / "neoforged" / "neoforge" / old).mkdir(parents=True)
    assert importing.read_versions(old_server, old_server / "world") == ("1.21.1", ("neoforge", "21.1.244"))
    (old_server / "logs" / "latest.log").unlink()
    with pytest.raises(importing.CantImport, match="Can't tell which neoforge version"):
        importing.read_versions(old_server, old_server / "world")
    (old_server / "libraries" / "net" / "neoforged" / "neoforge" / "21.1.233").rmdir()
    assert importing.read_versions(old_server, old_server / "world") == ("1.21.1", ("neoforge", "21.1.244")), \
        "one version in libraries/, and Minecraft's from level.dat"


def test_an_existing_world_profile_is_used_with_world(repo: Path, storage: Path, old_server: Path) -> None:
    (repo / "worlds" / "survival").mkdir(parents=True)
    (repo / "worlds" / "survival" / "world.yaml").write_text("schema_version: 1\nid: survival\nedition: java\n")
    done = importing.import_server(repo, "family-survival", old_server, storage, world="survival")
    assert done.world_id == "survival" and not (repo / "worlds" / "family-survival").exists()
    assert not any("stop it for good" in m["text"] for m in done.messages)


def test_cli_import_json(capsys: pytest.CaptureFixture[str], repo: Path, storage: Path, old_server: Path) -> None:
    code, out, err = invoke(capsys, "server", "import", "family-survival", "--from", str(old_server),
                            "--dry-run", "--worlds", str(repo), "--json")
    assert (code, err) == (EXIT_OK, "")
    found = json.loads(out)
    assert list(found) == ["server", "dry_run", "imported_from", "minecraft", "mod_loader", "world", "mods",
                           "unknown_jars", "settings", "messages"]
    assert (found["dry_run"], found["imported_from"], found["mod_loader"]) == (
        True, str(old_server), {"type": "fabric", "version": "0.16.14"})
    assert found["world"] == {"id": "family-survival", "path": str(old_server / "world")}
    assert found["mods"][0] == {"key": "chunky", "name": "Chunky", "action": "add", "from": None, "to": "1.4.23",
                                "side": "both", "reason": "found in mods/"}
    assert found["messages"][0] == {"level": "warning", "source": "minecraft-assistant",
                                    "text": "level-seed isn't imported: the world keeps its own seed"}


def test_cli_import_report(capsys: pytest.CaptureFixture[str], repo: Path, storage: Path, old_server: Path) -> None:
    code, out, err = invoke(capsys, "server", "import", "family-survival", "--from", str(old_server), "--worlds", str(repo))
    assert (code, out) == (EXIT_OK, "")
    assert err.splitlines() == [
        "Imported family-survival",
        f"  from        {old_server}",
        "  minecraft   1.21.1",
        "  mod loader  fabric 0.16.14",
        f"  world       family-survival ({old_server / 'world'})",
        "  settings    difficulty=hard, motd=Our §aserver, view-distance=12",
        "  added Chunky 1.4.23 (both, found in mods/)",
        "  added Fabric API 0.116.0 (both, found in mods/)",
        "  added Mod Menu 11.0.5 (client, found in mods/)",
        "  added Placeholder API 2.4.2 (both, required by modmenu; not in mods/)",
        "  not on Modrinth, not imported: custom-tweaks-1.0.jar (customtweaks)",
        "  Add each from its download link after importing, such as:",
        "    minecraft-assistant server add-mod family-survival customtweaks --url <its download link>",
        "  warning: level-seed isn't imported: the world keeps its own seed",
        "  warning: the old server uses this world too: stop it for good before deploying",
        "  Nothing on the server changed. Stop the old server, then deploy with:",
        "    minecraft-assistant server deploy family-survival",
    ]


def test_cli_import_refusals(capsys: pytest.CaptureFixture[str], repo: Path, storage: Path, old_server: Path, tmp_path: Path) -> None:
    code, out, err = invoke(capsys, "server", "import", "family-survival", "--from", str(tmp_path), "--worlds", str(repo))
    assert (code, out) == (EXIT_CANNOT_RUN, "")
    assert err.splitlines() == [
        "That isn't a server folder", f"  {tmp_path} has no server.properties",
        "Give the folder the server runs in: it holds server.properties, and usually mods/ and the world.",
    ]
    (old_server / "user_jvm_args.txt").unlink()
    code, out, err = invoke(capsys, "server", "import", "family-survival", "--from", str(old_server), "--worlds", str(repo))
    assert (code, err.splitlines()) == (EXIT_CANNOT_RUN, [
        "Can't tell how much memory the server needs", f"  {old_server} doesn't say (no -Xmx in user_jvm_args.txt)",
        "Give it with --memory, such as --memory 4G.",
    ])


def test_a_world_outside_storage_says_how_to_bring_it_in(
    capsys: pytest.CaptureFixture[str], repo: Path, storage: Path, old_server: Path, tmp_path: Path,
) -> None:
    elsewhere = tmp_path / "elsewhere"
    old_server.rename(elsewhere)
    code, out, err = invoke(capsys, "server", "import", "family-survival", "--from", str(elsewhere), "--worlds", str(repo))
    assert (code, out) == (EXIT_CANNOT_RUN, "")
    assert err.splitlines() == [
        "The server's world is outside the storage root",
        f"  world         {(elsewhere / 'world').resolve()}",
        f"  storage root  {storage.resolve()}",
        "Copy it into storage, record it, and import with --world:",
        f"  minecraft-assistant world copy {elsewhere.resolve() / 'world'} --output {storage / 'family-survival'}",
        f"  minecraft-assistant world add {storage / 'family-survival'} --id family-survival",
        f"  minecraft-assistant server import family-survival --from {elsewhere.resolve()} --world family-survival",
    ]
    assert not (repo / "servers").exists() and not (repo / "worlds").exists()


def test_forge_is_refused(old_server: Path) -> None:
    (old_server / "logs" / "latest.log").write_text("ModLauncher running: args [--fml.forgeVersion, 52.0.1]\n")
    with pytest.raises(importing.CantImport, match="Forge servers can't be imported yet"):
        importing.read_versions(old_server, old_server / "world")


def test_a_vanilla_server_imports_without_a_pack(repo: Path, storage: Path, old_server: Path) -> None:
    (old_server / "logs" / "latest.log").write_text("[Server thread/INFO]: Starting minecraft server version 1.21.1\n")
    for jar in (old_server / "mods").iterdir():
        jar.unlink()
    done = importing.import_server(repo, "family-survival", old_server, storage, memory="2G")
    assert (done.mod_loader, done.mods) == (None, [])
    assert not (repo / "servers" / "family-survival" / "pack").exists()


def test_properties_escapes() -> None:
    assert importing._unescape(r"a\:b\=c\\d\u00e9") == "a:b=c\\dé"


def test_version_helper_is_shared(tmp_path: Path) -> None:
    assert version("x", "FA", "1")["dependencies"] == []


def test_a_world_kept_elsewhere_is_named_with_world(
    capsys: pytest.CaptureFixture[str], repo: Path, storage: Path, old_server: Path,
) -> None:
    (old_server / "world").rename(storage / "mounted-world")
    code, out, err = invoke(capsys, "server", "import", "family-survival", "--from", str(old_server), "--worlds", str(repo))
    assert (code, err.splitlines()) == (EXIT_CANNOT_RUN, [
        "The server's world isn't in its folder", f"  no level.dat in {old_server / 'world'}",
        "If the world is kept elsewhere, such as a folder mounted into a container, record it with world add "
        "and import with --world <world>.",
    ])
    (repo / "worlds" / "survival").mkdir(parents=True)
    (repo / "worlds" / "survival" / "world.yaml").write_text("schema_version: 1\nid: survival\nedition: java\nlocation: mounted-world\n")
    done = importing.import_server(repo, "family-survival", old_server, storage, world="survival")
    assert (done.world_id, done.minecraft, done.world_path) == ("survival", "1.21.1", storage / "mounted-world")


def test_a_world_another_server_plays_is_refused(
    capsys: pytest.CaptureFixture[str], repo: Path, storage: Path, old_server: Path,
) -> None:
    importing.import_server(repo, "family-survival", old_server, storage)
    code, out, err = invoke(capsys, "server", "import", "second", "--from", str(old_server), "--world", "family-survival",
                            "--worlds", str(repo))
    assert (code, out) == (EXIT_CANNOT_RUN, "")
    assert err.splitlines() == [
        "That world is already played by another server",
        "  family-survival is the world of family-survival",
        "  two servers on one world save over each other's changes",
        "For a second server, give it its own copy of the world, then use that:",
        "  minecraft-assistant world copy <the world's folder> --output <storage>/family-survival-copy",
        "  minecraft-assistant world add <storage>/family-survival-copy --id family-survival-copy",
        f"  minecraft-assistant server import second --from {old_server} --world family-survival-copy",
        "If this server is to replace family-survival, that isn't supported yet.",
    ]
    assert not (repo / "servers" / "second").exists()
    code, out, err = invoke(capsys, "server", "create", "third", "--world", "family-survival", "--minecraft", "1.21.1",
                            "--memory", "2G", "--worlds", str(repo))
    assert (code, err.splitlines()[0]) == (EXIT_CANNOT_RUN, "That world is already played by another server")
    assert "  minecraft-assistant server create third <same flags> --world family-survival-copy" in err.splitlines()


def test_worlds_check_catches_two_servers_on_one_world(repo: Path, storage: Path, old_server: Path) -> None:
    importing.import_server(repo, "family-survival", old_server, storage)
    other = repo / "servers" / "second"
    other.mkdir()
    (other / "blueprint.yaml").write_text(
        (repo / "servers" / "family-survival" / "blueprint.yaml").read_text().replace("id: family-survival", "id: second"))
    found = [m["text"] for m in check_servers(repo).messages]
    assert any(t.startswith("world family-survival is also played by servers/family-survival") for t in found), found
