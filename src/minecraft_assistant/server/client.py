"""The players' side: a client pack and a server list, made from the deployed revision.

The ``.mrpack`` comes from the revision's frozen pack, never the pack being
edited, so players never get mods the server doesn't have. Server-only mods
stay in it marked unsupported on the client, so launchers skip them.
``servers.dat`` is Minecraft's multiplayer server list, holding one entry.
"""

from __future__ import annotations

import io
import json
import re
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path

from pynbt import NBTFile, TAG_Compound, TAG_List, TAG_String
from ruamel.yaml import YAML

from minecraft_assistant.server import revisions
from minecraft_assistant.server.blueprint import BLUEPRINT, Blueprint
from minecraft_assistant.server.pack import Packwiz, installed

SERVERS_DAT = "servers.dat"


class NeverDeployed(Exception):
    pass


class VanillaServer(Exception):
    pass


class OutputExists(Exception):
    def __init__(self, path: Path) -> None:
        super().__init__(str(path))
        self.path = path


@dataclass(frozen=True)
class Exported:
    revision: str
    mrpack: Path
    servers_dat: Path
    client_mods: int
    skipped_server_only: int


def servers_dat(name: str, address: str) -> bytes:
    """An uncompressed NBT server list with one server in it."""
    entry = TAG_Compound({"name": TAG_String(name), "ip": TAG_String(address)})
    root = NBTFile(value={"servers": TAG_List(TAG_Compound, [entry])})
    out = io.BytesIO()
    root.save(out)
    return out.getvalue()


def _set_top_level(text: str, key: str, value: str) -> str:
    """Replace a top-level string in pack.toml; tables start at the first ``[``."""
    head, sep, rest = text.partition("\n[")
    head = re.sub(rf"(?m)^{key} = .*$", lambda _: f"{key} = {json.dumps(value)}", head, count=1)
    return head + sep + rest


def export(folder: Path, output: Path, address: str, packwiz_program: Path | None = None) -> Exported:
    rid = revisions.read(folder).current()
    if rid is None:
        raise NeverDeployed(folder.name)
    contents = folder / revisions.REVISIONS / rid / revisions.CONTENTS
    frozen = Blueprint.model_validate(YAML(typ="safe").load((contents / BLUEPRINT).read_text(encoding="utf-8")))
    if frozen.pack is None:
        raise VanillaServer(frozen.minecraft.version)
    name = frozen.name or frozen.id
    mrpack = output / f"{name}-{rid}.mrpack"
    listing = output / SERVERS_DAT
    for path in (mrpack, listing):
        if path.exists():
            raise OutputExists(path)
    mods = [m for m in installed(contents / frozen.pack) if m.file.parent.name == "mods"]
    with tempfile.TemporaryDirectory(prefix="minecraft-assistant-export-") as scratch:
        pack = Path(scratch) / "pack"
        shutil.copytree(contents / frozen.pack, pack)  # the revision itself is never touched
        toml = pack / "pack.toml"
        text = _set_top_level(toml.read_text(encoding="utf-8"), "name", name)
        toml.write_text(_set_top_level(text, "version", rid), encoding="utf-8")
        built = Path(scratch) / mrpack.name
        Packwiz(pack, packwiz_program).run("modrinth", "export", "--output", str(built))
        output.mkdir(parents=True, exist_ok=True)
        shutil.move(built, mrpack)
    listing.write_bytes(servers_dat(name, address))
    server_only = sum(1 for m in mods if m.side == "server")
    return Exported(rid, mrpack, listing, len(mods) - server_only, server_only)
