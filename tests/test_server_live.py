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

# Live servers are named live-test, never a name someone might give a real server: Docker Compose
# projects are named after the server, so a test's cleanup would stop a real server of the same name.
live = pytest.mark.skipif(
    os.environ.get("MINECRAFT_ASSISTANT_LIVE_TESTS") != "1", reason="set MINECRAFT_ASSISTANT_LIVE_TESTS=1"
)


@live
def test_live_pack_with_real_packwiz_and_modrinth(make_worlds_repo: Callable[..., Path]) -> None:
    repo = make_worlds_repo()
    world = repo / "worlds" / "live-test"
    world.mkdir(parents=True)
    (world / "world.yaml").write_text("schema_version: 1\nid: live-test\nedition: java\n")
    create(repo, "live-test", "live-test", "1.21.1", "3G", "fabric", "0.16.14")
    folder, blueprint = find(repo, "live-test")
    packwiz = Packwiz(folder / "pack", tools.ensure_packwiz())
    added = mods.add_mod(blueprint, packwiz, "modmenu")
    assert added.mods[0]["key"] == "modmenu"
    assert {m["key"] for m in added.of("add")} >= {"modmenu", "fabric-api"}
    assert {m.slug: m.side for m in installed(packwiz.pack)}["modmenu"] == "client"
    with pytest.raises(mods.StillNeeded):
        mods.remove_mod(blueprint, packwiz, "fabric-api")
    assert mods.remove_mod(blueprint, packwiz, "modmenu").mods[0]["key"] == "modmenu"
    assert check_servers(repo).messages == []


@live
def test_live_deploy_on_this_computer(make_worlds_repo: Callable[..., Path], tmp_path: Path) -> None:
    import os
    import subprocess

    from minecraft_assistant import settings as settings_file
    from minecraft_assistant.server import deploy

    repo = make_worlds_repo()
    world = repo / "worlds" / "live-test"
    world.mkdir(parents=True)
    (world / "world.yaml").write_text("schema_version: 1\nid: live-test\nedition: java\nlocation: live-test\n")
    (tmp_path / "storage").mkdir()
    (tmp_path / "no-config.yaml").write_text(f"minecraft_eula: accepted\nstorage: {tmp_path / 'storage'}\n")
    create(repo, "live-test", "live-test", "1.21.1", "2G", "fabric", "0.16.14")
    folder, blueprint = find(repo, "live-test")
    blueprint_file = folder / "blueprint.yaml"
    blueprint_file.write_text(blueprint_file.read_text().replace("port: 25565", "port: 25598"))
    folder, blueprint = find(repo, "live-test")
    mods.add_mod(blueprint, Packwiz(folder / "pack", tools.ensure_packwiz()), "chunky", side="server")

    def context() -> deploy.Context:
        f, b = find(repo, "live-test")
        return deploy.context(repo, f, b, "localhost", settings_file.load(), os.environ)

    server = deploy.Localhost("live-test", {}, os.environ).folder
    try:
        first = deploy.deploy(context(), "First deploy")
        assert first.passed, first.report
        assert first.report["snapshot_skipped"] == "new_world"
        blueprint_file.write_text(blueprint_file.read_text() + "settings:\n  view-distance: 12\n")
        second = deploy.deploy(context(), "Add view-distance")
        assert second.passed, second.report
        assert "snapshot" in second.report
        assert [c["result"] for c in second.report["checks"]] == ["passed", "passed", "passed"]
        assert "view-distance=12" in (server / "data" / "server.properties").read_text()
        blueprint_file.write_text(blueprint_file.read_text().replace("settings:\n  view-distance: 12\n", ""))
        third = deploy.deploy(context(), "Drop view-distance")
        assert third.passed, third.report
        assert "view-distance=10" in (server / "data" / "server.properties").read_text(), "back to Minecraft's default"
        assert deploy.plan(context()).data["blocked"][0].startswith("nothing to deploy")

        from minecraft_assistant.server import testrun

        f, b = find(repo, "live-test")
        mods.add_mod(b, Packwiz(f / "pack", tools.ensure_packwiz()), "lithium")
        tested = testrun.test_run(context(), timeout=300)  # while the real server runs
        assert tested.passed, tested.record
        assert [c["id"] for c in tested.record["checks"] if c["result"] == "passed"] == [
            "server-ready", "world-loaded", "mods-loaded", "nothing-lost", "new-chunk", "jar-scan",
        ]
        assert deploy.plan(context()).data["test_run"] == {"id": tested.id, "result": "passed"}
        assert not [line for line in subprocess.run(["docker", "ps", "-a", "--format", "{{.Names}}"], capture_output=True,
                                                   text=True).stdout.splitlines() if "test-run" in line]
    finally:
        subprocess.run(["docker", "compose", "--project-directory", str(server), "-f", str(server / "compose.yaml"), "down"],
                       capture_output=True)


