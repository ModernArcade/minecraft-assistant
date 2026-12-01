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

The anchor is where you stand to paste: what the format calls ``Offset`` and
WorldEdit the clipboard's origin. In Sponge v3, ``Offset`` is the box's
lowest corner relative to the paste point, so anchoring only rewrites it;
older versions store it differently and aren't anchored. The bottom layer's
fill is counted from the block data, telling only air from anything else.
"""

from __future__ import annotations

import gzip
import io
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pynbt import NBTFile, TAG_Byte_Array, TAG_Int, TAG_Int_Array, TAG_Short

PERSONAL = ("Date", "Author", "Name")  # Sponge metadata fields that say when, or who
CORNERS = ("north-west", "north-east", "south-west", "south-east")  # north is -z, west is -x
AIR = {"minecraft:air", "minecraft:cave_air", "minecraft:void_air"}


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


@dataclass(frozen=True)
class Anchored:
    source: Path
    output: Path
    format: str
    corner: str
    ground_layers: int
    before: list[int]
    after: list[int]
    filled: int
    of: int
    air_above: int = 0

    def to_json(self) -> dict[str, Any]:
        return {
            "source": str(self.source),
            "output": str(self.output),
            "format": self.format,
            "corner": self.corner,
            "ground_layers": self.ground_layers,
            "air_above": self.air_above,
            "offset": {"before": self.before, "after": self.after},
            "bottom_layer": {"filled": self.filled, "of": self.of},
        }


def anchor(source: Path, output_dir: Path, corner: str, ground_layers: int, air_above: int = 0) -> Anchored:
    """Write a copy whose anchor is ``corner`` of the bottom layer, above ``ground_layers`` of ground,
    with ``air_above`` layers of air added on top, which clear the space above it when pasted."""
    target = output_dir / source.name
    if target.exists():
        raise FileExistsError(target)
    root = read(source)
    if not ("Schematic" in root and _version(root["Schematic"]) == 3):
        raise NotAStructure("only WorldEdit's current format (Sponge version 3) can be anchored; save it again with //schem save")
    schematic = root["Schematic"]
    width, height, length = (schematic[k].value & 0xFFFF for k in ("Width", "Height", "Length"))
    if ground_layers >= height:
        raise NotAStructure(f"it is {height} blocks tall, so it can't have {ground_layers} layers of ground")
    before = [int(v) for v in schematic["Offset"].value] if "Offset" in schematic else [0, 0, 0]
    after = [
        -(width - 1) if corner.endswith("east") else 0,
        -ground_layers,
        -(length - 1) if corner.startswith("south") else 0,
    ]
    schematic["Offset"] = TAG_Int_Array(after)
    blocks = schematic["Blocks"]
    air = {int(tag.value) for name, tag in blocks["Palette"].items() if name.split("[")[0] in AIR}
    filled = sum(1 for index in _varints(bytes(blocks["Data"].value))[: width * length] if index not in air)
    if air_above:
        if not air:
            ids = [int(tag.value) for _, tag in blocks["Palette"].items()]
            blocks["Palette"]["minecraft:air"] = TAG_Int(max(ids, default=-1) + 1)
            air = {max(ids, default=-1) + 1}
        layer = _varint(min(air)) * (width * length * air_above)  # y varies slowest, so new top layers go last
        blocks["Data"] = TAG_Byte_Array(bytes(blocks["Data"].value) + layer)
        schematic["Height"] = TAG_Short(height + air_above)
    data = io.BytesIO()
    root.save(data)
    output_dir.mkdir(parents=True, exist_ok=True)
    target.write_bytes(gzip.compress(data.getvalue(), mtime=0))
    return Anchored(source, target, "sponge-3", corner, ground_layers, before, after, filled, width * length, air_above)


def _varint(value: int) -> bytes:
    out = bytearray()
    while True:
        byte = value & 0x7F
        value >>= 7
        out.append(byte | (0x80 if value else 0))
        if not value:
            return bytes(out)


def _varints(data: bytes) -> list[int]:
    """Sponge block data: palette indexes as varints, x fastest, then z, then y."""
    values, value, shift = [], 0, 0
    for byte in data:
        value |= (byte & 0x7F) << shift
        if byte & 0x80:
            shift += 7
        else:
            values.append(value)
            value, shift = 0, 0
    return values
