"""The docker-ssh reference driver, run as a program, with stand-in docker and ssh commands."""

from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

PROGRAM = [sys.executable, "-m", "minecraft_assistant.drivers.docker_ssh"]

FAKE_DOCKER = """#!/bin/sh
echo "$@" >> "$FAKE_CALLS"
case "$*" in
  *" ps "*) [ -f "$FAKE_RUNNING" ] && echo container1 ;;
  *" up "*) touch "$FAKE_RUNNING" ;;
  *" stop"*) rm -f "$FAKE_RUNNING" ;;
  *"rcon-cli list"*) echo "There are 0 of a max of 20 players online: " ;;
  *" logs "*) echo 'Done (1.0s)! For help, type "help"' ;;
esac
exit 0
"""


@pytest.fixture
def host(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "docker").write_text(FAKE_DOCKER)
    (bin_dir / "ssh").write_text("#!/bin/sh\necho 'ssh: connect to host example.com port 22: Connection refused' >&2\nexit 255\n")
    for program in bin_dir.iterdir():
        program.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}:{os.environ['PATH']}")
    monkeypatch.setenv("FAKE_CALLS", str(tmp_path / "calls"))
    monkeypatch.setenv("FAKE_RUNNING", str(tmp_path / "running"))
    return tmp_path


def call(step: str, settings: dict[str, Any] | None = None, operation: str | None = None, confirmed: bool = False,
         **inputs: Any) -> dict[str, Any]:
    request = {"protocol": 1, "step": step, "server": "family-survival", "operation": operation, "confirmed": confirmed,
               "machine_settings": {}, "server_settings": settings or {}, **inputs}
    done = subprocess.run([*PROGRAM, step], input=json.dumps(request), capture_output=True, text=True, env=os.environ)
    assert done.returncode == 0, done.stderr
    result: dict[str, Any] = json.loads(done.stdout)
    return result


def test_describe() -> None:
    found = call("describe")
    assert (found["ok"], found["protocol"], found["name"]) == (True, 1, "docker-ssh")
    assert [s["step"] for s in found["steps"]][:3] == ["describe", "placement", "status"]


def test_placement_defaults_to_the_localhost_layout(host: Path) -> None:
    home = os.environ["HOME"]
    assert call("placement") == {
        "ok": True, "compose_project_name": "minecraft-family-survival",
        "world_path": f"{home}/.local/share/minecraft-assistant/servers/family-survival/world",
    }
    assert call("placement", {"world_path": "/srv/worlds/family-survival"})["world_path"] == "/srv/worlds/family-survival"


def test_a_package_round_trip(host: Path) -> None:
    settings = {"folder": str(host / "server"), "world_path": str(host / "world")}
    assert call("read_package", settings) == {"ok": True, "compose": None}
    config = host / "config"
    config.mkdir()
    (config / "mod.toml").write_text("x = 1\n")
    assert call("deploy_package", settings, compose="name: minecraft-family-survival\n", config=str(config)) == {"ok": True}
    assert call("read_package", settings)["compose"] == "name: minecraft-family-survival\n"
    assert (host / "server" / "config" / "mod.toml").read_text() == "x = 1\n"
    assert (host / "world").is_dir() and (host / "server" / "data").is_dir()
    (host / "server" / "config" / "kept.txt").write_text("the server's")
    call("deploy_package", settings, compose="name: changed\n")
    assert (host / "server" / "config" / "kept.txt").exists(), "without config, the server's config stays"


def test_running_the_server(host: Path) -> None:
    settings = {"folder": str(host / "server")}
    assert call("status", settings) == {"ok": True, "running": False}, "nothing deployed yet"
    call("deploy_package", settings, compose="name: x\n")
    call("start", settings)
    assert call("status", settings)["running"] is True
    assert "There are 0 of a max of 20" in call("console", settings, command="list")["reply"]
    assert "Done (1.0s)!" in call("logs", settings, since="2026-12-08T15:00:00Z")["log"]
    call("stop", settings)
    assert call("status", settings)["running"] is False
    calls = (host / "calls").read_text()
    assert f"compose --project-directory {host / 'server'} -f {host / 'server'}/compose.yaml exec -T minecraft rcon-cli list" in calls


def test_snapshots_and_restore(host: Path) -> None:
    settings = {"folder": str(host / "server"), "world_path": str(host / "world")}
    (host / "world").mkdir()
    (host / "world" / "level.dat").write_bytes(b"before")
    first = call("snapshot", settings, operation="20261208T150000Z", label="before a change")
    assert first == {"ok": True, "snapshot": "20261208T150000Z.tar.gz"}
    (host / "world" / "level.dat").write_bytes(b"after")
    assert call("snapshot", settings, operation="20261208T150000Z", label="again") == first, "the same operation, once"
    refused = call("restore", settings, operation="20261208T151000Z", snapshot=first["snapshot"])
    assert refused["error"]["kind"] == "refused"
    assert call("restore", settings, operation="20261208T151000Z", confirmed=True, snapshot=first["snapshot"]) == {"ok": True}
    assert (host / "world" / "level.dat").read_bytes() == b"before"
    assert (host / "world.replaced-20261208T151000Z" / "level.dat").read_bytes() == b"after", "kept until the next restore"


def test_reading_a_world_file(host: Path) -> None:
    settings = {"world_path": str(host / "world")}
    (host / "world").mkdir()
    (host / "world" / "level.dat").write_bytes(b"\x0a\x00\x00level")
    assert base64.b64decode(call("read_world_file", settings, path="level.dat")["content"]) == b"\x0a\x00\x00level"
    assert call("read_world_file", settings, path="missing.dat") == {"ok": True, "content": None}
    assert call("read_world_file", settings, path="../secret")["error"]["kind"] == "refused"


def test_a_host_that_cant_be_reached(host: Path) -> None:
    found = call("status", {"host": "you@example.com"})
    assert found["error"] == {
        "kind": "unreachable", "retry": True,
        "message": "can't reach you@example.com: ssh: connect to host example.com port 22: Connection refused",
    }


def test_progress_is_one_plain_line_per_step(host: Path) -> None:
    request = {"protocol": 1, "step": "stop", "server": "family-survival", "operation": None, "confirmed": False,
               "machine_settings": {}, "server_settings": {"folder": str(host / "server")}}
    done = subprocess.run([*PROGRAM, "stop"], input=json.dumps(request), capture_output=True, text=True, env=os.environ)
    assert done.stderr.splitlines() == ["stopping the server on this computer"]
    request["step"] = "status"
    quiet = subprocess.run([*PROGRAM, "status"], input=json.dumps(request), capture_output=True, text=True, env=os.environ)
    assert quiet.stderr == "", "quick reads say nothing"
