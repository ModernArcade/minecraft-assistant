"""``minecraft-assistant world``: individual Minecraft worlds."""

from __future__ import annotations

import dataclasses
import json
import os
import shlex
from pathlib import Path
from typing import Any

import click
from pydantic import ValidationError

from minecraft_assistant.cli.base import HelpGroup, current_settings, json_option, worlds_option
from minecraft_assistant.cli.output import (
    EXIT_CANNOT_RUN,
    EXIT_FAILED,
    Refusal,
    block,
    columns,
    emit_json,
    say,
)
from minecraft_assistant.cli.worlds import locate_or_refuse
from minecraft_assistant import settings as settings_file
from minecraft_assistant.paths import OutputNotEmpty, prepare_output_dir
from minecraft_assistant import worlds as worlds_repo
from minecraft_assistant.containers import (
    DockerUnavailable,
    UnpinnedImage,
    check_pinned,
    require_docker,
)
from minecraft_assistant import containers, modrinth, tools
from minecraft_assistant.world import bedrock, bedrock_db, chunks, content, convert, entities, items, java, loadtest, records, selection, simulate, snapshot, trim, workbench
from minecraft_assistant.world.inspection import NotAWorld, WorldReport, detect_edition, inspect

GROUP_HELP = """
Inspect, record, and safely copy Minecraft worlds

USAGE
  minecraft-assistant world <command> [flags]

COMMANDS
  inspect     Show a world's edition, version, size, chunks, and entities
  snapshot    Archive a world with checksums, then verify the archive
  verify      Check a snapshot against its manifest
  copy        Make a verified working copy of a world
  test        Check that a world loads on a disposable server
  convert     Convert a Bedrock world to Java, then check it loads
  add         Record a world in the worlds repository
  protect     Mark an area of a recorded world to keep when trimming
  trim        Plan and apply trims that delete unwanted chunks from a copy
  workbench   Open a world copy on a disposable WorldEdit server to copy structures
  items       Find items a Java world holds that its version doesn't know, and fix them
  chunks      Show what is stored in each chunk around a spot, with a map
  entities    Compare a world's entities with a converted copy's, to see what was lost
  simulate    Run a copy of a world on a server with nobody playing, then show what changed

FLAGS
  -h, --help  Show help for a command

EXAMPLES
  $ minecraft-assistant world inspect ~/worlds/family-survival
  $ minecraft-assistant world snapshot ~/worlds/family-survival --output ~/snapshots
  $ minecraft-assistant world copy ~/worlds/family-survival --output ~/work/family-survival
  $ minecraft-assistant world add ~/worlds/family-survival --id family-survival
  $ minecraft-assistant world test ~/work/family-survival --accept-eula
  $ minecraft-assistant world convert ~/worlds/family-bedrock --output ~/worlds/family-java --minecraft 1.21.1 --snapshot-dir ~/snapshots --accept-eula
"""

INSPECT_HELP = """
Show a world's edition, version, size, chunks, and entities

USAGE
  minecraft-assistant world inspect <path> [flags]

FLAGS
  --play-time  Also count chunks with recorded play time (reads every chunk; slow on large worlds)
  --json       Print the report as JSON
  -h, --help   Show help for this command

EXAMPLES
  $ minecraft-assistant world inspect ~/worlds/family-survival
  $ minecraft-assistant world inspect ~/worlds/family-survival --play-time
  $ minecraft-assistant world inspect ~/worlds/family-survival --json

NOTES
  Inspection only reads the world; it is safe on a copy or an offline world.
  Read a running server's world only from a copy: files change while it runs.
  Bedrock worlds count the chunks Bedrock has built and the entities it loads.
  Entity records no chunk lists are reported, not counted.

EXIT CODES
  0 inspected   1 world could not be read   2 could not run
"""


SNAPSHOT_HELP = """
Archive a world with checksums, then verify the archive

USAGE
  minecraft-assistant world snapshot <path> [flags]

FLAGS
  --output <dir>  Write the archive and its manifest into this folder
                  (default: snapshots_dir in the settings file, then the tool's data folder)
  --json          Print the result as JSON
  -h, --help      Show help for this command

EXAMPLES
  $ minecraft-assistant world snapshot ~/worlds/family-survival
  $ minecraft-assistant world snapshot ~/worlds/family-survival --output ~/snapshots --json

NOTES
  Stop the server first: a running server writes to the world while it is read.
  The world is only read. The output folder must not be inside the world.

EXIT CODES
  0 created and verified   1 verification failed   2 could not run
"""

VERIFY_HELP = """
Check a snapshot against its manifest

USAGE
  minecraft-assistant world verify <archive> [flags]

FLAGS
  --json       Print the result as JSON
  -h, --help   Show help for this command

EXAMPLES
  $ minecraft-assistant world verify ~/snapshots/family-survival-20261130T120000Z.tar.gz

EXIT CODES
  0 matches   1 does not match   2 could not run
"""

COPY_HELP = """
Make a verified working copy of a world

USAGE
  minecraft-assistant world copy <path> --output <dir> [flags]

FLAGS
  --output <dir>  Copy the world into this new or empty folder
  -h, --help      Show help for this command

EXAMPLES
  $ minecraft-assistant world copy ~/worlds/family-survival --output ~/work/family-survival

NOTES
  Stop the server first: a running server writes to the world while it is read.
  Every copied file is checked against the original.

EXIT CODES
  0 copied   1 copy failed   2 could not run
"""

ADD_HELP = """
Record a world in the worlds repository

USAGE
  minecraft-assistant world add <path> --id <id> [flags]

FLAGS
  --id <id>         Name the record, in lowercase words joined by hyphens
  --name <name>     Give the world a display name
  --parent <id>     Link to the recorded world this one was made from
  --storage <path>  Use this storage root instead of MINECRAFT_STORAGE or the settings file
  --worlds <path>   Use this worlds repository instead of searching for one
  -h, --help        Show help for this command

EXAMPLES
  $ minecraft-assistant world add ~/worlds/family-survival --id family-survival
  $ minecraft-assistant world add ~/worlds/family-java --id family-java --parent family-bedrock

NOTES
  The record stores the world's location relative to the storage root, the
  folder that holds your worlds on this machine, so the record stays portable.
  An existing record is never overwritten.

EXIT CODES
  0 recorded   1 refused   2 could not run
"""

TEST_HELP = """
Check that a world loads on a disposable server

USAGE
  minecraft-assistant world test <path> --accept-eula [flags]

FLAGS
  --accept-eula          Accept the Minecraft EULA for the disposable server
                         (or set minecraft_eula: accepted in the settings file)
  --minecraft <version>  Test on this Minecraft version instead of the world's own
  --report <file>        Also write the evidence to this new file
  --tmp-dir <path>       Put the temporary world copy here instead of the settings file's tmp_dir
                         or the system temp folder
  --server-image <ref>   Run this pinned server image instead of the default
  --timeout <seconds>    Give up if the server is not ready by then (default 300)
  --json                 Print the evidence as JSON
  -h, --help             Show help for this command

EXAMPLES
  $ minecraft-assistant world test ~/work/family-survival --accept-eula
  $ minecraft-assistant world test ~/work/family-survival --accept-eula --minecraft 1.21.4
  $ minecraft-assistant world test ~/work/family-survival --accept-eula --report ~/evidence/load.json
  $ minecraft-assistant world test ~/work/family-survival --accept-eula --tmp-dir /Volumes/scratch

NOTES
  The server runs on a verified copy in a temporary folder; the world itself is
  only read. Nothing connects to it: no ports are published.
  The server downloads Minecraft on first use, so it needs network access.
  A load test proves the world opened and loaded around spawn without errors.
  It does not test gameplay, entity behaviour, or chunks away from spawn.
  The copy needs as much free space as the world. It is deleted afterwards.
  The default server image is a fixed itzg/minecraft-server release with the
  Java version the Minecraft version needs. It changes only when
  minecraft-assistant is updated.
  The Minecraft EULA is at https://aka.ms/MinecraftEULA.

EXIT CODES
  0 loads   1 failed a check   2 could not run
"""

CONVERT_HELP = """
Convert a Bedrock world to Java, then check it loads

USAGE
  minecraft-assistant world convert <path> --minecraft <version> [flags]

FLAGS
  --output <dir>         Write the Java world into this new or empty folder
                         (default: <source>-java-<version> in conversions_dir)
  --minecraft <version>  Convert to this Java version, such as 1.21.1
  --accept-eula          Accept the Minecraft EULA for the load test's disposable server
                         (or set minecraft_eula: accepted in the settings file)
  --snapshot <archive>   Use this verified snapshot of the world as it is now
  --snapshot-dir <dir>   Snapshot the world into this folder first (default: snapshots_dir)
  --id <id>              Record the converted world under this id, linked to its source
  --name <name>          Give the recorded world a display name
  --storage <path>       Use this storage root instead of MINECRAFT_STORAGE or the settings file
  --worlds <path>        Use this worlds repository instead of searching for one
  --report <file>        Also write the conversion record to this new file
  --tmp-dir <path>       Put the temporary working copies here
  --json                 Print the conversion record as JSON
  -h, --help             Show help for this command

EXAMPLES
  $ minecraft-assistant world convert ~/worlds/family-bedrock --minecraft 1.21.1
  $ minecraft-assistant world convert ~/worlds/family-bedrock --output ~/worlds/family-java --minecraft 1.21.1 --snapshot ~/snapshots/family-bedrock-20261130T120000Z.tar.gz --accept-eula
  $ minecraft-assistant world convert ~/worlds/family-bedrock --output ~/worlds/family-java --minecraft 1.21.1 --snapshot-dir ~/snapshots --accept-eula --id family-java

NOTES
  Chunker does not convert mobs (villagers, pets, named mobs, armor stands,
  minecarts) or structure data (villages, strongholds). Only item frames and
  paintings survive. To keep mobs, convert by hand with another tool; see the
  world-management skill.
  Stop the Bedrock server first. The world is only read: a verified snapshot
  is taken first, then Chunker converts a working copy, which needs as much
  free space as the world. Recording with --id needs --output inside the
  storage folder, unless conversions_dir is inside it.
  Chunker is downloaded once, checked against a pinned checksum, and cached.
  Chunker writes some chunks with nothing in them, which show as holes to the
  void. They are removed from the Overworld and Nether of the output, so
  Minecraft generates them from the seed. The End's empty chunks are kept.

EXIT CODES
  0 converted and loads   1 a check failed   2 could not run
"""