@live
def test_live_deploy_through_the_docker_ssh_driver(make_worlds_repo: Callable[..., Path], tmp_path: Path) -> None:
    """The external-driver path end to end: the reference driver, run on this computer, with real Docker."""
    import os
    import subprocess

    from minecraft_assistant import settings as settings_file
    from minecraft_assistant.server import deploy

    repo = make_worlds_repo()
    world = repo / "worlds" / "live-test"
    world.mkdir(parents=True)
    (world / "world.yaml").write_text("schema_version: 1\nid: live-test\nedition: java\nlocation: live-test\n")
    (tmp_path / "storage").mkdir()
    (tmp_path / "no-config.yaml").write_text(f"minecraft_eula: accepted\nstorage: {tmp_path / 'storage'}\n")
    create(repo, "live-test", "live-test", "1.21.1", "2G")
    folder, _ = find(repo, "live-test")
    blueprint_file = folder / "blueprint.yaml"
    blueprint_file.write_text(blueprint_file.read_text().replace("port: 25565", "port: 25597"))
    server = tmp_path / "remote-server"
    (folder / "instance.yaml").write_text(
        f"schema_version: 1\ndriver: docker-ssh\ndriver_settings:\n  folder: {server}\n  world_path: {tmp_path / 'remote-world'}\n"
    )

    def context() -> deploy.Context:
        f, b = find(repo, "live-test")
        return deploy.context(repo, f, b, None, settings_file.load(), os.environ)

    try:
        first = deploy.deploy(context(), "First deploy")
        assert first.passed, first.report
        assert first.report["checks"][1]["name"] == "new world was created"
        blueprint_file.write_text(blueprint_file.read_text() + "settings:\n  view-distance: 12\n")
        second = deploy.deploy(context(), "Add view-distance")
        assert second.passed, second.report
        assert second.report["snapshot"]["driver"] == "docker-ssh"
        assert (server / "snapshots" / second.report["snapshot"]["id"]).is_file()
        back = deploy.rollback(context(), first.report["revision"], "restore")
        assert back.passed, back.report
        assert back.report["checks"][1] == {**back.report["checks"][1], "name": "restored world was loaded", "result": "passed"}
    finally:
        subprocess.run(["docker", "compose", "--project-directory", str(server), "-f", str(server / "compose.yaml"), "down"],
                       capture_output=True)


@live
def test_live_driver_test_on_the_docker_ssh_driver(tmp_path: Path) -> None:
    """The driver test suite against the reference driver, run on this computer, with real Docker."""
    import os
    import shutil
    import subprocess

    from minecraft_assistant.server import drivertest

    program = shutil.which("minecraft-assistant-driver-docker-ssh")
    assert program is not None
    server = tmp_path / "server"
    try:
        record = drivertest.run("docker-ssh", Path(program), {}, {"folder": str(server)})
        assert record["result"] == "passed", record
        assert all(c["result"] == "passed" for c in record["checks"]), record["checks"]
    finally:
        subprocess.run(["docker", "compose", "--project-directory", str(server), "-f", str(server / "compose.yaml"), "down"],
                       capture_output=True, env=os.environ)


