"""Importing a server that already exists: its folder is read, and a blueprint and pack are written.

The folder is a plain server folder or an ``itzg/minecraft-server`` data folder on this computer. It
is only read. The versions come from the server's own log (old loader versions stay in ``libraries/``
after an upgrade, so that folder is a fallback only when it holds exactly one); each jar in ``mods/``
is matched to its exact Modrinth release by its SHA-1; ``server.properties`` gives the settings that
differ from Minecraft's defaults, and the port. The world is recorded where it is, so it must be under
the storage root. Mods are added dependencies first, so the server's own release of each library is
the one kept.
"""

from __future__ import annotations

import hashlib
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML

from minecraft_assistant import modrinth
from minecraft_assistant.messages import message
from minecraft_assistant.server import jarscan
from minecraft_assistant.server.blueprint import (
    BLUEPRINT, MEMORY_PATTERN, REFUSED_SETTINGS, SERVERS, Setting, WorldInUse, servers_on_world,
)
from minecraft_assistant.server.create import create
from minecraft_assistant.server.mods import Entry, default_side, mod_entry, settle_sides
from minecraft_assistant.server.pack import Packwiz, installed, set_side
from minecraft_assistant.server.package import property_defaults
from minecraft_assistant.world import java
from minecraft_assistant.world.records import (
    ID_PATTERN, OutsideStorageRoot, WorldRecord, record_path, relative_location, write_new,
)
from minecraft_assistant.world.records import load as load_record

FOUND = "found in mods/"
LOG = Path("logs") / "latest.log"
NOT_IMPORTED = {  # settings that only matter when a world is first made; the loader writes the pack lists itself
    "level-seed": "the world keeps its own seed",
    "initial-enabled-packs": "used only when a world is first made",
    "initial-disabled-packs": "used only when a world is first made",
}


class CantImport(Exception):
    """Why the folder can't be imported, in the shape of a refusal."""

    def __init__(
        self, title: str, details: list[str], condition: str | None = None, lead_in: str | None = None,
        commands: list[str] | None = None,
    ) -> None:
        super().__init__(title)
        self.title, self.details, self.condition = title, details, condition
        self.lead_in, self.commands = lead_in, commands or []


@dataclass
class _Mod:
    project: modrinth.Project
    release: modrinth.Release
    side: str
    reason: str


@dataclass
class Imported:
    server: str
    dry_run: bool
    imported_from: Path
    minecraft: str
    mod_loader: tuple[str, str] | None
    world_id: str
    world_path: Path
    mods: list[Entry]
    unknown_jars: list[dict[str, str | None]]
    settings: dict[str, Setting]
    messages: list[dict[str, str]] = field(default_factory=list)

    def data(self) -> dict[str, Any]:
        return {
            "server": self.server, "dry_run": self.dry_run, "imported_from": str(self.imported_from),
            "minecraft": self.minecraft,
            "mod_loader": {"type": self.mod_loader[0], "version": self.mod_loader[1]} if self.mod_loader else None,
            "world": {"id": self.world_id, "path": str(self.world_path)},
            "mods": self.mods, "unknown_jars": self.unknown_jars, "settings": self.settings, "messages": self.messages,
        }


def read_properties(path: Path) -> dict[str, str]:
    """server.properties as written: Java's properties format, with its escapes undone."""
    found: dict[str, str] = {}
    for raw in path.read_text(encoding="latin-1").splitlines():
        line = raw.strip()
        if not line or line[0] in "#!":
            continue
        parts = re.split(r"(?<!\\)[=:]", line, maxsplit=1)
        key, value = parts[0].strip(), parts[1].lstrip() if len(parts) > 1 else ""
        found[_unescape(key)] = _unescape(value)
    return found


def _unescape(text: str) -> str:
    return re.sub(
        r"\\(u[0-9a-fA-F]{4}|.)",
        lambda m: chr(int(m.group(1)[1:], 16)) if m.group(1)[0] == "u" and len(m.group(1)) == 5
        else {"t": "\t", "n": "\n", "r": "\r", "f": "\f"}.get(m.group(1), m.group(1)),
        text,
    )


