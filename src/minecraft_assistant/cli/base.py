"""Click command classes that print hand-written help pages.

Help layouts follow the command-line-interface bundle's style guide. Each
command passes its page as ``help_page``; tests check every page against the
registered commands and flags.
"""

from __future__ import annotations

import difflib
from typing import Any

import click

from minecraft_assistant import settings as settings_file
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, Refusal

CONTEXT_SETTINGS: dict[str, Any] = {"help_option_names": ["-h", "--help"]}


class HelpCommand(click.Command):
    def __init__(self, *args: Any, help_page: str, **kwargs: Any) -> None:
        kwargs.setdefault("context_settings", CONTEXT_SETTINGS)
        super().__init__(*args, **kwargs)
        self.help_page = help_page

    def get_help(self, ctx: click.Context) -> str:
        return self.help_page.strip("\n")


class HelpGroup(click.Group):
    """A command group that prints its help when run bare and suggests near misses."""

    command_class = HelpCommand

    def __init__(self, *args: Any, help_page: str, **kwargs: Any) -> None:
        kwargs.setdefault("context_settings", CONTEXT_SETTINGS)
        kwargs.setdefault("invoke_without_command", True)
        super().__init__(*args, **kwargs)
        self.help_page = help_page

    def get_help(self, ctx: click.Context) -> str:
        return self.help_page.strip("\n")

    def parse_args(self, ctx: click.Context, args: list[str]) -> list[str]:
        ctx.meta[f"bare:{self.name}"] = not args
        return super().parse_args(ctx, args)

    def invoke(self, ctx: click.Context) -> Any:
        if ctx.meta.get(f"bare:{self.name}"):
            click.echo(self.get_help(ctx))
            return None
        return super().invoke(ctx)

    def resolve_command(
        self, ctx: click.Context, args: list[str]
    ) -> tuple[str | None, click.Command | None, list[str]]:
        name = args[0]
        if name not in self.commands and not name.startswith("-"):
            guesses = difflib.get_close_matches(name, self.list_commands(ctx), n=1)
            raise Refusal(
                f"Unknown command {name}",
                [f"did you mean {guesses[0]}"] if guesses else [],
                lead_in="See the commands with",
                commands=[f"{ctx.command_path} --help"],
                code=EXIT_CANNOT_RUN,
            )
        return super().resolve_command(ctx, args)


def worlds_option(function: Any) -> Any:
    return click.option(
        "--worlds",
        "worlds_path",
        metavar="<path>",
        help="Use this worlds repository instead of searching for one",
    )(function)


def json_option(function: Any) -> Any:
    return click.option("--json", "as_json", is_flag=True, help="Print the result as JSON")(
        function
    )


def current_settings() -> settings_file.Settings:
    """The user's settings, or a refusal naming the file and what's wrong with it."""
    try:
        return settings_file.load()
    except settings_file.SettingsInvalid as error:
        raise Refusal(
            "Settings file has problems",
            [str(error.path), *error.problems],
            condition="Fix the file, or move it aside to use the defaults.",
            code=EXIT_CANNOT_RUN,
        ) from error
