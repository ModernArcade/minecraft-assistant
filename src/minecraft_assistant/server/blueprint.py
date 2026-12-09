"""Server blueprints and instance files: ``servers/<folder>/blueprint.yaml`` and
``instance.yaml`` in a worlds repository.

A blueprint is a server's Minecraft truth: what it runs, its settings, which
world it plays, and what it expects. ``instance.yaml`` says where and how it
runs. Both layouts were signed off by the owner (ADR-0016); see
docs/design/server-management.md.

Unknown fields are warnings, not errors, so a newer file still loads. A few
``server.properties`` settings are refused because another field, or the
infrastructure, owns what they control.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

from minecraft_assistant.messages import message
from minecraft_assistant.paths import PathEscape, resolve_within
from minecraft_assistant.world.records import ID_PATTERN, record_path

SERVERS = "servers"
BLUEPRINT = "blueprint.yaml"
INSTANCE = "instance.yaml"

# Settings another field or the infrastructure owns, with where each belongs.
REFUSED_SETTINGS = {
    "server-port": "ports go in expects.ports; exposing them is the infrastructure's job",
    "query.port": "ports go in expects.ports; exposing them is the infrastructure's job",
    "rcon.port": "ports go in expects.ports; exposing them is the infrastructure's job",
    "rcon.password": "console access is the driver's job, and passwords never go in these files",
    "enable-rcon": "console access is the driver's job",
    "level-name": "the world is chosen by world",
}

Setting = str | int | float | bool


class _Open(BaseModel):
    """Keeps unknown fields, so they can be reported as warnings."""

    model_config = ConfigDict(extra="allow")


class ModLoader(_Open):
    type: Literal["fabric", "neoforge"]
    version: str = Field(min_length=1)


class Minecraft(_Open):
    edition: Literal["java"]
    version: str = Field(min_length=1, description="Exact Minecraft version, quoted")
    mod_loader: ModLoader | None = None


class Port(_Open):
    port: int = Field(ge=1, le=65535)
    protocol: Literal["tcp", "udp"]
    label: str | None = None


MEMORY_PATTERN = r"^[1-9][0-9]*[MG]$"


class Expects(_Open):
    memory: str = Field(pattern=MEMORY_PATTERN, description="Such as 3G or 1536M")
    ports: list[Port] = Field(min_length=1)


class Recommends(_Open):
    memory: str | None = Field(default=None, pattern=MEMORY_PATTERN)
    ports: list[Port] | None = None


class Blueprint(_Open):
    """servers/<folder>/blueprint.yaml in a worlds repository."""

    model_config = ConfigDict(extra="allow", title="blueprint.yaml")

    schema_version: Literal[1]
    id: str = Field(pattern=ID_PATTERN)
    name: str | None = None
    description: str | None = None
    minecraft: Minecraft
    pack: str | None = Field(default=None, description="The packwiz pack folder, relative to the blueprint")
    settings: dict[str, Setting] = Field(default_factory=dict)
    world: str = Field(pattern=ID_PATTERN)
    expects: Expects
    recommends: Recommends | None = None


class Instance(_Open):
    """servers/<folder>/instance.yaml in a worlds repository."""

    model_config = ConfigDict(extra="allow", title="instance.yaml")

    schema_version: Literal[1]
    driver: str = Field(pattern=ID_PATTERN)
    driver_settings: dict[str, Any] = Field(default_factory=dict)
    test_run_mode: Literal["ask", "always", "never"] | None = None
    test_run_location: Literal["localhost", "host"] | None = None


@dataclass
class ServerCheck:
    messages: list[dict[str, str]] = field(default_factory=list)

    def error(self, file: str, text: str) -> None:
        self.messages.append(message("error", text, file))

    def warning(self, file: str, text: str) -> None:
        self.messages.append(message("warning", text, file))

    @property
    def problems(self) -> list[str]:
        return [f"{m['file']}: {m['text']}" for m in self.messages if m["level"] == "error"]

    @property
    def warnings(self) -> list[str]:
        return [f"{m['file']}: {m['text']}" for m in self.messages if m["level"] == "warning"]


def check_servers(repo: Path) -> ServerCheck:
    """Check every blueprint and instance file under ``servers/``."""
    result = ServerCheck()
    owners: dict[str, str] = {}
    players: dict[str, str] = {}  # world: the server that plays it
    root = repo / SERVERS
    folders = sorted(p for p in root.iterdir() if p.is_dir()) if root.is_dir() else []
    for folder in folders:
        where = f"{SERVERS}/{folder.name}"
        blueprint_file = folder / BLUEPRINT
        if not blueprint_file.is_file():
            result.warning(where, f"no {BLUEPRINT}, so it isn't a server")
            continue
        blueprint = _load(blueprint_file, Blueprint, f"{where}/{BLUEPRINT}", result)
        if isinstance(blueprint, Blueprint):
            _check_blueprint(repo, folder, blueprint, f"{where}/{BLUEPRINT}", result)
            if blueprint.id in owners:
                result.error(
                    f"{where}/{BLUEPRINT}",
                    f"id {blueprint.id} is also used by {owners[blueprint.id]}; give each server its own id",
                )
            else:
                owners[blueprint.id] = where
            if blueprint.world in players:
                result.error(
                    f"{where}/{BLUEPRINT}",
                    f"world {blueprint.world} is also played by {players[blueprint.world]}; two servers on one world "
                    "save over each other's changes, so give each its own world",
                )
            else:
                players[blueprint.world] = where
        instance_file = folder / INSTANCE
        if instance_file.is_file():
            _load(instance_file, Instance, f"{where}/{INSTANCE}", result)
    return result


def _load(path: Path, model: type[BaseModel], where: str, result: ServerCheck) -> BaseModel | None:
    try:
        raw: Any = YAML(typ="safe").load(path.read_text(encoding="utf-8"))
    except YAMLError as error:
        result.error(where, f"not valid YAML: {str(error).strip().splitlines()[0]}")
        return None
    if not isinstance(raw, dict):
        result.error(where, "must be a mapping of fields")
        return None
    version = raw.get("schema_version")
    if version != 1:
        found = "no schema_version" if version is None else f"schema_version {version}"
        result.error(where, f"{found}: this version of minecraft-assistant reads 1")
        return None
    try:
        loaded = model.model_validate(raw)
    except ValidationError as error:
        for issue in error.errors():
            result.error(where, f"{_location(issue['loc'])}: {_message(issue)}")
        return None
    for name in _unknown_fields(loaded):
        result.warning(where, f"{name}: unknown field")
    return loaded


def _check_blueprint(repo: Path, folder: Path, blueprint: Blueprint, where: str, result: ServerCheck) -> None:
    if blueprint.id != folder.name:
        result.warning(where, f"the folder is {folder.name} but the id is {blueprint.id}")
    for key, reason in REFUSED_SETTINGS.items():
        if key in blueprint.settings:
            result.error(where, f"settings: {key} can't be set here: {reason}")
    has_loader = blueprint.minecraft.mod_loader is not None
    if has_loader != (blueprint.pack is not None):
        result.error(where, "a modded server has both minecraft.mod_loader and pack; a vanilla server has neither")
    if blueprint.pack is not None:
        try:
            pack = resolve_within(folder, blueprint.pack)
        except PathEscape:
            result.error(where, f"pack: {blueprint.pack} is outside the server's folder")
        else:
            if not (pack / "pack.toml").is_file():
                result.error(where, f"pack: {blueprint.pack} has no pack.toml")
    if not record_path(repo, blueprint.world).is_file():
        result.error(where, f"world: no world profile named {blueprint.world}")


def _unknown_fields(model: BaseModel, prefix: str = "") -> Iterator[str]:
    for name in model.model_extra or {}:
        yield f"{prefix}{name}"
    for name, value in model:
        if name == "settings" or name == "driver_settings":
            continue
        items = value if isinstance(value, list) else [value]
        for index, item in enumerate(items):
            if isinstance(item, BaseModel):
                where = f"{name}[{index}]" if isinstance(value, list) else name
                yield from _unknown_fields(item, f"{prefix}{where}.")


def _location(loc: tuple[int | str, ...]) -> str:
    return "".join(f"[{part}]" if isinstance(part, int) else f".{part}" for part in loc).lstrip(".")


def _message(issue: Any) -> str:
    if issue["loc"][-1:] == ("version",) and issue["type"] == "string_type":
        return "must be quoted text, such as \"1.21.1\""
    return str(issue["msg"])


class ServerNotFound(Exception):
    pass


class InvalidBlueprint(Exception):
    pass


class WorldInUse(Exception):
    def __init__(self, world: str, servers: list[str]) -> None:
        super().__init__(f"{world} is played by {', '.join(servers)}")
        self.world, self.servers = world, servers


def servers_on_world(repo: Path, world: str) -> list[str]:
    """The ids of the servers whose blueprint plays this world."""
    root = repo / SERVERS
    found = []
    for path in sorted(root.glob(f"*/{BLUEPRINT}")) if root.is_dir() else []:
        try:
            raw = YAML(typ="safe").load(path.read_text(encoding="utf-8"))
        except YAMLError:
            continue
        if isinstance(raw, dict) and raw.get("world") == world:
            found.append(str(raw.get("id", path.parent.name)))
    return found


def find(repo: Path, server_id: str) -> tuple[Path, Blueprint]:
    """The folder and blueprint of the server with this id."""
    root = repo / SERVERS
    for path in sorted(root.glob(f"*/{BLUEPRINT}")) if root.is_dir() else []:
        try:
            raw = YAML(typ="safe").load(path.read_text(encoding="utf-8"))
        except YAMLError:
            raw = None
        if isinstance(raw, dict) and raw.get("id") == server_id:
            try:
                return path.parent, Blueprint.model_validate(raw)
            except ValidationError as error:
                raise InvalidBlueprint(path) from error
    raise ServerNotFound(server_id)