def _typed(value: str) -> Setting:
    if value in ("true", "false"):
        return value == "true"
    if re.fullmatch(r"-?[0-9]+", value) and len(value.lstrip("-")) < 10:
        return int(value)
    return value


def _one_version(folder: Path) -> str | None:
    versions = [p.name for p in folder.iterdir() if p.is_dir()] if folder.is_dir() else []
    return versions[0] if len(versions) == 1 else None


def read_versions(server: Path, world: Path) -> tuple[str, tuple[str, str] | None]:
    """Minecraft's version and the mod loader with its version, as the server last ran them."""
    log = (server / LOG).read_text(encoding="utf-8", errors="replace") if (server / LOG).is_file() else ""
    if re.search(r"--fml\.forgeVersion, ", log) or (server / "libraries" / "net" / "minecraftforge" / "forge").is_dir():
        raise CantImport("Forge servers can't be imported yet", [f"{server} runs Forge"],
                         condition="Fabric and NeoForge servers can.")
    minecraft = re.search(r"Starting minecraft server version (\S+)", log)
    fabric = re.search(r"Loading Minecraft (\S+) with Fabric Loader (\S+)", log)
    neoforge = re.search(r"--fml\.neoForgeVersion, ([^,\]\s]+)", log)
    loader: tuple[str, str] | None = None
    if fabric:
        loader = ("fabric", fabric.group(2))
    elif neoforge:
        loader = ("neoforge", neoforge.group(1))
    else:
        libraries = server / "libraries" / "net"
        for kind, path in (("fabric", libraries / "fabricmc" / "fabric-loader"), ("neoforge", libraries / "neoforged" / "neoforge")):
            if path.is_dir():
                only = _one_version(path)
                if only is None:
                    raise CantImport(
                        f"Can't tell which {kind} version the server runs",
                        [f"{path} holds several, and there's no {LOG} saying which ran last"],
                        condition="Start the server once so it writes its log, then import again.",
                    )
                loader = (kind, only)
                break
    version = minecraft.group(1) if minecraft else (fabric.group(1) if fabric else None)
    if version is None and (world / "level.dat").is_file():
        version = java.read_level(world).version
    if version is None:
        raise CantImport("Can't tell the server's Minecraft version",
                         [f"there's no {LOG}, and the world's level.dat doesn't say"],
                         condition="Start the server once so it writes its log, then import again.")
    if loader is None and any((server / "mods").glob("*.jar")):
        raise CantImport("Can't tell the server's mod loader", [f"{server / 'mods'} has mods, but nothing says which loader runs them"],
                         condition="Start the server once so it writes its log, then import again.")
    return version, loader


def _memory(server: Path, given: str | None) -> str:
    if given:
        if not re.fullmatch(MEMORY_PATTERN, given):
            raise CantImport("That isn't a memory size", [given], condition="Use a number and M or G, such as 3G.")
        return given
    args = server / "user_jvm_args.txt"
    found = re.findall(r"^\s*-Xmx([0-9]+)([mMgG])\s*$", args.read_text(encoding="utf-8", errors="replace"), re.M) if args.is_file() else []
    if found:
        return f"{found[-1][0]}{found[-1][1].upper()}"
    raise CantImport("Can't tell how much memory the server needs", [f"{server} doesn't say (no -Xmx in user_jvm_args.txt)"],
                     condition="Give it with --memory, such as --memory 4G.")


