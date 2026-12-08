"""``minecraft-assistant driver``: the drivers this computer can use, and whether each works."""

from __future__ import annotations

import os
from importlib.metadata import version as package_version
from pathlib import Path
from typing import Any

import click
from ruamel.yaml import YAML

from minecraft_assistant.cli.base import HelpGroup, current_settings, json_option
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, EXIT_FAILED, Refusal, emit_json, say
from minecraft_assistant.messages import message
from minecraft_assistant.server import drivertest, external
from minecraft_assistant.server.localhost import DriverFailed

BUILT_IN_STEPS = {
    "localhost": ["describe", "placement", "status", "stop", "start", "console", "logs", "read_package",
                  "deploy_package", "snapshot", "restore", "read_world_file"],
    "manual": ["describe", "placement", "read_package"],  # every other step is done by the person
}

GROUP_HELP = """
See the drivers this computer can use to run servers

USAGE
  minecraft-assistant driver <command> [flags]

COMMANDS
  list   List the drivers found, and what each one can do
  check  Check that a driver works, without touching any server
  test   Test that a driver does what it claims, on a throwaway server

FLAGS
  -h, --help  Show help for a command

EXAMPLES
  $ minecraft-assistant driver list
  $ minecraft-assistant driver check docker-ssh

LEARN MORE
  A driver carries out a deploy's steps on one kind of setup. localhost is
  built in; others are programs named minecraft-assistant-driver-<name> on
  the PATH, or named in the settings file under drivers.
"""

LIST_HELP = """
List the drivers found, and what each one can do

USAGE
  minecraft-assistant driver list [flags]

FLAGS
  --json      Print the drivers as JSON
  -h, --help  Show help for this command

EXAMPLES
  $ minecraft-assistant driver list
  $ minecraft-assistant driver list --json

NOTES
  Asks each external driver to describe itself, which changes nothing. A
  driver with an error can't be used until it's fixed.

EXIT CODES
  0 listed
"""

CHECK_HELP = """
Check that a driver works, without touching any server

USAGE
  minecraft-assistant driver check <driver> [flags]

FLAGS
  --json      Print the result as JSON
  -h, --help  Show help for this command

EXAMPLES
  $ minecraft-assistant driver check docker-ssh
  $ minecraft-assistant driver check docker-ssh --json

NOTES
  Runs the driver's describe step, and checks its answer follows the
  protocol: a protocol this version speaks, and each step named once.

EXIT CODES
  0 works   1 has errors   2 could not run
"""


TEST_HELP = """
Test that a driver does what it claims, on a throwaway server

USAGE
  minecraft-assistant driver test <driver> [flags]

FLAGS
  --settings <file>  A YAML file of settings for the throwaway server, such as where the driver may put it
  --json             Print the result as JSON
  -h, --help         Show help for this command

EXAMPLES
  $ minecraft-assistant driver test docker-ssh --settings test-settings.yaml
  $ minecraft-assistant driver test docker-ssh --settings test-settings.yaml --json

NOTES
  Never touches a real server: it creates driver-test-<timestamp>, a vanilla
  server on a new world with 1G of memory and no ports open, runs every step
  the driver claims against it, and stops it. It checks results have the
  right shape, a repeated snapshot isn't taken twice, restoring needs
  confirming, world files are read safely, stopping is safe to repeat, and no
  result holds anything like a secret. It needs the Minecraft EULA accepted
  in the settings file. Afterwards it says what's left behind to remove.

EXIT CODES
  0 passed   1 failed   2 could not run
"""


def built_in(name: str) -> dict[str, Any]:
    return {
        "name": name, "built_in": True, "program": None, "protocol": None,
        "version": package_version("minecraft-assistant"),
        "steps": [{"step": s} for s in BUILT_IN_STEPS[name]], "messages": [],
    }


def entry(name: str, program: Any, machine_settings: dict[str, Any]) -> dict[str, Any]:
    """One external driver, described by itself, given this computer's settings for it."""
    found: dict[str, Any] = {"name": name, "built_in": False, "program": str(program), "protocol": None,
                             "version": None, "steps": [], "messages": []}
    try:
        described = external.External(name, program, "", machine_settings, time_limit=60).describe()
    except (external.BadDriver, DriverFailed) as error:
        found["messages"].append(message("error", str(error)))
        return found
    found.update(protocol=described.protocol, version=described.version,
                 steps=[{"step": s.step, **({"note": s.note} if s.note else {})} for s in described.steps])
    return found


