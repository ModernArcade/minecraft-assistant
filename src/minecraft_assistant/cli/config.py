"""``minecraft-assistant config``: the user's settings and where each comes from."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import click

from minecraft_assistant import settings as settings_file
from minecraft_assistant.machine import machine_file, read_machine
from minecraft_assistant import tools, worlds
from minecraft_assistant.cli.base import HelpGroup, current_settings, json_option
from minecraft_assistant.cli.output import emit_json
from minecraft_assistant.world import records

GROUP_HELP = """
Show your settings and where each one comes from

USAGE
  minecraft-assistant config <command> [flags]

COMMANDS
  show  List every setting, its value, and where the value comes from

FLAGS
  -h, --help  Show help for a command

EXAMPLES
  $ minecraft-assistant config show
"""

SHOW_HELP = """
List every setting, its value, and where the value comes from

USAGE
  minecraft-assistant config show [flags]

FLAGS
  --json      Print the settings as JSON
  -h, --help  Show help for this command

EXAMPLES
  $ minecraft-assistant config show
  $ minecraft-assistant config show --json

NOTES
  Settings come from environment variables (paths only), then the settings
  file, then built-in defaults; flags on each command override them all. The
  file is ~/.config/minecraft-assistant/config.yaml, or the file named by
  MINECRAFT_ASSISTANT_CONFIG. Paths are shown expanded.

EXIT CODES
  0 shown   2 the settings file has problems
"""

Source = Literal["environment", "file", "default", "unset"]


@dataclass(frozen=True)
class Resolved:
    name: str
    value: Any
    source: Source
    note: str | None = None
    env_var: str | None = None

    def to_json(self) -> dict[str, Any]:
        return {"value": self.value, "source": self.source, **({"note": self.note} if self.note else {})}


def _path(value: str) -> str:
    return str(Path(value).expanduser().resolve())


def resolve(config: settings_file.Settings, env: Mapping[str, str]) -> list[Resolved]:
    """Every setting the file accepts, resolved as commands resolve it, without flags."""
    found: list[Resolved] = []
    for name, env_var, configured, note in (
        ("worlds", worlds.ENV_VAR, config.worlds, "found by searching up from the current folder"),
        ("storage", records.STORAGE_ENV_VAR, config.storage, None),
    ):
        if env.get(env_var):
            found.append(Resolved(name, _path(env[env_var]), "environment", env_var=env_var))
        elif configured:
            found.append(Resolved(name, _path(configured), "file"))
        else:
            found.append(Resolved(name, None, "default" if note else "unset", note))
    for name, configured, default, note in (
        ("tmp_dir", config.tmp_dir, None, "the system's temporary folder"),
        ("scratch_dir", config.scratch_dir, str((tools.cache_dir() / "scratch").resolve()), None),
        ("snapshots_dir", config.snapshots_dir, str((settings_file.data_dir(env) / "snapshots").resolve()), None),
        ("conversions_dir", config.conversions_dir, str((settings_file.data_dir(env) / "conversions").resolve()), None),
    ):
        if configured:
            found.append(Resolved(name, _path(configured), "file"))
        else:
            found.append(Resolved(name, default, "default", note))
    for name, configured in (
        ("minecraft_eula", config.minecraft_eula), ("minecraft_player", config.minecraft_player),
        ("test_run_mode", config.test_run_mode),
    ):
        found.append(Resolved(name, configured, "file") if configured else Resolved(name, None, "unset"))
    if config.schematics_dir:
        found.append(Resolved("schematics_dir", _path(config.schematics_dir), "file"))
    else:
        found.append(Resolved("schematics_dir", None, "default", "structures/ in the worlds repository"))
    found.append(Resolved(
        "max_forced_chunks", config.max_forced_chunks, "file" if "max_forced_chunks" in config.model_fields_set else "default"
    ))
    trim_set = config.trim.model_fields_set
    for field in ("min_inhabited_minutes", "buffer_blocks"):
        found.append(Resolved(f"trim.{field}", getattr(config.trim, field), "file" if field in trim_set else "default"))
    return found


@click.group("config", cls=HelpGroup, help_page=GROUP_HELP)
def group() -> None:
    pass


@group.command("show", help_page=SHOW_HELP)
@json_option
def show_command(as_json: bool) -> None:
    config = current_settings()
    path = settings_file.config_path(os.environ)
    found = resolve(config, os.environ)
    computer = read_machine(os.environ)
    if as_json:
        emit_json({"file": str(path), "file_exists": path.is_file(), "settings": {r.name: r.to_json() for r in found},
                   "machine": {"file": str(machine_file(os.environ)), "id": computer.id if computer else None,
                               "name": computer.name if computer else None}})
        return
    rows = []
    for r in found:
        if r.source == "unset":
            rows.append((r.name, "not set", ""))
            continue
        value = str(r.value) if r.value is not None else r.note or ""
        where = {"environment": f"environment {r.env_var}", "file": "config file", "default": "default"}[r.source]
        rows.append((r.name, value, where))
    names = max(len(name) for name, _, _ in rows)
    values = max(len(value) for _, value, _ in rows)
    lines = [f"{name.ljust(names)}  {value.ljust(values)}  {where}".rstrip() for name, value, where in rows]
    missing = "" if path.is_file() else "  (not found: defaults apply)"
    if computer is None:
        about = "no id yet: one is made the first time a server is deployed here"
    else:
        about = f"id {computer.id}" + (f", called {computer.name}" if computer.name else ", no name (add name: to the file)")
    click.echo("\n".join([f"config file  {path}{missing}", f"this computer  {about}  ({machine_file(os.environ)})", "", *lines]))