def _plan_mods(jars: list[Path], loader: tuple[str, str], minecraft: str) -> tuple[list[_Mod], list[dict[str, str | None]], list[dict[str, str]]]:
    """Each jar's exact release, with required dependencies the folder doesn't have; dependencies come first."""
    sha_of = {jar: hashlib.sha1(jar.read_bytes()).hexdigest() for jar in jars}
    known = modrinth.releases_by_file(list(sha_of.values()))
    unknown: list[dict[str, str | None]] = []
    messages: list[dict[str, str]] = []
    present: dict[str, modrinth.Release] = {}
    for jar in jars:
        release = known.get(sha_of[jar])
        if release is None:
            ids = [m.id for m in jarscan.read_jar(jar.read_bytes(), jar.name)] if jar.stat().st_size else []
            unknown.append({"file": jar.name, "mod_id": ids[0] if ids else None})
        elif release.project_id in present:
            messages.append(message("warning", f"{jar.name} is a second copy of a mod already in mods/; only one is imported"))
        else:
            present[release.project_id] = release
    projects = modrinth.projects(list(present))
    planned: list[_Mod] = []
    seen: set[str] = set()
    requires: dict[str, list[str]] = {}

    def visit(project_id: str, release: modrinth.Release, reason: str) -> None:
        if project_id in seen:
            return
        seen.add(project_id)
        project = projects.get(project_id) or modrinth.project(project_id)
        projects[project_id] = project
        for dep_project, dep_version in release.required:
            if dep_project is None and dep_version:
                dep_project = modrinth.releases([dep_version])[dep_version].project_id
            if dep_project is None:
                continue
            requires.setdefault(project_id, []).append(dep_project)
            if dep_project in present:
                visit(dep_project, present[dep_project], FOUND)
                continue
            try:
                dep_release = modrinth.releases([dep_version])[dep_version] if dep_version else \
                    modrinth.newest_release(dep_project, loader[0], minecraft)
            except modrinth.NoCompatibleVersion as error:
                messages.append(message("warning", f"{project.slug} needs {error.project}, which has no {loader[0]} release for {minecraft}"))
                continue
            visit(dep_project, dep_release, f"required by {project.slug}; not in mods/")
        planned.append(_Mod(project, release, default_side(project), reason))

    for project_id, release in present.items():
        visit(project_id, release, FOUND)
    sides = settle_sides({m.project.id: m.side for m in planned}, requires)
    for mod in planned:
        mod.side = sides[mod.project.id]
    return planned, unknown, messages


