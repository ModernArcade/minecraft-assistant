"""The user's settings file (ADR-0018).

Settings resolve as: command-line flag, then environment variable, then this
file, then a built-in default. A missing file means every setting uses its
default. The format was signed off by the owner (ADR-0016).
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

CONFIG_ENV_VAR = "MINECRAFT_ASSISTANT_CONFIG"


class TrimSettings(BaseModel):
    """Defaults for world trimming."""

    model_config = ConfigDict(extra="forbid")

    min_inhabited_minutes: float = Field(
        default=5, ge=0, description="Keep chunks players spent at least this long near; 0 turns the rule off"
    )
    buffer_blocks: int = Field(
        default=32, ge=0, description="Buffer around protected areas that don't set their own"
    )


class DriverSettings(BaseModel):
    """One driver's settings for this machine; only the driver reads ``settings``."""

    model_config = ConfigDict(extra="forbid")

    path: str | None = Field(default=None, description="The driver program, when it isn't on the PATH")
    settings: dict[str, Any] = Field(default_factory=dict, description="Passed to the driver unread")


class Settings(BaseModel):
    """~/.config/minecraft-assistant/config.yaml. Every setting is optional."""

    model_config = ConfigDict(extra="forbid", title="config.yaml")

    schema_version: Literal[1] = 1
    worlds: str | None = None
    storage: str | None = None
    tmp_dir: str | None = None
    minecraft_eula: Literal["accepted"] | None = None
    minecraft_player: str | None = Field(
        default=None, pattern=r"^[A-Za-z0-9_]{3,16}$", description="Made operator on workbench servers"
    )
    schematics_dir: str | None = Field(
        default=None, description="Shared WorldEdit schematics; defaults to structures/ in the worlds repository"
    )
    scratch_dir: str | None = Field(
        default=None, description="Disposable work kept until you delete it; defaults to scratch/ in the tool's cache"
    )
    snapshots_dir: str | None = Field(
        default=None, description="Where snapshots go; defaults to snapshots/ in the tool's data folder"
    )
    conversions_dir: str | None = Field(
        default=None, description="Where converted worlds go without --output; defaults to conversions/ in the tool's data folder"
    )
    test_run_mode: Literal["ask", "always", "never"] | None = Field(
        default=None, description="Whether to test changes before deploying them; a server's instance.yaml wins; unset means ask"
    )
    max_forced_chunks: int = Field(
        default=256, ge=1, description="Most chunks world simulate keeps loaded at once"
    )
    trim: TrimSettings = Field(default_factory=TrimSettings)
    drivers: dict[str, DriverSettings] = Field(
        default_factory=dict, description="Settings for each external driver, by name"
    )

    def path(self, value: str | None) -> Path | None:
        return Path(value).expanduser() if value else None


class SettingsInvalid(Exception):
    def __init__(self, path: Path, problems: list[str]) -> None:
        super().__init__(f"{path}: {'; '.join(problems)}")
        self.path = path
        self.problems = problems


def config_path(env: Mapping[str, str]) -> Path:
    if env.get(CONFIG_ENV_VAR):
        return Path(env[CONFIG_ENV_VAR]).expanduser()
    base = env.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "minecraft-assistant" / "config.yaml"


def data_dir(env: Mapping[str, str]) -> Path:
    """Data the user keeps, such as snapshots: $XDG_DATA_HOME/minecraft-assistant."""
    base = env.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / "minecraft-assistant"


def load(env: Mapping[str, str] | None = None) -> Settings:
    path = config_path(os.environ if env is None else env)
    if not path.is_file():
        return Settings()
    try:
        raw: Any = YAML(typ="safe").load(path.read_text(encoding="utf-8"))
    except YAMLError as error:
        raise SettingsInvalid(path, [f"not valid YAML: {str(error).splitlines()[0]}"]) from error
    if raw is None:
        return Settings()
    if not isinstance(raw, dict):
        raise SettingsInvalid(path, ["must be a mapping of settings"])
    try:
        return Settings.model_validate(raw)
    except ValidationError as error:
        problems = []
        for issue in error.errors():
            where = ".".join(str(part) for part in issue["loc"])
            if issue["type"] == "extra_forbidden":
                problems.append(f"{where}: unknown setting")
            elif where == "minecraft_eula":
                problems.append("minecraft_eula: the only accepted value is accepted")
            else:
                problems.append(f"{where}: {issue['msg']}")
        raise SettingsInvalid(path, problems) from error
