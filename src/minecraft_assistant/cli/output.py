"""Exit codes (ADR-0010) and output streams (ADR-0011).

Data someone asked for goes to stdout. Reports, warnings, and refusals go to
stderr. Commands never exit with a bare number.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from typing import Any

import click

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_CANNOT_RUN = 2
EXIT_WAITING = 3  # a step is waiting for the person; --resume carries on


def block(
    heading: str,
    details: Sequence[str] = (),
    *,
    lead_in: str | None = None,
    commands: Sequence[str] = (),
    condition: str | None = None,
) -> str:
    """Lay out a report or refusal: heading, indented detail, then a remedy.

    A remedy is either a lead-in ending in a colon with the commands indented
    beneath it, or a sentence stating the condition that must change.
    """
    lines = [heading, *(f"  {detail}" if detail else "" for detail in details)]
    if lead_in:
        lines.append(f"{lead_in}:")
        lines += [f"  {command}" for command in commands]
    if condition:
        lines.append(condition)
    return "\n".join(lines)


def columns(rows: Sequence[tuple[str, str]]) -> list[str]:
    """Align ``label value`` rows into detail lines."""
    width = max((len(label) for label, _ in rows), default=0)
    return [f"{label.ljust(width)}  {value}" for label, value in rows]


def say(heading: str, details: Sequence[str] = ()) -> None:
    click.echo(block(heading, details), err=True)


def emit_json(payload: Any) -> None:
    click.echo(json.dumps(payload, indent=2))


class Refusal(Exception):
    """A command could not do what was asked; carries the message and exit code."""

    def __init__(
        self,
        heading: str,
        details: Sequence[str] = (),
        *,
        lead_in: str | None = None,
        commands: Sequence[str] = (),
        condition: str | None = None,
        code: int = EXIT_FAILED,
    ) -> None:
        super().__init__(heading)
        self.message = block(
            heading, details, lead_in=lead_in, commands=commands, condition=condition
        )
        self.code = code