def import_server(
    repo: Path, server_id: str, source: Path, storage: Path | None, world: str | None = None, memory: str | None = None,
    dry_run: bool = False, packwiz: type[Packwiz] | None = None,
) -> Imported:
    source = source.expanduser().resolve()
    packwiz = packwiz or Packwiz
    if not re.fullmatch(ID_PATTERN, server_id):
        raise CantImport("That isn't a server id", [server_id], condition="Use lowercase words joined by hyphens.")
    properties_file = source / "server.properties"
    if not properties_file.is_file():
        raise CantImport("That isn't a server folder", [f"{source} has no server.properties"],
                         condition="Give the folder the server runs in: it holds server.properties, and usually mods/ and the world.")
    if (repo / SERVERS / server_id).exists():
        raise CantImport(f"There's already a server named {server_id}", [str(repo / SERVERS / server_id)],
                         condition="Choose another name.")
    properties = read_properties(properties_file)
    level_name = properties.get("level-name", "world")
    world_path = source / level_name
    if world is None and not (world_path / "level.dat").is_file():
        raise CantImport(
            "The server's world isn't in its folder", [f"no level.dat in {world_path}"],
            condition="If the world is kept elsewhere, such as a folder mounted into a container, record it "
                      "with world add and import with --world <world>.",
        )
    minecraft, loader = read_versions(source, world_path)
    size = _memory(source, memory)

    world_id = world or server_id
    location = ""
    if world is not None:
        if not record_path(repo, world).is_file():
            raise CantImport(f"There's no world profile named {world}", [str(record_path(repo, world))])
        if servers := servers_on_world(repo, world):
            raise WorldInUse(world, servers)
        profile = load_record(record_path(repo, world))
        if profile.location and storage is not None:
            world_path = storage / profile.location
    else:
        if record_path(repo, world_id).exists():
            raise CantImport(f"A world profile named {world_id} already exists", [str(record_path(repo, world_id))],
                             condition="Pass --world to use it, if it's this server's world.")
        if storage is None:
            raise CantImport("No storage root", ["the world is recorded where it is, so it must be under the storage root"],
                             condition="Set storage in the settings file, or MINECRAFT_STORAGE.")
        try:
            location = relative_location(world_path, storage)
        except OutsideStorageRoot as error:
            raise CantImport(
                "The server's world is outside the storage root",
                [f"world         {error.path}", f"storage root  {error.root}"],
                lead_in="Copy it into storage, record it, and import with --world",
                commands=[
                    f"minecraft-assistant world copy {world_path} --output {storage / world_id}",
                    f"minecraft-assistant world add {storage / world_id} --id {world_id}",
                    f"minecraft-assistant server import {server_id} --from {source} --world {world_id}",
                ],
            ) from error

    defaults = {k: _unescape(v) for k, v in property_defaults().items()}  # stored as server.properties writes them
    settings: dict[str, Setting] = {}
    messages: list[dict[str, str]] = []
    for key, value in sorted(properties.items()):
        if key in REFUSED_SETTINGS or key in NOT_IMPORTED or defaults.get(key) == value:
            continue
        settings[key] = _typed(value)
    if properties.get("level-seed"):
        messages.append(message("warning", "level-seed isn't imported: the world keeps its own seed"))
    port = int(properties.get("server-port", "25565") or 25565)

    jars = sorted(p for p in (source / "mods").glob("*.jar") if p.is_file()) if loader else []
    planned, unknown, found_messages = _plan_mods(jars, loader, minecraft) if loader and jars else ([], [], [])
    messages += found_messages
    if world is None:
        messages.append(message("warning", "the old server uses this world too: stop it for good before deploying"))
    entries = sorted(
        (mod_entry(m.project.slug, m.project.title, "add", None, m.release.version_number, m.side, m.reason) for m in planned),
        key=lambda e: e["key"] or "",
    )
    result = Imported(server_id, dry_run, source, minecraft, loader, world_id, world_path, entries, unknown, settings, messages)
    if dry_run:
        return result

    if world is None:
        write_new(repo, WorldRecord(id=world_id, edition="java", location=location))
    try:
        made = create(repo, server_id, world_id, minecraft, size, loader[0] if loader else None, loader[1] if loader else None,
                      packwiz=packwiz)
    except Exception:
        if world is None:
            record_path(repo, world_id).unlink()
            record_path(repo, world_id).parent.rmdir()
        raise
    _write_blueprint(made.folder / BLUEPRINT, settings, port)
    if planned:
        pack = packwiz(made.folder / "pack")
        for mod in planned:  # dependencies first, so packwiz finds them in place
            pack.add_modrinth(mod.project.id, mod.release.version_id)
            entry = next(m for m in installed(pack.pack) if m.provider_project_id == mod.project.id)
            set_side(entry, mod.side)
        pack.refresh()
        wanted = {m.project.id: m.release.version_id for m in planned}
        for entry in installed(pack.pack):
            if entry.provider_project_id not in wanted:
                result.messages.append(message("warning", f"packwiz also added {entry.slug}, which wasn't planned"))
            elif entry.version_id != wanted[entry.provider_project_id]:
                result.messages.append(message("error", f"{entry.slug} ended up at another release than the server has"))
    if (source / "config").is_dir():
        shutil.copytree(source / "config", made.folder / "config")
    return result


def _write_blueprint(path: Path, settings: dict[str, Setting], port: int) -> None:
    yaml = YAML()
    yaml.preserve_quotes = True
    yaml.indent(mapping=2, sequence=4, offset=2)  # as create writes it
    data = yaml.load(path.read_text(encoding="utf-8"))
    data["expects"]["ports"][0]["port"] = port
    if settings:
        data["settings"] = dict(settings)
    with path.open("w", encoding="utf-8") as handle:
        yaml.dump(data, handle)
