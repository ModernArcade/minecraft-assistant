"""World records in the worlds repository: ``worlds/<id>/world.yaml`` (ADR-0009).

A record holds only facts that don't drift: identity, edition, location,
lineage, and protected regions. Observed state such as the Minecraft version
changes whenever a server opens the world, so it is read with ``world inspect``
rather than stored. The world's files stay in external storage, at a location
relative to a storage root that each machine supplies.
"""

from __future__ import annotations

import io
import shutil
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from ruamel.yaml import YAML
from ruamel.yaml.comments import CommentedMap, CommentedSeq

from minecraft_assistant.paths import resolve_within
from minecraft_assistant.world import selection
from minecraft_assistant.world.coords import chunks_covering

RECORD = "world.yaml"
STORAGE_ENV_VAR = "MINECRAFT_STORAGE"
ID_PATTERN = r"^[a-z0-9]+(-[a-z0-9]+)*$"


class ProtectedRegion(BaseModel):
    """An area that destructive operations must keep.

    Either two inclusive block corners (x, z), or a selection painted in MCA
    Selector and stored beside the record. ``buffer_blocks`` widens it on every
    side; when absent, the settings default applies (the area's own value wins).
    """

    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=ID_PATTERN)
    dimension: str = "minecraft:overworld"
    corner_a: tuple[int, int] | None = None
    corner_b: tuple[int, int] | None = None
    selection: str | None = Field(
        default=None, description="Selection file, relative to the world record's folder"
    )
    buffer_blocks: int | None = Field(default=None, ge=0, description="Extra blocks kept on every side")
    note: str | None = None

    @model_validator(mode="after")
    def corners_or_selection(self) -> ProtectedRegion:
        has_corners = self.corner_a is not None and self.corner_b is not None
        partial = (self.corner_a is None) != (self.corner_b is None)
        if partial or has_corners == (self.selection is not None):
            raise ValueError("give either corner_a and corner_b, or selection")
        return self

    def chunks(self, record_dir: Path, default_buffer_blocks: int) -> set[tuple[int, int]]:
        buffer = self.buffer_blocks if self.buffer_blocks is not None else default_buffer_blocks
        if self.corner_a is not None and self.corner_b is not None:
            box = chunks_covering(self.corner_a, self.corner_b, buffer)
            return {
                (x, z)
                for x in range(box.min_x, box.max_x + 1)
                for z in range(box.min_z, box.max_z + 1)
            }
        assert self.selection is not None
        path = resolve_within(record_dir, self.selection)
        return selection.widen(selection.read(path), buffer)


class WorldRecord(BaseModel):
    """worlds/<id>/world.yaml in a worlds repository."""

    model_config = ConfigDict(extra="forbid", title="world.yaml")

    schema_version: Literal[1] = 1
    id: str = Field(pattern=ID_PATTERN)
    name: str | None = None
    edition: Literal["java", "bedrock"]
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


def storage_root(
    explicit: str | None, env: Mapping[str, str], configured: str | None = None
) -> Path | None:
    value = explicit or env.get(STORAGE_ENV_VAR) or configured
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
    yaml.dump(record.model_dump(mode="json", exclude_defaults=False, exclude_none=True), buffer)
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



class NoRecord(Exception):
    def __init__(self, path: Path) -> None:
        super().__init__(f"{path} does not exist")
        self.path = path


class DuplicateArea(Exception):
    def __init__(self, world_id: str, area_id: str) -> None:
        super().__init__(f"{world_id} already has a protected area named {area_id}")
        self.world_id = world_id
        self.area_id = area_id


def add_protected_region(
    worlds_repo: Path, world_id: str, area: ProtectedRegion, selection_source: Path | None = None
) -> Path:
    """Append a protected area to a world record, keeping its comments and layout.

    A painted selection is validated, then copied to ``protected/<area id>.csv``
    beside the record.
    """
    path = record_path(worlds_repo, world_id)
    if not path.is_file():
        raise NoRecord(path)
    yaml = YAML()
    data = yaml.load(path.read_text(encoding="utf-8"))
    existing = data.get("protected_regions") or []
    if any(entry.get("id") == area.id for entry in existing):
        raise DuplicateArea(world_id, area.id)
    target = None
    if selection_source is not None:
        selection.read(selection_source)
        target = path.parent / "protected" / f"{area.id}.csv"
        if target.exists():
            raise DuplicateArea(world_id, area.id)
        area = area.model_copy(update={"selection": f"protected/{area.id}.csv"})
    entry = CommentedMap()
    for key, value in area.model_dump(mode="json", exclude_none=True).items():
        if isinstance(value, list):
            value = CommentedSeq(value)
            value.fa.set_flow_style()
        entry[key] = value
    if "protected_regions" not in data or data["protected_regions"] is None:
        data["protected_regions"] = CommentedSeq()
    data["protected_regions"].append(entry)
    WorldRecord.model_validate(YAML(typ="safe").load(_dump(yaml, data)))
    if target is not None and selection_source is not None:
        target.parent.mkdir(exist_ok=True)
        shutil.copyfile(selection_source, target)
    path.write_text(_dump(yaml, data), encoding="utf-8")
    return path


def _dump(yaml: YAML, data: Any) -> str:
    buffer = io.StringIO()
    yaml.dump(data, buffer)
    return buffer.getvalue()