PROTECT_HELP = """
Mark an area of a recorded world to keep when trimming

USAGE
  minecraft-assistant world protect <world-id> --name <id> (--from <x,z> --to <x,z> | --selection <file>) [flags]

FLAGS
  --name <id>            Name the area, in lowercase words joined by hyphens
  --from <x,z>           One corner, in block coordinates
  --to <x,z>             The opposite corner, in block coordinates
  --selection <file>     Use a selection painted and exported in MCA Selector
  --dimension <id>       Protect an area in this dimension (default minecraft:overworld)
  --buffer-blocks <n>    Keep this many extra blocks around the area (default from settings)
  --note <text>          Say what the area is
  --worlds <path>        Use this worlds repository instead of searching for one
  -h, --help             Show help for this command

EXAMPLES
  $ minecraft-assistant world protect family-java --name town --from -500,-500 --to 500,500 --note "Main village"
  $ minecraft-assistant world protect family-java --name rail-line --selection ~/Downloads/rail-line.csv
  $ minecraft-assistant world protect family-java --name nether-hub --from -40,-40 --to 40,40 --dimension minecraft:the_nether

NOTES
  The area is added to worlds/<world-id>/world.yaml; comments there are kept.
  A painted selection is copied to worlds/<world-id>/protected/<id>.csv, so it
  can be reopened in MCA Selector. To remove an area, delete it from world.yaml.

EXIT CODES
  0 protected   1 refused   2 could not run
"""

TRIM_HELP = """
Plan and apply trims that delete unwanted chunks from a copy

USAGE
  minecraft-assistant world trim <command> [flags]

COMMANDS
  plan        Work out which chunks a trim would delete, without deleting any
  apply       Trim a verified copy of a world according to a plan

FLAGS
  -h, --help  Show help for a command

EXAMPLES
  $ minecraft-assistant world trim plan ~/worlds/family-java --output ~/trims/family-java
  $ minecraft-assistant world trim apply ~/worlds/family-java --plan ~/trims/family-java --output ~/worlds/family-java-trimmed --snapshot-dir ~/snapshots
"""

TRIM_PLAN_HELP = """
Work out which chunks a trim would delete, without deleting any

USAGE
  minecraft-assistant world trim plan <path> --output <dir> [flags]

FLAGS
  --output <dir>                 Write the plan into this new or empty folder
  --min-inhabited-minutes <n>    Keep chunks players spent at least this long near (0 turns it off)
  --buffer-blocks <n>            Buffer around protected areas that don't set their own
  --worlds <path>                Use this worlds repository instead of searching for one
  --storage <path>               Use this storage root instead of MINECRAFT_STORAGE or the settings file
  --tmp-dir <path>               Put temporary files here
  --json                         Print the plan as JSON
  -h, --help                     Show help for this command

EXAMPLES
  $ minecraft-assistant world trim plan ~/worlds/family-java --output ~/trims/family-java
  $ minecraft-assistant world trim plan ~/worlds/family-java --output ~/trims/family-java --min-inhabited-minutes 10

NOTES
  Protected areas come from the world's record (world protect). Chunks MCA
  Selector can't read are always kept. If the world has no recorded play time
  (typical after a conversion), the time rule is not applied.
  Open a dimension's .csv in MCA Selector (Selection > Import selection) to see
  the planned deletion on the map. Defaults come from the settings file.

EXIT CODES
  0 planned   1 refused   2 could not run
"""

TRIM_APPLY_HELP = """
Trim a verified copy of a world according to a plan

USAGE
  minecraft-assistant world trim apply <path> --plan <dir> --output <dir> [flags]

FLAGS
  --plan <dir>           Use the plan in this folder
  --output <dir>         Write the trimmed world into this new or empty folder
  --snapshot <archive>   Use this verified snapshot of the world as it is now
  --snapshot-dir <dir>   Snapshot the world into this folder first (default: snapshots_dir)
  --id <id>              Record the trimmed world under this id, linked to its source
  --name <name>          Give the recorded world a display name
  --accept-eula          Accept the Minecraft EULA for the load test's disposable server
                         (or set minecraft_eula: accepted in the settings file)
  --report <file>        Also write the trim record to this new file
  --worlds <path>        Use this worlds repository instead of searching for one
  --storage <path>       Use this storage root instead of MINECRAFT_STORAGE or the settings file
  --tmp-dir <path>       Put temporary files here
  --json                 Print the trim record as JSON
  -h, --help             Show help for this command

EXAMPLES
  $ minecraft-assistant world trim apply ~/worlds/family-java --plan ~/trims/family-java --output ~/worlds/family-java-trimmed
  $ minecraft-assistant world trim apply ~/worlds/family-java --plan ~/trims/family-java --output ~/worlds/family-java-trimmed --snapshot-dir ~/snapshots --id family-java-trimmed

NOTES
  The world itself is never changed: a verified copy is trimmed. The plan is
  refused if the world changed since it was made, or if it would delete a
  chunk that is protected now. Stop the server first.

EXIT CODES
  0 trimmed and loads   1 a check failed   2 could not run
"""

WORKBENCH_HELP = """
Open a world copy on a disposable WorldEdit server to copy structures

USAGE
  minecraft-assistant world workbench <command> [flags]

COMMANDS
  start       Copy a world and open the copy on a WorldEdit server you can join
  stop        Stop a workbench, saving its world copy
  status      List running workbenches

FLAGS
  -h, --help  Show help for a command

EXAMPLES
  $ minecraft-assistant world workbench start ~/worlds/old-world --output ~/work/old-world
  $ minecraft-assistant world workbench status
  $ minecraft-assistant world workbench stop ~/work/old-world
"""

WORKBENCH_START_HELP = """
Copy a world and open the copy on a WorldEdit server you can join

USAGE
  minecraft-assistant world workbench start <path> --output <dir> [flags]

FLAGS
  --output <dir>         Put the world copy in this new or empty folder; it is kept
  --op <player>          Make this player operator (or set minecraft_player in the settings file)
  --schematics <dir>     Share schematics through this folder (default: settings, then structures/ in the worlds repository)
  --accept-eula          Accept the Minecraft EULA for the workbench server
                         (or set minecraft_eula: accepted in the settings file)
  --allow-pack <name>    Treat this data pack as vanilla content; can be repeated
  --worlds <path>        Use this worlds repository instead of searching for one
  --json                 Print the session as JSON
  -h, --help             Show help for this command

EXAMPLES
  $ minecraft-assistant world workbench start ~/worlds/old-world --output ~/work/old-world
  $ minecraft-assistant world workbench start ~/worlds/family-java --output ~/work/family-java --op you

NOTES
  The server runs exactly the world's own Minecraft version, with Fabric API and
  WorldEdit only, so a normal client can join. It listens on localhost only.
  Worlds containing blocks from mods are refused: a server without those mods
  would delete them. Stop the workbench when done; the edited copy stays in
  --output.

EXIT CODES
  0 ready   1 refused or failed to start   2 could not run
"""

WORKBENCH_STOP_HELP = """
Stop a workbench, saving its world copy

USAGE
  minecraft-assistant world workbench stop <world-copy> [flags]

FLAGS
  --json       Print the result as JSON
  -h, --help   Show help for this command

EXAMPLES
  $ minecraft-assistant world workbench stop ~/work/old-world

NOTES
  The server saves the world before it stops. Check the edited copy with
  minecraft-assistant world test before using it.

EXIT CODES
  0 stopped   1 no workbench for that world   2 could not run
"""

WORKBENCH_STATUS_HELP = """
List running workbenches

USAGE
  minecraft-assistant world workbench status

FLAGS
  -h, --help   Show help for this command

EXAMPLES
  $ minecraft-assistant world workbench status

EXIT CODES
  0 listed   2 could not run
"""

MARKS = {"passed": "[x]", "failed": "[!]", "skipped": "[-]"}


@click.group("world", cls=HelpGroup, help_page=GROUP_HELP)
def group() -> None:
    pass


@group.command("inspect", help_page=INSPECT_HELP)
@click.argument("path", metavar="<path>", type=click.Path(path_type=Path))
@click.option("--play-time", "play_time", is_flag=True)
@json_option
def inspect_command(path: Path, as_json: bool, play_time: bool) -> None:
    try:
        report = inspect(path, play_time=play_time)
    except NotAWorld as error:
        raise Refusal(
            "Not a Minecraft world",
            [f"{error.path} {error.reason}"],
            condition="A world folder contains level.dat, plus region/ for Java or db/ for Bedrock.",
            code=EXIT_CANNOT_RUN,
        ) from error
    except Exception as error:
        raise Refusal(
            "Could not read the world",
            [str(path.resolve()), f"{type(error).__name__}: {error}"],
            code=EXIT_FAILED,
        ) from error
    if as_json:
        emit_json(to_json(report))
    else:
        click.echo(render(report))


def to_json(report: WorldReport) -> dict[str, Any]:
    payload = dataclasses.asdict(report)
    payload["path"] = str(report.path)
    payload["dimensions"] = [
        {
            key: value
            for key, value in dimension.items()
            if key != "path" and not (key == "inhabited_chunks" and value is None)
        }
        for dimension in payload["dimensions"]
    ]
    payload["entity_totals"] = report.entity_totals
    return payload


def render(report: WorldReport) -> str:
    version = report.version or "unknown"
    if report.data_version is not None:
        version += f" (data version {report.data_version})"
    lines = [
        report.name or report.path.name,
        f"  edition   {report.edition.capitalize()}",
        f"  version   {version}",
        f"  size      {human_size(report.size_bytes)}",
        f"  played    {report.last_played or 'unknown'}",
        f"  modified  {report.last_modified or 'unknown'}",
        f"  path      {report.path}",
    ]
    if report.dimensions:
        width = max(len(d.name) for d in report.dimensions)
        played = any(d.inhabited_chunks is not None for d in report.dimensions)
        header = f"  {'dimension'.ljust(width)}  {'regions':>8}  {'chunks':>9}  {'entities':>9}"
        lines += ["", header + (f"  {'played in':>9}" if played else "")]
        for d in report.dimensions:
            entities = "—" if d.entities is None else f"{sum(d.entities.values()):,}"
            regions = "-" if d.region_files is None else f"{d.region_files:,}"
            row = f"  {d.name.ljust(width)}  {regions:>8}  {d.chunks:>9,}  {entities:>9}"
            if played:
                row += f"  {d.inhabited_chunks or 0:>9,}"
            lines.append(row)
        if played and not any(d.inhabited_chunks for d in report.dimensions):
            lines.append("  no chunk has recorded play time; time-based trim rules can't be used")
    totals = report.entity_totals
    if totals:
        width = max(len(name) for name in totals)
        lines += ["", f"  {'entity'.ljust(width)}  {'count':>7}"]
        lines += [f"  {name.ljust(width)}  {count:>7,}" for name, count in totals.items()]
    if report.not_counted:
        lines += ["", "Not counted:", *(f"  {item}" for item in report.not_counted)]
    return "\n".join(lines)


def human_size(size: int) -> str:
    value = float(size)
    for unit in ("bytes", "KB", "MB", "GB"):
        if value < 1000 or unit == "GB":
            return f"{value:,.0f} {unit}" if unit == "bytes" else f"{value:,.1f} {unit}"
        value /= 1000
    return f"{value:,.1f} TB"


