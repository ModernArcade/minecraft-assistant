"""Convert a Bedrock world to Java with Chunker, then load-test the result.

Chunker opens a Bedrock world database for writing (it takes a lock and may
write log files), so it never sees the source: it converts a verified working
copy in a temporary folder, which is deleted afterwards. Conversion refuses to start without a verified snapshot whose content
matches the source as it is now. The conversion record format is documented
in the architecture and was signed off by the owner (ADR-0016).
"""

from __future__ import annotations

import re
import shutil
from collections import Counter
import subprocess
import tempfile
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from minecraft_assistant import containers, tools
from minecraft_assistant.world import bedrock_db, entities, items, java, loadtest, snapshot
from minecraft_assistant.world.evidence import Record
from minecraft_assistant.world.inspection import NotAWorld, WorldReport, inspect

CHECKS = [
    ("source-snapshot", "source snapshot verified"),
    ("converted", "Chunker finished"),
    ("output-inspected", "output is a Java world"),
    ("empty-chunks-removed", "empty chunks removed"),
    ("items-known", "every item is known to Java"),
    ("output-loads", "converted world loads"),
]

# A load error about an item the items-known check already reported is that
# same problem, so it is a warning, not a failed load (the item check warns).
INVALID_ITEM = re.compile(r"Tried to load invalid item: .*: (\S+?)'?$")

# Chunker writes Bedrock chunk records that hold no terrain as finished, empty
# Java chunks, which show as holes to the void. Empty End chunks are real void.
EMPTY_CHUNK_DIMENSIONS = {"minecraft:overworld": "Overworld", "minecraft:the_nether": "Nether"}

KNOWN_LOSSES = (
    "Chunker does not convert mobs (villagers, pets, named mobs, armor stands, "
    "minecarts) or structure data (villages, strongholds); only item frames and "
    "paintings survive."
)

UNSUPPORTED_FORMAT = "Invalid value for option '--outputFormat'"


class Runner(Protocol):
    def __call__(self, args: list[str]) -> subprocess.CompletedProcess[str]: ...


def run_process(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, capture_output=True, text=True)


@dataclass
class ConversionRecord(Record):
    source: dict[str, Any] = field(default_factory=dict)
    output: dict[str, Any] = field(default_factory=dict)
    tool: dict[str, Any] = field(default_factory=dict)
    entity_changes: dict[str, Any] | None = None
    fixable_items: bool = False  # reported, not stored: `world items fix` can replace some

    def to_json(self) -> dict[str, Any]:
        return {
            **self.header("world-conversion"),
            "source": self.source,
            "output": self.output,
            **({"entity_changes": self.entity_changes} if self.entity_changes is not None else {}),
            "tool": self.tool,
            **self.tail(),
        }


def java_era(bedrock_version: str | None) -> tuple[int, ...] | None:
    """The oldest Java version of the same era as a Bedrock version.

    Bedrock kept 1.x numbering and jumped from 1.21.x to 1.26.x, while Java
    moved to year.drop numbering after 1.21.11 (see knowledge/minecraft-versions.md).
    """
    if not bedrock_version:
        return None
    try:
        parts = loadtest.parse_version(bedrock_version)
    except loadtest.UnsupportedVersion:
        return None
    if len(parts) < 2 or parts[0] != 1:
        return None
    return (parts[1],) if parts[1] >= 26 else (1, parts[1])


def older_era_warning(bedrock_version: str | None, java_version: str) -> str | None:
    era = java_era(bedrock_version)
    if era is None or loadtest.parse_version(java_version) >= era:
        return None
    era_name = ".".join(map(str, era)) + ".x"
    return (
        f"Java {java_version} is older than this Bedrock {bedrock_version} world's era "
        f"(Java {era_name}); blocks, items, and biomes added since {java_version} "
        "will be replaced or dropped"
    )


def output_format(minecraft_version: str) -> str:
    loadtest.parse_version(minecraft_version)
    return "JAVA_" + minecraft_version.replace(".", "_")


