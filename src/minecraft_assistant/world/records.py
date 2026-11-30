"""World records in the worlds repository: ``worlds/<id>/world.yaml`` (ADR-0009).

A record holds metadata only. The world's files stay in external storage, at
a location relative to a storage root that each machine supplies, so machine
paths never enter the worlds repository.
"""

from __future__ import annotations

import io
from collections.abc import Mapping
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from ruamel.yaml import YAML
from ruamel.yaml.scalarstring import DoubleQuotedScalarString

from minecraft_assistant.world.coords import ChunkBox, chunks_covering

RECORD = "world.yaml"
STORAGE_ENV_VAR = "MINECRAFT_STORAGE"
ID_PATTERN = r"^[a-z0-9]+(-[a-z0-9]+)*$"


class ProtectedRegion(BaseModel):
    """An area that destructive operations must keep. Corners are inclusive block (x, z)."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=ID_PATTERN)
    dimension: str = "minecraft:overworld"
    corner_a: tuple[int, int]
    corner_b: tuple[int, int]
    buffer: int = Field(default=0, ge=0, description="Extra blocks kept on every side")
    note: str | None = None

    def chunks(self) -> ChunkBox:
        return chunks_covering(self.corner_a, self.corner_b, self.buffer)


class WorldRecord(BaseModel):
    """worlds/<id>/world.yaml in a worlds repository."""

    model_config = ConfigDict(extra="forbid", title="world.yaml")

    schema_version: Literal[1] = 1
    id: str = Field(pattern=ID_PATTERN)
    name: str | None = None
    edition: Literal["java", "bedrock"]
    minecraft_version: str | None = None
    location: str | None = Field(
        default=None, description="World folder, relative to the machine's storage root"
    )
    parent: str | None = Field(default=None, pattern=ID_PATTERN)
    protected_regions: list[ProtectedRegion] = Field(default_factory=list)


class StorageRootMissing(Exception):
    """No storage root was supplied, so a location can't be recorded portably."""


class OutsideStorageRoot(Exception):
    def __init__(self, path: Path, root: Path) -> None:
        super().__init__(f"{path} is not inside {root}")
        self.path = path
        self.root = root


class RecordExists(Exception):
    def __init__(self, path: Path) -> None:
        super().__init__(f"{path} already exists")
        self.path = path


def storage_root(explicit: str | None, env: Mapping[str, str]) -> Path | None:
    value = explicit or env.get(STORAGE_ENV_VAR)
    return Path(value).expanduser().resolve() if value else None


def relative_location(world: Path, root: Path) -> str:
    resolved = world.resolve()
    if not resolved.is_relative_to(root):
        raise OutsideStorageRoot(resolved, root)
    return resolved.relative_to(root).as_posix()


def record_path(worlds_repo: Path, world_id: str) -> Path:
    return worlds_repo / "worlds" / world_id / RECORD


def dump(record: WorldRecord) -> str:
    yaml = YAML()
    yaml.default_flow_style = None
    buffer = io.StringIO()
    data = record.model_dump(mode="json", exclude_defaults=False, exclude_none=True)
    if "minecraft_version" in data:
        # Quote versions: unquoted, 1.21 or 26.1 would read back as a number.
        data["minecraft_version"] = DoubleQuotedScalarString(data["minecraft_version"])
    yaml.dump(data, buffer)
    return buffer.getvalue()


def write_new(worlds_repo: Path, record: WorldRecord) -> Path:
    """Write a new record. Never overwrites: an existing record is refused."""
    path = record_path(worlds_repo, record.id)
    if path.exists():
        raise RecordExists(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "x", encoding="utf-8") as handle:
        handle.write(dump(record))
    return path


def load(path: Path) -> WorldRecord:
    return WorldRecord.model_validate(YAML(typ="safe").load(path.read_text(encoding="utf-8")))