def eula_refusal(commands: list[str]) -> Refusal:
    from minecraft_assistant.settings import config_path

    return Refusal(
        "Minecraft EULA not accepted",
        ["a Minecraft server only starts after you accept https://aka.ms/MinecraftEULA"],
        lead_in="Accept it for this command with",
        commands=commands,
        condition=f"Or accept it once for every command by adding minecraft_eula: accepted to {config_path(os.environ)}.",
        code=EXIT_CANNOT_RUN,
    )


def world_or_refuse(path: Path) -> WorldReport:
    try:
        return inspect(path)
    except NotAWorld as error:
        raise Refusal(
            "Not a Minecraft world",
            [f"{error.path} {error.reason}"],
            condition="A world folder contains level.dat, plus region/ for Java or db/ for Bedrock.",
            code=EXIT_CANNOT_RUN,
        ) from error


def overlap_refusal(error: snapshot.OverlappingPaths) -> Refusal:
    return Refusal(
        "Output overlaps the world",
        [f"world   {error.source}", f"output  {error.output}"],
        condition="Choose an output folder outside the world, and not containing it.",
        code=EXIT_CANNOT_RUN,
    )


@group.command("snapshot", help_page=SNAPSHOT_HELP)
@click.argument("path", metavar="<path>", type=click.Path(path_type=Path))
@click.option("--output", "output", metavar="<dir>", type=click.Path(path_type=Path))
@json_option
@click.pass_context
def snapshot_command(ctx: click.Context, path: Path, output: Path | None, as_json: bool) -> None:
    report = world_or_refuse(path)
    output = snapshots_folder(output, current_settings())
    try:
        made = snapshot.create(
            path,
            output,
            version=report.version,
            data_version=report.data_version,
            last_played=report.last_played,
            last_modified=report.last_modified,
        )
    except snapshot.OverlappingPaths as error:
        raise overlap_refusal(error) from error
    checked = snapshot.verify(made.archive)
    if as_json:
        emit_json(
            {
                "archive": str(made.archive),
                "manifest": str(made.manifest),
                "files": made.files,
                "bytes": made.bytes,
                "archive_sha256": made.archive_sha256,
                "content_sha256": made.content_sha256,
                "verified": checked.ok,
                "problems": checked.problems,
            }
        )
    rows = [("archive", str(made.archive)), ("manifest", str(made.manifest)), ("files", f"{made.files:,}")]
    if checked.ok:
        if not as_json:
            say("Snapshot created and verified", columns(rows))
        return
    if not as_json:
        say("Snapshot failed verification", columns(rows) + checked.problems)
    ctx.exit(EXIT_FAILED)


@group.command("verify", help_page=VERIFY_HELP)
@click.argument("archive", metavar="<archive>", type=click.Path(path_type=Path))
@json_option
@click.pass_context
def verify_command(ctx: click.Context, archive: Path, as_json: bool) -> None:
    if not archive.is_file():
        raise Refusal("No such snapshot", [str(archive.resolve())], code=EXIT_CANNOT_RUN)
    checked = snapshot.verify(archive)
    if as_json:
        emit_json({"archive": str(checked.archive), "checked": checked.checked, "ok": checked.ok, "problems": checked.problems})
    elif checked.ok:
        say("Snapshot matches its manifest", columns([("archive", str(checked.archive)), ("files", f"{checked.checked:,}")]))
    else:
        say("Snapshot does not match its manifest", [str(checked.archive), *checked.problems])
    if not checked.ok:
        ctx.exit(EXIT_FAILED)


@group.command("copy", help_page=COPY_HELP)
@click.argument("path", metavar="<path>", type=click.Path(path_type=Path))
@click.option("--output", "output", required=True, metavar="<dir>", type=click.Path(path_type=Path))
def copy_command(path: Path, output: Path) -> None:
    world_or_refuse(path)
    try:
        snapshot.check_separate(path, output)
        target = prepare_output_dir(output)
        count = snapshot.copy(path, target)
    except snapshot.OverlappingPaths as error:
        raise overlap_refusal(error) from error
    except OutputNotEmpty as error:
        raise Refusal(
            "Output folder is not empty",
            [str(error.path)],
            condition="Copy into a new or empty folder; existing files are never overwritten.",
            code=EXIT_CANNOT_RUN,
        ) from error
    except OSError as error:
        raise Refusal("Copy failed", [str(error)], code=EXIT_FAILED) from error
    say("Copied and verified world", columns([("from", str(path.resolve())), ("to", str(target)), ("files", f"{count:,}")]))


@group.command("add", help_page=ADD_HELP)
@click.argument("path", metavar="<path>", type=click.Path(path_type=Path))
@click.option("--id", "world_id", required=True, metavar="<id>")
@click.option("--name", metavar="<name>")
@click.option("--parent", metavar="<id>")
@click.option("--storage", metavar="<path>")
@worlds_option
@click.pass_context
def add_command(
    ctx: click.Context,
    path: Path,
    world_id: str,
    name: str | None,
    parent: str | None,
    storage: str | None,
    worlds_path: str | None,
) -> None:
    repo = locate_or_refuse(ctx, worlds_path).path
    report = world_or_refuse(path)
    root = records.storage_root(storage, os.environ, current_settings().storage)
    if root is None:
        raise Refusal(
            "No storage root",
            [f"{records.STORAGE_ENV_VAR} is not set and --storage was not given"],
            lead_in="Name the folder that holds your worlds with",
            commands=[f"{ctx.command_path} {path} --id {world_id} --storage <path>"],
            code=EXIT_CANNOT_RUN,
        )
    try:
        location = records.relative_location(path, root)
    except records.OutsideStorageRoot as error:
        raise Refusal(
            "World is outside the storage root",
            [f"world         {error.path}", f"storage root  {error.root}"],
            condition="Move the world under the storage root, or supply the root that holds it.",
            code=EXIT_CANNOT_RUN,
        ) from error
    if parent and not records.record_path(repo, parent).is_file():
        raise Refusal(
            f"No recorded world {parent}",
            [f"looked for {records.record_path(repo, parent)}"],
            condition="Record the parent world first, or leave out --parent.",
        )
    try:
        record = records.WorldRecord(
            id=world_id,
            name=name or report.name,
            edition=report.edition,
            location=location,
            parent=parent,
        )
        written = records.write_new(repo, record)
    except ValidationError as error:
        raise Refusal(
            "Invalid world record",
            [f"{'.'.join(map(str, issue['loc']))}: {issue['msg']}" for issue in error.errors()],
            condition="Ids are lowercase letters and digits, joined by single hyphens.",
            code=EXIT_CANNOT_RUN,
        ) from error
    except records.RecordExists as error:
        raise Refusal(
            f"World {world_id} is already recorded",
            [str(error.path)],
            condition="Records are never overwritten. Choose another --id, or edit the record by hand.",
        ) from error
    say(
        f"Recorded world {world_id}",
        columns(
            [
                ("created", str(written.relative_to(repo))),
                ("edition", report.edition.capitalize()),
                ("location", location),
            ]
        ),
    )


@group.command("test", help_page=TEST_HELP)
@click.argument("path", metavar="<path>", type=click.Path(path_type=Path))
@click.option("--accept-eula", is_flag=True)
@click.option("--minecraft", "minecraft_version", metavar="<version>")
@click.option("--report", "report_file", metavar="<file>", type=click.Path(path_type=Path))
@click.option("--tmp-dir", "tmp_dir", metavar="<path>", type=click.Path(path_type=Path))
@click.option("--server-image", "server_image", metavar="<ref>")
@click.option("--timeout", default=300, type=click.IntRange(min=10), metavar="<seconds>")
@json_option
@click.pass_context
def test_command(
    ctx: click.Context,
    path: Path,
    accept_eula: bool,
    minecraft_version: str | None,
    report_file: Path | None,
    tmp_dir: Path | None,
    server_image: str | None,
    timeout: int,
    as_json: bool,
) -> None:
    report = world_or_refuse(path)
    if report.edition != "java":
        raise Refusal(
            "Only Java worlds can be load-tested",
            [f"{report.path} is a Bedrock world"],
            condition="Convert it to Java first, then test the converted world.",
            code=EXIT_CANNOT_RUN,
        )
    config = current_settings()
    if not (accept_eula or config.minecraft_eula == "accepted"):
        raise eula_refusal([f"{ctx.command_path} {path} --accept-eula"])
    tmp_dir = tmp_dir or config.path(config.tmp_dir)
    target = minecraft_version or report.version
    if target is None:
        raise Refusal(
            "The world's Minecraft version is unknown",
            [f"{report.path}/level.dat has no version name"],
            lead_in="Choose the version to test on with",
            commands=[f"{ctx.command_path} {path} --accept-eula --minecraft <version>"],
            code=EXIT_CANNOT_RUN,
        )
    try:
        loadtest.check_not_older(report.version, target)
    except loadtest.UnsupportedVersion as error:
        raise Refusal(
            "Cannot test on that Minecraft version",
            [str(error)],
            condition="Test on the world's own version or a newer release.",
            code=EXIT_CANNOT_RUN,
        ) from error
    if report_file and report_file.exists():
        raise Refusal(
            "Report file already exists",
            [str(report_file.resolve())],
            condition="Evidence is never overwritten. Choose a new file name.",
            code=EXIT_CANNOT_RUN,
        )
    if tmp_dir is not None and not tmp_dir.is_dir():
        raise Refusal(
            "Temporary folder does not exist",
            [str(tmp_dir.resolve())],
            condition="Create it first, or leave out --tmp-dir to use the system temp folder.",
            code=EXIT_CANNOT_RUN,
        )
    if server_image is not None:
        try:
            check_pinned(server_image)
        except UnpinnedImage as error:
            raise Refusal(
                "Server image is not pinned",
                [server_image],
                condition="Name an exact tag or digest, such as itzg/minecraft-server:2026.11.1-java21; latest is refused.",
                code=EXIT_CANNOT_RUN,
            ) from error
    try:
        require_docker()
    except DockerUnavailable as error:
        raise Refusal(
            "Docker is not available",
            [str(error)],
            condition="Install Docker from https://docs.docker.com/get-docker/ and start it, then run this again.",
            code=EXIT_CANNOT_RUN,
        ) from error
    evidence = loadtest.run(
        path,
        report,
        target,
        record=matching_record(path),
        image=server_image,
        timeout=timeout,
        work_root=tmp_dir.resolve() if tmp_dir else None,
    )
    payload = evidence.to_json()
    if report_file:
        report_file.parent.mkdir(parents=True, exist_ok=True)
        with open(report_file, "x", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)
            handle.write("\n")
    if as_json:
        emit_json(payload)
    else:
        heading = (
            f"World loads on Minecraft {target}"
            if evidence.result == "passed"
            else f"World failed the load test on Minecraft {target}"
        )
        width = max(len(c.name) for c in evidence.checks)
        lines = [
            f"{MARKS[c.result]} {c.name.ljust(width)}  {c.detail or ''}".rstrip()
            for c in evidence.checks
        ]
        lines += [f"    {line}" for line in evidence.errors[:10]]
        if report_file:
            lines.append(f"evidence  {report_file.resolve()}")
        say(heading, lines)
        click.echo("Not tested:\n  " + ", ".join(loadtest.NOT_TESTED), err=True)
    if evidence.result != "passed":
        ctx.exit(EXIT_FAILED)


