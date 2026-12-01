"""The structure-copy workbench, with Docker and Modrinth simulated. A live test runs only when enabled."""

from __future__ import annotations

import gzip
import json
import os
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest
from pynbt import TAG_Compound, TAG_Int, TAG_List, TAG_String
from worldgen import make_java_world, nbt_bytes

from minecraft_assistant import containers, modrinth
from minecraft_assistant.cli import run
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, EXIT_FAILED, EXIT_OK
from minecraft_assistant.world import loadtest, snapshot, workbench

LIVE = os.environ.get("MINECRAFT_ASSISTANT_LIVE_TESTS") == "1"
MODS = [modrinth.ProjectVersion("fabric-api", "0.116.18+1.21.1", "AbC12345"), modrinth.ProjectVersion("worldedit", "7.3.8", "WTAFvuRx")]


def test_start_args_pin_mods_and_publish_on_localhost_only(tmp_path: Path) -> None:
    args = workbench.start_args("old-world-3f2a", tmp_path / "w", tmp_path / "s", "1.21.1", "you", 25571, MODS)
    assert "127.0.0.1:25571:25565" in args
    assert "MODRINTH_PROJECTS=fabric-api:AbC12345,worldedit:WTAFvuRx" in args
    assert "OPS=you" in args and "TYPE=FABRIC" in args and "VERSION=1.21.1" in args
    assert f"type=bind,source={(tmp_path / 's').resolve()},target={workbench.WORLDEDIT_SCHEMATICS}" in args
    assert f"type=bind,source={(tmp_path / 'w').resolve()},target=/data/world" in args
    assert "minecraft-assistant=workbench" in args and "--volume" in args
    assert args[-1] == "itzg/minecraft-server:2026.11.1-java21"


def test_running_sessions_reads_container_labels() -> None:
    inspected = [{
        "Name": "/minecraft-assistant-workbench-old-world-3f2a",
        "Config": {"Labels": {workbench.LABEL_SESSION: "old-world-3f2a", workbench.LABEL_WORLD: "/work/old, world"}},
        "NetworkSettings": {"Ports": {"25565/tcp": [{"HostIp": "127.0.0.1", "HostPort": "25571"}]}},
    }]

    def runner(args: list[str]) -> subprocess.CompletedProcess[str]:
        out = "abc123\n" if args[1] == "ps" else json.dumps(inspected)
        return subprocess.CompletedProcess(args, 0, out, "")

    assert workbench.running_sessions(runner) == [{
        "session": "old-world-3f2a", "world": "/work/old, world", "address": "localhost:25571",
        "container": "minecraft-assistant-workbench-old-world-3f2a",
    }]


def test_free_port_skips_ports_in_use() -> None:
    import socket

    with socket.socket() as held:
        held.bind(("127.0.0.1", 0))
        taken = held.getsockname()[1]
        assert workbench.free_port(range(taken, taken + 2)) == taken + 1


# --- CLI ---------------------------------------------------------------------


def modded(root: Path) -> Path:
    world = make_java_world(root)
    level = nbt_bytes({"Data": TAG_Compound({
        "DataVersion": TAG_Int(3955),
        "Version": TAG_Compound({"Name": TAG_String("1.21.1")}),
        "DataPacks": TAG_Compound({"Enabled": TAG_List(TAG_String, ["vanilla", "mod:create"])}),
    })})
    (world / "level.dat").write_bytes(gzip.compress(level))
    return world


def invoke(capsys: pytest.CaptureFixture[str], *args: str) -> tuple[int, str, str]:
    code = run(list(args))
    out, err = capsys.readouterr()
    return code, out, err


