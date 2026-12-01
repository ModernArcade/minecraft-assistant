"""A disposable WorldEdit server for copying structures between Java worlds.

The workbench opens a verified copy of a world on a Fabric server with only
Fabric API and WorldEdit, at exactly the world's own Minecraft version. The
player joins with a normal client and uses WorldEdit by hand. Schematics are
saved to a folder shared by every session, which is how a structure moves from
one world to another.

Sessions are tracked only through labels on their containers. The server's own
files live in an anonymous volume removed at stop; only the world copy and the
schematics folder persist. Output formats were signed off by the owner
(ADR-0016).
"""

from __future__ import annotations

import json
import re
import secrets
import socket
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any

from minecraft_assistant import containers, modrinth
from minecraft_assistant.world import loadtest

PURPOSE = "workbench"
LABEL_SESSION = "minecraft-assistant.session"
LABEL_WORLD = "minecraft-assistant.world"
WORLDEDIT_SCHEMATICS = "/data/config/worldedit/schematics"
PORTS = range(25570, 25600)


class NoFreePort(Exception):
    pass


class WorkbenchFailed(Exception):
    def __init__(self, message: str, log_tail: str) -> None:
        super().__init__(message)
        self.log_tail = log_tail


@dataclass(frozen=True)
class Session:
    name: str
    world: Path
    address: str


def free_port(candidates: range = PORTS) -> int:
    for port in candidates:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            try:
                probe.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    raise NoFreePort(f"no free port between {candidates.start} and {candidates.stop - 1}")


def session_name(world: Path) -> str:
    stem = re.sub(r"[^a-z0-9-]+", "-", world.name.lower()).strip("-") or "world"
    return f"{stem}-{secrets.token_hex(2)}"


def resolve_mods(minecraft_version: str) -> list[modrinth.ProjectVersion]:
    return [
        modrinth.release_for("fabric-api", "fabric", minecraft_version),
        modrinth.release_for("worldedit", "fabric", minecraft_version),
    ]


def start_args(
    session: str,
    world: Path,
    schematics: Path,
    minecraft_version: str,
    player: str,
    port: int,
    mods: list[modrinth.ProjectVersion],
) -> list[str]:
    image = loadtest.image_for(minecraft_version)
    containers.check_pinned(image)
    env = {
        "EULA": "TRUE",
        "TYPE": "FABRIC",
        "VERSION": minecraft_version,
        "LEVEL": "world",
        "MEMORY": "2G",
        "OPS": player,
        "MODRINTH_PROJECTS": ",".join(f"{m.project}:{m.version_id}" for m in mods),
        "MOTD": "minecraft-assistant workbench",
    }
    args = [
        "docker", "run", "--detach", "--name", f"minecraft-assistant-workbench-{session}",
        "--label", f"{containers.LABEL}={PURPOSE}",
        "--label", f"{LABEL_SESSION}={session}",
        "--label", f"{LABEL_WORLD}={world}",
        "--publish", f"127.0.0.1:{port}:25565",
        "--volume", "/data",
    ]
    for key, value in sorted(env.items()):
        args += ["--env", f"{key}={value}"]
    for mount in (
        containers.Mount(world, "/data/world", read_only=False),
        containers.Mount(schematics, WORLDEDIT_SCHEMATICS, read_only=False),
    ):
        args += ["--mount", containers.mount_spec(mount)]
    return [*args, image]


def run(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, capture_output=True, text=True)


def running_sessions(runner: Callable[[list[str]], subprocess.CompletedProcess[str]] = run) -> list[dict[str, str]]:
    ids = runner(["docker", "ps", "--quiet", "--filter", f"label={containers.LABEL}={PURPOSE}"]).stdout.split()
    if not ids:
        return []
    details = json.loads(runner(["docker", "inspect", *ids]).stdout or "[]")
    sessions = []
    for item in details:
        labels = item.get("Config", {}).get("Labels", {}) or {}
        bindings = (item.get("NetworkSettings", {}).get("Ports") or {}).get("25565/tcp") or []
        port = bindings[0].get("HostPort") if bindings else None
        sessions.append({
            "session": labels.get(LABEL_SESSION, ""),
            "world": labels.get(LABEL_WORLD, ""),
            "address": f"localhost:{port}" if port else "",
            "container": item.get("Name", "").lstrip("/"),
        })
    return sorted(sessions, key=lambda s: s["session"])


def wait_until_ready(container: str, docker: loadtest.Docker, timeout: float, poll: float = 3) -> str:
    deadline = time.monotonic() + timeout
    while True:
        log = docker.logs(container)
        match = loadtest.READY.search(log)
        if match:
            return match.group(0)
        if not docker.running(container) or time.monotonic() > deadline:
            raise WorkbenchFailed("the workbench server did not start", log[-3000:])
        time.sleep(poll)


def start_payload(session: Session, minecraft_version: str, player: str, schematics: Path, image: str, digest: str | None, mods: list[modrinth.ProjectVersion]) -> dict[str, Any]:
    return {
        "session": session.name,
        "world": str(session.world),
        "address": session.address,
        "minecraft_version": minecraft_version,
        "op": player,
        "schematics": str(schematics),
        "server": {"image": image, "image_digest": digest},
        "mods": [{"project": m.project, "version": m.version, "version_id": m.version_id} for m in mods],
    }


def fix_permissions(container: str, runner: Callable[[list[str]], subprocess.CompletedProcess[str]] | None = None) -> None:
    """Give the server's user WorldEdit's config folder.

    Docker creates the folders above the schematics mount as root, and the
    server doesn't run as root, so WorldEdit couldn't write there and every
    command failed while printing its reply.
    """
    (runner or run)(["docker", "exec", "--user", "root", container, "chown", "--reference=/data", "/data/config", "/data/config/worldedit"])


def cheatsheet() -> str:
    """The WorldEdit commands printed when a workbench starts; edit data/worldedit-cheatsheet.txt."""
    return resources.files("minecraft_assistant").joinpath("data/worldedit-cheatsheet.txt").read_text(encoding="utf-8")


def stop(container: str, runner: Callable[[list[str]], subprocess.CompletedProcess[str]] = run) -> None:
    """Stop gracefully so the server saves the world, then remove it and its volume."""
    runner(["docker", "stop", "--time", "60", container])
    runner(["docker", "rm", "--volumes", container])
