"""``minecraft-assistant server``: servers in the worlds repository."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import click

from minecraft_assistant import modrinth, tools
from minecraft_assistant.cli.base import HelpGroup, json_option, worlds_option
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, EXIT_FAILED, Refusal, columns, emit_json, say
from minecraft_assistant.cli.worlds import locate_or_refuse
from minecraft_assistant.server import blueprint, mods
from minecraft_assistant.server.create import InvalidServerRequest, ServerExists, create
from minecraft_assistant.server.pack import Packwiz, PackwizFailed

GROUP_HELP = """
Work with servers: their blueprints and mods

USAGE
  minecraft-assistant server <command> [flags]

COMMANDS
  create      Create a server's blueprint, and an empty pack for a modded server
  add-mod     Add a mod and the mods it needs to a server's pack
  remove-mod  Remove a mod from a server's pack

FLAGS
  -h, --help  Show help for a command

EXAMPLES
  $ minecraft-assistant server create family-survival --world family-survival --minecraft 1.21.1 --mod-loader fabric --memory 3G
  $ minecraft-assistant server add-mod family-survival modmenu

LEARN MORE
  Nothing runs until a server is deployed. Servers live in the worlds
  repository, under servers/<id>/; worlds check validates them.
"""

CREATE_HELP = """
Create a server's blueprint, and an empty pack for a modded server

USAGE
  minecraft-assistant server create <id> --world <world-id> --minecraft <version> --memory <size> [flags]

FLAGS
  --world <world-id>             The world profile it plays
  --minecraft <version>          The exact Minecraft version, such as 1.21.1
  --memory <size>                Memory the server counts on, such as 3G or 1536M
  --mod-loader <loader>          fabric or neoforge; leave out for a vanilla server
  --mod-loader-version <version> Pin this mod loader build; the newest is used otherwise
  --worlds <path>                Use this worlds repository
  --json                         Print the result as JSON
  -h, --help                     Show help for this command

EXAMPLES
  $ minecraft-assistant server create family-survival --world family-survival --minecraft 1.21.1 --memory 3G
  $ minecraft-assistant server create family-survival --world family-survival --minecraft 1.21.1 --mod-loader neoforge --memory 4G --json

NOTES
  Writes servers/<id>/blueprint.yaml, and for a modded server an empty
  packwiz pack in servers/<id>/pack/. The server listens on port 25565; edit
  the blueprint to change that, or to add settings. Nothing runs until the
  server is deployed. packwiz is built the first time a pack is made, which
  takes about a minute and needs Docker.

EXIT CODES
  0 created   2 could not run
"""

ADD_MOD_HELP = """
Add a mod and the mods it needs to a server's pack

USAGE
  minecraft-assistant server add-mod <id> <project> [flags]

FLAGS
  --side <side>           both, server, or client; decided from Modrinth otherwise
  --update-dependencies   Allow updating a mod already in the pack that this mod needs newer
  --worlds <path>         Use this worlds repository
  --json                  Print the result as JSON
  -h, --help              Show help for this command

EXAMPLES
  $ minecraft-assistant server add-mod family-survival modmenu
  $ minecraft-assistant server add-mod family-survival chunky --side server --json

NOTES
  <project> is the mod's Modrinth name or id. The newest release for the
  server's exact Minecraft version and mod loader is added, with every mod it
  requires. A mod already in the pack is left as it is, and the report says
  whether a newer one exists. A mod Modrinth lists as incompatible with one in
  the pack is refused. Sides default to both unless Modrinth says a side
  can't run it. The pack changes; the server doesn't until it's deployed.

EXIT CODES
  0 added or already present   2 could not run
"""

REMOVE_MOD_HELP = """
Remove a mod from a server's pack

USAGE
  minecraft-assistant server remove-mod <id> <project> [flags]

FLAGS
  --worlds <path>  Use this worlds repository
  --json           Print the result as JSON
  -h, --help       Show help for this command

EXAMPLES
  $ minecraft-assistant server remove-mod family-survival modmenu
  $ minecraft-assistant server remove-mod family-survival modmenu --json

NOTES
  A mod another mod still needs isn't removed. Mods it needed stay in the
  pack. The pack changes; the server doesn't until it's deployed.

EXIT CODES
  0 removed   1 still needed by another mod   2 could not run
