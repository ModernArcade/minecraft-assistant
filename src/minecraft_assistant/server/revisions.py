"""Revisions and history: ``servers/<folder>/revisions/<id>/`` and ``history.jsonl``.

Each deploy freezes a revision: ``revision.yaml`` and a copy of what it was
made of in ``contents/``. A revision never changes; its status lives in the
history, one JSON object per line, only ever appended. Each line is flushed
to disk before the step it describes starts, so an interrupted deploy can be
resumed. Both layouts were signed off by the owner (ADR-0016); see
docs/design/server-management.md.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML

from minecraft_assistant.server.blueprint import BLUEPRINT, Blueprint

REVISIONS = "revisions"
REVISION_FILE = "revision.yaml"
CONTENTS = "contents"
HISTORY = "history.jsonl"
EVENTS = ("deploying", "step", "waiting", "deployed", "failed", "test_run")
STEPS = ("snapshot", "stop", "restore_world", "deploy_package", "start", "check")
UNION_MERGE = "servers/*/history.jsonl merge=union"
REVISIONS_KEPT = 10


def revision_id(now: datetime | None = None) -> str:
    return (now or datetime.now(UTC)).strftime("%Y%m%dT%H%M%SZ")


def unique_revision_id(folder: Path, now: datetime | None = None) -> str:
    """A timestamp id no revision or history event uses yet; the next free second."""
    moment = now or datetime.now(UTC)
    taken = {e["revision"] for e in read(folder).events} | (
        {p.name for p in (folder / REVISIONS).iterdir()} if (folder / REVISIONS).is_dir() else set()
    )
    while (rid := revision_id(moment)) in taken:
        moment += timedelta(seconds=1)
    return rid


def timestamp(now: datetime | None = None) -> str:
    return (now or datetime.now(UTC)).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass(frozen=True)
class Revision:
    server: str
    description: str
    assistant_version: str
    driver: str
    lock: dict[str, str]
    previous: str | None = None
    snapshot: dict[str, str] | None = None
    snapshot_skipped: str | None = None
    contents_from: str | None = None
    world_from: dict[str, str] | None = None
    test_run: str | None = None

    def to_yaml(self) -> dict[str, Any]:
        data: dict[str, Any] = {"schema_version": 1, "server": self.server}
        if self.previous:
            data["previous"] = self.previous
        if self.contents_from:
            data["contents_from"] = self.contents_from
        data["description"] = self.description
        data["assistant_version"] = self.assistant_version
        data["driver"] = self.driver
        if self.snapshot:
            data["snapshot"] = self.snapshot
        else:
            data["snapshot_skipped"] = self.snapshot_skipped
        if self.world_from:
            data["world_from"] = self.world_from
        if self.test_run:
            data["test_run"] = self.test_run
        data["lock"] = self.lock
        return data


def fingerprint(folder: Path, blueprint: Blueprint) -> str:
    """One hash of what a revision is made of: the blueprint, pack and config, by path and content."""
    files = [folder / BLUEPRINT]
    for part in [blueprint.pack.rstrip("/") if blueprint.pack else None, "config"]:
        if part and (folder / part).is_dir():
            files += sorted(p for p in (folder / part).rglob("*") if p.is_file())
    digest = hashlib.sha256()
    for path in files:
        digest.update(path.relative_to(folder).as_posix().encode() + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return "sha256:" + digest.hexdigest()


def write_revision(folder: Path, blueprint: Blueprint, rid: str, revision: Revision) -> Path:
    """Freeze a revision: its record and a copy of the blueprint, pack and config."""
    target = folder / REVISIONS / rid
    contents = target / CONTENTS
    contents.mkdir(parents=True)
    shutil.copy2(folder / BLUEPRINT, contents / BLUEPRINT)
    if blueprint.pack:
        shutil.copytree(folder / blueprint.pack, contents / blueprint.pack.rstrip("/"))
    if (folder / "config").is_dir():
        shutil.copytree(folder / "config", contents / "config")
    out = io.StringIO()
    yaml = YAML()
    yaml.width = 4096
    yaml.dump(revision.to_yaml(), out)
    (target / REVISION_FILE).write_text(out.getvalue(), encoding="utf-8")
    return target


def read_revision(folder: Path, rid: str) -> dict[str, Any]:
    data: dict[str, Any] = YAML(typ="safe").load((folder / REVISIONS / rid / REVISION_FILE).read_text(encoding="utf-8"))
    return data


def prune(folder: Path, keep_current: str | None, kept: int = REVISIONS_KEPT) -> list[str]:
    """Remove the oldest revisions beyond ``kept``, never the current one."""
    root = folder / REVISIONS
    ids = sorted(p.name for p in root.iterdir() if p.is_dir()) if root.is_dir() else []
    removed = []
    for rid in ids[: max(0, len(ids) - kept)]:
        if rid != keep_current:
            shutil.rmtree(root / rid)
            removed.append(rid)
    return removed


def append(folder: Path, event: str, revision: str | None, **fields: str) -> dict[str, str | None]:
    """Append one event and flush it to disk before returning."""
    entry: dict[str, str | None] = {"at": timestamp(), "event": event, "revision": revision, **fields}
    with (folder / HISTORY).open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    return entry


@dataclass
class History:
    events: list[dict[str, Any]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def current(self) -> str | None:
        """The latest revision recorded as deployed."""
        deployed = [e["revision"] for e in self.events if e["event"] == "deployed"]
        return deployed[-1] if deployed else None

    def last_packaged(self) -> str | None:
        """The revision that last wrote the server's package, deployed or not: what's on disk."""
        written = [e["revision"] for e in self.events if e["event"] == "step" and e.get("step") == "deploy_package"]
        return written[-1] if written else None

    def _last(self) -> dict[str, dict[str, Any]]:
        last: dict[str, dict[str, Any]] = {}
        for event in self.events:
            if event["event"] != "test_run":
                last[event["revision"]] = event
        return last

    def waiting(self) -> tuple[str, str] | None:
        """A revision waiting for the person to do a step: (revision, step)."""
        for revision, event in self._last().items():
            if event["event"] == "waiting":
                return revision, event["step"]
        return None

    def interrupted(self) -> tuple[str, str] | None:
        """A revision whose last event is a step: (revision, step) to resume from."""
        for revision, event in self._last().items():
            if event["event"] == "step":
                return revision, event["step"]
        return None


def read(folder: Path) -> History:
    """Every event, oldest first; unknown events and broken lines are skipped with a warning."""
    history = History()
    path = folder / HISTORY
    if not path.is_file():
        return history
    lines = path.read_text(encoding="utf-8").split("\n")
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            unfinished = number == len(lines) or (number == len(lines) - 1 and lines[-1] == "")
            reason = "an unfinished last line" if unfinished else "a line that isn't JSON"
            history.warnings.append(f"{HISTORY} line {number}: skipped {reason}")
            continue
        if not isinstance(event, dict) or event.get("event") not in EVENTS or "revision" not in event:
            kind = event.get("event") if isinstance(event, dict) else None
            history.warnings.append(f"{HISTORY} line {number}: skipped an event this version doesn't know ({kind})")
            continue
        history.events.append(event)
    history.events.sort(key=lambda e: str(e.get("at", "")))
    return history


def ensure_union_merge(repo: Path) -> bool:
    """Mark history files as union-merged in the worlds repository's .gitattributes."""
    path = repo / ".gitattributes"
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    if UNION_MERGE in text.splitlines():
        return False
    path.write_text(text + ("" if not text or text.endswith("\n") else "\n") + UNION_MERGE + "\n", encoding="utf-8")
    return True


def events_for(history: History, revision: str) -> Iterable[dict[str, Any]]:
    return (e for e in history.events if e["revision"] == revision)