@live
def test_live_client_export_runs_in_packwiz_installer(make_worlds_repo: Callable[..., Path], tmp_path: Path) -> None:
    """The real packwiz exports the packs, and the real packwiz-installer syncs the instance, as Prism would."""
    import hashlib
    import json
    import shutil
    import subprocess
    import zipfile

    from minecraft_assistant.server import client, revisions

    repo = make_worlds_repo()
    world = repo / "worlds" / "live-test"
    world.mkdir(parents=True)
    (world / "world.yaml").write_text("schema_version: 1\nid: live-test\nedition: java\n")
    create(repo, "live-test", "live-test", "1.21.1", "3G", "fabric", "0.16.14")
    folder, blueprint = find(repo, "live-test")
    mods.add_mod(blueprint, Packwiz(folder / "pack", tools.ensure_packwiz()), "modmenu")
    rid = "20261209T120000Z"
    contents = folder / revisions.REVISIONS / rid / revisions.CONTENTS
    contents.mkdir(parents=True)
    shutil.copy(folder / "blueprint.yaml", contents / "blueprint.yaml")
    shutil.copytree(folder / "pack", contents / "pack")
    revisions.append(folder, "deploying", rid, description="First deploy")
    revisions.append(folder, "deployed", rid)

    made = client.export(folder, tmp_path / "out", "example.com:25566", packwiz_program=tools.ensure_packwiz())
    hosted = client.export(folder, tmp_path / "hosted", "example.com", "https://example.com/fs/",
                           packwiz_program=tools.ensure_packwiz()).hosted_pack
    assert hosted is not None
    pack_toml = (hosted / "pack.toml").read_text()
    index = (hosted / "index.toml").read_bytes()
    assert hashlib.sha256(index).hexdigest() in pack_toml, "the index's hash is current after marking preserve"
    assert b'file = "options.txt"' in index and b"preserve = true" in index

    with zipfile.ZipFile(made.mrpack) as mrpack:
        names = mrpack.namelist()
        files = json.loads(mrpack.read("modrinth.index.json"))["files"]
    assert "overrides/servers.dat" in names and not any(n.endswith("options.txt") for n in names)
    assert any(f["path"] == "mods/" + f["path"].split("/")[-1] and "modmenu" in f["path"] for f in files)

    instances = tmp_path / "prism"
    with zipfile.ZipFile(made.prism_instance) as archive:
        archive.extractall(instances)
        root = archive.namelist()[0].split("/")[0]
    game = instances / root / "minecraft"
    command = next(line for line in (game.parent / "instance.cfg").read_text().splitlines() if line.startswith("PreLaunch"))
    args = command.split('\\" ', 1)[1].rstrip('"').split()  # what follows "$INST_JAVA"

    def launch() -> None:
        # Prism runs the step in the game folder with the instance's Java
        user = ["--user", f"{os.getuid()}:{os.getgid()}"]
        done = subprocess.run(
            ["docker", "run", "--rm", *user, "-e", "HOME=/tmp", "-v", f"{game.parent}:/instance", "-w", "/instance/minecraft",
             tools.JAVA_RUNTIME_IMAGE, "java", *args],
            capture_output=True, text=True, timeout=300,
        )
        assert done.returncode == 0, done.stdout + done.stderr

    launch()
    assert any(p.name.startswith("modmenu") for p in (game / "mods").iterdir())
    assert (game / "servers.dat").is_file()
    assert (game / "options.txt").read_text() == "skipMultiplayerWarning:true\n"
    (game / "options.txt").write_text("skipMultiplayerWarning:true\nfov:0.5\n")  # the player changes a setting
    manifest = game.parent / "mmc-pack.json"
    manifest.write_text(manifest.read_text().replace('"0.16.14"', '"0.16.10"'))  # as if the pack had moved on
    launch()
    assert (game / "options.txt").read_text() == "skipMultiplayerWarning:true\nfov:0.5\n", "written once, then left alone"
    assert json.loads((game.parent / "mmc-pack.json").read_text())["components"][1]["version"] == "0.16.14"
