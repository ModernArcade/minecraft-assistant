"""The server package: the Compose file a server runs from.

Minecraft Assistant creates the whole file once, then changes only its own
lane in place, leaving everything else (comments, layout, the
infrastructure's choices) as it found it. The layout was signed off by the
owner (ADR-0016); see docs/design/server-management.md.
"""

from __future__ import annotations

import functools
import io
import re
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from importlib import resources
from pathlib import Path, PurePath
from typing import Any

from ruamel.yaml import YAML
from ruamel.yaml.comments import CommentedMap
from ruamel.yaml.scalarstring import DoubleQuotedScalarString, LiteralScalarString

from minecraft_assistant.server.blueprint import Blueprint
from minecraft_assistant.server.pack import installed
from minecraft_assistant.world.loadtest import image_for, java_runtime

SERVICE = "minecraft"
BLOCK = "x-minecraft-assistant"
LOADER_VERSION_KEY = {"fabric": "FABRIC_LOADER_VERSION", "neoforge": "NEOFORGE_VERSION"}
# Every environment key in Minecraft Assistant's lane; anything else is left alone.
LANE_KEYS = (
    "EULA", "TYPE", "VERSION", *LOADER_VERSION_KEY.values(), "MODRINTH_PROJECTS", "MODS",
    "MODRINTH_DOWNLOAD_DEPENDENCIES", "REMOVE_OLD_MODS", "CUSTOM_SERVER_PROPERTIES",
)


@dataclass(frozen=True)
class Placement:
    """Where the driver puts things, decided outside the blueprint (the placement step, signed off 2026-12-08).

    ``uid`` and ``gid`` are the itzg image's UID and GID; only the localhost driver sets them, as this
    computer's infrastructure. On other hosts the infrastructure decides.
    """

    compose_project_name: str
    world_path: PurePath
    uid: int | None = None
    gid: int | None = None


def _yaml() -> YAML:
    yaml = YAML()
    yaml.indent(mapping=2, sequence=4, offset=2)
    yaml.width = 4096
    yaml.preserve_quotes = True  # the infrastructure's lines keep their quoting; "22:22" unquoted reads as a number
    return yaml


def server_mods(pack: Path) -> tuple[list[str], list[str]]:
    """The pinned server-side mods: Modrinth ``project:version`` entries and URLs."""
    projects, urls = [], []
    for mod in installed(pack):
        if mod.file.parent.name != "mods" or mod.side == "client":
            continue
        if mod.provider_project_id and mod.version_id:
            projects.append(f"{mod.provider_project_id}:{mod.version_id}")
        elif mod.url:
            urls.append(mod.url)
    return projects, urls


def _setting(value: str | int | float | bool) -> str:
    return str(value).lower() if isinstance(value, bool) else str(value)


@functools.cache
def property_defaults() -> dict[str, str]:
    """Minecraft's defaults for server.properties (data/server-properties-defaults.yaml)."""
    text = resources.files("minecraft_assistant").joinpath("data/server-properties-defaults.yaml").read_text(encoding="utf-8")
    return {str(k): str(v) for k, v in (YAML(typ="safe").load(text)["properties"] or {}).items()}


def lane_environment(blueprint: Blueprint, folder: Path, reset: Mapping[str, str] | None = None) -> dict[str, str]:
    """The environment values Minecraft Assistant owns, from the blueprint and pack. ``reset`` sends
    settings that just left the blueprint once more, at their defaults: the server image only writes
    the settings it's given, so a setting simply left out would keep its old value."""
    loader = blueprint.minecraft.mod_loader
    env: dict[str, str] = {
        "EULA": "TRUE",
        "TYPE": loader.type.upper() if loader else "VANILLA",
        "VERSION": blueprint.minecraft.version,
    }
    if loader:
        env[LOADER_VERSION_KEY[loader.type]] = loader.version
    if blueprint.pack:
        projects, urls = server_mods(folder / blueprint.pack)
        if projects:
            env["MODRINTH_PROJECTS"] = "\n".join(projects)
        if urls:
            env["MODS"] = "\n".join(urls)
        env["MODRINTH_DOWNLOAD_DEPENDENCIES"] = "none"
        env["REMOVE_OLD_MODS"] = "TRUE"
    lines = [f"{k}={_setting(v)}" for k, v in blueprint.settings.items()]
    lines += [f"{k}={v}" for k, v in (reset or {}).items() if k not in blueprint.settings]
    if lines:
        env["CUSTOM_SERVER_PROPERTIES"] = "\n".join(lines)
    return env


