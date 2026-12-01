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
  scrub   Write a copy with where and when it was saved removed, for sharing
  anchor  Write a copy that pastes from a corner of the build, where you stand

FLAGS
  -h, --help  Show help for a command

EXAMPLES
  $ minecraft-assistant structure scrub ~/minecraft-worlds/structures/gazebo.schem --output ~/shared
  $ minecraft-assistant structure anchor ~/minecraft-worlds/structures/gazebo.schem --output ~/anchored --corner north-west --ground 1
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


ANCHOR_HELP = """
Write a copy that pastes from a corner of the build, where you stand

USAGE
  minecraft-assistant structure anchor <schematic> --output <dir> --ground <layers> [flags]

FLAGS
  --output <dir>      Write the copy into this folder, under the same file name
  --corner <corner>   north-east (default), north-west, south-west, or south-east
  --ground <layers>   How many layers at the bottom are ground, or 0
  --air-above <n>     Add this many layers of air on top, to clear the space above it when pasted
  --json              Print the result as JSON
  -h, --help          Show help for this command

EXAMPLES
  $ minecraft-assistant structure anchor ~/minecraft-worlds/structures/gazebo.schem --output ~/anchored --ground 1
  $ minecraft-assistant structure anchor ~/minecraft-worlds/structures/gazebo.schem --output ~/anchored --ground 1 --air-above 1
  $ minecraft-assistant structure anchor ~/minecraft-worlds/structures/statue.schem --output ~/anchored --corner south-east --ground 0 --json

NOTES
  The anchor is where you stand to paste: what the schematic format calls
  Offset and WorldEdit the clipboard's origin. It is set when you type
  //copy, wherever you happen to stand. This moves it to a corner of the
  build. With ground, you stand on that corner's ground block and the build's
  ground replaces yours; with no ground, you stand at the corner and the build
  sits on the ground you stand on. North is -z, west is -x. The report counts
  how full the bottom layer is: a full one is usually ground. Only WorldEdit's
  current format (Sponge version 3) is anchored. The original is only read.

EXIT CODES
  0 written   2 could not run
"""


@group.command("anchor", help_page=ANCHOR_HELP)
@click.argument("schematic", metavar="<schematic>", type=click.Path(path_type=Path))
@click.option("--output", "output", required=True, metavar="<dir>", type=click.Path(path_type=Path))
@click.option("--corner", default="north-east", type=click.Choice(structures.CORNERS), metavar="<corner>")
@click.option("--ground", "ground", required=True, type=click.IntRange(min=0), metavar="<layers>")
@click.option("--air-above", "air_above", default=0, type=click.IntRange(0, 16), metavar="<n>")
@json_option
def anchor_command(schematic: Path, output: Path, corner: str, ground: int, air_above: int, as_json: bool) -> None:
    if not schematic.is_file():
        raise Refusal("No such schematic", [str(schematic)], code=EXIT_CANNOT_RUN)
    try:
        result = structures.anchor(schematic.resolve(), output.resolve(), corner, ground, air_above)
    except structures.NotAStructure as error:
        raise Refusal("Can't anchor this schematic", [f"{schematic}: {error}"], code=EXIT_CANNOT_RUN) from error
    except FileExistsError as error:
        raise Refusal(
            "The anchored copy already exists",
            [str(error.args[0])],
            condition="Files are never overwritten. Choose another --output folder, or remove that file first.",
            code=EXIT_CANNOT_RUN,
        ) from error
    if as_json:
        emit_json(result.to_json())
        return
    where = f"stand on the {corner} corner block" if ground else f"stand at the {corner} corner"
    layers = f"{ground} ground layer{'s' if ground > 1 else ''}" if ground else "no ground"
    lines = columns([
        ("from", str(result.source)),
        ("to", str(result.output)),
        ("corner", f"{corner}, {layers}"),
        ("bottom", f"{result.filled:,} of {result.of:,} blocks filled"),
        *([("air above", f"{air_above} layer{'s' if air_above > 1 else ''} added")] if air_above else []),
    ])
    if not ground and result.filled == result.of:
        lines.append("warning: the bottom layer is full; if it's ground, use --ground 1 or more")
    say(f"Anchor moved: {where}, then paste", lines)
