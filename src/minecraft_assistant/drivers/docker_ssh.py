"""minecraft-assistant-driver-docker-ssh: a server run by Docker Compose on another machine, over SSH.

The reference external driver. It uses only Python's standard library and imports nothing from
Minecraft Assistant: everything it knows comes from the driver protocol (version 1), so it's also the
example to copy when writing a driver for another setup. Every step is a shell command run with
``ssh <host>``; files travel over the same connection as tar streams. The host needs SSH and Docker,
nothing else.

Settings, from the server's ``instance.yaml`` (``driver_settings``):

- ``host``: the SSH destination, as typed after ``ssh``. Left out, the commands run on this computer
  instead, which is how the live tests prove the protocol against real Docker.
- ``folder``: where the server lives on the host; default
  ``~/.local/share/minecraft-assistant/servers/<server>``, the localhost driver's layout.
- ``world_path``: the world folder on the host; default ``<folder>/world``.

Snapshots are tar archives in ``<folder>/snapshots/``, on the same machine as the server, so they
protect against mistakes, not against losing the machine. A restore keeps the world it replaced, as
``<world>.replaced-<operation>``, until the next restore.
"""

from __future__ import annotations

import json
import shlex
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path
from typing import Any

PROTOCOL = 1
VERSION = "0.1.0"
SERVICE = "minecraft"
STEPS = [
    {"step": "describe"}, {"step": "placement"}, {"step": "status"}, {"step": "stop"}, {"step": "start"},
    {"step": "console"}, {"step": "logs"}, {"step": "read_package"}, {"step": "deploy_package"},
    {"step": "snapshot", "note": "a tar archive of the world folder, on the same machine"},
    {"step": "restore"}, {"step": "read_world_file"},
]
NONE = "__minecraft_assistant_none__"
# What each step tells the person while it runs; quick reads say nothing.
PROGRESS = {
    "deploy_package": "putting the server package in place",
    "start": "starting the server",
    "stop": "stopping the server",
    "snapshot": "taking a snapshot of the world",
    "restore": "putting the world back from a snapshot",
}


class Failed(Exception):
    def __init__(self, kind: str, message: str, retry: bool = False) -> None:
        super().__init__(message)
        self.kind, self.retry = kind, retry


def path(value: str) -> str:
    """A path for the remote shell: quoted, with a leading ~ left for the shell to expand."""
    if value == "~":
        return '"$HOME"'
    if value.startswith("~/"):
        return '"$HOME"/' + shlex.quote(value[2:])
    return shlex.quote(value)


class Host:
    def __init__(self, request: dict[str, Any]) -> None:
        settings = request.get("server_settings") or {}
        self.server = str(request["server"])
        self.host = settings.get("host")
        self.folder = str(settings.get("folder") or f"~/.local/share/minecraft-assistant/servers/{self.server}")
        self.world = str(settings.get("world_path") or f"{self.folder}/world")

    def run(self, script: str, data: bytes | None = None) -> bytes:
        command = ["ssh", "-o", "BatchMode=yes", str(self.host), script] if self.host else ["sh", "-c", script]
        try:
            done = subprocess.run(command, input=data, capture_output=True)
        except FileNotFoundError as error:
            raise Failed("failed", f"{command[0]} isn't installed on this computer") from error
        if done.returncode != 0:
            lines = done.stderr.decode(errors="replace").strip().splitlines()
            why = lines[-1] if lines else f"exit code {done.returncode}"
            if self.host and done.returncode == 255:
                raise Failed("unreachable", f"can't reach {self.host}: {why}", retry=True)
            raise Failed("failed", why)
        return done.stdout

    def compose(self, *args: str) -> str:
        folder = path(self.folder)
        return f"docker compose --project-directory {folder} -f {folder}/compose.yaml " + " ".join(args)


