"""Creating a server: its blueprint, and an empty pack when it has a mod loader.

With a new world, it also records the world's profile, pointing at a folder in
storage that the server fills on its first start: a normal world, with a
random seed unless one is given. Nothing runs until the server is deployed.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from minecraft_assistant.server.blueprint import BLUEPRINT, MEMORY_PATTERN, SERVERS, WorldInUse, servers_on_world
from minecraft_assistant.server.pack import PACK_FILE, Packwiz
from minecraft_assistant.world.records import ID_PATTERN, WorldRecord, record_path, write_new

PACK_FOLDER = "pack"


class ServerExists(Exception):
    pass


class InvalidServerRequest(Exception):
    pass


@dataclass(frozen=True)
class Created:
    server: str
    folder: Path
    written: list[str]


def create(
    repo: Path,
    server_id: str,
    world: str,
    minecraft: str,
    memory: str,
    mod_loader: str | None = None,
    mod_loader_version: str | None = None,
    packwiz: type[Packwiz] | None = None,
    new_world: bool = False,
    seed: str | None = None,
    storage: Path | None = None,
) -> Created:
    if not re.fullmatch(ID_PATTERN, server_id):
        raise InvalidServerRequest(f"{server_id} isn't a valid id: use lowercase words joined by hyphens")
    if not re.fullmatch(MEMORY_PATTERN, memory):
        raise InvalidServerRequest(f"{memory} isn't a memory size: use a number and M or G, such as 3G")
    if mod_loader_version and not mod_loader:
        raise InvalidServerRequest("--mod-loader-version needs --mod-loader")
    if seed is not None and not new_world:
        raise InvalidServerRequest("--seed needs --new-world: an existing world keeps its own seed")
    if new_world:
        if not re.fullmatch(ID_PATTERN, world):
            raise InvalidServerRequest(f"{world} isn't a valid id: use lowercase words joined by hyphens")
        if record_path(repo, world).exists():
            raise InvalidServerRequest(f"a world profile named {world} already exists: leave out --new-world to use it")
        if storage is None:
            raise InvalidServerRequest("no storage folder is set, so there's nowhere to put the new world")
        place = storage / world
        if place.exists() and (not place.is_dir() or any(place.iterdir())):
            raise InvalidServerRequest(f"{place} already exists and isn't empty: record that world with world add")
    elif not record_path(repo, world).is_file():
        raise InvalidServerRequest(f"there's no world profile named {world}")
    folder = repo / SERVERS / server_id
    if folder.exists():
        raise ServerExists(folder)
    if not new_world and (servers := servers_on_world(repo, world)):
        raise WorldInUse(world, servers)  # each would save over the other's changes
    written = []
    loader_block = ""
    pack_line = ""
    if mod_loader:
        try:
            runner = packwiz or Packwiz
            version = runner(folder / PACK_FOLDER).init(server_id, minecraft, mod_loader, mod_loader_version)
        except Exception:
            if folder.exists() and not (folder / BLUEPRINT).exists():
                _remove_partial(folder)
            raise
        loader_block = f"  mod_loader:\n    type: {mod_loader}\n    version: {json.dumps(version)}\n"
        pack_line = f"pack: {PACK_FOLDER}/\n"
        written += [f"{PACK_FOLDER}/{PACK_FILE}", f"{PACK_FOLDER}/index.toml"]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / BLUEPRINT).write_text(
        "schema_version: 1\n"
        f"id: {server_id}\n"
        "minecraft:\n"
        "  edition: java\n"
        f"  version: {json.dumps(minecraft)}\n"
        f"{loader_block}"
        f"{pack_line}"
        + (f"settings:\n  level-seed: {json.dumps(seed)}\n" if seed is not None else "")
        + f"world: {world}\n"
        "expects:\n"
        f"  memory: {memory}\n"
        "  ports:\n"
        "    - port: 25565\n"
        "      protocol: tcp\n"
        "      label: game\n",
        encoding="utf-8",
    )
    if new_world:  # last, so a failure above never leaves a world profile without its server
        write_new(repo, WorldRecord(id=world, edition="java", location=world))
        written.append(f"../../worlds/{world}/world.yaml")
    return Created(server_id, folder, [BLUEPRINT, *written])


def _remove_partial(folder: Path) -> None:
    """Undo a half-made server folder that only this command created."""
    for path in sorted(folder.rglob("*"), reverse=True):
        path.rmdir() if path.is_dir() else path.unlink()
    folder.rmdir()
