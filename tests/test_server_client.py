"""server history and export-client, with a fake packwiz."""

from __future__ import annotations

import io
import json
import zipfile
from collections.abc import Callable
from pathlib import Path

import pytest
from pynbt import NBTFile

from minecraft_assistant.cli import run
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, EXIT_OK
from minecraft_assistant import tools
from minecraft_assistant.server import client, revisions

RID = "20261206T140801Z"
BLUEPRINT = (
    "schema_version: 1\nid: family-survival\nname: Family Survival\nworld: family-survival\n"
    "minecraft:\n  edition: java\n  version: \"1.21.1\"\n  mod_loader:\n    type: fabric\n    version: \"0.16.14\"\n"
    "pack: pack/\nexpects:\n  memory: 3G\n  ports:\n    - port: 25565\n      protocol: tcp\n"
)
PACK_TOML = (
    'name = "family-survival"\nauthor = "minecraft-assistant"\nversion = "1.0.0"\npack-format = "packwiz:1.1.0"\n\n'
    '[index]\nfile = "index.toml"\nhash-format = "sha256"\nhash = "abc"\n\n[versions]\nfabric = "0.16.14"\nminecraft = "1.21.1"\n'
)


class FakePackwiz:
    """Stands in for the packwiz program: refresh lists the pack's files, export records what it was given."""

    seen: list[str] = []
    exported_files: list[set[str]] = []

    def __init__(self, pack: Path, program: Path | None = None) -> None:
        self.pack = pack

    def run(self, *args: str) -> str:
        if args == ("refresh",):
            index = self.pack / "index.toml"
            kept = index.read_text() if index.exists() else ""
            files = sorted(p.relative_to(self.pack).as_posix() for p in self.pack.rglob("*")
                           if p.is_file() and p.name not in ("pack.toml", "index.toml"))
            index.write_text("".join(
                f'[[files]]\nfile = "{f}"\n' + ("preserve = true\n" if f'file = "{f}"\npreserve = true' in kept else "")
                for f in files))
            return ""
        assert args[:3] == ("modrinth", "export", "--output")
        FakePackwiz.seen.append((self.pack / "pack.toml").read_text())
        FakePackwiz.exported_files.append({p.name for p in self.pack.rglob("*") if p.is_file()})
        Path(args[3]).write_bytes(b"PK mrpack")
        return ""


