"""A server's packwiz pack: reading its mods and running packwiz on it.

packwiz itself writes the pack (ADR-0026), so clients that read packwiz packs
always get its exact format. The pack's Minecraft version and mod loader are
generated from the blueprint before every packwiz command, and never edited
by hand.
"""

from __future__ import annotations

import re
import subprocess
import tomllib
from dataclasses import dataclass
from pathlib import Path

from minecraft_assistant import tools

PACK_FILE = "pack.toml"


class PackwizFailed(Exception):
    pass


@dataclass(frozen=True)
class InstalledMod:
    file: Path
    name: str
    filename: str
    side: str
    provider_project_id: str | None  # the mod's project on its provider (Modrinth's mod-id)
    version_id: str | None
    url: str | None = None

    @property
    def slug(self) -> str:
        return self.file.name.removesuffix(".pw.toml")


def installed(pack: Path) -> list[InstalledMod]:
    """Every mod-like entry in the pack (mods, resource packs, shaders)."""
    found = []
    for file in sorted(pack.rglob("*.pw.toml")):
        data = tomllib.loads(file.read_text(encoding="utf-8"))
        modrinth = data.get("update", {}).get("modrinth", {})
        found.append(
            InstalledMod(
                file,
                data.get("name", file.stem),
                data.get("filename", ""),
                data.get("side", "both"),
                modrinth.get("mod-id"),
                modrinth.get("version"),
                data.get("download", {}).get("url"),
            )
        )
    return found


def set_side(mod: InstalledMod, side: str) -> None:
    text = mod.file.read_text(encoding="utf-8")
    if re.search(r'(?m)^side = ".*"$', text):
        text = re.sub(r'(?m)^side = ".*"$', f'side = "{side}"', text, count=1)
    else:
        text = text.replace("\n[download]", f'\nside = "{side}"\n\n[download]', 1)
    mod.file.write_text(text, encoding="utf-8")


def sync_versions(pack: Path, minecraft: str, loader: str, loader_version: str) -> None:
    """Write the blueprint's versions into pack.toml's [versions] table."""
    path = pack / PACK_FILE
    text = path.read_text(encoding="utf-8")
    table = f'[versions]\n{loader} = "{loader_version}"\nminecraft = "{minecraft}"\n'
    text = re.sub(r"(?ms)^\[versions\]\n.*?(?=^\[|\Z)", table, text, count=1)
    path.write_text(text, encoding="utf-8")


class Packwiz:
    """Runs the pinned packwiz program in one pack folder, never interactively."""

    def __init__(self, pack: Path, program: Path | None = None) -> None:
        self.pack = pack
        self.program = program

    def run(self, *args: str) -> str:
        program = self.program or tools.ensure_packwiz()
        cache = tools.cache_dir() / "packwiz-cache"
        result = subprocess.run(
            [str(program), "--cache", str(cache), *args],
            cwd=self.pack, capture_output=True, text=True, stdin=subprocess.DEVNULL,
        )
        if result.returncode != 0:
            lines = (result.stderr or result.stdout).strip().splitlines()
            raise PackwizFailed(f"packwiz {args[0]} failed: {lines[-1] if lines else 'no output'}")
        return result.stdout

    def init(self, name: str, minecraft: str, loader: str, loader_version: str | None) -> str:
        """Create the pack; return the exact mod loader version it uses."""
        self.pack.mkdir(parents=True)
        pin = [f"--{loader}-version", loader_version] if loader_version else [f"--{loader}-latest"]
        self.run(
            "init", "--name", name, "--author", "minecraft-assistant", "--version", "1.0.0",
            "--mc-version", minecraft, "--modloader", loader, *pin,
        )
        versions = tomllib.loads((self.pack / PACK_FILE).read_text(encoding="utf-8"))["versions"]
        return str(versions[loader])

    def add_modrinth(self, project_id: str, version_id: str) -> None:
        self.run("modrinth", "add", "--project-id", project_id, "--version-id", version_id, "-y")

    def add_url(self, slug: str, name: str, url: str) -> None:
        """A file from a direct link; --force, since packwiz would rather send CurseForge links elsewhere."""
        self.run("url", "add", name, url, "--meta-name", slug, "--force", "-y")

    def remove(self, slug: str) -> None:
        self.run("remove", slug)

    def refresh(self) -> None:
        self.run("refresh")
