"""The players' side: a Prism instance and a client pack, made from the deployed revision.

Both come from the revision's frozen pack, never the pack being edited, so players never get mods
the server doesn't have. Server-only mods stay in it marked unsupported on the client, so launchers
skip them.

The Prism instance runs packwiz-installer before each launch: it fetches the pack from a web
address (``--pack-url``) or, with no hosting, from a copy of the pack inside the instance. The
installer's version is pinned in the instance. The pack carries ``servers.dat`` (Minecraft's
server list, holding this server) and ``options.txt`` (skipping the multiplayer warning), written
once and then left as the player has it. The ``.mrpack`` is for other launchers; it carries
``servers.dat`` but not ``options.txt``, since the format can't leave a player's copy alone.
"""

from __future__ import annotations

import io
import json
import re
import shutil
import tempfile
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from importlib import resources
from importlib.metadata import version as package_version
from pathlib import Path

from pynbt import NBTFile, TAG_Compound, TAG_List, TAG_String
from ruamel.yaml import YAML

from minecraft_assistant import tools
from minecraft_assistant.server import revisions
from minecraft_assistant.server.blueprint import BLUEPRINT, Blueprint
from minecraft_assistant.server.pack import Packwiz, installed

SERVERS_DAT = "servers.dat"
OPTIONS = "options.txt"
OPTIONS_TEXT = "skipMultiplayerWarning:true\n"
GAME = "minecraft"  # the instance's game folder
LOCAL_PACK = "minecraft-assistant-pack"  # the pack inside an instance made without hosting
LOADERS = {"fabric": "net.fabricmc.fabric-loader", "neoforge": "net.neoforged"}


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
    prism_instance: Path
    mrpack: Path
    hosted_pack: Path | None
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


def file_name(name: str) -> str:
    """A server's display name as a file name: characters file systems refuse become hyphens."""
    return re.sub(r'[\\/:*?"<>|\x00-\x1f]+', "-", name).strip(" .-") or "server"


def pack_toml_url(pack_url: str) -> str:
    """Where the instance fetches the pack: the URL as given if it names pack.toml, else pack.toml inside it."""
    return pack_url if pack_url.endswith("/pack.toml") else pack_url.rstrip("/") + "/pack.toml"


def instance_cfg(name: str, pack: str, rid: str) -> str:
    """Prism's instance settings: the name, and the step that syncs the pack before each launch."""
    command = (
        f'"$INST_JAVA" -jar {tools.PACKWIZ_INSTALLER_BOOTSTRAP.filename} -g --bootstrap-no-update '
        f"--bootstrap-main-jar {tools.PACKWIZ_INSTALLER.filename} {pack}"
    )
    notes = (
        f"Made by Minecraft Assistant {package_version('minecraft-assistant')} from revision {rid}. Before each "
        f"launch, packwiz-installer {tools.PACKWIZ_INSTALLER.version} (bootstrap "
        f"{tools.PACKWIZ_INSTALLER_BOOTSTRAP.version}) brings the mods up to date from {pack}."
    )
    return (
        "[General]\nConfigVersion=1.2\nInstanceType=OneSix\nOverrideCommands=true\n"
        f"PreLaunchCommand={_ini(command)}\nname={_ini(name)}\nnotes={_ini(notes)}\n"
    )


def _ini(value: str) -> str:
    """A quoted value for Prism's settings file (Qt's format), so commas and quotes stay as written."""
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def mmc_pack(blueprint: Blueprint) -> str:
    """Prism's component list: Minecraft and the loader; Prism fills in the rest on first launch."""
    loader = blueprint.minecraft.mod_loader
    assert loader is not None
    components = [
        {"uid": "net.minecraft", "version": blueprint.minecraft.version, "important": True},
        {"uid": LOADERS[loader.type], "version": loader.version},
    ]
    return json.dumps({"formatVersion": 1, "components": components}, indent=2) + "\n"


