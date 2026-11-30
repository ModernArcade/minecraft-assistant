"""``minecraft-assistant world``: individual Minecraft worlds."""

from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

import click

from minecraft_assistant.cli.base import HelpGroup, json_option
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, EXIT_FAILED, Refusal, emit_json
from minecraft_assistant.world.inspection import NotAWorld, WorldReport, inspect

GROUP_HELP = """
Inspect Minecraft worlds without changing them

USAGE
  minecraft-assistant world <command> [flags]

COMMANDS
  inspect     Show a world's edition, version, size, chunks, and entities

FLAGS
  -h, --help  Show help for a command

EXAMPLES
  $ minecraft-assistant world inspect ~/worlds/family-survival
"""

INSPECT_HELP = """
Show a world's edition, version, size, chunks, and entities

USAGE
  minecraft-assistant world inspect <path> [flags]

FLAGS
  --json       Print the report as JSON
  -h, --help   Show help for this command

EXAMPLES
  $ minecraft-assistant world inspect ~/worlds/family-survival
  $ minecraft-assistant world inspect ~/worlds/family-survival --json

NOTES
  Inspection only reads the world; it is safe on a copy or an offline world.
  Read a running server's world only from a copy: files change while it runs.
  Bedrock worlds report edition, version, and size; chunks and entities are
  not counted yet.

EXIT CODES
  0 inspected   1 world could not be read   2 could not run
"""


@click.group("world", cls=HelpGroup, help_page=GROUP_HELP)
def group() -> None:
    pass


@group.command("inspect", help_page=INSPECT_HELP)
@click.argument("path", metavar="<path>", type=click.Path(path_type=Path))
@json_option
def inspect_command(path: Path, as_json: bool) -> None:
    try:
        report = inspect(path)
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
        {key: value for key, value in dimension.items() if key != "path"}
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
        f"  path      {report.path}",
    ]
    if report.dimensions:
        width = max(len(d.name) for d in report.dimensions)
        lines += ["", f"  {'dimension'.ljust(width)}  {'regions':>8}  {'chunks':>9}  {'entities':>9}"]
        for d in report.dimensions:
            entities = "—" if d.entities is None else f"{sum(d.entities.values()):,}"
            lines.append(f"  {d.name.ljust(width)}  {d.region_files:>8,}  {d.chunks:>9,}  {entities:>9}")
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