def matching_record(
    path: Path, worlds_path: str | None = None, storage: str | None = None
) -> str | None:
    """The id of the recorded world stored at ``path``, when one can be found."""
    config = current_settings()
    root = records.storage_root(storage, os.environ, config.storage)
    try:
        repo = worlds_repo.locate(worlds_path, os.environ, Path.cwd(), config.worlds).path
    except (worlds_repo.WorldsNotFound, worlds_repo.NotAWorldsRepository):
        return None
    if root is None:
        return None
    target = path.resolve()
    for record_file in sorted((repo / "worlds").glob(f"*/{records.RECORD}")):
        try:
            record = records.load(record_file)
        except (ValidationError, OSError):
            continue
        if record.location and (root / record.location).resolve() == target:
            return record.id
    return None


@group.command("convert", help_page=CONVERT_HELP)
@click.argument("path", metavar="<path>", type=click.Path(path_type=Path))
@click.option("--output", "output", metavar="<dir>", type=click.Path(path_type=Path))
@click.option("--minecraft", "minecraft_version", required=True, metavar="<version>")
@click.option("--accept-eula", is_flag=True)
@click.option("--snapshot", "snapshot_archive", metavar="<archive>", type=click.Path(path_type=Path))
@click.option("--snapshot-dir", "snapshot_dir", metavar="<dir>", type=click.Path(path_type=Path))
@click.option("--id", "world_id", metavar="<id>")
@click.option("--name", metavar="<name>")
@click.option("--storage", metavar="<path>")
@worlds_option
@click.option("--report", "report_file", metavar="<file>", type=click.Path(path_type=Path))
@click.option("--tmp-dir", "tmp_dir", metavar="<path>", type=click.Path(path_type=Path))
@json_option
@click.pass_context
def convert_command(
    ctx: click.Context,
    path: Path,
    output: Path | None,
    minecraft_version: str,
    accept_eula: bool,
    snapshot_archive: Path | None,
    snapshot_dir: Path | None,
    world_id: str | None,
    name: str | None,
    storage: str | None,
    worlds_path: str | None,
    report_file: Path | None,
    tmp_dir: Path | None,
    as_json: bool,
) -> None:
    source = world_or_refuse(path)
    if source.edition != "bedrock":
        raise Refusal(
            "Only Bedrock worlds can be converted",
            [f"{source.path} is already a Java world"],
            code=EXIT_CANNOT_RUN,
        )
    config = current_settings()
    if not (accept_eula or config.minecraft_eula == "accepted"):
        raise eula_refusal([f"{ctx.command_path} {path} --minecraft {minecraft_version} --accept-eula"])
    if output is None:
        conversions = config.path(config.conversions_dir) or settings_file.data_dir(os.environ) / "conversions"
        output = conversions / f"{path.resolve().name}-java-{minecraft_version}"
    tmp_dir = tmp_dir or config.path(config.tmp_dir)
    try:
        convert.output_format(minecraft_version)
    except loadtest.UnsupportedVersion as error:
        raise Refusal("Not a Java release version", [str(error)], code=EXIT_CANNOT_RUN) from error
    one_snapshot_source(snapshot_archive, snapshot_dir)
    if snapshot_archive is None:
        snapshot_dir = snapshots_folder(snapshot_dir, config)
    if report_file and report_file.exists():
        raise Refusal(
            "Report file already exists",
            [str(report_file.resolve())],
            condition="Records are never overwritten. Choose a new file name.",
            code=EXIT_CANNOT_RUN,
        )
    if tmp_dir is not None and not tmp_dir.is_dir():
        raise Refusal("Temporary folder does not exist", [str(tmp_dir.resolve())], code=EXIT_CANNOT_RUN)
    try:
        snapshot.check_separate(path, output)
        target = prepare_output_dir(output)
    except snapshot.OverlappingPaths as error:
        raise overlap_refusal(error) from error
    except OutputNotEmpty as error:
        raise Refusal(
            "Output folder is not empty",
            [str(error.path)],
            condition="Convert into a new or empty folder; existing files are never overwritten.",
            code=EXIT_CANNOT_RUN,
        ) from error

    planned = None
    repo = None
    if world_id:
        repo = locate_or_refuse(ctx, worlds_path).path
        root = records.storage_root(storage, os.environ, current_settings().storage)
        if root is None:
            raise Refusal(
                "No storage root",
                [f"{records.STORAGE_ENV_VAR} is not set and --storage was not given"],
                condition="Supply the folder that holds your worlds with --storage, or leave out --id.",
                code=EXIT_CANNOT_RUN,
            )
        try:
            location = records.relative_location(target, root)
            planned = records.WorldRecord(
                id=world_id,
                name=name or source.name,
                edition="java",
                location=location,
                parent=matching_record(path),
            )
        except records.OutsideStorageRoot as error:
            raise Refusal(
                "Output is outside the storage root",
                [f"output        {error.path}", f"storage root  {error.root}"],
                condition="Convert into a folder under the storage root, or leave out --id.",
                code=EXIT_CANNOT_RUN,
            ) from error
        except ValidationError as error:
            raise Refusal(
                "Invalid world record",
                [f"{'.'.join(map(str, i['loc']))}: {i['msg']}" for i in error.errors()],
                code=EXIT_CANNOT_RUN,
            ) from error
        if records.record_path(repo, world_id).exists():
            raise Refusal(
                f"World {world_id} is already recorded",
                [str(records.record_path(repo, world_id))],
                condition="Records are never overwritten. Choose another --id.",
                code=EXIT_CANNOT_RUN,
            )
    try:
        require_docker()
        tools.ensure(tools.CHUNKER)
    except DockerUnavailable as error:
        raise Refusal(
            "Docker is not available",
            [str(error)],
            condition="Install Docker from https://docs.docker.com/get-docker/ and start it, then run this again.",
            code=EXIT_CANNOT_RUN,
        ) from error
    except (tools.ToolDownloadFailed, tools.ToolChecksumMismatch) as error:
        raise Refusal("Chunker could not be prepared", [str(error)], code=EXIT_CANNOT_RUN) from error

    notes = [convert.KNOWN_LOSSES]
    era_warning = convert.older_era_warning(source.version, minecraft_version)
    if era_warning:
        notes.append(era_warning[0].upper() + era_warning[1:] + ".")
    say("Converting a Bedrock world to Java", notes)
    if snapshot_dir is not None:
        try:
            made = snapshot.create(
                path,
                snapshot_dir,
                version=source.version,
                data_version=source.data_version,
                last_played=source.last_played,
                last_modified=source.last_modified,
            )
        except snapshot.OverlappingPaths as error:
            raise overlap_refusal(error) from error
        snapshot_archive = made.archive
    assert snapshot_archive is not None

    def load_test(world: Path, report: WorldReport) -> loadtest.Evidence:
        return loadtest.run(
            world, report, minecraft_version, work_root=tmp_dir.resolve() if tmp_dir else None
        )

    record = convert.convert(
        path,
        source,
        snapshot_archive,
        target,
        minecraft_version,
        source_record=matching_record(path),
        output_record=world_id if planned else None,
        load_test=load_test,
        work_root=tmp_dir.resolve() if tmp_dir else None,
    )
    written = None
    if planned and repo and record.result == "passed":
        written = records.write_new(repo, planned)
    payload = record.to_json()
    if report_file:
        report_file.parent.mkdir(parents=True, exist_ok=True)
        with open(report_file, "x", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)
            handle.write("\n")
    if as_json:
        emit_json(payload)
    else:
        heading = (
            f"Converted to Java {minecraft_version}; the world loads"
            if record.result == "passed"
            else "Conversion failed"
        )
        width = max(len(c.name) for c in record.checks)
        lines = []
        if record.entity_changes is not None:
            lines += [*entities.report(record.entity_changes), ""]
        lines += [
            f"{MARKS[c.result]} {c.name.ljust(width)}  {c.detail or ''}".rstrip()
            for c in record.checks
        ]
        lines += [f"    {m['level']}: {m['text']}" for m in record.messages[:10]]
        if record.fixable_items:
            lines.append(
                f"fix items with: minecraft-assistant world items fix {shlex.quote(str(target))} --output <dir>"
                " (it takes a verified snapshot first)"
            )
        lines.append(f"output    {target}")
        lines.append(f"snapshot  {snapshot_archive.resolve()}")
        if written and repo:
            lines.append(f"recorded  {written.relative_to(repo)}")
        if report_file:
            lines.append(f"record    {report_file.resolve()}")
        say(heading, lines)
    if record.result != "passed":
        ctx.exit(EXIT_FAILED)


def snapshots_folder(flag: Path | None, config: settings_file.Settings) -> Path:
    """--snapshot-dir, then the snapshots_dir setting, then snapshots/ in the data folder."""
    return flag or config.path(config.snapshots_dir) or settings_file.data_dir(os.environ) / "snapshots"


def one_snapshot_source(snapshot_archive: Path | None, snapshot_dir: Path | None) -> None:
    if snapshot_archive is not None and snapshot_dir is not None:
        raise Refusal(
            "Give --snapshot or --snapshot-dir, not both",
            ["--snapshot uses an existing snapshot; --snapshot-dir makes a new one"],
            code=EXIT_CANNOT_RUN,
        )


def parse_xz(value: str, flag: str) -> tuple[int, int]:
    try:
        x, z = (int(part) for part in value.split(","))
    except ValueError:
        raise Refusal(
            f"{flag} needs block coordinates",
            [f"got {value!r}"],
            condition=f"Give x and z separated by a comma, such as {flag} -500,-500.",
            code=EXIT_CANNOT_RUN,
        ) from None
    return x, z


