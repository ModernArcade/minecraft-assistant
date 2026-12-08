"""server history and export-client, with a fake packwiz."""

from __future__ import annotations

import io
import json
from collections.abc import Callable
from pathlib import Path

import pytest
from pynbt import NBTFile

from minecraft_assistant.cli import run
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, EXIT_OK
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
    seen: list[str] = []

    def __init__(self, pack: Path, program: Path | None = None) -> None:
        self.pack = pack

    def run(self, *args: str) -> str:
        assert args[:3] == ("modrinth", "export", "--output")
        FakePackwiz.seen.append((self.pack / "pack.toml").read_text())
        Path(args[3]).write_bytes(b"PK mrpack")
        return ""


@pytest.fixture(autouse=True)
def fake_packwiz(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(client, "Packwiz", FakePackwiz)
    FakePackwiz.seen = []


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
    assert made.mrpack == tmp_path / "out" / f"Family Survival-{RID}.mrpack" and made.mrpack.read_bytes() == b"PK mrpack"
    assert (made.client_mods, made.skipped_server_only) == (3, 1), "the undeployed mod is left out"
    sent = FakePackwiz.seen[0]
    assert 'name = "Family Survival"\n' in sent and f'version = "{RID}"\n' in sent
    assert '[versions]\nfabric = "0.16.14"\nminecraft = "1.21.1"' in sent
    frozen = folder / "revisions" / RID / "contents" / "pack" / "pack.toml"
    assert frozen.read_text() == PACK_TOML, "the revision is never changed"


def test_export_never_overwrites(server: Path, tmp_path: Path) -> None:
    folder = deployed(server)
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "servers.dat").write_bytes(b"theirs")
    with pytest.raises(client.OutputExists):
        client.export(folder, tmp_path / "out", "example.com")
    assert (tmp_path / "out" / "servers.dat").read_bytes() == b"theirs"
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
        "written": {"mrpack": str(out_dir / f"Family Survival-{RID}.mrpack"), "servers_dat": str(out_dir / "servers.dat")},
        "address": "example.com:25566",
        "mods": {"client": 3, "skipped_server_only": 1},
    }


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
        f"  revision     {RID}",
        f"  mrpack       {out_dir / f'Family Survival-{RID}.mrpack'}",
        f"  server list  {out_dir / 'servers.dat'}",
        "  address      example.com",
        "  mods         3 for players; 1 only the server needs, skipped",
        "  Players import the .mrpack into their launcher; servers.dat goes in the game folder.",
    ]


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
