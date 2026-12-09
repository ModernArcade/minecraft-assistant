"""This computer's id, so a server's files can say which computer runs it without naming the computer.

``machine.yaml`` sits beside the settings file and is never shared: ``id`` is random, made the first
time it's needed, and ``name`` is an optional label for messages ("gaming PC"), set by hand. A
worlds repository stores only the id.
"""

from __future__ import annotations

import os
import secrets
import socket
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from ruamel.yaml import YAML

from minecraft_assistant import settings as settings_file

MACHINE_FILE = "machine.yaml"


@dataclass(frozen=True)
class Machine:
    id: str
    name: str | None = None

    def __str__(self) -> str:
        return self.name or self.id


def machine_file(env: Mapping[str, str] | None = None) -> Path:
    return settings_file.config_path(os.environ if env is None else env).parent / MACHINE_FILE


def network_name() -> str:
    """The name earlier versions stored: still recognized, so their servers stay this computer's."""
    return socket.gethostname().split(".")[0]


def read_machine(env: Mapping[str, str] | None = None) -> Machine | None:
    """This computer's id and name, or None before one has been made."""
    path = machine_file(env)
    if not path.is_file():
        return None
    data = YAML(typ="safe").load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict) or not data.get("id"):
        return None
    name = data.get("name")
    return Machine(str(data["id"]), str(name) if name else None)


def this_machine(env: Mapping[str, str] | None = None) -> Machine:
    """This computer's id and name, making the id the first time."""
    if (found := read_machine(env)) is not None:
        return found
    path = machine_file(env)
    made = Machine(secrets.token_hex(6))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "# This computer's id for Minecraft Assistant. Never shared; keep it if you move this folder.\n"
        f"id: {made.id}\n# name: gaming PC   # optional, for messages\n",
        encoding="utf-8",
    )
    return made


def is_this_machine(value: str, env: Mapping[str, str] | None = None) -> bool:
    return value in (this_machine(env).id, network_name())
