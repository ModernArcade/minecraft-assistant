"""Creating a server: its blueprint, and an empty pack when it has a mod loader.

Nothing runs until the server is deployed.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from minecraft_assistant.server.blueprint import BLUEPRINT, MEMORY_PATTERN, SERVERS
from minecraft_assistant.server.pack import PACK_FILE, Packwiz
from minecraft_assistant.world.records import ID_PATTERN, record_path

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
) -> Created:
    if not re.fullmatch(ID_PATTERN, server_id):
        raise InvalidServerRequest(f"{server_id} isn't a valid id: use lowercase words joined by hyphens")
    if not re.fullmatch(MEMORY_PATTERN, memory):
        raise InvalidServerRequest(f"{memory} isn't a memory size: use a number and M or G, such as 3G")
    if mod_loader_version and not mod_loader:
        raise InvalidServerRequest("--mod-loader-version needs --mod-loader")
    if not record_path(repo, world).is_file():
        raise InvalidServerRequest(f"there's no world profile named {world}")
    folder = repo / SERVERS / server_id
    if folder.exists():
        raise ServerExists(folder)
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
        f"world: {world}\n"
        "expects:\n"
        f"  memory: {memory}\n"
        "  ports:\n"
        "    - port: 25565\n"
        "      protocol: tcp\n"
        "      label: game\n",
        encoding="utf-8",
    )
    return Created(server_id, folder, [BLUEPRINT, *written])


def _remove_partial(folder: Path) -> None:
    """Undo a half-made server folder that only this command created."""
    for path in sorted(folder.rglob("*"), reverse=True):
        path.rmdir() if path.is_dir() else path.unlink()
    folder.rmdir()