def handle(step: str, request: dict[str, Any]) -> dict[str, Any]:
    host = Host(request)
    if step in PROGRESS:
        print(f"{PROGRESS[step]} on {host.host or 'this computer'}", file=sys.stderr)
    folder, world = path(host.folder), path(host.world)
    operation = request.get("operation")
    if step == "describe":
        return {"protocol": PROTOCOL, "name": "docker-ssh", "version": VERSION, "steps": STEPS}
    if step == "placement":
        resolved = host.run(f"echo {world}").decode().strip()
        return {"compose_project_name": f"minecraft-{host.server}", "world_path": resolved}
    if step == "read_package":
        found = host.run(f"if [ -f {folder}/compose.yaml ]; then cat {folder}/compose.yaml; else printf {NONE}; fi")
        text = found.decode()
        return {"compose": None if text == NONE else text}
    if step == "deploy_package":
        host.run(f"mkdir -p {folder}/data {world} && cat > {folder}/.compose.yaml.new && "
                 f"mv {folder}/.compose.yaml.new {folder}/compose.yaml", request["compose"].encode())
        if request.get("config"):
            with tempfile.TemporaryFile() as bundle:
                with tarfile.open(fileobj=bundle, mode="w") as tar:
                    tar.add(request["config"], arcname=".")
                bundle.seek(0)
                host.run(f"rm -rf {folder}/config && mkdir -p {folder}/config && tar xf - -C {folder}/config", bundle.read())
        return {}
    if step == "status":
        found = host.run(f"if [ -f {folder}/compose.yaml ]; then {host.compose('ps', '--status', 'running', '--quiet')}; fi")
        return {"running": bool(found.strip())}
    if step == "stop":
        host.run(f"if [ -f {folder}/compose.yaml ]; then {host.compose('stop')}; fi")
        return {}
    if step == "start":
        host.run(host.compose("up", "--detach"))
        return {}
    if step == "console":
        reply = host.run(host.compose("exec", "-T", SERVICE, "rcon-cli", shlex.quote(str(request["command"]))))
        return {"reply": reply.decode(errors="replace")}
    if step == "logs":
        log = host.run(host.compose("logs", "--no-log-prefix", "--since", shlex.quote(str(request["since"])), SERVICE))
        return {"log": log.decode(errors="replace")}
    if step == "snapshot":
        archive = f"{folder}/snapshots/{shlex.quote(str(operation))}.tar.gz"
        host.run(f"mkdir -p {folder}/snapshots && if [ ! -f {archive} ]; then "
                 f"tar czf {archive}.partial -C {world} . && mv {archive}.partial {archive}; fi")
        return {"snapshot": f"{operation}.tar.gz"}
    if step == "restore":
        if not request.get("confirmed"):
            raise Failed("refused", "restoring replaces the world, so it needs confirming")
        name = str(request["snapshot"])
        if "/" in name or name.startswith("."):
            raise Failed("refused", f"{name} isn't a snapshot id")
        archive = f"{folder}/snapshots/{shlex.quote(name)}"
        restoring = path(f"{host.world}.restoring-{operation}")
        replaced = path(f"{host.world}.replaced-{operation}")
        host.run(f"test -f {archive} && rm -rf {restoring} && mkdir -p {restoring} && tar xzf {archive} -C {restoring} && "
                 f"rm -rf {world}.replaced-* && if [ -d {world} ]; then mv {world} {replaced}; fi && mv {restoring} {world}")
        return {}
    if step == "read_world_file":
        relative = str(request["path"])
        if relative.startswith("/") or ".." in Path(relative).parts:
            raise Failed("refused", f"{relative} isn't inside the world folder")
        target = f"{world}/{shlex.quote(relative)}"
        encoded = host.run(f"if [ -f {target} ]; then base64 < {target}; else printf {NONE}; fi").decode().strip()
        return {"content": None if encoded == NONE else "".join(encoded.split())}
    raise Failed("not_supported", f"the docker-ssh driver has no {step} step")


def main() -> None:
    step = sys.argv[1] if len(sys.argv) > 1 else "describe"
    request = json.load(sys.stdin)
    try:
        result = {"ok": True, **handle(step, request)}
    except Failed as error:
        result = {"ok": False, "error": {"kind": error.kind, "message": str(error), "retry": error.retry}}
    json.dump(result, sys.stdout)


if __name__ == "__main__":
    main()