def test_modded_world_is_refused(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    code, _, err = invoke(capsys, "world", "workbench", "start", str(modded(tmp_path / "m")), "--output", str(tmp_path / "o"), "--accept-eula", "--op", "you")
    assert code == EXIT_FAILED
    assert err.splitlines()[:2] == ["World has content from mods", "  data packs from mods: mod:create"]
    assert not (tmp_path / "o").exists()


def test_player_is_required(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    code, _, err = invoke(capsys, "world", "workbench", "start", str(make_java_world(tmp_path / "w")), "--output", str(tmp_path / "o"), "--accept-eula")
    assert code == EXIT_CANNOT_RUN and err.startswith("No player to make operator")


def test_eula_is_required(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    code, _, err = invoke(capsys, "world", "workbench", "start", str(make_java_world(tmp_path / "w")), "--output", str(tmp_path / "o"), "--op", "you")
    assert code == EXIT_CANNOT_RUN and err.startswith("Minecraft EULA not accepted")


@pytest.fixture
def simulated(monkeypatch: pytest.MonkeyPatch) -> list[list[str]]:
    started: list[list[str]] = []

    class FakeDocker:
        def start(self, args: list[str]) -> None:
            started.append(args)

        def logs(self, name: str) -> str:
            return 'Done (1.0s)! For help, type "help"'

        def running(self, name: str) -> bool:
            return True

        def remove(self, name: str) -> None:
            pass

    monkeypatch.setattr("minecraft_assistant.cli.world.require_docker", lambda: None)
    monkeypatch.setattr(workbench, "resolve_mods", lambda version: MODS)
    monkeypatch.setattr(workbench, "free_port", lambda: 25571)
    monkeypatch.setattr(loadtest, "DockerCLI", FakeDocker)
    monkeypatch.setattr(containers, "image_digest", lambda image: "sha256:" + "d" * 64)
    monkeypatch.setattr(workbench, "run", lambda args: started.append(args) or subprocess.CompletedProcess(args, 0, "", ""))
    return started


def test_start_copies_the_world_and_reports_the_session(
    capsys: pytest.CaptureFixture[str], simulated: list[list[str]], tmp_path: Path, make_worlds_repo: Callable[..., Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = make_worlds_repo()
    monkeypatch.setenv("MINECRAFT_WORLDS", str(repo))
    world = make_java_world(tmp_path / "old-world")
    code, out, err = invoke(capsys, "world", "workbench", "start", str(world), "--output", str(tmp_path / "work"), "--accept-eula", "--op", "you", "--json")
    assert code == EXIT_OK, err
    payload = json.loads(out)
    assert list(payload) == ["session", "world", "address", "minecraft_version", "op", "schematics", "server", "mods"]
    assert payload["address"] == "localhost:25571" and payload["op"] == "you"
    assert payload["schematics"] == str((repo / "structures").resolve())
    assert payload["mods"][1] == {"project": "worldedit", "version": "7.3.8", "version_id": "WTAFvuRx"}
    assert snapshot.fingerprint_folder(tmp_path / "work") == snapshot.fingerprint_folder(world)
    assert (repo / "structures").is_dir()


def test_start_fixes_worldedit_permissions_and_prints_the_cheatsheet(
    capsys: pytest.CaptureFixture[str], simulated: list[list[str]], tmp_path: Path
) -> None:
    world = make_java_world(tmp_path / "old-world")
    code, out, err = invoke(capsys, "world", "workbench", "start", str(world), "--output", str(tmp_path / "work"),
                            "--accept-eula", "--op", "you", "--schematics", str(tmp_path / "schematics"))
    assert (code, out) == (EXIT_OK, ""), err
    container = simulated[0][simulated[0].index("--name") + 1]
    assert simulated[1] == ["docker", "exec", "--user", "root", container, "chown", "--reference=/data", "/data/config", "/data/config/worldedit"]
    assert err.endswith("\n" + workbench.cheatsheet())
    assert "//trim" in err and "WorldEdit CUI" in err


def test_stop_without_a_session_is_refused(capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(workbench, "running_sessions", lambda runner=None: [])
    code, _, err = invoke(capsys, "world", "workbench", "stop", str(tmp_path))
    assert code == EXIT_FAILED and err.startswith("No workbench is running for that world")


# --- Live --------------------------------------------------------------------


@pytest.mark.skipif(not LIVE, reason="set MINECRAFT_ASSISTANT_LIVE_TESTS=1 to run against real Docker")
def test_live_workbench(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    from test_world_loadtest import generate_real_world

    world = generate_real_world(tmp_path / "gen", "1.21.1")
    before = snapshot.fingerprint_folder(world)
    schematics = tmp_path / "schematics"
    code, out, err = invoke(capsys, "world", "workbench", "start", str(world), "--output", str(tmp_path / "work"),
                            "--accept-eula", "--op", "Notch", "--schematics", str(schematics), "--json")
    assert code == EXIT_OK, err
    session = json.loads(out)
    try:
        container = f"minecraft-assistant-workbench-{session['session']}"
        log = subprocess.run(["docker", "logs", container], capture_output=True, text=True)
        assert "WorldEdit" in log.stdout + log.stderr, "WorldEdit must be loaded"
        subprocess.run(["docker", "exec", container, "rcon-cli", "worldedit version"], check=True, capture_output=True)
        log = subprocess.run(["docker", "logs", container], capture_output=True, text=True)
        assert "AccessDeniedException" not in log.stdout + log.stderr, "WorldEdit must be able to write its config folder"
        subprocess.run(["docker", "exec", container, "sh", "-c", f"echo probe > {workbench.WORLDEDIT_SCHEMATICS}/probe.txt"], check=True)
        assert (schematics / "probe.txt").read_text().strip() == "probe", "schematics folder must be shared"
        status = subprocess.run(["uv", "run", "minecraft-assistant", "world", "workbench", "status"], capture_output=True, text=True)
        assert session["session"] in status.stdout
    finally:
        assert invoke(capsys, "world", "workbench", "stop", str(tmp_path / "work"))[0] == EXIT_OK
    assert snapshot.fingerprint_folder(world) == before, "the original must not change"
    leftover = subprocess.run(["docker", "ps", "-a", "--filter", f"label=minecraft-assistant.session={session['session']}", "-q"],
                              capture_output=True, text=True)
    assert leftover.stdout.strip() == "", "this session's container must be gone; other sessions may be running"
    code, _, err = invoke(capsys, "world", "test", str(tmp_path / "work"), "--accept-eula")
    assert code == EXIT_OK, err
