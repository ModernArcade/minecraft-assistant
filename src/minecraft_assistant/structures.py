"""Structures: WorldEdit schematics, and scrubbed copies of them for sharing.

WorldEdit saves where a build was copied from and when, and the Sponge
format can also name its author. A scrubbed copy has those removed and keeps
everything needed to paste it. Only the few fields involved are touched, in
the two Sponge versions WorldEdit writes (ADR-0017). The output format was
signed off by the owner (ADR-0016).

- Sponge v3 (WorldEdit for Minecraft 1.20.5 and newer): the location is
  ``Metadata.WorldEdit.Origin``; ``Offset`` is relative and kept.
- Sponge v1 and v2: ``Offset`` is the build's lowest corner in the world.
  Setting it to zero keeps the paste handle, which WorldEdit stores relative
  to it in ``Metadata.WEOffsetX/Y/Z``.
"""

from __future__ import annotations

import gzip
import io
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pynbt import NBTFile, TAG_Int_Array

PERSONAL = ("Date", "Author", "Name")  # Sponge metadata fields that say when, or who


class NotAStructure(Exception):
    pass


@dataclass(frozen=True)
class Scrubbed:
    source: Path
    output: Path
    format: str
    removed: list[str]

    def to_json(self) -> dict[str, Any]:
        return {"source": str(self.source), "output": str(self.output), "format": self.format, "removed": self.removed}


def read(path: Path) -> NBTFile:
    try:
        return NBTFile(io.BytesIO(gzip.decompress(path.read_bytes())))
    except (OSError, EOFError, zlib.error) as error:
        raise NotAStructure("not a gzip-compressed schematic") from error
    except Exception as error:  # pynbt raises plain errors on bad NBT
        raise NotAStructure("its contents can't be read as a schematic") from error


def scrub(source: Path, output_dir: Path) -> Scrubbed:
    """Write a scrubbed copy of ``source`` into ``output_dir``; ``source`` is only read."""
    target = output_dir / source.name
    if target.exists():
        raise FileExistsError(target)
    root = read(source)
    removed: list[str] = []
    if "Schematic" in root and _version(root["Schematic"]) == 3:
        schematic, form = root["Schematic"], "sponge-3"
        worldedit = schematic["Metadata"]["WorldEdit"] if "Metadata" in schematic and "WorldEdit" in schematic["Metadata"] else None
        if worldedit is not None and "Origin" in worldedit:
            del worldedit["Origin"]
            removed.append("origin")
    elif _version(root) in (1, 2) and "Palette" in root:
        schematic, form = root, f"sponge-{_version(root)}"
        if "Offset" in root and any(part != 0 for part in root["Offset"].value):
            root["Offset"] = TAG_Int_Array([0, 0, 0])
            removed.append("origin")
    elif "Materials" in root or "WEOriginX" in root:
        raise NotAStructure("it's an old MCEdit .schematic, which isn't supported yet; WorldEdit's //schem save writes the newer format")
    else:
        raise NotAStructure("it isn't a Sponge schematic, the format WorldEdit's //schem save writes")
    metadata = schematic["Metadata"] if "Metadata" in schematic else None
    for key in PERSONAL:
        if metadata is not None and key in metadata:
            del metadata[key]
            removed.append(key.lower())
    data = io.BytesIO()
    root.save(data)
    output_dir.mkdir(parents=True, exist_ok=True)
    target.write_bytes(gzip.compress(data.getvalue(), mtime=0))
    return Scrubbed(source, target, form, removed)


def _version(tag: Any) -> int | None:
    return int(tag["Version"].value) if "Version" in tag else None