@group.command("protect", help_page=PROTECT_HELP)
@click.argument("world_id", metavar="<world-id>")
@click.option("--name", "area_id", required=True, metavar="<id>")
@click.option("--from", "corner_from", metavar="<x,z>")
@click.option("--to", "corner_to", metavar="<x,z>")
@click.option("--selection", "selection_file", metavar="<file>", type=click.Path(path_type=Path))
@click.option("--dimension", default="minecraft:overworld", metavar="<id>")
@click.option("--buffer-blocks", "buffer_blocks", type=click.IntRange(min=0), metavar="<n>")
@click.option("--note", metavar="<text>")
@worlds_option
@click.pass_context
def protect_command(
    ctx: click.Context,
    world_id: str,
    area_id: str,
    corner_from: str | None,
    corner_to: str | None,
    selection_file: Path | None,
    dimension: str,
    buffer_blocks: int | None,
    note: str | None,
    worlds_path: str | None,
) -> None:
    corners = corner_from is not None or corner_to is not None
    if corners == (selection_file is not None) or (corners and not (corner_from and corner_to)):
        raise Refusal(
            "Give the area as corners or as a selection",
            [],
            lead_in="Use one of",
            commands=[
                f"{ctx.command_path} {world_id} --name {area_id} --from <x,z> --to <x,z>",
                f"{ctx.command_path} {world_id} --name {area_id} --selection <file>",
            ],
            code=EXIT_CANNOT_RUN,
        )
    if selection_file is not None and not selection_file.is_file():
        raise Refusal("No such selection file", [str(selection_file.resolve())], code=EXIT_CANNOT_RUN)
    repo = locate_or_refuse(ctx, worlds_path).path
    try:
        area = records.ProtectedRegion(
            id=area_id,
            dimension=dimension,
            corner_a=parse_xz(corner_from, "--from") if corner_from else None,
            corner_b=parse_xz(corner_to, "--to") if corner_to else None,
            selection="pending" if selection_file else None,
            buffer_blocks=buffer_blocks,
            note=note,
        )
        written = records.add_protected_region(repo, world_id, area, selection_file)
    except ValidationError as error:
        raise Refusal(
            "Invalid protected area",
            [f"{'.'.join(map(str, i['loc']))}: {i['msg']}" for i in error.errors()],
            condition="Names are lowercase letters and digits, joined by single hyphens.",
            code=EXIT_CANNOT_RUN,
        ) from error
    except records.NoRecord as error:
        raise Refusal(
            f"No recorded world {world_id}",
            [f"looked for {error.path}"],
            lead_in="Record it first with",
            commands=[f"{ctx.command_path.rsplit(' ', 1)[0]} add <path> --id {world_id}"],
        ) from error
    except records.DuplicateArea as error:
        raise Refusal(
            f"{world_id} already has an area named {area_id}",
            [str(records.record_path(repo, world_id))],
            condition="Choose another --name, or remove the existing area from world.yaml first.",
        ) from error
    except selection.SelectionInvalid as error:
        raise Refusal(
            "Selection file can't be used",
            [str(error.path), f"line {error.line}: {error.reason}"],
            condition="Export the selection again from MCA Selector without inverting it.",
            code=EXIT_CANNOT_RUN,
        ) from error
    stored = records.load(written)
    saved = next(a for a in stored.protected_regions if a.id == area_id)
    default_buffer = current_settings().trim.buffer_blocks
    chunks = saved.chunks(written.parent, default_buffer)
    buffer_text = (
        f"{saved.buffer_blocks} blocks" if saved.buffer_blocks is not None else f"{default_buffer} blocks (default)"
    )
    where = (
        f"{saved.corner_a[0]},{saved.corner_a[1]} to {saved.corner_b[0]},{saved.corner_b[1]}"
        if saved.corner_a and saved.corner_b
        else str(saved.selection)
    )
    say(
        f"Protected {area_id} in {world_id}",
        columns(
            [
                ("area", where),
                ("dimension", saved.dimension),
                ("buffer", buffer_text),
                ("chunks", f"{len(chunks):,} kept"),
                ("updated", str(written.relative_to(repo))),
            ]
        ),
    )


def find_record(
    path: Path, worlds_path: str | None, storage: str | None
) -> tuple[records.WorldRecord | None, Path | None]:
    """The world record whose location is ``path``, when one can be found."""
    world_id = matching_record(path, worlds_path, storage)
    if world_id is None:
        return None, None
    config = current_settings()
    repo = worlds_repo.locate(worlds_path, os.environ, Path.cwd(), config.worlds).path
    record_file = records.record_path(repo, world_id)
    return records.load(record_file), record_file.parent


def require_tools() -> None:
    try:
        require_docker()
        tools.ensure(tools.MCA_SELECTOR)
    except DockerUnavailable as error:
        raise Refusal(
            "Docker is not available",
            [str(error)],
            condition="Install Docker from https://docs.docker.com/get-docker/ and start it, then run this again.",
            code=EXIT_CANNOT_RUN,
        ) from error
    except (tools.ToolDownloadFailed, tools.ToolChecksumMismatch) as error:
        raise Refusal("MCA Selector could not be prepared", [str(error)], code=EXIT_CANNOT_RUN) from error


def java_world_or_refuse(path: Path) -> WorldReport:
    report = world_or_refuse(path)
    if report.edition != "java":
        raise Refusal(
            "Only Java worlds can be trimmed",
            [f"{report.path} is a Bedrock world"],
            condition="Convert it to Java first.",
            code=EXIT_CANNOT_RUN,
        )
    return report


@group.group("trim", cls=HelpGroup, help_page=TRIM_HELP)
def trim_group() -> None:
    pass


@trim_group.command("plan", help_page=TRIM_PLAN_HELP)
@click.argument("path", metavar="<path>", type=click.Path(path_type=Path))
@click.option("--output", "output", required=True, metavar="<dir>", type=click.Path(path_type=Path))
@click.option("--min-inhabited-minutes", "min_inhabited", type=click.FloatRange(min=0), metavar="<n>")
@click.option("--buffer-blocks", "buffer_blocks", type=click.IntRange(min=0), metavar="<n>")
@worlds_option
@click.option("--storage", metavar="<path>")
@click.option("--tmp-dir", "tmp_dir", metavar="<path>", type=click.Path(path_type=Path))
@json_option
def trim_plan_command(
    path: Path,
    output: Path,
    min_inhabited: float | None,
    buffer_blocks: int | None,
    worlds_path: str | None,
    storage: str | None,
    tmp_dir: Path | None,
    as_json: bool,
) -> None:
    import tempfile

    report = java_world_or_refuse(path)
    config = current_settings()
    record, record_dir = find_record(path, worlds_path, storage)
    try:
        snapshot.check_separate(path, output)
        folder = prepare_output_dir(output)
    except snapshot.OverlappingPaths as error:
        raise overlap_refusal(error) from error
    except OutputNotEmpty as error:
        raise Refusal("Output folder is not empty", [str(error.path)], condition="Write the plan into a new or empty folder.", code=EXIT_CANNOT_RUN) from error
    require_tools()
    tmp_root = tmp_dir or config.path(config.tmp_dir)
    with tempfile.TemporaryDirectory(prefix="minecraft-assistant-trim-", dir=tmp_root) as work:
        try:
            plan = trim.make_plan(
                path.resolve(),
                report,
                record=record,
                record_dir=record_dir,
                min_inhabited_minutes=config.trim.min_inhabited_minutes if min_inhabited is None else min_inhabited,
                default_buffer=config.trim.buffer_blocks if buffer_blocks is None else buffer_blocks,
                work=Path(work),
            )
        except trim.TrimRefused as error:
            raise Refusal(
                "Trim plan refused",
                [str(error)],
                condition="Protect the areas to keep with world protect, or turn on the time rule.",
            ) from error
        except trim.ToolFailed as error:
            raise Refusal("MCA Selector failed", [str(error)], code=EXIT_FAILED) from error
    written = trim.write_plan(plan, folder)
    if as_json:
        emit_json(plan.data)
        return
    rows = []
    for d in plan.data["dimensions"]:
        rows.append(
            f"{d['name']}: delete {d['delete']:,}, keep {d['keep']:,}, "
            f"unreadable and kept {d['unevaluated']:,} (of {d['chunks']:,})"
        )
    rows += [f"{m['level']}: {m['text']}" for m in plan.data["messages"]]
    rows.append(f"plan  {written}")
    click.echo(
        block(
            "Trim planned; nothing has been deleted",
            rows,
            lead_in="Apply it to a copy with",
            commands=[f"minecraft-assistant world trim apply {path} --plan {folder} --output <dir>"],
        ),
        err=True,
    )


@trim_group.command("apply", help_page=TRIM_APPLY_HELP)
@click.argument("path", metavar="<path>", type=click.Path(path_type=Path))
@click.option("--plan", "plan_folder", required=True, metavar="<dir>", type=click.Path(path_type=Path))
@click.option("--output", "output", required=True, metavar="<dir>", type=click.Path(path_type=Path))
@click.option("--snapshot", "snapshot_archive", metavar="<archive>", type=click.Path(path_type=Path))
@click.option("--snapshot-dir", "snapshot_dir", metavar="<dir>", type=click.Path(path_type=Path))
@click.option("--id", "world_id", metavar="<id>")
@click.option("--name", metavar="<name>")
@click.option("--accept-eula", is_flag=True)
@click.option("--report", "report_file", metavar="<file>", type=click.Path(path_type=Path))
@worlds_option
@click.option("--storage", metavar="<path>")
@click.option("--tmp-dir", "tmp_dir", metavar="<path>", type=click.Path(path_type=Path))
@json_option
@click.pass_context
def trim_apply_command(
    ctx: click.Context,
    path: Path,
    plan_folder: Path,
    output: Path,
    snapshot_archive: Path | None,
    snapshot_dir: Path | None,
    world_id: str | None,
    name: str | None,
    accept_eula: bool,
    report_file: Path | None,
    worlds_path: str | None,
    storage: str | None,
    tmp_dir: Path | None,
    as_json: bool,
) -> None:
    report = java_world_or_refuse(path)
    config = current_settings()
    if not (accept_eula or config.minecraft_eula == "accepted"):
        raise eula_refusal([f"{ctx.command_path} {path} --plan {plan_folder} --output {output} --accept-eula"])
    if not (plan_folder / trim.PLAN_FILE).is_file():
        raise Refusal("No trim plan found", [f"looked for {plan_folder / trim.PLAN_FILE}"], code=EXIT_CANNOT_RUN)
    one_snapshot_source(snapshot_archive, snapshot_dir)
    if snapshot_archive is None:
        snapshot_dir = snapshots_folder(snapshot_dir, config)
    if report_file and report_file.exists():
        raise Refusal("Report file already exists", [str(report_file.resolve())], condition="Records are never overwritten. Choose a new file name.", code=EXIT_CANNOT_RUN)
    record, record_dir = find_record(path, worlds_path, storage)
    try:
        snapshot.check_separate(path, output)
        target = prepare_output_dir(output)
    except snapshot.OverlappingPaths as error:
        raise overlap_refusal(error) from error
    except OutputNotEmpty as error:
        raise Refusal("Output folder is not empty", [str(error.path)], condition="Trim into a new or empty folder.", code=EXIT_CANNOT_RUN) from error
    planned = None
    repo = None
    if world_id:
        repo = locate_or_refuse(ctx, worlds_path).path
        root = records.storage_root(storage, os.environ, config.storage)
        if root is None:
            raise Refusal("No storage root", [f"{records.STORAGE_ENV_VAR} is not set and --storage was not given"], condition="Supply the folder that holds your worlds, or leave out --id.", code=EXIT_CANNOT_RUN)
        try:
            planned = records.WorldRecord(
                id=world_id,
                name=name or report.name,
                edition="java",
                location=records.relative_location(target, root),
                parent=record.id if record else None,
            )
        except records.OutsideStorageRoot as error:
            raise Refusal("Output is outside the storage root", [f"output        {error.path}", f"storage root  {error.root}"], code=EXIT_CANNOT_RUN) from error
        except ValidationError as error:
            raise Refusal("Invalid world record", [f"{'.'.join(map(str, i['loc']))}: {i['msg']}" for i in error.errors()], code=EXIT_CANNOT_RUN) from error
        if records.record_path(repo, world_id).exists():
            raise Refusal(f"World {world_id} is already recorded", [str(records.record_path(repo, world_id))], condition="Records are never overwritten. Choose another --id.", code=EXIT_CANNOT_RUN)
    require_tools()
    if snapshot_dir is not None:
        made = snapshot.create(
            path, snapshot_dir, version=report.version, data_version=report.data_version,
            last_played=report.last_played, last_modified=report.last_modified,
        )
        snapshot_archive = made.archive
    assert snapshot_archive is not None
    tmp_root = tmp_dir or config.path(config.tmp_dir)

    def load_test(world: Path, world_report: WorldReport) -> loadtest.Evidence:
        return loadtest.run(world, world_report, world_report.version or "", work_root=tmp_root.resolve() if tmp_root else None)

    try:
        result = trim.apply_plan(
            path.resolve(), report, plan_folder, snapshot_archive, target,
            record=record, record_dir=record_dir, default_buffer=config.trim.buffer_blocks,
            output_record=world_id if planned else None, load_test=load_test,
        )
    except trim.TrimRefused as error:
        raise Refusal("Trim plan can't be used", [str(error)], code=EXIT_CANNOT_RUN) from error
    written = None
    if planned and repo and result.result == "passed":
        written = records.write_new(repo, planned)
    payload = result.to_json()
    if report_file:
        report_file.parent.mkdir(parents=True, exist_ok=True)
        with open(report_file, "x", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)
            handle.write("\n")
    if as_json:
        emit_json(payload)
    else:
        width = max(len(c.name) for c in result.checks)
        lines = [f"{MARKS[c.result]} {c.name.ljust(width)}  {c.detail or ''}".rstrip() for c in result.checks]
        lines += [f"    {m['level']}: {m['text']}" for m in result.messages[:10]]
        lines.append(f"output    {target}")
        if written and repo:
            lines.append(f"recorded  {written.relative_to(repo)}")
        say("Trimmed copy written; the world loads" if result.result == "passed" else "Trim failed", lines)
    if result.result != "passed":
        ctx.exit(EXIT_FAILED)


