"""``minecraft-assistant structure``: saved builds."""

from __future__ import annotations

from pathlib import Path

import click

from minecraft_assistant import structures
from minecraft_assistant.cli.base import HelpGroup, json_option
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, Refusal, columns, emit_json, say

GROUP_HELP = """
Work with saved builds: WorldEdit schematics

USAGE
  minecraft-assistant structure <command> [flags]

COMMANDS
  scrub  Write a copy with where and when it was saved removed, for sharing

FLAGS
  -h, --help  Show help for a command

EXAMPLES
  $ minecraft-assistant structure scrub ~/minecraft-worlds/structures/gazebo.schem --output ~/shared
"""

SCRUB_HELP = """
Write a copy with where and when it was saved removed, for sharing

USAGE
  minecraft-assistant structure scrub <schematic> --output <dir> [flags]

FLAGS
  --output <dir>  Write the scrubbed copy into this folder, under the same file name
  --json          Print the result as JSON
  -h, --help      Show help for this command

EXAMPLES
  $ minecraft-assistant structure scrub ~/minecraft-worlds/structures/gazebo.schem --output ~/shared
  $ minecraft-assistant structure scrub ~/minecraft-worlds/structures/gazebo.schem --output ~/shared --json

NOTES
  WorldEdit saves the coordinates a build was copied from and the date, and a
  schematic can also hold an author and a name. The copy has those removed;
  the blocks and everything needed to paste it are kept, but it can no longer
  be pasted back at its original spot with //paste -o. Scrub before sharing;
  keep the original. The values removed are never printed. Reads the Sponge
  format WorldEdit writes (versions 1 to 3); the original is only read.

EXIT CODES
  0 written   2 could not run
"""


@click.group("structure", cls=HelpGroup, help_page=GROUP_HELP)
def group() -> None:
    pass


@group.command("scrub", help_page=SCRUB_HELP)
@click.argument("schematic", metavar="<schematic>", type=click.Path(path_type=Path))
@click.option("--output", "output", required=True, metavar="<dir>", type=click.Path(path_type=Path))
@json_option
def scrub_command(schematic: Path, output: Path, as_json: bool) -> None:
    if not schematic.is_file():
        raise Refusal("No such schematic", [str(schematic)], code=EXIT_CANNOT_RUN)
    try:
        result = structures.scrub(schematic.resolve(), output.resolve())
    except structures.NotAStructure as error:
        raise Refusal("Not a schematic this can scrub", [f"{schematic}: {error}"], code=EXIT_CANNOT_RUN) from error
    except FileExistsError as error:
        raise Refusal(
            "The scrubbed copy already exists",
            [str(error.args[0])],
            condition="Files are never overwritten. Choose another --output folder, or remove that file first.",
            code=EXIT_CANNOT_RUN,
        ) from error
    if as_json:
        emit_json(result.to_json())
        return
    removed = ", ".join(result.removed) if result.removed else "nothing; it was already scrubbed"
    say("Scrubbed copy written", columns([("from", str(result.source)), ("to", str(result.output)), ("removed", removed)]))