def _machine(config: Any, name: str) -> dict[str, Any]:
    setting = config.drivers.get(name)
    return dict(setting.settings) if setting else {}


def _lines(found: dict[str, Any]) -> list[str]:
    kind = "built in" if found["built_in"] else found["program"]
    steps = ", ".join(s["step"] for s in found["steps"] if s["step"] != "describe")
    lines = [f"{found['name']}  {kind}" + (f"  version {found['version']}" if found["version"] else "")]
    if steps:
        lines.append(f"  steps: {steps}")
    lines += [f"  {m['level']}: {m['text']}" for m in found["messages"]]
    return lines


@click.group("driver", cls=HelpGroup, help_page=GROUP_HELP)
def group() -> None:
    pass


@group.command("list", help_page=LIST_HELP)
@json_option
def list_command(as_json: bool) -> None:
    config = current_settings()
    drivers = [built_in(name) for name in BUILT_IN_STEPS]
    drivers += [entry(name, program, _machine(config, name))
                for name, program in external.installed(os.environ, config.drivers).items()]
    if as_json:
        emit_json({"drivers": drivers})
        return
    say("Drivers", [line for found in drivers for line in _lines(found)])


@group.command("check", help_page=CHECK_HELP)
@click.argument("name", metavar="<driver>")
@json_option
@click.pass_context
def check_command(ctx: click.Context, name: str, as_json: bool) -> None:
    if name in BUILT_IN_STEPS:
        found = built_in(name)
    else:
        config = current_settings()
        try:
            program = external.find(name, config.drivers, os.environ)
        except external.DriverNotFound as error:
            raise Refusal("No such driver", [str(error)], code=EXIT_CANNOT_RUN) from error
        found = entry(name, program, _machine(config, name))
    failed = any(m["level"] == "error" for m in found["messages"])
    if as_json:
        emit_json(found)
    else:
        say(f"The {name} driver has problems" if failed else f"The {name} driver works", _lines(found))
    if failed:
        ctx.exit(EXIT_FAILED)


@group.command("test", help_page=TEST_HELP)
@click.argument("name", metavar="<driver>")
@click.option("--settings", "settings_file", type=click.Path(exists=True, dir_okay=False, path_type=Path), metavar="<file>")
@json_option
@click.pass_context
def test_command(ctx: click.Context, name: str, settings_file: Path | None, as_json: bool) -> None:
    config = current_settings()
    if name in BUILT_IN_STEPS:
        raise Refusal("Built-in drivers are tested with Minecraft Assistant itself", [name], code=EXIT_CANNOT_RUN)
    if config.minecraft_eula != "accepted":
        raise Refusal(
            "The Minecraft EULA isn't accepted", ["the test runs a Minecraft server"],
            condition="Accept it (https://aka.ms/MinecraftEULA) with minecraft_eula: accepted in the settings file.",
            code=EXIT_CANNOT_RUN,
        )
    try:
        program = external.find(name, config.drivers, os.environ)
    except external.DriverNotFound as error:
        raise Refusal("No such driver", [str(error)], code=EXIT_CANNOT_RUN) from error
    server_settings: dict[str, Any] = {}
    if settings_file is not None:
        loaded = YAML(typ="safe").load(settings_file.read_text(encoding="utf-8")) or {}
        if not isinstance(loaded, dict):
            raise Refusal("Those aren't settings", [f"{settings_file} must hold a mapping of settings"], code=EXIT_CANNOT_RUN)
        server_settings = loaded
    record = drivertest.run(name, program, _machine(config, name), server_settings)
    if as_json:
        emit_json(record)
    else:
        lines = [f"{c['name']}: {c['result']}" + (f" ({c['detail']})" if c.get("detail") else "") for c in record["checks"]]
        lines += [f"{m['level']}: {m['text']}" for m in record["messages"]]
        if record["left_behind"]:
            left = record["left_behind"]
            lines.append(f"Left behind, stopped, to remove: {left['compose_project_name']}, world at {left['world_path']}")
        say(f"The {name} driver {'passed' if record['result'] == 'passed' else 'failed'} its tests", lines)
    if record["result"] != "passed":
        ctx.exit(EXIT_FAILED)