def source_fields(report: WorldReport, content_sha256: str) -> dict[str, Any]:
    fields: dict[str, Any] = {"edition": report.edition, "version": report.version}
    if report.data_version is not None:
        fields["data_version"] = report.data_version
    fields["last_played"] = report.last_played
    fields["last_modified"] = report.last_modified
    fields["content_sha256"] = content_sha256
    return fields


def read_source_entities(working_copy: Path, record: ConversionRecord) -> list[entities.Entity] | None:
    """Read the source's entities before Chunker opens the copy, which it may write to."""
    try:
        found = entities.bedrock_entities(working_copy)
    except bedrock_db.UnreadableDatabase as error:
        record.message("warning", "minecraft-assistant", f"source entities not counted: {error}", check="converted")
        return None
    totals = Counter(entity.id for entity in found)
    record.source["entities"] = dict(sorted(totals.items(), key=lambda item: (-item[1], item[0])))
    return found


def compare_entities(
    source: list[entities.Entity], source_version: str | None, output: Path, output_version: str, record: ConversionRecord
) -> None:
    try:
        changes = entities.compare(source, entities.java_entities(output)).to_json()
    except entities.CannotCompare as error:
        record.message("warning", "minecraft-assistant", f"entities not compared: {error}", check="converted")
        return
    record.entity_changes = changes
    lost = entities.lost_precious(changes)
    if lost:
        record.message("warning", "minecraft-assistant", f"{lost} in the conversion", check="converted")
    note = entities.stale_note(("bedrock", source_version), ("java", output_version))
    if note:
        record.message("warning", "minecraft-assistant", note[0].upper() + note[1:], check="converted")


def empty_chunks_detail(removed: dict[str, int]) -> str:
    total = sum(removed.values())
    if not total:
        return "no empty chunks found"
    counts = ", ".join(f"{label} {count:,}" for label, count in removed.items())
    return f"removed {total:,} empty chunks ({counts})"


def chunker_args(source: Path, output: Path, jar: Path, fmt: str) -> list[str]:
    return containers.run_args(
        tools.JAVA_RUNTIME_IMAGE,
        ["java", "-XX:MaxRAMPercentage=75", "-jar", "/tools/chunker.jar",
         "-i", "/input", "-o", "/output", "-f", fmt],
        [
            containers.Mount(source, "/input", read_only=False),
            containers.Mount(output, "/output", read_only=False),
            containers.Mount(jar, "/tools/chunker.jar"),
        ],
    )