def _preserve(pack: Path, file: str) -> None:
    """Mark a file in the pack's index so packwiz-installer writes it once and then leaves it alone."""
    index = pack / "index.toml"
    text = index.read_text(encoding="utf-8")
    line = f"file = {json.dumps(file)}\n"
    if line not in text:
        raise ValueError(f"{file} isn't in the pack's index")
    index.write_text(text.replace(line, line + "preserve = true\n", 1), encoding="utf-8")


def export(
    folder: Path, output: Path, address: str, pack_url: str | None = None, packwiz_program: Path | None = None,
    fetch: Callable[[tools.Tool], Path] | None = None,
) -> Exported:
    rid = revisions.read(folder).current()
    if rid is None:
        raise NeverDeployed(folder.name)
    contents = folder / revisions.REVISIONS / rid / revisions.CONTENTS
    frozen = Blueprint.model_validate(YAML(typ="safe").load((contents / BLUEPRINT).read_text(encoding="utf-8")))
    if frozen.pack is None:
        raise VanillaServer(frozen.minecraft.version)
    name = frozen.name or frozen.id
    prism = output / f"{file_name(name)}.zip"  # Prism suggests the instance's name from the file's
    mrpack = output / f"{name}-{rid}.mrpack"
    hosted = output / f"{frozen.id}-pack-{rid}" if pack_url else None
    for path in (prism, mrpack, hosted):
        if path is not None and path.exists():
            raise OutputExists(path)
    fetch = fetch or tools.ensure
    jars = [fetch(tools.PACKWIZ_INSTALLER_BOOTSTRAP), fetch(tools.PACKWIZ_INSTALLER)]
    mods = [m for m in installed(contents / frozen.pack) if m.file.parent.name == "mods"]
    with tempfile.TemporaryDirectory(prefix="minecraft-assistant-export-") as scratch:
        pack = Path(scratch) / "pack"
        shutil.copytree(contents / frozen.pack, pack)  # the revision itself is never touched
        toml = pack / "pack.toml"
        text = _set_top_level(toml.read_text(encoding="utf-8"), "name", name)
        toml.write_text(_set_top_level(text, "version", rid), encoding="utf-8")
        (pack / SERVERS_DAT).write_bytes(servers_dat(name, address))
        packwiz = Packwiz(pack, packwiz_program)
        packwiz.run("refresh")
        built = Path(scratch) / mrpack.name
        packwiz.run("modrinth", "export", "--output", str(built))
        (pack / OPTIONS).write_text(OPTIONS_TEXT, encoding="utf-8")
        packwiz.run("refresh")
        _preserve(pack, OPTIONS)
        packwiz.run("refresh")  # keeps preserve, and updates the index's hash in pack.toml

        instance = Path(scratch) / "instance" / name
        game = instance / GAME
        game.mkdir(parents=True)
        if pack_url:
            source = pack_toml_url(pack_url)
        else:
            shutil.copytree(pack, game / LOCAL_PACK)
            source = f"{LOCAL_PACK}/pack.toml"  # Prism runs the step in the game folder
        (instance / "instance.cfg").write_text(instance_cfg(name, source, rid), encoding="utf-8")
        (instance / "mmc-pack.json").write_text(mmc_pack(frozen), encoding="utf-8")
        for jar in jars:
            shutil.copyfile(jar, game / jar.name)
        license_text = resources.files("minecraft_assistant").joinpath("data/packwiz-installer-LICENSE.txt").read_bytes()
        (game / "packwiz-installer-LICENSE.txt").write_bytes(license_text)

        output.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(prism, "x", zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(instance.parent.rglob("*")):
                archive.write(path, path.relative_to(instance.parent).as_posix())
        shutil.move(built, mrpack)
        if hosted is not None:
            shutil.copytree(pack, hosted)
    server_only = sum(1 for m in mods if m.side == "server")
    return Exported(rid, prism, mrpack, hosted, len(mods) - server_only, server_only)
