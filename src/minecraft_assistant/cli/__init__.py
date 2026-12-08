"""The ``minecraft-assistant`` command line.

Every exit goes through ``main``: parser errors are translated here and never
reach command code, and refusals carry their own exit code.
"""

from __future__ import annotations

import sys
from collections.abc import Sequence
from importlib.metadata import version

import click

from minecraft_assistant.cli import config, driver, server, structure, world, worlds
from minecraft_assistant.cli.base import HelpGroup
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, EXIT_OK, Refusal, block

ROOT_HELP = """
A knowledge base, management toolkit, and set of Agent Skills for managing Minecraft environments

USAGE
  minecraft-assistant <command> <subcommand> [flags]

CORE COMMANDS
  world       Inspect Minecraft worlds without changing them
  worlds      Work with the worlds repository that holds your Minecraft content
  structure   Work with saved builds: scrub them before sharing
  server      Work with servers: their blueprints and mods
  driver      See the drivers this computer can use to run servers
  config      Show your settings and where each one comes from

FLAGS
  -h, --help  Show help for a command
  --version   Show the minecraft-assistant version

EXAMPLES
  $ minecraft-assistant world inspect ~/worlds/family-survival
  $ minecraft-assistant worlds check --worlds ~/minecraft-worlds

LEARN MORE
  Read about a command with:
    minecraft-assistant <command> --help
"""


@click.group("minecraft-assistant", cls=HelpGroup, help_page=ROOT_HELP)
@click.version_option(
    version("minecraft-assistant"), "--version", message="minecraft-assistant %(version)s"
)
def cli() -> None:
    pass


cli.add_command(world.group)
cli.add_command(worlds.group)
cli.add_command(structure.group)
cli.add_command(server.group)
cli.add_command(driver.group)
cli.add_command(config.group)


def run(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return its exit code."""
    try:
        result = cli.main(
            args=list(argv) if argv is not None else None,
            prog_name="minecraft-assistant",
            standalone_mode=False,
        )
    except Refusal as refusal:
        click.echo(refusal.message, err=True)
        return refusal.code
    except click.NoSuchOption as error:
        details = [f"did you mean {error.possibilities[0]}"] if error.possibilities else []
        click.echo(
            block(
                f"Unknown flag {error.option_name}",
                details,
                lead_in="See the flags with",
                commands=[f"{_command_path(error)} --help"],
            ),
            err=True,
        )
        return EXIT_CANNOT_RUN
    except click.UsageError as error:
        click.echo(
            block(
                error.format_message().rstrip("."),
                lead_in="See the usage with",
                commands=[f"{_command_path(error)} --help"],
            ),
            err=True,
        )
        return EXIT_CANNOT_RUN
    except click.exceptions.Exit as exit_:
        return exit_.exit_code
    except click.Abort:
        click.echo("Interrupted", err=True)
        return EXIT_CANNOT_RUN
    return result if isinstance(result, int) else EXIT_OK


def main() -> None:
    sys.exit(run())


def _command_path(error: click.UsageError) -> str:
    return error.ctx.command_path if error.ctx else "minecraft-assistant"