def convert(
    source: Path,
    source_report: WorldReport,
    snapshot_archive: Path,
    output: Path,
    minecraft_version: str,
    *,
    source_record: str | None = None,
    output_record: str | None = None,
    runner: Runner = run_process,
    load_test: Callable[[Path, WorldReport], loadtest.Evidence] | None = None,
    work_root: Path | None = None,
    item_registry: Callable[[str], items.Registry] | None = None,
) -> ConversionRecord:
    fmt = output_format(minecraft_version)
    jar = tools.ensure(tools.CHUNKER)
    record: ConversionRecord = ConversionRecord.with_checks(
        *CHECKS,
        tool={
            "name": tools.CHUNKER.name,
            "version": tools.CHUNKER.version,
            "sha256": tools.CHUNKER.sha256,
            "output_format": fmt,
            "runtime_image": tools.JAVA_RUNTIME_IMAGE,
            "runtime_digest": None,
        },
    )
    current = snapshot.fingerprint_folder(source)
    record.source = {
        **({"record": source_record} if source_record else {}),
        **source_fields(source_report, current),
        "snapshot_sha256": None,
    }

    verified = snapshot.verify(snapshot_archive)
    manifest = snapshot.read_manifest(snapshot_archive)
    if not verified.ok:
        record.check("source-snapshot").record("failed", "; ".join(verified.problems))
        return record
    if manifest.get("content_sha256") != current:
        record.check("source-snapshot").record(
            "failed", "the snapshot is not of the world as it is now"
        )
        return record
    record.source["snapshot_sha256"] = manifest["archive_sha256"]
    record.check("source-snapshot").record("passed", snapshot_archive.name)

    warning = older_era_warning(source_report.version, minecraft_version)
    if warning:
        record.message("warning", "minecraft-assistant", warning, check="converted")

    work = Path(tempfile.mkdtemp(prefix="minecraft-assistant-convert-", dir=work_root))
    try:
        working_copy = work / "source"
        snapshot.copy(source, working_copy)
        source_entities = read_source_entities(working_copy, record)
        done = runner(chunker_args(working_copy, output, jar, fmt))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    record.tool["runtime_digest"] = containers.image_digest(tools.JAVA_RUNTIME_IMAGE)
    lines = [line.strip() for line in (done.stdout + done.stderr).splitlines() if line.strip()]
    for line in lines:
        if "WARN" in line:
            record.message("warning", "chunker", line, check="converted")
    if done.returncode != 0:
        if any(UNSUPPORTED_FORMAT in line for line in lines):
            detail = f"Chunker {tools.CHUNKER.version} cannot write Java {minecraft_version}"
        else:
            detail = f"Chunker exited with code {done.returncode}"
            for line in lines[-20:]:
                record.message("error", "chunker", line, check="converted")
        record.check("converted").record("failed", detail)
        return record
    record.check("converted").record("passed")

    try:
        output_report = inspect(output)
    except NotAWorld as error:
        record.check("output-inspected").record("failed", f"no Java world was written: {error.reason}")
        return record
    record.output = {
        **({"record": output_record} if output_record else {}),
        "edition": output_report.edition,
        "version": output_report.version,
        "data_version": output_report.data_version,
        "content_sha256": snapshot.fingerprint_folder(output),
        "entities": output_report.entity_totals,
    }
    if output_report.edition != "java":
        record.check("output-inspected").record("failed", f"output is a {output_report.edition} world")
        return record
    if not loadtest.same_version(output_report.version, minecraft_version):
        record.check("output-inspected").record(
            "failed", f"output is Java {output_report.version}, not {minecraft_version}"
        )
        return record
    record.check("output-inspected").record(
        "passed", f"Java {output_report.version}, data version {output_report.data_version}"
    )

    try:
        removed = {
            label: java.remove_empty_chunks(dimension)
            for dimension in java.find_dimensions(output)
            if (label := EMPTY_CHUNK_DIMENSIONS.get(dimension.name))
        }
    except OSError as error:
        record.check("empty-chunks-removed").record("failed", f"could not rewrite a region file: {error}")
        return record
    if any(removed.values()):
        record.output["content_sha256"] = snapshot.fingerprint_folder(output)
    record.check("empty-chunks-removed").record("passed", empty_chunks_detail(removed))
    if source_entities is not None:
        compare_entities(source_entities, source_report.version, output, minecraft_version, record)

    check = record.check("items-known")
    check.name = f"every item is known to Java {minecraft_version}"
    try:
        registry = (item_registry or items.registry)(minecraft_version)
    except items.RegistryUnavailable as error:
        check.record("failed", f"the item list could not be made: {error}")
        return record
    found = items.scan(output, registry.ids)
    record.fixable_items = bool(found.fixable)
    for unknown in found.unknown.values():
        record.message("warning", "minecraft-assistant", items.describe(unknown), check="items-known")
    check.record("passed", found.summary() if found.unknown else None)

    if load_test is None:
        def load_test(path: Path, report: WorldReport) -> loadtest.Evidence:
            return loadtest.run(path, report, minecraft_version)

    evidence = load_test(output, output_report)
    passed = sum(1 for c in evidence.checks if c.result == "passed")
    explained = [
        entry for entry in evidence.messages
        if entry["level"] == "error" and (match := INVALID_ITEM.search(entry["text"])) and match.group(1) in found.unknown
    ]
    only_unknown_items = (
        evidence.result != "passed"
        and all(c.result == "passed" or c.id == "no-load-errors" for c in evidence.checks)
        and len(explained) == len(evidence.errors)
    )
    for entry in evidence.messages:
        level = "warning" if entry in explained else entry["level"]
        record.message(level, entry["source"], entry["text"], check="output-loads")  # type: ignore[arg-type]
    detail = f"{passed} of {len(evidence.checks)} load checks passed on Minecraft {minecraft_version}"
    if only_unknown_items:
        detail += "; the errors are the unknown items reported above"
    record.check("output-loads").record("passed" if evidence.result == "passed" or only_unknown_items else "failed", detail)
    return record