"""


@click.group("server", cls=HelpGroup, help_page=GROUP_HELP)
def group() -> None:
    pass


@contextmanager
def _outside_refusals() -> Iterator[None]:
    """Turn failures of Modrinth and packwiz into refusals that say what happened."""
    try:
        yield
    except modrinth.ModrinthUnavailable as error:
        raise Refusal("Can't reach Modrinth", [str(error)], code=EXIT_CANNOT_RUN) from error
    except (tools.ToolBuildFailed, PackwizFailed) as error:
        raise Refusal("packwiz failed", [str(error)], code=EXIT_CANNOT_RUN) from error


def _server(ctx: click.Context, worlds_path: str | None, server_id: str) -> tuple[Path, blueprint.Blueprint]:
    repo = locate_or_refuse(ctx, worlds_path).path
    try:
        return blueprint.find(repo, server_id)
    except blueprint.ServerNotFound as error:
        raise Refusal(
            "No such server", [f"no blueprint in {repo / blueprint.SERVERS} has the id {server_id}"],
            code=EXIT_CANNOT_RUN,
        ) from error
    except blueprint.InvalidBlueprint as error:
        raise Refusal(
            "The server's blueprint has problems", [str(error.args[0])],
            lead_in="See them with", commands=["minecraft-assistant worlds check"], code=EXIT_CANNOT_RUN,
        ) from error


def _pack(ctx: click.Context, folder: Path, found: blueprint.Blueprint) -> Packwiz:
    if found.pack is None:
        raise Refusal(
            "A vanilla server has no mods",
            [f"{found.id} has no mod loader or pack"],
            condition="Mods need a mod loader. Create a modded server with --mod-loader.",
            code=EXIT_CANNOT_RUN,
        )
    return Packwiz(folder / found.pack)


@group.command("create", help_page=CREATE_HELP)
@click.argument("server_id", metavar="<id>")
@click.option("--world", "world", required=True, metavar="<world-id>")
@click.option("--minecraft", "minecraft", required=True, metavar="<version>")
@click.option("--memory", "memory", required=True, metavar="<size>")
@click.option("--mod-loader", "mod_loader", type=click.Choice(["fabric", "neoforge"]), metavar="<loader>")
@click.option("--mod-loader-version", "mod_loader_version", metavar="<version>")
@worlds_option
@json_option
@click.pass_context
def create_command(
    ctx: click.Context, server_id: str, world: str, minecraft: str, memory: str,
    mod_loader: str | None, mod_loader_version: str | None, worlds_path: str | None, as_json: bool,
) -> None:
    repo = locate_or_refuse(ctx, worlds_path).path
    try:
        with _outside_refusals():
            made = create(repo, server_id, world, minecraft, memory, mod_loader, mod_loader_version)
    except InvalidServerRequest as error:
        raise Refusal("Can't create that server", [str(error)], code=EXIT_CANNOT_RUN) from error
    except ServerExists as error:
        raise Refusal(
            "That server already exists", [str(error.args[0])],
            condition="Servers are never overwritten. Choose another id.", code=EXIT_CANNOT_RUN,
        ) from error
    if as_json:
        emit_json({"server": made.server, "folder": str(made.folder), "written": made.written})
        return
    say(
        f"Server {made.server} created",
        columns([("folder", str(made.folder)), ("written", ", ".join(made.written))])
        + ["Nothing is running yet; deploying it starts it."],
    )


@group.command("add-mod", help_page=ADD_MOD_HELP)
@click.argument("server_id", metavar="<id>")
@click.argument("project", metavar="<project>")
@click.option("--side", "side", type=click.Choice(mods.SIDES), metavar="<side>")
@click.option("--update-dependencies", "update_dependencies", is_flag=True)
@worlds_option
@json_option
@click.pass_context
def add_mod_command(
    ctx: click.Context, server_id: str, project: str, side: str | None,
    update_dependencies: bool, worlds_path: str | None, as_json: bool,
) -> None:
    folder, found = _server(ctx, worlds_path, server_id)
    packwiz = _pack(ctx, folder, found)
    try:
        with _outside_refusals():
            result = mods.add_mod(found, packwiz, project, side, update_dependencies)
    except modrinth.ProjectNotFound as error:
        raise Refusal("No such mod on Modrinth", [project], code=EXIT_CANNOT_RUN) from error
    except modrinth.NoCompatibleVersion as error:
        raise Refusal("No build of that mod for this server", [str(error)], code=EXIT_CANNOT_RUN) from error
    except mods.Incompatible as error:
        raise Refusal(
            "Mods that can't be used together",
            [f"{error.mod} can't be used with {error.other}, says Modrinth"],
            code=EXIT_CANNOT_RUN,
        ) from error
    except mods.DependencyNeedsUpdate as error:
        raise Refusal(
            "A mod already in the pack would need updating",
            [str(error), "updating a mod can change what's built with it"],
            lead_in="To update it as well, run",
            commands=[f"{ctx.command_path} {server_id} {project} --update-dependencies"],
            code=EXIT_CANNOT_RUN,
        ) from error
    if as_json:
        emit_json({"server": found.id, "added": result.added, "already_present": result.already_present})
        return
    lines = [f"added {m['name']} {m['version']} ({m['side']}, {m['reason']})" for m in result.added]
    for m in result.already_present:
        newer = f"; {m['newer_available']} is available" if m["newer_available"] else ""
        lines.append(f"already in the pack: {m['name']} {m['version']}{newer}")
    title = "Mods added" if result.added else "Nothing to add"
    say(title, lines + ["The server changes when it's deployed."])


@group.command("remove-mod", help_page=REMOVE_MOD_HELP)
@click.argument("server_id", metavar="<id>")
@click.argument("project", metavar="<project>")
@worlds_option
@json_option
@click.pass_context
def remove_mod_command(ctx: click.Context, server_id: str, project: str, worlds_path: str | None, as_json: bool) -> None:
    folder, found = _server(ctx, worlds_path, server_id)
    packwiz = _pack(ctx, folder, found)
    try:
        with _outside_refusals():
            removed = mods.remove_mod(found, packwiz, project)
    except (mods.ModNotInPack, modrinth.ProjectNotFound) as error:
        raise Refusal("That mod isn't in the pack", [project], code=EXIT_CANNOT_RUN) from error
    except mods.StillNeeded as error:
        if as_json:
            emit_json({"server": found.id, "removed": [], "still_needed_by": error.needed_by})
        else:
            say("Not removed: other mods need it", [f"{error.mod} is needed by {', '.join(error.needed_by)}"])
        ctx.exit(EXIT_FAILED)
    if as_json:
        emit_json({"server": found.id, "removed": [removed], "still_needed_by": []})
        return
    say("Mod removed", [f"removed {removed['name']} {removed['version']}", "The server changes when it's deployed."])
