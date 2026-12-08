"""The manual driver: the person does each step, and deploy waits for them.

It can't see or touch the server, so every step that acts on it is ``not_supported``, and deploy
hands it to the person with exact instructions (``server deploy --resume`` carries on). It keeps the
package it last handed over in this computer's data folder, so the next deploy changes only Minecraft
Assistant's part of it. The world's path on the server's machine comes from ``instance.yaml``:
``driver_settings: {world_path: ...}``.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path, PurePosixPath
from typing import Any, NoReturn

from minecraft_assistant import settings as settings_file
from minecraft_assistant.server.localhost import COMPOSE, DriverFailed
from minecraft_assistant.server.package import Placement

STEPS = ["describe", "placement", "read_package"]


def handed_over(data: Path, server_id: str) -> Path:
    """Where a package goes when the person puts it in place: on this computer, for them to copy."""
    return data / "servers" / server_id / "package"


class Manual:
    name = "manual"

    def __init__(self, server_id: str, driver_settings: Mapping[str, Any], env: Mapping[str, str] | None = None) -> None:
        env = os.environ if env is None else env
        self.server_id = server_id
        self.world_path = driver_settings.get("world_path")
        self.folder = handed_over(settings_file.data_dir(env), server_id)

    def _by_hand(self, step: str) -> NoReturn:
        raise DriverFailed("not_supported", f"the manual driver leaves {step.replace('_', ' ')} to you")

    def wrong_machine(self) -> str | None:
        return None

    def placement(self) -> Placement:
        if not self.world_path:
            raise DriverFailed(
                "failed", "the manual driver needs world_path in instance.yaml's driver_settings: "
                "where the world folder is on the server's machine")
        return Placement(f"minecraft-{self.server_id}", PurePosixPath(str(self.world_path)))

    def read_package(self) -> str | None:
        path = self.folder / COMPOSE
        return path.read_text(encoding="utf-8") if path.is_file() else None

    def deploy_package(self, text: str, config: Path | None, operation: str | None = None) -> str | None:
        self._by_hand("deploy_package")

    def running(self) -> bool:
        self._by_hand("status")

    def console(self, service: str, command: str) -> str:
        self._by_hand("console")

    def players(self, service: str) -> list[str] | None:
        return None

    def stop(self) -> None:
        self._by_hand("stop")

    def start(self) -> None:
        self._by_hand("start")

    def logs(self, service: str, since: str) -> str:
        self._by_hand("logs")

    def read_world_file(self, path: str) -> bytes | None:
        self._by_hand("read_world_file")

    def snapshot(self, label: str, operation: str) -> dict[str, str]:
        self._by_hand("snapshot")

    def check_snapshot(self, snapshot_id: str) -> str | None:
        return None

    def restore(self, snapshot_id: str, operation: str) -> None:
        self._by_hand("restore")

    def forget_replaced(self) -> None:
        pass

    def installed_mods(self) -> set[str] | None:
        return None
