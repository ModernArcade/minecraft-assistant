"""Checksummed snapshots and verified working copies of world folders.

A snapshot is a ``.tar.gz`` archive plus a manifest recording the SHA-256 of
every file as it was archived, and of the archive itself. Verification reads
the archive back and compares. The source world is only ever read.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import tarfile
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import IO, Any

CHUNK = 1024 * 1024
MANIFEST_SUFFIX = ".manifest.json"


class OverlappingPaths(Exception):
    """Source and output overlap, so writing could alter the source."""

    def __init__(self, source: Path, output: Path) -> None:
        super().__init__(f"{output} overlaps {source}")
        self.source = source
        self.output = output


@dataclass
class Snapshot:
    archive: Path
    manifest: Path
    files: int
    bytes: int
    archive_sha256: str
    content_sha256: str


@dataclass
class Verification:
    archive: Path
    checked: int = 0
    problems: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems


class _HashingReader:
    def __init__(self, handle: IO[bytes]) -> None:
        self.handle = handle
        self.digest = hashlib.sha256()

    def read(self, size: int = -1) -> bytes:
        data = self.handle.read(size)
        self.digest.update(data)
        return data


def check_separate(source: Path, output: Path) -> None:
    source, output = source.resolve(), output.resolve()
    if output.is_relative_to(source) or source.is_relative_to(output):
        raise OverlappingPaths(source, output)


def world_files(source: Path) -> list[Path]:
    """Regular files under ``source``, sorted, not following symbolic links."""
    found = []
    for root, dirs, files in os.walk(source, followlinks=False):
        dirs.sort()
        for name in sorted(files):
            path = Path(root) / name
            if path.is_file() and not path.is_symlink():
                found.append(path)
    return found


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while block := handle.read(CHUNK):
            digest.update(block)
    return digest.hexdigest()


def content_fingerprint(file_hashes: dict[str, str]) -> str:
    """One hash identifying an exact set of files and their contents.

    It is the SHA-256 of ``sha256sum``-style lines (``<hash>  <path>``) sorted by
    path, so the same world state gives the same fingerprint whether it was
    snapshotted, copied, or tested.
    """
    lines = "".join(f"{digest}  {path}\n" for path, digest in sorted(file_hashes.items()))
    return hashlib.sha256(lines.encode("utf-8")).hexdigest()


def fingerprint_folder(source: Path) -> str:
    return content_fingerprint(
        {path.relative_to(source).as_posix(): sha256_file(path) for path in world_files(source)}
    )


def create(
    source: Path,
    output_dir: Path,
    now: datetime | None = None,
    *,
    version: str | None = None,
    data_version: int | None = None,
    last_played: str | None = None,
    last_modified: str | None = None,
) -> Snapshot:
    source = source.resolve()
    check_separate(source, output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    stamp = (now or datetime.now(UTC)).strftime("%Y%m%dT%H%M%SZ")
    archive = output_dir.resolve() / f"{source.name}-{stamp}.tar.gz"
    manifest_path = archive.with_name(archive.name.removesuffix(".tar.gz") + MANIFEST_SUFFIX)
    entries: dict[str, dict[str, Any]] = {}
    total = 0
    with tarfile.open(archive, "x:gz") as tar:
        for path in world_files(source):
            name = path.relative_to(source).as_posix()
            info = tar.gettarinfo(str(path), arcname=name)
            with path.open("rb") as handle:
                reader = _HashingReader(handle)
                tar.addfile(info, reader)
            entries[name] = {"size": info.size, "sha256": reader.digest.hexdigest()}
            total += info.size
    archive_sha = sha256_file(archive)
    content_sha = content_fingerprint({name: entry["sha256"] for name, entry in entries.items()})
    manifest = {
        "format": 1,
        "source_name": source.name,
        "created": stamp,
        "archive": archive.name,
        "archive_sha256": archive_sha,
        "content_sha256": content_sha,
        "version": version,
        "data_version": data_version,
        "last_played": last_played,
        "last_modified": last_modified,
        "files": entries,
    }
    with open(manifest_path, "x", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2, sort_keys=True)
    return Snapshot(archive, manifest_path, len(entries), total, archive_sha, content_sha)


def manifest_path(archive: Path) -> Path:
    return archive.with_name(archive.name.removesuffix(".tar.gz") + MANIFEST_SUFFIX)


def read_manifest(archive: Path) -> dict[str, Any]:
    path = manifest_path(archive.resolve())
    if not path.is_file():
        return {}
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return data


def verify(archive: Path) -> Verification:
    archive = archive.resolve()
    result = Verification(archive)
    manifest_path = archive.with_name(archive.name.removesuffix(".tar.gz") + MANIFEST_SUFFIX)
    if not manifest_path.is_file():
        result.problems.append(f"no manifest at {manifest_path.name}")
        return result
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if sha256_file(archive) != manifest["archive_sha256"]:
        result.problems.append("archive checksum does not match the manifest")
    expected: dict[str, dict[str, Any]] = manifest["files"]
    recorded = {name: entry["sha256"] for name, entry in expected.items()}
    if content_fingerprint(recorded) != manifest.get("content_sha256"):
        result.problems.append("content fingerprint does not match the manifest's files")
    seen = set()
    try:
        with tarfile.open(archive, "r:gz") as tar:
            for member in tar:
                if not member.isfile():
                    continue
                seen.add(member.name)
                handle = tar.extractfile(member)
                if handle is None or member.name not in expected:
                    result.problems.append(f"unexpected file {member.name}")
                    continue
                digest = hashlib.sha256()
                while block := handle.read(CHUNK):
                    digest.update(block)
                if digest.hexdigest() != expected[member.name]["sha256"]:
                    result.problems.append(f"changed file {member.name}")
                result.checked += 1
    except (tarfile.TarError, OSError, EOFError) as error:
        result.problems.append(f"archive could not be read: {error}")
    for name in sorted(set(expected) - seen):
        result.problems.append(f"missing file {name}")
    return result


def copy(source: Path, destination: Path) -> int:
    """Copy a world into an empty or new folder, then confirm every file matches."""
    source = source.resolve()
    check_separate(source, destination)
    files = world_files(source)
    destination.mkdir(parents=True, exist_ok=True)
    for path in files:
        target = destination / path.relative_to(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
    mismatched = [
        path.relative_to(source).as_posix()
        for path in files
        if sha256_file(path) != sha256_file(destination / path.relative_to(source))
    ]
    if mismatched:
        raise OSError(f"copy does not match the source: {', '.join(mismatched[:5])}")
    return len(files)