@group.group("workbench", cls=HelpGroup, help_page=WORKBENCH_HELP)
def workbench_group() -> None:
    pass


@workbench_group.command("start", help_page=WORKBENCH_START_HELP)
@click.argument("path", metavar="<path>", type=click.Path(path_type=Path))
@click.option("--output", "output", required=True, metavar="<dir>", type=click.Path(path_type=Path))
@click.option("--op", "player", metavar="<player>")
@click.option("--schematics", "schematics", metavar="<dir>", type=click.Path(path_type=Path))
@click.option("--accept-eula", is_flag=True)
@click.option("--allow-pack", "allowed_packs", multiple=True, metavar="<name>")
@worlds_option
@json_option
@click.pass_context
def workbench_start_command(
    ctx: click.Context,
    path: Path,
    output: Path,
    player: str | None,
    schematics: Path | None,
    accept_eula: bool,
    allowed_packs: tuple[str, ...],
    worlds_path: str | None,
    as_json: bool,
) -> None:
    report = java_world_or_refuse(path)
    config = current_settings()
    version = report.version or ""
    try:
        loadtest.parse_version(version)
    except loadtest.UnsupportedVersion as error:
        raise Refusal("The world's Minecraft version can't be used", [str(error)], code=EXIT_CANNOT_RUN) from error
    found_mods = content.mod_packs(path.resolve(), set(allowed_packs))
    if found_mods:
        raise Refusal(
            "World has content from mods",
            [f"data packs from mods: {', '.join(found_mods)}"],
            condition=(
                "A workbench without those mods would delete their blocks. Copying structures in "
                "modded worlds comes later. If a listed pack is vanilla, pass --allow-pack <name>."
            ),
        )
    if not (accept_eula or config.minecraft_eula == "accepted"):
        raise eula_refusal([f"{ctx.command_path} {path} --output {output} --accept-eula"])
    player = player or config.minecraft_player
    if not player:
        raise Refusal(
            "No player to make operator",
            ["WorldEdit only works for operators"],
            lead_in="Name your Minecraft account with",
            commands=[f"{ctx.command_path} {path} --output {output} --op <player>"],
            condition="Or set minecraft_player in the settings file.",
            code=EXIT_CANNOT_RUN,
        )
    if schematics is None:
        if config.schematics_dir:
            schematics = Path(config.schematics_dir).expanduser()
        else:
            schematics = locate_or_refuse(ctx, worlds_path).path / "structures"
    schematics.mkdir(parents=True, exist_ok=True)
    try:
        snapshot.check_separate(path, output)
        target = prepare_output_dir(output)
    except snapshot.OverlappingPaths as error:
        raise overlap_refusal(error) from error
    except OutputNotEmpty as error:
        raise Refusal("Output folder is not empty", [str(error.path)], condition="Use a new or empty folder; existing files are never overwritten.", code=EXIT_CANNOT_RUN) from error
    try:
        require_docker()
        mods = workbench.resolve_mods(version)
        port = workbench.free_port()
    except DockerUnavailable as error:
        raise Refusal("Docker is not available", [str(error)], condition="Install Docker from https://docs.docker.com/get-docker/ and start it, then run this again.", code=EXIT_CANNOT_RUN) from error
    except modrinth.NoCompatibleVersion as error:
        raise Refusal("No WorldEdit build for this world's version", [str(error)], condition="The workbench runs only the world's own version, so it can't be used for this world yet.") from error
    except (modrinth.ModrinthUnavailable, workbench.NoFreePort) as error:
        raise Refusal("The workbench can't start", [str(error)], code=EXIT_CANNOT_RUN) from error
    snapshot.copy(path, target)
    name = workbench.session_name(target)
    args = workbench.start_args(name, target, schematics.resolve(), version, player, port, mods)
    container = f"minecraft-assistant-workbench-{name}"
    docker = loadtest.DockerCLI()
    docker.start(args)
    workbench.fix_permissions(container)  # before Minecraft boots: WorldEdit writes there at startup
    try:
        workbench.wait_until_ready(container, docker, timeout=300)
    except workbench.WorkbenchFailed as error:
        workbench.stop(container)
        lines = [line for line in error.log_tail.splitlines() if "ERROR" in line or "Exception" in line][-5:]
        raise Refusal("The workbench server did not start", lines or ["no error lines in its log"], condition=f"The world copy is kept in {target}.") from error
    session = workbench.Session(name, target, f"localhost:{port}")
    image = args[-1]
    if as_json:
        emit_json(workbench.start_payload(session, version, player, schematics.resolve(), image, containers.image_digest(image), mods))
        return
    worldedit = next(m for m in mods if m.project == "worldedit")
    click.echo(
        block(
            f"Workbench ready: join {session.address}",
            columns([
                ("session", name),
                ("world", f"{target} (a verified copy; the original is untouched)"),
                ("minecraft", f"{version} with WorldEdit {worldedit.version}"),
                ("operator", player),
                ("schematics", str(schematics.resolve())),
            ]),
            lead_in="Stop it, saving the world, with",
            commands=[f"minecraft-assistant world workbench stop {target}"],
        ),
        err=True,
    )
    click.echo("\n" + workbench.cheatsheet().rstrip("\n"), err=True)


@workbench_group.command("stop", help_page=WORKBENCH_STOP_HELP)
@click.argument("world_copy", metavar="<world-copy>", type=click.Path(path_type=Path))
@json_option
def workbench_stop_command(world_copy: Path, as_json: bool) -> None:
    target = str(world_copy.resolve())
    sessions = workbench.running_sessions()
    match = next((s for s in sessions if s["world"] == target), None)
    if match is None:
        raise Refusal(
            "No workbench is running for that world",
            [target],
            lead_in="See running workbenches with",
            commands=["minecraft-assistant world workbench status"],
        )
    workbench.stop(match["container"])
    fingerprint = snapshot.fingerprint_folder(world_copy.resolve())
    if as_json:
        emit_json({"session": match["session"], "world": target, "content_sha256": fingerprint})
        return
    click.echo(
        block(
            "Workbench stopped; the world copy is saved",
            columns([("session", match["session"]), ("world", target)]),
            lead_in="Check it loads with",
            commands=[f"minecraft-assistant world test {target}"],
        ),
        err=True,
    )


@workbench_group.command("status", help_page=WORKBENCH_STATUS_HELP)
def workbench_status_command() -> None:
    try:
        require_docker()
    except DockerUnavailable as error:
        raise Refusal("Docker is not available", [str(error)], code=EXIT_CANNOT_RUN) from error
    sessions = workbench.running_sessions()
    if not sessions:
        click.echo(
            block("No workbenches running", lead_in="Start one with", commands=["minecraft-assistant world workbench start <path> --output <dir>"]),
            err=True,
        )
        return
    width = max(len(s["session"]) for s in sessions)
    for s in sessions:
        click.echo(f"{s['session'].ljust(width)}  {s['address']:<16}  {s['world']}")


ITEMS_HELP = """
Find items a Java world holds that its version doesn't know, and fix them

USAGE
  minecraft-assistant world items <command> [flags]

COMMANDS
  check       List items the world's Minecraft version doesn't know, and where they are
  fix         Replace the obvious ones in a verified copy of the world

FLAGS
  -h, --help  Show help for a command

EXAMPLES
  $ minecraft-assistant world items check ~/worlds/family-java
  $ minecraft-assistant world items fix ~/worlds/family-java --output ~/worlds/family-java-fixed --snapshot-dir ~/snapshots
"""

ITEMS_CHECK_HELP = """
List items the world's Minecraft version doesn't know, and where they are

USAGE
  minecraft-assistant world items check <path> [flags]

FLAGS
  --minecraft <version>  Check against this Minecraft version instead of the world's own
  --json                 Print the result as JSON
  -h, --help             Show help for this command

EXAMPLES
  $ minecraft-assistant world items check ~/worlds/family-java
  $ minecraft-assistant world items check ~/worlds/family-java --minecraft 1.21.4 --json

NOTES
  Every item stack is checked: containers, items inside shulker boxes and
  bundles, mobs, item frames, and players. Minecraft deletes an item it doesn't
  know when it loads it, so these items will be lost when the world is played.
  The list of known items comes from the official server for that version: it
  is downloaded once from Mojang, its data report is run in a container, and
  the result is cached. The world is only read.

EXIT CODES
  0 every item is known   1 unknown items found   2 could not run
"""

