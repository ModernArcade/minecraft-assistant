"""The localhost driver: a server run by Docker Compose on this computer.

Each server gets a folder in the data folder, ``servers/<id>/``, holding its
``compose.yaml``, a ``config/`` copy and ``data/`` (the server's ``/data``).
The world stays where its world profile says and is mounted. The driver
records which computer runs the server and refuses from any other, so a
worlds repository shared between computers never starts a second copy.
"""

from __future__ import annotations

import os
import re
import shutil
import socket
import subprocess
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from minecraft_assistant import settings as settings_file

COMPOSE = "compose.yaml"
PLAYERS = re.compile(r"There are (\d+) of a max of \d+ players online:?(.*)")


class DriverFailed(Exception):
    """A step that didn't work: ``kind`` is failed, not_supported, unreachable, busy or refused."""

    def __init__(self, kind: str, message: str, retry: bool = False) -> None:
        super().__init__(message)
        self.kind = kind
        self.retry = retry


def this_machine() -> str:
    return socket.gethostname().split(".")[0]


class Localhost:
    name = "localhost"

    def __init__(self, server_id: str, driver_settings: Mapping[str, Any], env: Mapping[str, str] | None = None) -> None:
        env = os.environ if env is None else env
        self.server_id = server_id
        self.settings = dict(driver_settings)
        configured = self.settings.get("data_path")
        self.folder = (
            Path(str(configured)).expanduser()
            if configured
            else settings_file.data_dir(env) / "servers" / server_id
        )
        self.compose_project = f"minecraft-{server_id}"

    # Everything that touches Docker goes through here, so tests can replace it.
    def docker(self, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        try:
            result = subprocess.run(
                ["docker", "compose", "--project-directory", str(self.folder), "-f", str(self.folder / COMPOSE), *args],
                capture_output=True, text=True, stdin=subprocess.DEVNULL,
            )
        except FileNotFoundError as error:
            raise DriverFailed("unreachable", "Docker isn't installed") from error
        if check and result.returncode != 0:
            lines = (result.stderr or result.stdout).strip().splitlines()
            raise DriverFailed("failed", f"docker compose {args[0]}: {lines[-1] if lines else 'failed'}")
        return result

    def wrong_machine(self) -> str | None:
        """The computer that runs this server, when it isn't this one."""
        machine = self.settings.get("machine")
        return str(machine) if machine and str(machine) != this_machine() else None

    def read_package(self) -> str | None:
        path = self.folder / COMPOSE
        return path.read_text(encoding="utf-8") if path.is_file() else None

    def write_package(self, text: str, config: Path | None) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        (self.folder / "data").mkdir(exist_ok=True)
        target = self.folder / "config"
        if target.exists():
            shutil.rmtree(target)
        if config and config.is_dir():
            shutil.copytree(config, target)
        else:
            target.mkdir()
        self.write_compose(text)

    def write_compose(self, text: str) -> None:
        """Replace compose.yaml in one step; a running server isn't affected."""
        partial = self.folder / f".{COMPOSE}.new"
        partial.write_text(text, encoding="utf-8")
        partial.replace(self.folder / COMPOSE)

    def running(self) -> bool:
        if self.read_package() is None:
            return False
        result = self.docker("ps", "--status", "running", "--quiet", check=False)
        return result.returncode == 0 and bool(result.stdout.strip())

    def console(self, service: str, command: str) -> str:
        return self.docker("exec", "-T", service, "rcon-cli", command).stdout

    def players(self, service: str) -> list[str] | None:
        try:
            reply = self.console(service, "list")
        except DriverFailed:
            return None
        match = PLAYERS.search(reply)
        if match is None:
            return None
        return [name.strip() for name in match.group(2).split(",") if name.strip()]

    def stop(self) -> None:
        if self.read_package() is not None:
            self.docker("stop")

    def start(self) -> None:
        self.docker("up", "--detach")

    def logs(self, service: str, since: str) -> str:
        return self.docker("logs", "--no-log-prefix", "--since", since, service, check=False).stdout

    def mods_folder(self) -> Path:
        return self.folder / "data" / "mods"
