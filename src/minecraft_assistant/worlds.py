"""Locate and validate the worlds repository (ADR-0009).

The worlds repository is found by, in order: an explicit path, the
``MINECRAFT_WORLDS`` environment variable, the settings file, then the nearest
ancestor of the current directory containing the marker file (ADR-0018).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, ValidationError
from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

from minecraft_assistant.messages import message
from minecraft_assistant.server.blueprint import check_servers

MARKER = "minecraft-worlds.yaml"
ENV_VAR = "MINECRAFT_WORLDS"
SCHEMA_VERSION = 1

Source = Literal["flag", "env", "config", "search"]


class WorldsConfig(BaseModel):
    """The minecraft-worlds.yaml marker file that identifies a worlds repository."""

    model_config = ConfigDict(extra="forbid", title="minecraft-worlds.yaml")

    schema_version: Literal[1]


@dataclass(frozen=True)
class Located:
    path: Path
    source: Source


class WorldsNotFound(Exception):
    """No worlds repository could be located."""

    def __init__(self, searched_from: Path) -> None:
        super().__init__(f"no {MARKER} in {searched_from} or above")
        self.searched_from = searched_from


class NotAWorldsRepository(Exception):
    """An explicitly supplied path is not a worlds repository."""

    def __init__(self, path: Path, source: Source, missing: bool) -> None:
        reason = "does not exist" if missing else f"has no {MARKER}"
        super().__init__(f"{path} {reason}")
        self.path = path
        self.source = source
        self.missing = missing


def locate(
    explicit: str | None, env: Mapping[str, str], cwd: Path, configured: str | None = None
) -> Located:
    candidates: list[tuple[str | None, Source]] = [
        (explicit, "flag"),
        (env.get(ENV_VAR), "env"),
        (configured, "config"),
    ]
    for value, source in candidates:
        if value:
            path = Path(value).expanduser().resolve()
            if not path.is_dir():
                raise NotAWorldsRepository(path, source, missing=True)
            if not (path / MARKER).is_file():
                raise NotAWorldsRepository(path, source, missing=False)
            return Located(path, source)
    start = cwd.resolve()
    for folder in (start, *start.parents):
        if (folder / MARKER).is_file():
            return Located(folder, "search")
    raise WorldsNotFound(start)


@dataclass
class CheckResult:
    path: Path
    messages: list[dict[str, str]] = field(default_factory=list)

    @property
    def valid(self) -> bool:
        return not any(m["level"] == "error" for m in self.messages)


def check(path: Path) -> CheckResult:
    """Check the marker file, then every server's blueprint and instance file."""
    result = CheckResult(path)
    _check_marker(path, result)
    if result.valid:
        result.messages += check_servers(path).messages
    return result


def _check_marker(path: Path, result: CheckResult) -> None:
    def problem(text: str) -> None:
        result.messages.append(message("error", text, MARKER))
    try:
        raw: Any = YAML(typ="safe").load((path / MARKER).read_text(encoding="utf-8"))
    except YAMLError as error:
        problem(f"not valid YAML: {_first_line(error)}")
        return
    if not isinstance(raw, dict):
        problem("must be a mapping of settings")
        return
    version = raw.get("schema_version")
    if version is None:
        problem("no schema_version")
        return
    if version != SCHEMA_VERSION:
        problem(f"schema_version {version}: this version of minecraft-assistant reads {SCHEMA_VERSION}")
        return
    try:
        WorldsConfig.model_validate(raw)
    except ValidationError as error:
        for issue in error.errors():
            where = ".".join(str(part) for part in issue["loc"])
            text = "unknown setting" if issue["type"] == "extra_forbidden" else issue["msg"]
            problem(f"{where}: {text}")


def _first_line(error: YAMLError) -> str:
    return str(error).strip().splitlines()[0]