ITEMS_FIX_HELP = """
Replace the obvious ones in a verified copy of the world

USAGE
  minecraft-assistant world items fix <path> --output <dir> [flags]

FLAGS
  --output <dir>         Write the fixed world into this new or empty folder
  --snapshot-dir <dir>   Snapshot the world into this folder first (default: snapshots_dir)
  --id <id>              Record the fixed world under this id, linked to its source
  --name <name>          Give the recorded world a display name
  --accept-eula          Accept the Minecraft EULA for the load test's disposable server
                         (or set minecraft_eula: accepted in the settings file)
  --report <file>        Also write the fix record to this new file
  --worlds <path>        Use this worlds repository instead of searching for one
  --storage <path>       Use this storage root instead of MINECRAFT_STORAGE or the settings file
  --tmp-dir <path>       Put temporary files here
  --json                 Print the fix record as JSON
  -h, --help             Show help for this command

EXAMPLES
  $ minecraft-assistant world items fix ~/worlds/family-java --output ~/worlds/family-java-fixed --snapshot-dir ~/snapshots
  $ minecraft-assistant world items fix ~/worlds/family-java --output ~/worlds/family-java-fixed --snapshot-dir ~/snapshots --id family-java-fixed

NOTES
  Fixed: items Bedrock stores under their block's name (wall_torch becomes
  torch, soul_wall_torch soul_torch, redstone_wall_torch redstone_torch).
  Other unknown items are listed and left alone. The world itself is never
  changed: a verified snapshot is taken, then a copy is fixed, checked again,
  and load-tested. Stop the server first.

EXIT CODES
  0 fixed and loads, or nothing to fix   1 a check failed   2 could not run
"""


def registry_or_refuse(version: str) -> items.Registry:
    try:
        return items.registry(version)
    except items.RegistryUnavailable as error:
        raise Refusal("Can't get the list of known items", [str(error)], code=EXIT_CANNOT_RUN) from error


@group.group("items", cls=HelpGroup, help_page=ITEMS_HELP)
def items_group() -> None:
    pass


@items_group.command("check", help_page=ITEMS_CHECK_HELP)
@click.argument("path", metavar="<path>", type=click.Path(path_type=Path))
@click.option("--minecraft", "minecraft_version", metavar="<version>")
@json_option
@click.pass_context
def items_check_command(ctx: click.Context, path: Path, minecraft_version: str | None, as_json: bool) -> None:
    report = java_world_or_refuse(path)
    version = minecraft_version or report.version
    if not version:
        raise Refusal("The world's Minecraft version is unknown", [str(report.path)], condition="Name one with --minecraft.", code=EXIT_CANNOT_RUN)
    known = registry_or_refuse(version)
    found = items.scan(report.path, known.ids)
    if as_json:
        emit_json(items.check_report(report.path, version, known, found))
    elif found.unknown:
        commands = [f"minecraft-assistant world items fix {shlex.quote(str(path))} --output <dir>"] if found.fixable else []
        click.echo(
            block(
                f"Unknown items in {report.name or report.path.name}",
                [f"{found.summary()}, checked against Minecraft {version}", *(items.describe(u) for u in found.unknown.values())],
                lead_in="Fix them in a copy, after a snapshot, with" if commands else None,
                commands=commands,
                condition=None if commands else "None of them has an obvious replacement; they will be lost when the world is played.",
            ),
            err=True,
        )
    else:
        say(f"Every item is known to Minecraft {version}", [f"{len(known.ids):,} items in the item registry"])
    if found.unknown:
        ctx.exit(EXIT_FAILED)


@items_group.command("fix", help_page=ITEMS_FIX_HELP)
@click.argument("path", metavar="<path>", type=click.Path(path_type=Path))
@click.option("--output", "output", required=True, metavar="<dir>", type=click.Path(path_type=Path))
@click.option("--snapshot-dir", "snapshot_dir", metavar="<dir>", type=click.Path(path_type=Path))
@click.option("--id", "world_id", metavar="<id>")
@click.option("--name", metavar="<name>")
@click.option("--accept-eula", is_flag=True)
@click.option("--report", "report_file", metavar="<file>", type=click.Path(path_type=Path))
@worlds_option
@click.option("--storage", metavar="<path>")
@click.option("--tmp-dir", "tmp_dir", metavar="<path>", type=click.Path(path_type=Path))
@json_option
@click.pass_context
def items_fix_command(
    ctx: click.Context,
    path: Path,
    output: Path,
    snapshot_dir: Path | None,
    world_id: str | None,
    name: str | None,
    accept_eula: bool,
    report_file: Path | None,
    worlds_path: str | None,
    storage: str | None,
    tmp_dir: Path | None,
    as_json: bool,
) -> None:
    report = java_world_or_refuse(path)
    config = current_settings()
    if not (accept_eula or config.minecraft_eula == "accepted"):
        raise eula_refusal([f"{ctx.command_path} {path} --output {output} --accept-eula"])
    snapshot_dir = snapshots_folder(snapshot_dir, config)
    if report_file and report_file.exists():
        raise Refusal("Report file already exists", [str(report_file.resolve())], condition="Records are never overwritten. Choose a new file name.", code=EXIT_CANNOT_RUN)
    version = report.version or ""
    known = registry_or_refuse(version)
    before = items.scan(report.path, known.ids)
    if not before.fixable:
        say("Nothing to fix", [before.summary() + "; none has an obvious replacement" if before.unknown else f"every item is known to Minecraft {version}"])
        return
    try:
        snapshot.check_separate(path, output)
        target = prepare_output_dir(output)
    except snapshot.OverlappingPaths as error:
        raise overlap_refusal(error) from error
    except OutputNotEmpty as error:
        raise Refusal("Output folder is not empty", [str(error.path)], condition="Fix into a new or empty folder.", code=EXIT_CANNOT_RUN) from error
    record, _ = find_record(path, worlds_path, storage)
    planned = None
    repo = None
    if world_id:
        repo = locate_or_refuse(ctx, worlds_path).path
        root = records.storage_root(storage, os.environ, config.storage)
        if root is None:
            raise Refusal("No storage root", [f"{records.STORAGE_ENV_VAR} is not set and --storage was not given"], condition="Supply the folder that holds your worlds, or leave out --id.", code=EXIT_CANNOT_RUN)
        try:
            planned = records.WorldRecord(
                id=world_id,
                name=name or report.name,
                edition="java",
                location=records.relative_location(target, root),
                parent=record.id if record else None,
            )
        except records.OutsideStorageRoot as error:
            raise Refusal("Output is outside the storage root", [f"output        {error.path}", f"storage root  {error.root}"], code=EXIT_CANNOT_RUN) from error
        except ValidationError as error:
            raise Refusal("Invalid world record", [f"{'.'.join(map(str, i['loc']))}: {i['msg']}" for i in error.errors()], code=EXIT_CANNOT_RUN) from error
        if records.record_path(repo, world_id).exists():
            raise Refusal(f"World {world_id} is already recorded", [str(records.record_path(repo, world_id))], condition="Records are never overwritten. Choose another --id.", code=EXIT_CANNOT_RUN)
    try:
        require_docker()
    except DockerUnavailable as error:
        raise Refusal("Docker is not available", [str(error)], condition="Install Docker from https://docs.docker.com/get-docker/ and start it, then run this again.", code=EXIT_CANNOT_RUN) from error
    try:
        made = snapshot.create(
            path, snapshot_dir, version=report.version, data_version=report.data_version,
            last_played=report.last_played, last_modified=report.last_modified,
        )
    except snapshot.OverlappingPaths as error:
        raise overlap_refusal(error) from error
    tmp_root = tmp_dir or config.path(config.tmp_dir)

    def load_test(world: Path, world_report: WorldReport) -> loadtest.Evidence:
        return loadtest.run(world, world_report, world_report.version or "", work_root=tmp_root.resolve() if tmp_root else None)

    result = items.fix_world(
        report.path, report, made.archive, target, known,
        source_record=record.id if record else None,
        output_record=world_id if planned else None,
        load_test=load_test,
    )
    written = None
    if planned and repo and result.result == "passed":
        written = records.write_new(repo, planned)
    payload = result.to_json()
    if report_file:
        report_file.parent.mkdir(parents=True, exist_ok=True)
        with open(report_file, "x", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)
            handle.write("\n")
    if as_json:
        emit_json(payload)
    else:
        width = max(len(c.name) for c in result.checks)
        lines = [f"{MARKS[c.result]} {c.name.ljust(width)}  {c.detail or ''}".rstrip() for c in result.checks]
        lines += [f"    {m['level']}: {m['text']}" for m in result.messages[:10]]
        lines += [f"replaced  {f['from']} → {f['to']}  ×{f['stacks']:,}" for f in result.fixed_items]
        lines += [f"left      {u['id']}  ×{u['stacks']:,}, no obvious replacement" for u in result.unfixed_items]
        lines.append(f"output    {target}")
        lines.append(f"snapshot  {made.archive.resolve()}")
        if written and repo:
            lines.append(f"recorded  {written.relative_to(repo)}")
        say("Fixed copy written; the world loads" if result.result == "passed" else "Fix failed", lines)
    if result.result != "passed":
        ctx.exit(EXIT_FAILED)


CHUNKS_HELP = """
Show what is stored in each chunk around a spot, with a map

USAGE
  minecraft-assistant world chunks <path> --at <x> <z> [flags]
  minecraft-assistant world chunks <path> --chunk <x> <z> [flags]

FLAGS
  --at <x> <z>          Look around these block coordinates (the XYZ line on the F3 screen, without Y)
  --chunk <x> <z>       Look around this chunk (the Chunk line on the F3 screen)
  --dimension <name>    overworld, nether, or end (default overworld)
  --radius <chunks>     How far around to look, 0 to 32 (default 8)
  --json                Print every stored chunk in the area as JSON
  -h, --help            Show help for this command

EXAMPLES
  $ minecraft-assistant world chunks ~/worlds/family-java --at 450 1582
  $ minecraft-assistant world chunks ~/worlds/family-bedrock --chunk 28 98 --dimension nether --radius 2 --json

NOTES
  Works on Java and Bedrock worlds, and only reads them. The map has north at
  the top. Details are shown for the chunk asked about, and for up to 10
  chunks that are stored with no blocks or can't be read: the usual causes of
  holes. Read a copy of a world a game or server has open.

EXIT CODES
  0 shown   2 could not run
"""


