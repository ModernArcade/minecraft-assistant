"""Plan and apply trims of Java worlds with MCA Selector.

Planning never deletes anything. Applying trims a verified copy, never the
source. What is protected is computed here, from protected areas, never by
MCA Selector's filter. MCA Selector is only asked which chunks fall below the
play-time threshold, and its answers are checked: it always exits 0, so
``error:`` lines are treated as failure, and chunks it can't evaluate are
kept. Formats are documented in the architecture (signed off, ADR-0016).
"""

from __future__ import annotations

import hashlib
import json
import struct
import subprocess
from collections.abc import Callable
from dataclasses import dataclass, field
from importlib.metadata import version as package_version
from pathlib import Path
from typing import Any, Protocol

from minecraft_assistant import containers, tools
from minecraft_assistant.world import java, loadtest, records, selection, snapshot
from minecraft_assistant.world.evidence import Record, now
from minecraft_assistant.world.inspection import WorldReport, inspect
from minecraft_assistant.world.selection import Chunk

PLAN_FILE = "plan.json"
TICKS_PER_MINUTE = 20 * 60

APPLY_CHECKS = [
    ("source-snapshot", "source snapshot verified"),
    ("plan-current", "plan matches the world as it is now"),
    ("deleted", "planned chunks deleted"),
    ("protected-intact", "every protected chunk is still present"),
    ("output-loads", "trimmed world loads"),
]


class TrimRefused(Exception):
    """A plan can't safely be made or applied; the message says why."""


class ToolFailed(Exception):
    pass


class Runner(Protocol):
    def __call__(self, args: list[str]) -> subprocess.CompletedProcess[str]: ...


def run_process(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, capture_output=True, text=True)