@pytest.fixture(autouse=True)
def fake_packwiz(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(client, "Packwiz", FakePackwiz)
    # the download edge: the jars come from GitHub in real runs
    monkeypatch.setattr(tools, "ensure", lambda tool: _jar(tmp_path / "jars", tool))
    FakePackwiz.seen = []
    FakePackwiz.exported_files = []


def _jar(folder: Path, tool: tools.Tool) -> Path:
    folder.mkdir(exist_ok=True)
    path = folder / tool.filename
    path.write_bytes(f"{tool.name} {tool.version}".encode())
    return path


def zipped(path: Path) -> dict[str, bytes]:
    with zipfile.ZipFile(path) as archive:
        return {name: archive.read(name) for name in archive.namelist() if not name.endswith("/")}


def write_pack(pack: Path) -> None:
    (pack / "mods").mkdir(parents=True)
    (pack / "pack.toml").write_text(PACK_TOML)
    for slug, side in (("fabric-api", "both"), ("sodium", "client"), ("modmenu", "client"), ("chunky", "server")):
        (pack / "mods" / f"{slug}.pw.toml").write_text(f'name = "{slug}"\nfilename = "{slug}.jar"\nside = "{side}"\n')


@pytest.fixture
def server(make_worlds_repo: Callable[..., Path]) -> Path:
    repo = make_worlds_repo()
    folder = repo / "servers" / "family-survival"
    folder.mkdir(parents=True)
    (folder / "blueprint.yaml").write_text(BLUEPRINT)
    write_pack(folder / "pack")
    return repo


def deployed(repo: Path, rid: str = RID) -> Path:
    folder = repo / "servers" / "family-survival"
    contents = folder / "revisions" / rid / "contents"
    contents.mkdir(parents=True)
    (contents / "blueprint.yaml").write_text((folder / "blueprint.yaml").read_text())
    write_pack(contents / "pack")
    revisions.append(folder, "deploying", rid, description="First deploy")
    revisions.append(folder, "deployed", rid)
    return folder


def invoke(capsys: pytest.CaptureFixture[str], *args: str) -> tuple[int, str, str]:
    code = run(list(args))
    out, err = capsys.readouterr()
    return code, out, err


def test_servers_dat_lists_one_server() -> None:
    root = NBTFile(io.BytesIO(client.servers_dat("Family Survival", "example.com:25566")))
    entry = root["servers"].value[0]
    assert (root.name, entry["name"].value, entry["ip"].value) == ("", "Family Survival", "example.com:25566")


def test_export_uses_the_deployed_revision(server: Path, tmp_path: Path) -> None:
    folder = deployed(server)
    (folder / "pack" / "mods" / "create.pw.toml").write_text('name = "create"\nfilename = "c.jar"\nside = "both"\n')
    made = client.export(folder, tmp_path / "out", "example.com")
    assert made.revision == RID
    assert made.prism_instance == tmp_path / "out" / "Family Survival.zip"
    assert made.mrpack == tmp_path / "out" / f"Family Survival-{RID}.mrpack" and made.mrpack.read_bytes() == b"PK mrpack"
    assert made.hosted_pack is None
    assert (made.client_mods, made.skipped_server_only) == (3, 1), "the undeployed mod is left out"
    sent = FakePackwiz.seen[0]
    assert 'name = "Family Survival"\n' in sent and f'version = "{RID}"\n' in sent
    assert '[versions]\nfabric = "0.16.14"\nminecraft = "1.21.1"' in sent
    frozen = folder / "revisions" / RID / "contents" / "pack"
    assert (frozen / "pack.toml").read_text() == PACK_TOML, "the revision is never changed"
    assert sorted(p.name for p in frozen.iterdir()) == ["mods", "pack.toml"]


def test_the_mrpack_lists_the_server_but_leaves_options_alone(server: Path, tmp_path: Path) -> None:
    client.export(deployed(server), tmp_path / "out", "example.com")
    assert "servers.dat" in FakePackwiz.exported_files[0]
    assert "options.txt" not in FakePackwiz.exported_files[0], "an .mrpack can't leave a player's copy alone"


def test_an_instance_without_hosting_carries_the_pack(server: Path, tmp_path: Path) -> None:
    made = client.export(deployed(server), tmp_path / "out", "example.com:25566")
    files = zipped(made.prism_instance)
    root, game, pack = "Family Survival", "Family Survival/minecraft", "Family Survival/minecraft/minecraft-assistant-pack"
    assert files[f"{game}/packwiz-installer-bootstrap.jar"] == b"packwiz-installer-bootstrap v0.0.3"
    assert files[f"{game}/packwiz-installer.jar"] == b"packwiz-installer v0.5.14"
    assert b"MIT License" in files[f"{game}/packwiz-installer-LICENSE.txt"]
    cfg = files[f"{root}/instance.cfg"].decode()
    assert cfg.splitlines()[:5] == [
        "[General]", "ConfigVersion=1.2", "InstanceType=OneSix", "OverrideCommands=true",
        'PreLaunchCommand="\\"$INST_JAVA\\" -jar packwiz-installer-bootstrap.jar -g --bootstrap-no-update '
        '--bootstrap-main-jar packwiz-installer.jar minecraft-assistant-pack/pack.toml"',
    ]
    assert 'name="Family Survival"' in cfg.splitlines()
    assert f"from revision {RID}" in cfg and "packwiz-installer v0.5.14 (bootstrap v0.0.3)" in cfg
    assert json.loads(files[f"{root}/mmc-pack.json"]) == {"formatVersion": 1, "components": [
        {"uid": "net.minecraft", "version": "1.21.1", "important": True},
        {"uid": "net.fabricmc.fabric-loader", "version": "0.16.14"},
    ]}
    assert files[f"{pack}/options.txt"] == b"skipMultiplayerWarning:true\n"
    assert 'file = "options.txt"\npreserve = true\n' in files[f"{pack}/index.toml"].decode()
    assert 'file = "servers.dat"\npreserve' not in files[f"{pack}/index.toml"].decode(), "the server list is kept current"
    listed = NBTFile(io.BytesIO(files[f"{pack}/servers.dat"]))["servers"].value[0]
    assert (listed["name"].value, listed["ip"].value) == ("Family Survival", "example.com:25566")
    assert f"{pack}/mods/chunky.pw.toml" in files


def test_an_instance_with_hosting_fetches_from_the_url(server: Path, tmp_path: Path) -> None:
    made = client.export(deployed(server), tmp_path / "out", "example.com", "https://example.com/family-survival/")
    files = zipped(made.prism_instance)
    assert not any("minecraft-assistant-pack" in name for name in files)
    cfg = files["Family Survival/instance.cfg"].decode()
    assert "--bootstrap-main-jar packwiz-installer.jar https://example.com/family-survival/pack.toml\"" in cfg
    assert made.hosted_pack == tmp_path / "out" / f"family-survival-pack-{RID}"
    hosted = made.hosted_pack
    assert sorted(p.name for p in hosted.iterdir()) == ["index.toml", "mods", "options.txt", "pack.toml", "servers.dat"]
    assert 'file = "options.txt"\npreserve = true\n' in (hosted / "index.toml").read_text()


@pytest.mark.parametrize(("given", "fetched"), [
    ("https://example.com/packs/fs", "https://example.com/packs/fs/pack.toml"),
    ("https://example.com/packs/fs/", "https://example.com/packs/fs/pack.toml"),
    ("https://example.com/packs/fs/pack.toml", "https://example.com/packs/fs/pack.toml"),
])
def test_pack_toml_url(given: str, fetched: str) -> None:
    assert client.pack_toml_url(given) == fetched


def test_instance_settings_keep_commas_and_quotes() -> None:
    cfg = client.instance_cfg('Sam\'s "Big", Server', "minecraft-assistant-pack/pack.toml", RID)
    assert 'name="Sam\'s \\"Big\\", Server"' in cfg.splitlines()


@pytest.mark.parametrize("existing", ["Family Survival.zip", "Family Survival-{rid}.mrpack", "family-survival-pack-{rid}"])
def test_export_never_overwrites(server: Path, tmp_path: Path, existing: str) -> None:
    folder = deployed(server)
    target = tmp_path / "out" / existing.format(rid=RID)
    target.parent.mkdir()
    target.write_bytes(b"theirs")
    with pytest.raises(client.OutputExists):
        client.export(folder, tmp_path / "out", "example.com", "https://example.com/fs/")
    assert target.read_bytes() == b"theirs"
    assert FakePackwiz.seen == []


def test_export_refuses_an_undeployed_server(capsys: pytest.CaptureFixture[str], server: Path, tmp_path: Path) -> None:
    code, out, err = invoke(
        capsys, "server", "export-client", "family-survival", "--output", str(tmp_path / "out"),
        "--address", "example.com", "--worlds", str(server),
    )
    assert (code, out) == (EXIT_CANNOT_RUN, "")
    assert err.splitlines() == [
        "The server hasn't been deployed",
        "  family-survival has no deployed revision to export",
        "Deploy it first with:",
        "  minecraft-assistant server deploy family-survival",
    ]


@pytest.mark.parametrize("address", ["example.com:99999", "example.com:", "two words", ":25565"])
def test_export_refuses_a_bad_address(capsys: pytest.CaptureFixture[str], server: Path, address: str) -> None:
    code, out, err = invoke(
        capsys, "server", "export-client", "family-survival", "--output", "out", "--address", address,
        "--worlds", str(server),
    )
    assert (code, out) == (EXIT_CANNOT_RUN, "")
    assert err.splitlines() == [
        "That isn't an address players can join", f"  {address}",
        "Give a host, or host:port, such as example.com:25565.",
    ]


def test_export_refuses_a_vanilla_server(capsys: pytest.CaptureFixture[str], server: Path, tmp_path: Path) -> None:
    folder = deployed(server)
    contents = folder / "revisions" / RID / "contents" / "blueprint.yaml"
    contents.write_text(contents.read_text().replace("pack: pack/\n", ""))
    code, out, err = invoke(
        capsys, "server", "export-client", "family-survival", "--output", str(tmp_path / "out"),
        "--address", "example.com", "--worlds", str(server),
    )
    assert (code, out) == (EXIT_CANNOT_RUN, "")
    assert err.splitlines() == [
        "A vanilla server needs no client pack", "  players join with plain Minecraft 1.21.1 at example.com",
    ]


def test_cli_export_json(capsys: pytest.CaptureFixture[str], server: Path, tmp_path: Path) -> None:
    deployed(server)
    out_dir = tmp_path / "out"
    code, out, err = invoke(
        capsys, "server", "export-client", "family-survival", "--output", str(out_dir),
        "--address", "example.com:25566", "--worlds", str(server), "--json",
    )
    assert (code, err) == (EXIT_OK, "")
    assert json.loads(out) == {
        "server": "family-survival", "revision": RID,
        "written": {
            "prism_instance": str(out_dir / "Family Survival.zip"),
            "mrpack": str(out_dir / f"Family Survival-{RID}.mrpack"),
            "hosted_pack": None,
        },
        "address": "example.com:25566", "pack_url": None,
        "mods": {"client": 3, "skipped_server_only": 1},
    }
    assert list(json.loads(out)) == ["server", "revision", "written", "address", "pack_url", "mods"]


def test_cli_export_json_with_hosting(capsys: pytest.CaptureFixture[str], server: Path, tmp_path: Path) -> None:
    deployed(server)
    out_dir = tmp_path / "out"
    code, out, err = invoke(
        capsys, "server", "export-client", "family-survival", "--output", str(out_dir), "--address", "example.com",
        "--pack-url", "https://example.com/fs/", "--worlds", str(server), "--json",
    )
    found = json.loads(out)
    assert (code, err) == (EXIT_OK, "")
    assert (found["written"]["hosted_pack"], found["pack_url"]) == (str(out_dir / f"family-survival-pack-{RID}"), "https://example.com/fs/")


def test_cli_export_report(capsys: pytest.CaptureFixture[str], server: Path, tmp_path: Path) -> None:
    deployed(server)
    out_dir = tmp_path / "out"
    code, out, err = invoke(
        capsys, "server", "export-client", "family-survival", "--output", str(out_dir),
        "--address", "example.com", "--worlds", str(server),
    )
    assert (code, out) == (EXIT_OK, "")
    assert err.splitlines() == [
        "Client pack exported",
        f"  revision        {RID}",
        f"  Prism instance  {out_dir / 'Family Survival.zip'}",
        f"  mrpack          {out_dir / f'Family Survival-{RID}.mrpack'}",
        "  address         example.com",
        "  mods            3 for players; 1 only the server needs, skipped",
        "  Players drag the Prism instance into Prism Launcher once; it gets the mods before each launch.",
        "  Tell them the first launch shows nothing for a few minutes while it downloads; they should wait.",
        "  Without hosting, a new revision means a new instance.",
        "  The .mrpack is for other launchers.",
    ]


def test_cli_export_report_with_hosting(capsys: pytest.CaptureFixture[str], server: Path, tmp_path: Path) -> None:
    deployed(server)
    out_dir = tmp_path / "out"
    code, out, err = invoke(
        capsys, "server", "export-client", "family-survival", "--output", str(out_dir), "--address", "example.com",
        "--pack-url", "https://example.com/fs/", "--worlds", str(server),
    )
    assert (code, out) == (EXIT_OK, "")
    lines = err.splitlines()
    assert lines[4] == f"  hosted pack     {out_dir / f'family-survival-pack-{RID}'}"
    assert lines[-2] == "  Upload the hosted pack's contents to https://example.com/fs/; instances update from there."


@pytest.mark.parametrize("url", ["example.com/fs", "ftp://example.com/fs", "https://", "https://exa mple.com"])
def test_export_refuses_a_bad_pack_url(capsys: pytest.CaptureFixture[str], server: Path, url: str) -> None:
    code, out, err = invoke(
        capsys, "server", "export-client", "family-survival", "--output", "out", "--address", "example.com",
        "--pack-url", url, "--worlds", str(server),
    )
    assert (code, out) == (EXIT_CANNOT_RUN, "")
    assert err.splitlines() == [
        "That isn't a web address players' launchers can fetch from", f"  {url}",
        "Give an http or https address, such as https://example.com/family-survival/.",
    ]


def test_export_refuses_when_packwiz_installer_cant_be_fetched(
    capsys: pytest.CaptureFixture[str], server: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    deployed(server)

    def offline(tool: tools.Tool) -> Path:
        raise tools.ToolDownloadFailed(f"could not download {tool.url}: offline")

    monkeypatch.setattr(tools, "ensure", offline)
    code, out, err = invoke(
        capsys, "server", "export-client", "family-survival", "--output", str(tmp_path / "out"),
        "--address", "example.com", "--worlds", str(server),
    )
    assert (code, out) == (EXIT_CANNOT_RUN, "")
    assert err.splitlines() == [
        "packwiz-installer could not be prepared",
        f"  could not download {tools.PACKWIZ_INSTALLER_BOOTSTRAP.url}: offline",
    ]
    assert not (tmp_path / "out").exists()


def test_cli_history(capsys: pytest.CaptureFixture[str], server: Path) -> None:
    folder = deployed(server, "20261201T000000Z")
    revisions.append(folder, "deploying", "20261202T000000Z", description="Add Create")
    revisions.append(folder, "step", "20261202T000000Z", step="start")
    revisions.append(folder, "failed", "20261202T000000Z", step="start", kind="failed", message="server exited")
    revisions.append(folder, "deploying", "20261203T000000Z", description="Add Chunky")
    revisions.append(folder, "failed", "20261203T000000Z", step="stop", kind="players_online",
                     message="players joined during the snapshot: someone")
    revisions.append(folder, "deploying", "20261204T000000Z", description="Add Chunky")
    revisions.append(folder, "deployed", "20261204T000000Z")
    revisions.append(folder, "deploying", "20261205T000000Z", description="Add Lithium")
    revisions.append(folder, "step", "20261205T000000Z", step="deploy_package")
    code, out, err = invoke(capsys, "server", "history", "family-survival", "--worlds", str(server))
    assert (code, out) == (EXIT_OK, "")
    assert err.splitlines() == [
        "History of family-survival",
        "  20261201T000000Z  First deploy  superseded",
        "  20261202T000000Z  Add Create    failed at start: server exited",
        "  20261203T000000Z  Add Chunky    cancelled: players joined during the snapshot: someone",
        "  20261204T000000Z  Add Chunky    current",
        "  20261205T000000Z  Add Lithium   unfinished at deploy_package",
    ]


def test_cli_history_json_is_the_events_as_stored(capsys: pytest.CaptureFixture[str], server: Path) -> None:
    folder = deployed(server)
    code, out, err = invoke(capsys, "server", "history", "family-survival", "--worlds", str(server), "--json")
    assert (code, err) == (EXIT_OK, "")
    stored = [json.loads(line) for line in (folder / "history.jsonl").read_text().splitlines()]
    assert json.loads(out) == stored


def test_cli_history_of_a_server_never_deployed(capsys: pytest.CaptureFixture[str], server: Path) -> None:
    code, out, err = invoke(capsys, "server", "history", "family-survival", "--worlds", str(server))
    assert (code, out) == (EXIT_OK, "")
    assert err.splitlines() == ["Never deployed", "  Deploy it with: minecraft-assistant server deploy family-survival"]


@pytest.mark.parametrize(("name", "file"), [
    ("Family Survival", "Family Survival"), ("Sam's: Big/Server?", "Sam's- Big-Server"), ("...", "server"),
])
def test_the_instance_file_is_named_for_players(name: str, file: str) -> None:
    assert client.file_name(name) == file