def _block(blueprint: Blueprint, revision: str) -> CommentedMap:
    block = CommentedMap()
    block["server"] = blueprint.id
    block["revision"] = revision
    expects = CommentedMap(memory=blueprint.expects.memory)
    expects["persistent"] = ["/data"]
    expects.fa.set_flow_style()
    block["expects"] = expects
    if blueprint.recommends and blueprint.recommends.memory:
        recommends = CommentedMap(memory=blueprint.recommends.memory)
        recommends.fa.set_flow_style()
        block["recommends"] = recommends
    return block


# Values YAML could misread as numbers or booleans are always quoted.
QUOTED = ("EULA", "VERSION", *LOADER_VERSION_KEY.values(), "REMOVE_OLD_MODS")


def _scalar(value: str, key: str = "") -> str:
    if "\n" in value:
        literal: str = LiteralScalarString(value)
        return literal
    if key in QUOTED:
        quoted: str = DoubleQuotedScalarString(value)
        return quoted
    return value


def render(
    blueprint: Blueprint, folder: Path, revision: str, placement: Placement, reset: Mapping[str, str] | None = None,
) -> str:
    """A complete, new server package."""
    env = CommentedMap((k, _scalar(v, k)) for k, v in lane_environment(blueprint, folder, reset).items())
    memory = blueprint.recommends.memory if blueprint.recommends and blueprint.recommends.memory else None
    env["MEMORY"] = memory or blueprint.expects.memory
    if placement.uid is not None and placement.gid is not None:
        env["UID"], env["GID"] = str(placement.uid), str(placement.gid)
    service = CommentedMap()
    service["image"] = image_for(blueprint.minecraft.version)
    service["environment"] = env
    service["volumes"] = ["./config:/config:ro", "./data:/data", f"{placement.world_path}:/data/world"]
    service["ports"] = [
        DoubleQuotedScalarString(f"{p.port}:{p.port}" + ("/udp" if p.protocol == "udp" else ""))
        for p in blueprint.expects.ports
    ]
    service["restart"] = "unless-stopped"
    service["stop_grace_period"] = "90s"
    service[BLOCK] = _block(blueprint, revision)
    document = CommentedMap(name=placement.compose_project_name)
    document["services"] = CommentedMap({SERVICE: service})
    out = io.StringIO()
    _yaml().dump(document, out)
    return out.getvalue()


class NotOurPackage(Exception):
    pass


def our_service(document: Mapping[str, Any]) -> tuple[str, Any]:
    """The service carrying the x-minecraft-assistant block, whatever it's called."""
    for name, service in (document.get("services") or {}).items():
        if isinstance(service, Mapping) and BLOCK in service:
            return name, service
    raise NotOurPackage("no service carries an x-minecraft-assistant block")


def update(
    text: str, blueprint: Blueprint, folder: Path, revision: str, reset: Mapping[str, str] | None = None,
) -> str:
    """Change only Minecraft Assistant's lane of an existing package, in place."""
    yaml = _yaml()
    document = yaml.load(text)
    _, service = our_service(document)
    env = service.setdefault("environment", CommentedMap())
    wanted = lane_environment(blueprint, folder, reset)
    for key in LANE_KEYS:
        if key in wanted:
            env[key] = _scalar(wanted[key], key)
        elif key in env:
            del env[key]
    if image_java(str(service.get("image", ""))) != java_runtime(blueprint.minecraft.version):
        service["image"] = image_for(blueprint.minecraft.version)
    service[BLOCK] = _block(blueprint, revision)
    out = io.StringIO()
    yaml.dump(document, out)
    return out.getvalue()


def image_java(image: str) -> int | None:
    """The Java version an itzg image tag names: ``2026.11.1-java21`` and ``java21`` both say 21."""
    match = re.search(r"(?:^|[:\-])java(\d+)", image.rpartition(":")[2] if ":" in image else "")
    return int(match.group(1)) if match else None


def lane(text: str) -> dict[str, Any]:
    """What a package says in Minecraft Assistant's lane, for comparing (drift)."""
    document = YAML(typ="safe").load(text)
    _, service = our_service(document)
    env = service.get("environment") or {}
    if isinstance(env, list):
        env = dict(item.split("=", 1) for item in env)
    values = {key: str(env[key]) for key in LANE_KEYS if key in env}
    block = service[BLOCK] or {}
    return {"environment": values, "image": service.get("image"), "revision": block.get("revision")}


def linux_ids() -> tuple[int, int] | None:
    if sys.platform.startswith("linux"):
        import os

        return os.getuid(), os.getgid()
    return None