@group.command("chunks", help_page=CHUNKS_HELP)
@click.argument("path", metavar="<path>", type=click.Path(path_type=Path))
@click.option("--at", "at", nargs=2, type=int, metavar="<x> <z>")
@click.option("--chunk", "chunk", nargs=2, type=int, metavar="<x> <z>")
@click.option("--dimension", type=click.Choice(sorted(chunks.DIMENSIONS)), default="overworld", metavar="<name>")
@click.option("--radius", type=click.IntRange(0, 32), default=8, metavar="<chunks>")
@json_option
def chunks_command(
    path: Path,
    at: tuple[int, int] | None,
    chunk: tuple[int, int] | None,
    dimension: str,
    radius: int,
    as_json: bool,
) -> None:
    if (at is None) == (chunk is None):
        raise Refusal(
            "Say where to look",
            ["give block coordinates with --at <x> <z>, or a chunk with --chunk <x> <z>"],
            code=EXIT_CANNOT_RUN,
        )
    try:
        edition = detect_edition(path.resolve())
    except NotAWorld as error:
        raise Refusal(
            "Not a Minecraft world",
            [f"{error.path} {error.reason}"],
            condition="A world folder contains level.dat, plus region/ for Java or db/ for Bedrock.",
            code=EXIT_CANNOT_RUN,
        ) from error
    center = (at[0] // 16, at[1] // 16) if at else chunk
    assert center is not None
    try:
        area = chunks.read_area(path.resolve(), edition, dimension, center, radius)
    except bedrock_db.UnreadableDatabase as error:
        raise Refusal("The world database can't be read", [str(error)], code=EXIT_CANNOT_RUN) from error
    if as_json:
        emit_json(area.to_json())
        return
    odd = [c for c in area.chunks.values() if c.state in ("empty", "unreadable") and (c.x, c.z) != center]
    odd.sort(key=lambda c: (abs(c.x - center[0]) + abs(c.z - center[1]), c.z, c.x))
    lines = [*area.map(), "", chunks.LEGEND, "", *chunks.describe(area, area.chunks.get(center), center)]
    for found in odd[:10]:
        lines += ["", *chunks.describe(area, found, (found.x, found.z))]
    if len(odd) > 10:
        lines += ["", f"… {len(odd) - 10} more stored with no blocks or unreadable, see --json"]
    label = area.dimension.removeprefix("minecraft:").replace("the_", "").capitalize()
    say(f"Chunks within {radius} of chunk {center[0]}, {center[1]} in the {label}", lines)


ENTITIES_HELP = """
Compare a world's entities with a converted copy's, to see what was lost

USAGE
  minecraft-assistant world entities <command> [flags]

COMMANDS
  compare  Match entities by position and list the named and tamed mobs that were lost

FLAGS
  -h, --help  Show help for a command

EXAMPLES
  $ minecraft-assistant world entities compare ~/worlds/family-bedrock ~/worlds/family-java
"""

ENTITIES_COMPARE_HELP = """
Match entities by position and list the named and tamed mobs that were lost

USAGE
  minecraft-assistant world entities compare <source> <converted> [flags]

FLAGS
  --json      Print the comparison as JSON
  -h, --help  Show help for this command

EXAMPLES
  $ minecraft-assistant world entities compare ~/worlds/family-bedrock ~/worlds/family-java
  $ minecraft-assistant world entities compare ~/worlds/family-bedrock ~/worlds/family-java --json

NOTES
  Use it after converting by hand, for example with je2be; world convert runs
  the same comparison itself. Entities are matched by dimension and position,
  within 2 blocks, so a renamed type (villager_v2 to villager) shows as a type
  change, not a loss. Named mobs are listed first, then tamed ones, then
  whether leashed mobs kept their leash. Losses in chunks Bedrock hasn't built
  are harmless: those chunks generate fresh mobs, and so are the acceptable
  losses, such as arrows in flight.
  Works on Java and Bedrock worlds, and only reads them. Read copies of worlds
  a game or server has open.

EXIT CODES
  0 no named or tamed mobs or leashes lost   1 some were lost   2 could not run
"""


@group.group("entities", cls=HelpGroup, help_page=ENTITIES_HELP)
def entities_group() -> None:
    pass


def world_entities_or_refuse(path: Path) -> tuple[str, str | None, list[entities.Entity]]:
    try:
        edition = detect_edition(path.resolve())
    except NotAWorld as error:
        raise Refusal(
            "Not a Minecraft world",
            [f"{error.path} {error.reason}"],
            condition="A world folder contains level.dat, plus region/ for Java or db/ for Bedrock.",
            code=EXIT_CANNOT_RUN,
        ) from error
    level = bedrock.read_level(path.resolve()) if edition == "bedrock" else java.read_level(path.resolve())
    try:
        return edition, level.version, entities.read(path.resolve(), edition)
    except bedrock_db.UnreadableDatabase as error:
        raise Refusal("The world database can't be read", [f"{path}: {error}"], code=EXIT_CANNOT_RUN) from error
    except entities.CannotCompare as error:
        raise Refusal("Can't read this world's entities", [f"{path}: {error}"], code=EXIT_CANNOT_RUN) from error


@entities_group.command("compare", help_page=ENTITIES_COMPARE_HELP)
@click.argument("source", metavar="<source>", type=click.Path(path_type=Path))
@click.argument("converted", metavar="<converted>", type=click.Path(path_type=Path))
@json_option
@click.pass_context
def entities_compare_command(ctx: click.Context, source: Path, converted: Path, as_json: bool) -> None:
    source_edition, source_version, before = world_entities_or_refuse(source)
    edition, version, after = world_entities_or_refuse(converted)
    changes = entities.compare(before, after).to_json()
    lost = entities.lost_precious(changes)
    note = entities.stale_note((source_edition, source_version), (edition, version))
    if as_json:
        emit_json(changes)
    else:
        heading = lost[0].upper() + lost[1:] if lost else "No named or tamed mobs were lost"
        say(heading, entities.report(changes, edition, note=note))
    if lost:
        ctx.exit(EXIT_FAILED)


SIMULATE_HELP = """
Run a copy of a world on a server with nobody playing, then show what changed

USAGE
  minecraft-assistant world simulate <path> [flags]

FLAGS
  --output <dir>      Put the simulated copy in this new or empty folder
                      (default: <world>-simulated in scratch_dir)
  --at <x> <z>        Also keep the chunk at these block coordinates loaded; can be repeated
  --dimension <name>  overworld, nether, or end, for --at (default overworld)
  --minutes <n>       How long the server runs, 1 to 30 (default 3)
  --allow-upgrade     On Bedrock, run the newest server if the world's own version can't be downloaded
  --accept-eula       Accept the Minecraft EULA for the disposable server
                      (or set minecraft_eula: accepted in the settings file)
  --json              Print the result as JSON
  -h, --help          Show help for this command

EXAMPLES
  $ minecraft-assistant world simulate ~/worlds/family-bedrock
  $ minecraft-assistant world simulate ~/worlds/family-java --at 120 -40 --minutes 5 --json

NOTES
  By default it keeps loaded every chunk holding a named or tamed mob; on
  Bedrock, only those in chunks Bedrock hasn't built, which converters skip.
  Running the copy builds those chunks, so their mobs survive a conversion of
  the copy. Mob spawning is off while it runs. Entities are followed by their
  own ids, so a mob that walks away is still found. At most max_forced_chunks
  chunks are kept loaded (default 256); Bedrock also allows at most 10 areas
  of 100 chunks. The world itself is only read. It takes a few minutes.

EXIT CODES
  0 every watched mob is still there   1 one is gone   2 could not run
"""


@group.command("simulate", help_page=SIMULATE_HELP)
@click.argument("path", metavar="<path>", type=click.Path(path_type=Path))
@click.option("--output", "output", metavar="<dir>", type=click.Path(path_type=Path))
@click.option("--at", "at", nargs=2, type=int, multiple=True, metavar="<x> <z>")
@click.option("--dimension", type=click.Choice(sorted(chunks.DIMENSIONS)), default="overworld", metavar="<name>")
@click.option("--minutes", type=click.IntRange(1, 30), default=3, metavar="<n>")
@click.option("--allow-upgrade", is_flag=True)
@click.option("--accept-eula", is_flag=True)
@json_option
@click.pass_context
def simulate_command(
    ctx: click.Context,
    path: Path,
    output: Path | None,
    at: tuple[tuple[int, int], ...],
    dimension: str,
    minutes: int,
    allow_upgrade: bool,
    accept_eula: bool,
    as_json: bool,
) -> None:
    try:
        edition = detect_edition(path.resolve())
    except NotAWorld as error:
        raise Refusal(
            "Not a Minecraft world",
            [f"{error.path} {error.reason}"],
            condition="A world folder contains level.dat, plus region/ for Java or db/ for Bedrock.",
            code=EXIT_CANNOT_RUN,
        ) from error
    config = current_settings()
    if not (accept_eula or config.minecraft_eula == "accepted"):
        raise eula_refusal([f"{ctx.command_path} {path} --accept-eula"])
    scratch = config.path(config.scratch_dir) or tools.cache_dir() / "scratch"
    output = output or scratch / f"{path.resolve().name}-simulated"
    try:
        snapshot.check_separate(path, output)
        target = prepare_output_dir(output)
    except snapshot.OverlappingPaths as error:
        raise overlap_refusal(error) from error
    except OutputNotEmpty as error:
        raise Refusal(
            "Output folder is not empty",
            [str(error.path)],
            condition="Simulate into a new or empty folder; existing files are never overwritten.",
            code=EXIT_CANNOT_RUN,
        ) from error
    try:
        require_docker()
    except DockerUnavailable as error:
        raise Refusal(
            "Docker is not available",
            [str(error)],
            condition="Install Docker from https://docs.docker.com/get-docker/ and start it, then run this again.",
            code=EXIT_CANNOT_RUN,
        ) from error
    extra = [(chunks.DIMENSIONS[dimension], x // 16, z // 16) for x, z in at]
    try:
        result = simulate.run(
            path.resolve(), edition, target, extra=extra, minutes=minutes,
            limit=config.max_forced_chunks, allow_upgrade=allow_upgrade,
        )
    except simulate.CannotSimulate as error:
        details = [*error.details, *(["server log:", *error.log_tail.splitlines()] if error.log_tail else [])]
        raise Refusal(str(error), details, code=EXIT_CANNOT_RUN) from error
    except (bedrock_db.UnreadableDatabase, entities.CannotCompare) as error:
        raise Refusal("Can't read this world's entities", [str(error)], code=EXIT_CANNOT_RUN) from error
    if as_json:
        emit_json(result.to_json())
    else:
        heading = f"Simulated a copy for {minutes} minute{'s' if minutes > 1 else ''}, with {len(result.kept_loaded):,} chunk{'s' if len(result.kept_loaded) > 1 else ''} kept loaded"
        say(heading, [*simulate.report(result), f"output    {target}"])
    if result.lost:
        ctx.exit(EXIT_FAILED)