def chunk_positions(region: Path) -> set[Chunk]:
    """Absolute coordinates of every chunk stored in a region file."""
    rx, rz = (int(part) for part in region.name.split(".")[1:3])
    with region.open("rb") as handle:
        header = handle.read(4096)
    if len(header) < 4096:
        return set()
    return {
        (rx * 32 + index % 32, rz * 32 + index // 32)
        for index, location in enumerate(struct.unpack(">1024I", header))
        if location
    }


def dimension_chunks(dimension: java.Dimension) -> set[Chunk]:
    found: set[Chunk] = set()
    for region in java.region_files(dimension.path / "region"):
        found |= chunk_positions(region)
    return found


def file_slug(dimension: str) -> str:
    return dimension.replace(":", "_").replace("/", "_")


@dataclass
class McaSelector:
    runner: Runner = run_process

    def _args(self, world: Path, dimension: java.Dimension, extra: list[str], mounts: list[containers.Mount], read_only: bool) -> list[str]:
        jar = tools.ensure(tools.MCA_SELECTOR)
        relative = dimension.path.relative_to(world)
        folders = []
        for kind in ("region", "entities", "poi"):
            if (dimension.path / kind).is_dir():
                folders += [f"--{kind}", f"/world/{relative.as_posix()}/{kind}".replace("/./", "/")]
        return containers.run_args(
            tools.JAVA_RUNTIME_IMAGE,
            ["java", "-jar", "/tools/mcaselector.jar", "--world", "/world", *folders, *extra],
            [containers.Mount(world, "/world", read_only=read_only), containers.Mount(jar, "/tools/mcaselector.jar"), *mounts],
        )

    def _run(self, args: list[str]) -> str:
        done = self.runner(args)
        output = done.stdout + done.stderr
        errors = [line for line in output.splitlines() if line.startswith("error:")]
        if done.returncode != 0 or errors:
            raise ToolFailed("; ".join(errors) or f"MCA Selector exited with code {done.returncode}")
        return output

    def select(self, world: Path, dimension: java.Dimension, query: str, work: Path) -> set[Chunk]:
        out = work / "select.csv"
        out.unlink(missing_ok=True)
        self._run(
            self._args(
                world, dimension,
                ["--mode", "select", "--query", query, "--output", "/out/select.csv"],
                [containers.Mount(work, "/out", read_only=False)],
                read_only=True,
            )
        )
        return selection.read(out) if out.exists() else set()

    def delete(self, world: Path, dimension: java.Dimension, chosen: Path) -> None:
        self._run(
            self._args(
                world, dimension,
                ["--mode", "delete", "--selection", "/plan/delete.csv"],
                [containers.Mount(chosen, "/plan/delete.csv")],
                read_only=False,
            )
        )


def protected_chunks(record: records.WorldRecord | None, record_dir: Path | None, dimension: str, default_buffer: int) -> set[Chunk]:
    if record is None or record_dir is None:
        return set()
    chunks: set[Chunk] = set()
    for area in record.protected_regions:
        if area.dimension == dimension:
            chunks |= area.chunks(record_dir, default_buffer)
    return chunks


@dataclass
class Plan:
    data: dict[str, Any]
    selections: dict[str, set[Chunk]] = field(default_factory=dict)


def make_plan(
    world: Path,
    report: WorldReport,
    *,
    record: records.WorldRecord | None,
    record_dir: Path | None,
    min_inhabited_minutes: float,
    default_buffer: int,
    work: Path,
    tool: McaSelector | None = None,
) -> Plan:
    tool = tool or McaSelector()
    messages: list[dict[str, str]] = []
    areas = [a.id for a in record.protected_regions] if record else []
    if not areas:
        messages.append({"level": "warning", "source": "minecraft-assistant", "text": "no protected areas: only the time rule keeps chunks"})
    time_rule = min_inhabited_minutes > 0
    dimensions: list[dict[str, Any]] = []
    deletions: dict[str, set[Chunk]] = {}
    played_anywhere = False
    found = java.find_dimensions(world)
    if time_rule:
        for dimension in found:
            if tool.select(world, dimension, "InhabitedTime > 0", work):
                played_anywhere = True
                break
        if not played_anywhere:
            time_rule = False
            messages.append({
                "level": "warning",
                "source": "minecraft-assistant",
                "text": "no chunk in this world has recorded play time, so the time rule was not applied; only protected areas are kept",
            })
    threshold = round(min_inhabited_minutes * TICKS_PER_MINUTE)
    for dimension in found:
        every = dimension_chunks(dimension)
        protected = protected_chunks(record, record_dir, dimension.name, default_buffer) & every
        if time_rule:
            played = tool.select(world, dimension, f"InhabitedTime >= {threshold}", work) & every
            below = tool.select(world, dimension, f"InhabitedTime < {threshold}", work) & every
            unevaluated = every - played - below
            delete = below - protected
        else:
            played = set()
            unevaluated = set()
            delete = every - protected
        keep = every - delete - unevaluated
        deletions[dimension.name] = delete
        dimensions.append({
            "name": dimension.name,
            "chunks": len(every),
            "delete": len(delete),
            "keep": len(keep),
            "unevaluated": len(unevaluated),
            "kept_by": {"protected": len(protected), "inhabited": len(played)},
            "selection": f"{file_slug(dimension.name)}.csv",
        })
    total_kept = sum(d["keep"] + d["unevaluated"] for d in dimensions)
    if dimensions and total_kept == 0:
        raise TrimRefused("this plan would keep nothing")
    data = {
        "format": 1,
        "kind": "world-trim-plan",
        "assistant_version": package_version("minecraft-assistant"),
        "created_at": now(),
        "world": {
            **({"record": record.id} if record else {}),
            "edition": report.edition,
            "version": report.version,
            "data_version": report.data_version,
            "content_sha256": snapshot.fingerprint_folder(world),
        },
        "rules": {"protected_regions": areas, "min_inhabited_minutes": min_inhabited_minutes if time_rule else 0},
        "dimensions": dimensions,
        "tool": {
            "name": tools.MCA_SELECTOR.name,
            "version": tools.MCA_SELECTOR.version,
            "sha256": tools.MCA_SELECTOR.sha256,
            "runtime_image": tools.JAVA_RUNTIME_IMAGE,
        },
        "messages": messages,
    }
    return Plan(data, deletions)


def write_plan(plan: Plan, folder: Path) -> Path:
    for dimension in plan.data["dimensions"]:
        selection.write(folder / dimension["selection"], plan.selections[dimension["name"]])
    path = folder / PLAN_FILE
    with open(path, "x", encoding="utf-8") as handle:
        json.dump(plan.data, handle, indent=2)
        handle.write("\n")
    return path


def read_plan(folder: Path) -> tuple[dict[str, Any], dict[str, set[Chunk]], str]:
    raw = (folder / PLAN_FILE).read_bytes()
    data: dict[str, Any] = json.loads(raw)
    if data.get("kind") != "world-trim-plan" or data.get("format") != 1:
        raise TrimRefused(f"{folder / PLAN_FILE} is not a trim plan")
    selections = {d["name"]: selection.read(folder / d["selection"]) for d in data["dimensions"]}
    return data, selections, hashlib.sha256(raw).hexdigest()


@dataclass
class TrimRecord(Record):
    source: dict[str, Any] = field(default_factory=dict)
    output: dict[str, Any] = field(default_factory=dict)
    plan: dict[str, Any] = field(default_factory=dict)
    dimensions: list[dict[str, Any]] = field(default_factory=list)
    tool: dict[str, Any] = field(default_factory=dict)

    def to_json(self) -> dict[str, Any]:
        return {
            **self.header("world-trim"),
            "source": self.source,
            "output": self.output,
            "plan": self.plan,
            "dimensions": self.dimensions,
            "tool": self.tool,
            **self.tail(),
        }


def apply_plan(
    source: Path,
    report: WorldReport,
    plan_folder: Path,
    snapshot_archive: Path,
    output: Path,
    *,
    record: records.WorldRecord | None,
    record_dir: Path | None,
    default_buffer: int,
    output_record: str | None = None,
    tool: McaSelector | None = None,
    load_test: Callable[[Path, WorldReport], loadtest.Evidence] | None = None,
) -> TrimRecord:
    tool = tool or McaSelector()
    data, deletions, plan_sha = read_plan(plan_folder)
    trim: TrimRecord = TrimRecord.with_checks(
        *APPLY_CHECKS,
        plan={"created_at": data["created_at"], "sha256": plan_sha},
        tool={**data["tool"], "runtime_digest": None},
    )
    current = snapshot.fingerprint_folder(source)
    trim.source = {
        **({"record": record.id} if record else {}),
        "edition": report.edition,
        "version": report.version,
        "data_version": report.data_version,
        "last_played": report.last_played,
        "last_modified": report.last_modified,
        "content_sha256": current,
        "snapshot_sha256": None,
    }

    verified = snapshot.verify(snapshot_archive)
    manifest = snapshot.read_manifest(snapshot_archive)
    if not verified.ok or manifest.get("content_sha256") != current:
        detail = "; ".join(verified.problems) or "the snapshot is not of the world as it is now"
        trim.check("source-snapshot").record("failed", detail)
        return trim
    trim.source["snapshot_sha256"] = manifest["archive_sha256"]
    trim.check("source-snapshot").record("passed", snapshot_archive.name)

    if data["world"]["content_sha256"] != current:
        trim.check("plan-current").record("failed", "the world has changed since the plan was made")
        return trim
    clashes = sum(
        len(deletions[name] & protected_chunks(record, record_dir, name, default_buffer)) for name in deletions
    )
    if clashes:
        trim.check("plan-current").record("failed", f"the plan would delete {clashes} protected chunks")
        return trim
    trim.check("plan-current").record("passed")

    snapshot.copy(source, output)
    found = {d.name: d for d in java.find_dimensions(output)}
    before = {name: dimension_chunks(dim) for name, dim in found.items()}
    for name, chosen in deletions.items():
        if chosen and name in found:
            selection_file = plan_folder / f"{file_slug(name)}.csv"
            try:
                tool.delete(output, found[name], selection_file)
            except ToolFailed as error:
                trim.message("error", "mcaselector", str(error), check="deleted")
                trim.check("deleted").record("failed", "MCA Selector reported an error")
                return trim
    trim.tool["runtime_digest"] = containers.image_digest(tools.JAVA_RUNTIME_IMAGE)
    after = {name: dimension_chunks(dim) for name, dim in found.items()}
    remaining = sum(len(after.get(name, set()) & chosen) for name, chosen in deletions.items())
    trim.dimensions = [
        {"name": name, "chunks_before": len(before[name]), "deleted": len(before[name] - after[name]), "chunks_after": len(after[name])}
        for name in found
    ]
    total = sum(d["deleted"] for d in trim.dimensions)
    if remaining:
        trim.check("deleted").record("failed", f"{remaining} planned chunks are still present")
        return trim
    trim.check("deleted").record("passed", f"{total:,} chunks")

    missing = sum(
        len((protected_chunks(record, record_dir, name, default_buffer) & before[name]) - after[name])
        for name in found
    )
    if missing:
        trim.check("protected-intact").record("failed", f"{missing} protected chunks are missing")
        return trim
    trim.check("protected-intact").record("passed")

    output_report = inspect(output)
    trim.output = {
        **({"record": output_record} if output_record else {}),
        "edition": output_report.edition,
        "version": output_report.version,
        "data_version": output_report.data_version,
        "content_sha256": snapshot.fingerprint_folder(output),
    }
    target_version = output_report.version or ""
    if load_test is None:
        def load_test(path: Path, report: WorldReport) -> loadtest.Evidence:
            return loadtest.run(path, report, target_version)
    evidence = load_test(output, output_report)
    passed = sum(1 for c in evidence.checks if c.result == "passed")
    for entry in evidence.messages:
        trim.message(entry["level"], entry["source"], entry["text"], check="output-loads")  # type: ignore[arg-type]
    trim.check("output-loads").record(
        "passed" if evidence.result == "passed" else "failed",
        f"{passed} of {len(evidence.checks)} load checks passed on Minecraft {target_version}",
    )
    return trim
