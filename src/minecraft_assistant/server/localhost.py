"""The localhost driver: a server run by Docker Compose on this computer.

Each server gets a folder in the data folder, ``servers/<id>/``, holding its
``compose.yaml``, a ``config/`` copy and ``data/`` (the server's ``/data``).
The world stays where its world profile says and is mounted. The driver
records which computer runs the server and refuses from any other, so a
worlds repository shared between computers never starts a second copy.

It meets the same steps as an external driver (see external.py): here the
world is a folder on this computer, so snapshots are verified archives in the
snapshots folder, and putting one back unpacks it beside the world first.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tarfile
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from minecraft_assistant import settings as settings_file
from minecraft_assistant.machine import is_this_machine
from minecraft_assistant.server.package import Placement, linux_ids
from minecraft_assistant.world import snapshot as snapshots

COMPOSE = "compose.yaml"
PLAYERS = re.compile(r"There are (\d+) of a max of \d+ players online:?(.*)")


class DriverFailed(Exception):
    """A step that didn't work: ``kind`` is failed, not_supported, unreachable, busy or refused."""

    def __init__(self, kind: str, message: str, retry: bool = False) -> None:
        super().__init__(message)
        self.kind = kind
        self.retry = retry


def parse_players(reply: str) -> list[str] | None:
    """Who is online, from the reply to the list command; None when the reply isn't one."""
    match = PLAYERS.search(reply)
    if match is None:
        return None
    return [name.strip() for name in match.group(2).split(",") if name.strip()]


class Localhost:
    name = "localhost"

    def __init__(
        self, server_id: str, driver_settings: Mapping[str, Any], env: Mapping[str, str] | None = None,
        world: Path | None = None, snapshots_dir: Path | None = None,
    ) -> None:
        env = os.environ if env is None else env
        self.env = env
        self.world = world
        self.snapshots_dir = snapshots_dir
        self.replaced: Path | None = None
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
        """The id of the computer that runs this server, when it isn't this one."""
        machine = self.settings.get("machine")
        return str(machine) if machine and not is_this_machine(str(machine), self.env) else None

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
        return parse_players(reply)

    def stop(self) -> None:
        if self.read_package() is not None:
            self.docker("stop")

    def start(self) -> None:
        self.docker("up", "--detach")

    def logs(self, service: str, since: str) -> str:
        return self.docker("logs", "--no-log-prefix", "--since", since, service, check=False).stdout

    def mods_folder(self) -> Path:
        return self.folder / "data" / "mods"

    # The steps deploy uses, as every driver offers them.

    def placement(self) -> Placement:
        assert self.world is not None
        ids = linux_ids()
        return Placement(self.compose_project, self.world.resolve(), *(ids if ids else (None, None)))

    def deploy_package(self, text: str, config: Path | None, operation: str | None = None) -> str | None:
        """Put the package in place; without ``config``, the server's config stays as it is. The image was
        pulled here before the deploy began, so its digest is already known: returns None."""
        if self.world is not None:
            self.world.mkdir(parents=True, exist_ok=True)
        if config is None:
            self.write_compose(text)
        else:
            self.write_package(text, config)
        return None

    def read_world_file(self, path: str) -> bytes | None:
        assert self.world is not None
        target = (self.world / path).resolve()
        if not target.is_relative_to(self.world.resolve()):
            raise DriverFailed("refused", f"{path} isn't inside the world folder")
        return target.read_bytes() if target.is_file() else None

    def snapshot(self, label: str, operation: str) -> dict[str, str]:
        assert self.world is not None and self.snapshots_dir is not None
        made = snapshots.create(self.world, self.snapshots_dir, datetime.strptime(operation, "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC))
        return {"driver": self.name, "id": made.archive.name}

    def check_snapshot(self, snapshot_id: str) -> str | None:
        """Why a snapshot can't be put back, or None."""
        assert self.snapshots_dir is not None
        archive = self.snapshots_dir / snapshot_id
        if not archive.is_file():
            return f"the snapshot {snapshot_id} isn't in {self.snapshots_dir} any more, so the world can't be put back"
        if problems := snapshots.verify(archive).problems:
            return f"the snapshot {snapshot_id} doesn't match its checksums: {problems[0]}"
        return None

    def restore(self, snapshot_id: str, operation: str) -> None:
        """Unpack the snapshot beside the world, then swap it in; the replaced world waits for forget_replaced."""
        assert self.world is not None and self.snapshots_dir is not None
        restoring = self.world.with_name(f"{self.world.name}.restoring-{operation}")
        with tarfile.open(self.snapshots_dir / snapshot_id, "r:gz") as tar:
            tar.extractall(restoring, filter="data")
        if self.world.exists():
            self.replaced = self.world.with_name(f"{self.world.name}.replaced-{operation}")
            self.world.rename(self.replaced)
        restoring.rename(self.world)

    def forget_replaced(self) -> None:
        """Remove the world a restore replaced, once the restored one passed its checks."""
        if self.replaced is not None:
            shutil.rmtree(self.replaced)
            self.replaced = None

    def installed_mods(self) -> set[str] | None:
        """The mod files in the server's mods folder."""
        folder = self.mods_folder()
        return {p.name for p in folder.glob("*.jar")} if folder.is_dir() else set()
