"""Inspect a world folder without modifying it."""

from __future__ import annotations

import os
from collections import Counter
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from minecraft_assistant.world import bedrock, bedrock_db, java

Edition = Literal["java", "bedrock"]


class NotAWorld(Exception):
    """A folder is not a Java or Bedrock world."""

    def __init__(self, path: Path, reason: str) -> None:
        super().__init__(f"{path} {reason}")
        self.path = path
        self.reason = reason


@dataclass
class DimensionReport:
    name: str
    region_files: int | None  # None for Bedrock, which has no region files
    chunks: int
    entities: dict[str, int] | None
    unreadable_chunks: int = 0
    inhabited_chunks: int | None = None


@dataclass
class WorldReport:
    path: Path
    edition: Edition
    name: str | None
    version: str | None
    data_version: int | None
    size_bytes: int
    last_played: str | None
    last_modified: str | None
    dimensions: list[DimensionReport] = field(default_factory=list)
    not_counted: list[str] = field(default_factory=list)

    @property
    def entity_totals(self) -> dict[str, int]:
        totals: Counter[str] = Counter()
        for dimension in self.dimensions:
            totals.update(dimension.entities or {})
        return dict(sorted(totals.items(), key=lambda item: (-item[1], item[0])))


def detect_edition(path: Path) -> Edition:
    if not path.is_dir():
        raise NotAWorld(path, "is not a folder")
    level = path / "level.dat"
    if not level.is_file():
        raise NotAWorld(path, "has no level.dat")
    if (path / "db").is_dir():
        return "bedrock"
    with level.open("rb") as handle:
        if handle.read(2) == b"\x1f\x8b":
            return "java"
    raise NotAWorld(path, "has a level.dat that is neither Java nor Bedrock")


def inspect(path: Path, *, play_time: bool = False) -> WorldReport:
    path = path.resolve()
    edition = detect_edition(path)
    size = folder_size(path)
    modified = last_modified(path)
    if edition == "bedrock":
        level = bedrock.read_level(path)
        report = WorldReport(
            path=path,
            edition=edition,
            name=level.name,
            version=level.version,
            data_version=None,
            size_bytes=size,
            last_played=utc(level.last_played_s),
            last_modified=modified,
        )
        add_bedrock_counts(report, path)
        return report
    java_level = java.read_level(path)
    report = WorldReport(
        path=path,
        edition=edition,
        name=java_level.name,
        version=java_level.version,
        data_version=java_level.data_version,
        size_bytes=size,
        last_played=utc(java_level.last_played_ms / 1000 if java_level.last_played_ms else None),
        last_modified=modified,
    )
    entities_supported = True
    for dimension in java.find_dimensions(path):
        regions = java.region_files(dimension.path / "region")
        dimension.region_files = len(regions)
        dimension.chunks = sum(java.count_chunks(region) for region in regions)
        entities_supported = java.count_entities(dimension, java_level.data_version)
        report.dimensions.append(
            DimensionReport(
                name=dimension.name,
                region_files=dimension.region_files,
                chunks=dimension.chunks,
                entities=dict(dimension.entities) if entities_supported else None,
                unreadable_chunks=dimension.unreadable_chunks,
                inhabited_chunks=java.count_inhabited(dimension) if play_time else None,
            )
        )
    if not entities_supported:
        report.not_counted.append(
            "entities: worlds saved before Minecraft 1.17 store them inside chunks, "
            "which is not read yet"
        )
    if any(dimension.unreadable_chunks for dimension in report.dimensions):
        report.not_counted.append(
            "entities in some chunks: their compression is not supported "
            "(LZ4 or external chunk files)"
        )
    return report


def add_bedrock_counts(report: WorldReport, path: Path) -> None:
    try:
        counts = bedrock.count(path)
    except bedrock_db.UnreadableDatabase as error:
        report.not_counted.append(f"chunks and entities: the world database could not be read ({error})")
        return
    for number, name in bedrock_db.DIMENSIONS.items():
        entities = counts.entities.get(number, Counter())
        if counts.chunks[number] or entities:
            report.dimensions.append(
                DimensionReport(name=name, region_files=None, chunks=counts.chunks[number], entities=dict(entities))
            )
    if counts.unlisted_entities:
        report.not_counted.append(
            f"{counts.unlisted_entities:,} entity record{'' if counts.unlisted_entities == 1 else 's'} "
            "no chunk lists; Bedrock never loads them"
        )


def folder_size(path: Path) -> int:
    total = 0
    for root, _, files in os.walk(path, followlinks=False):
        for name in files:
            file = Path(root) / name
            if not file.is_symlink():
                total += file.stat().st_size
    return total


def utc(epoch_seconds: float | None) -> str | None:
    """Format a Unix time as UTC ISO 8601 to the second, or None for a missing or zero value."""
    if not epoch_seconds:
        return None
    return datetime.fromtimestamp(epoch_seconds, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def last_modified(path: Path) -> str | None:
    """The newest modification time of any file in the world, as UTC ISO 8601."""
    newest = 0.0
    for root, _, files in os.walk(path, followlinks=False):
        for name in files:
            file = Path(root) / name
            if not file.is_symlink():
                newest = max(newest, file.stat().st_mtime)
    return utc(newest)
