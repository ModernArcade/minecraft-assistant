"""``minecraft-assistant worlds``: the worlds repository."""

from __future__ import annotations

import os
from pathlib import Path

import click

from minecraft_assistant import worlds
from minecraft_assistant.messages import line
from minecraft_assistant.cli.base import HelpGroup, current_settings, json_option, worlds_option
from minecraft_assistant.cli.output import (
    EXIT_CANNOT_RUN,
    EXIT_FAILED,
    Refusal,
    columns,
    emit_json,
    say,
)

GROUP_HELP = """
Work with the worlds repository that holds your servers, packs, and world records

USAGE
  minecraft-assistant worlds <command> [flags]

COMMANDS
  check       Check that the worlds repository is valid

FLAGS
  -h, --help  Show help for a command

EXAMPLES
  $ minecraft-assistant worlds check
  $ minecraft-assistant worlds check --worlds ~/minecraft-worlds
"""

CHECK_HELP = """
Check that the worlds repository is valid

USAGE
  minecraft-assistant worlds check [flags]

FLAGS
  --worlds <path>  Use this worlds repository instead of searching for one
  --json           Print the result as JSON
  -h, --help       Show help for this command

EXAMPLES
  $ minecraft-assistant worlds check
  $ minecraft-assistant worlds check --worlds ~/minecraft-worlds
  $ minecraft-assistant worlds check --json

NOTES
  Without --worlds, the repository comes from MINECRAFT_WORLDS, then the
  settings file, then the nearest folder at or above the current one that
  contains minecraft-worlds.yaml.

EXIT CODES
  0 valid   1 problems found   2 could not run
"""

SOURCE_LABEL = {
    "flag": "--worlds",
    "env": "MINECRAFT_WORLDS",
    "config": "settings file",
    "search": "found from the current folder",
}


@click.group("worlds", cls=HelpGroup, help_page=GROUP_HELP)
def group() -> None:
    pass


@group.command("check", help_page=CHECK_HELP)
@worlds_option
@json_option
@click.pass_context
def check(ctx: click.Context, worlds_path: str | None, as_json: bool) -> None:
    located = locate_or_refuse(ctx, worlds_path)
    result = worlds.check(located.path)
    if as_json:
        emit_json(
            {
                "path": str(result.path),
                "source": located.source,
                "valid": result.valid,
                "messages": result.messages,
            }
        )
    else:
        rows = [("path", str(result.path)), ("source", SOURCE_LABEL[located.source])]
        lines = [line(m) for m in result.messages]
        title = "Worlds repository is valid" if result.valid else "Worlds repository has problems"
        say(title, columns(rows) + lines)
    if not result.valid:
        ctx.exit(EXIT_FAILED)


def locate_or_refuse(ctx: click.Context, explicit: str | None) -> worlds.Located:
    """Locate the worlds repository, or refuse with the ways to supply one."""
    fix = [f"{ctx.command_path} --worlds <path>"]
    try:
        return worlds.locate(explicit, os.environ, Path.cwd(), current_settings().worlds)
    except worlds.WorldsNotFound as error:
        raise Refusal(
            "No worlds repository found",
            [
                f"searched {error.searched_from} and every folder above it for {worlds.MARKER}",
                f"{worlds.ENV_VAR} is not set",
            ],
            lead_in="Point at one with",
            commands=fix,
            code=EXIT_CANNOT_RUN,
        ) from error
    except worlds.NotAWorldsRepository as error:
        origin = SOURCE_LABEL[error.source]
        reason = "does not exist" if error.missing else f"has no {worlds.MARKER}"
        raise Refusal(
            "Not a worlds repository",
            [f"{error.path} {reason}", f"from {origin}"],
            condition=f"A worlds repository is a folder that contains {worlds.MARKER}.",
            code=EXIT_CANNOT_RUN,
        ) from error
