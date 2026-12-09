"""``minecraft-assistant server``: servers in the worlds repository."""

from __future__ import annotations

import os
import re
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import click

from minecraft_assistant import modrinth, tools
from minecraft_assistant.cli.base import HelpGroup, current_settings, json_option, worlds_option
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, EXIT_FAILED, EXIT_WAITING, Refusal, columns, emit_json, say
from minecraft_assistant.cli.worlds import locate_or_refuse
from minecraft_assistant.server import blueprint, client, deploy, importing, mods, packshare, revisions, testrun
from minecraft_assistant.messages import line as message_line
from minecraft_assistant.server.localhost import DriverFailed
from minecraft_assistant.server.create import InvalidServerRequest, ServerExists, create
from minecraft_assistant.server.pack import Packwiz, PackwizFailed, installed
from minecraft_assistant.world import records
from minecraft_assistant.world.loadtest import UnsupportedVersion

GROUP_HELP = """
Work with servers: their blueprints and mods

USAGE
  minecraft-assistant server <command> [flags]

COMMANDS
  create         Create a server's blueprint, and an empty pack for a modded server
  import         Bring an existing server's folder in: its blueprint, pack and world
  find-mod       Find mods for a server, the ones popular modpacks use first
  add-mod        Add a mod and the mods it needs to a server's pack
  update-mod     Update a mod in a server's pack to a newer (or chosen) release
  remove-mod     Remove a mod from a server's pack
  upgrade        Move a server and every mod to a newer Minecraft version
  plan           Show what deploying a server would do, changing nothing
  test-run       Try the changes on a disposable copy of the world first
  deploy         Deploy a server: snapshot, stop, revision, package, start, check
  rollback       Go back to an earlier revision, and optionally its world
  history        Show a server's deploys, oldest first
  export-client  Make the players' side: a Prism instance and a client pack

FLAGS
  -h, --help  Show help for a command

EXAMPLES
  $ minecraft-assistant server create family-survival --world family-survival --minecraft 1.21.1 --mod-loader fabric --memory 3G
  $ minecraft-assistant server add-mod family-survival modmenu
  $ minecraft-assistant server deploy family-survival --driver localhost
  $ minecraft-assistant server export-client family-survival --output ~/Desktop/family-survival --address example.com

LEARN MORE
  Nothing runs until a server is deployed. Servers live in the worlds
  repository, under servers/<id>/; worlds check validates them.
"""

CREATE_HELP = """
Create a server's blueprint, and an empty pack for a modded server

USAGE
  minecraft-assistant server create <server> --world <world> --minecraft <version> --memory <size> [flags]

FLAGS
  --world <world>                The world profile it plays
  --minecraft <version>          The exact Minecraft version, such as 1.21.1
  --memory <size>                Memory the server counts on, such as 3G or 1536M
  --mod-loader <loader>          fabric or neoforge; leave out for a vanilla server
  --mod-loader-version <version> Pin this mod loader build; the newest is used otherwise
  --new-world                    Start a new world, recorded as <world>, made on the first deploy
  --seed <seed>                  The new world's seed; random otherwise
  --worlds <path>                Use this worlds repository
  --json                         Print the result as JSON
  -h, --help                     Show help for this command

EXAMPLES
  $ minecraft-assistant server create family-survival --world family-survival --minecraft 1.21.1 --memory 3G
  $ minecraft-assistant server create family-survival --world family-survival --minecraft 1.21.1 --mod-loader neoforge --memory 4G --json
  $ minecraft-assistant server create creative-build --world creative-build --new-world --seed 8675309 --minecraft 1.21.1 --memory 2G

NOTES
  Writes servers/<id>/blueprint.yaml, and for a modded server an empty
  packwiz pack in servers/<id>/pack/. The server listens on port 25565; edit
  the blueprint to change that, or to add settings. With --new-world, it
  also records the world's profile, pointing at an empty folder in storage;
  the server makes a normal world there on its first start, with a random
  seed unless --seed is given. Nothing runs until the server is deployed. packwiz is built the first time a pack is made, which
  takes about a minute and needs Docker.

EXIT CODES
  0 created   2 could not run
"""

ADD_MOD_HELP = """
Add a mod and the mods it needs to a server's pack

USAGE
  minecraft-assistant server add-mod <server> <mod> [flags]

FLAGS
  --version <version>     Add this build instead of the newest release, even a beta
  --url <url>             Add the mod from this direct download link, for mods not on Modrinth
  --side <side>           both, server, or client; decided from Modrinth otherwise
  --update-dependencies   Allow updating a mod already in the pack that this mod needs newer
  --worlds <path>         Use this worlds repository
  --json                  Print the result as JSON
  -h, --help              Show help for this command

EXAMPLES
  $ minecraft-assistant server add-mod family-survival modmenu
  $ minecraft-assistant server add-mod family-survival chunky --side server --json
  $ minecraft-assistant server add-mod family-survival chunky --version 1.4.23
  $ minecraft-assistant server add-mod family-survival custom-tweaks --url https://example.com/custom-tweaks-1.0.jar

NOTES
  <mod> is the mod's slug on its provider, such as sodium, or its id. The
  newest release for the server's exact Minecraft version and mod loader is
  added, with every mod it requires. A mod already in the pack is left as it
  is, and the report says whether a newer one exists. A mod Modrinth lists
  as incompatible with one in the pack is refused. Sides default to both
  unless Modrinth says a side can't run it, and a mod that another requires
  goes wherever that one goes. The pack changes; the server doesn't until
  it's deployed.

  With --url, <mod> is its name in the pack. The file is checked to be a
  mod for this server's loader and pinned by its hash. If the same file is
  on Modrinth, it's added from there instead. Otherwise nothing adds what
  it requires and nothing can update it: a test run checks the jars.

EXIT CODES
  0 added or already present   2 could not run
"""

UPDATE_MOD_HELP = """
Update a mod in a server's pack to a newer (or chosen) release

USAGE
  minecraft-assistant server update-mod <server> <mod> [flags]

FLAGS
  --version <version>      Use this release instead of the newest, even an older one
  --update-dependencies    Also update mods in the pack that the new release needs newer
  --worlds <path>          Use this worlds repository
  --json                   Print the result as JSON
  -h, --help               Show help for this command

EXAMPLES
  $ minecraft-assistant server update-mod family-survival create-fabric
  $ minecraft-assistant server update-mod family-survival create-fabric --version 6.0.4 --json

NOTES
  <mod> is the mod's key in the pack, such as sodium. Takes the newest
  release, by date, for the server's exact Minecraft version and mod loader,
  keeping the mod's side. Mods the new release needs that aren't in the pack
  are added. Updating a mod can change what's been built with it: deploying
  snapshots the world first, and server rollback is the way back. Nothing
  changes on the server until it's deployed.

EXIT CODES
  0 updated or already up to date   2 could not run
"""

UPGRADE_HELP = """
Move a server and every mod to a newer Minecraft version

USAGE
  minecraft-assistant server upgrade <server> --minecraft <version> [flags]

FLAGS
  --minecraft <version>           The Minecraft version to move to; never an older one
  --mod-loader-version <version>  Use this mod loader build; the newest for the version otherwise
  --dry-run                       Work out the upgrade without changing anything
  --worlds <path>                 Use this worlds repository
  --json                          Print the result as JSON
  -h, --help                      Show help for this command

EXAMPLES
  $ minecraft-assistant server upgrade family-survival --minecraft 1.21.4 --dry-run
  $ minecraft-assistant server upgrade family-survival --minecraft 1.21.4 --json

NOTES
  Sets the blueprint's Minecraft version and mod loader build, and moves
  every mod to its newest release for the new version, keeping each mod's
  side and adding new dependencies. A mod with no build for the new
  version stops the upgrade, and nothing is changed: remove it, replace it,
  or wait for one. Nothing changes on the server until it's deployed. Once
  deployed, the world can't be opened in the old version again; server
  rollback --world restore is the way back.

EXIT CODES
  0 upgraded (or worked out, with --dry-run)   1 a mod has no build: nothing changed   2 could not run
"""

REMOVE_MOD_HELP = """
Remove a mod from a server's pack

USAGE
  minecraft-assistant server remove-mod <server> <mod> [flags]

FLAGS
  --worlds <path>  Use this worlds repository
  --json           Print the result as JSON
  -h, --help       Show help for this command

EXAMPLES
  $ minecraft-assistant server remove-mod family-survival modmenu
  $ minecraft-assistant server remove-mod family-survival modmenu --json

NOTES
  <mod> is the mod's key in the pack, such as sodium. A mod another mod
  still needs isn't removed. Mods it needed stay in the pack. The pack
  changes; the server doesn't until it's deployed.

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


def _world_in_use(error: blueprint.WorldInUse, command: str) -> Refusal:
    """Refuse a second server on a world, and say how to give it its own copy."""
    new = f"{error.world}-copy"
    return Refusal(
        "That world is already played by another server",
        [f"{error.world} is the world of {', '.join(error.servers)}",
         "two servers on one world save over each other's changes"],
        lead_in="For a second server, give it its own copy of the world, then use that",
        commands=[
            f"minecraft-assistant world copy <the world's folder> --output <storage>/{new}",
            f"minecraft-assistant world add <storage>/{new} --id {new}",
            f"{command} --world {new}",
        ],
        condition=f"If this server is to replace {', '.join(error.servers)}, that isn't supported yet.",
        code=EXIT_CANNOT_RUN,
    )


@group.command("create", help_page=CREATE_HELP)
@click.argument("server_id", metavar="<server>")
@click.option("--world", "world", required=True, metavar="<world>")
@click.option("--minecraft", "minecraft", required=True, metavar="<version>")
@click.option("--memory", "memory", required=True, metavar="<size>")
@click.option("--mod-loader", "mod_loader", type=click.Choice(["fabric", "neoforge"]), metavar="<loader>")
@click.option("--mod-loader-version", "mod_loader_version", metavar="<version>")
@click.option("--new-world", "new_world", is_flag=True)
@click.option("--seed", "seed", metavar="<seed>")
@worlds_option
@json_option
@click.pass_context
def create_command(
    ctx: click.Context, server_id: str, world: str, minecraft: str, memory: str,
    mod_loader: str | None, mod_loader_version: str | None, new_world: bool, seed: str | None,
    worlds_path: str | None, as_json: bool,
) -> None:
    repo = locate_or_refuse(ctx, worlds_path).path
    storage = records.storage_root(None, os.environ, current_settings().storage)
    try:
        with _outside_refusals():
            made = create(
                repo, server_id, world, minecraft, memory, mod_loader, mod_loader_version,
                new_world=new_world, seed=seed, storage=storage,
            )
    except InvalidServerRequest as error:
        raise Refusal("Can't create that server", [str(error)], code=EXIT_CANNOT_RUN) from error
    except blueprint.WorldInUse as error:
        raise _world_in_use(error, f"minecraft-assistant server create {server_id} <same flags>") from error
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
        + ([f"The world {world} is made on the first deploy: a normal world, "
            + (f"with seed {seed}." if seed is not None else "with a random seed.")] if new_world else [])
        + ["Nothing is running yet; deploying it starts it."],
    )


IMPORT_HELP = """
Bring an existing server's folder in: its blueprint, pack and world

USAGE
  minecraft-assistant server import <server> --from <folder> [flags]

FLAGS
  --from <folder>   The folder the server runs in, holding server.properties
  --world <world>   Use this world profile instead of recording the server's world
  --memory <size>   Memory the server counts on, such as 4G, when the folder doesn't say
  --dry-run         Show what would be imported, writing nothing
  --worlds <path>   Use this worlds repository
  --json            Print the result as JSON
  -h, --help        Show help for this command

EXAMPLES
  $ minecraft-assistant server import family-survival --from ~/old-server --dry-run
  $ minecraft-assistant server import family-survival --from ~/old-server --memory 4G
  $ minecraft-assistant server import family-survival --from ~/old-server --world family-survival --json

NOTES
  The folder is only read. Versions come from the server's log; each jar in
  mods/ is matched to its exact Modrinth release by its checksum, and jars
  Modrinth doesn't know are listed, never added. Settings that differ from
  Minecraft's defaults go in the blueprint, and config/ is copied beside it.
  The world is recorded where it is, so it must be under the storage root.
  Nothing on the server changes until it's deployed: stop the old server
  first, since both would use the same world.

EXIT CODES
  0 imported   2 could not run
"""


@group.command("import", help_page=IMPORT_HELP)
@click.argument("server_id", metavar="<server>")
@click.option("--from", "source", required=True, type=click.Path(path_type=Path), metavar="<folder>")
@click.option("--world", "world", metavar="<world>")
@click.option("--memory", "memory", metavar="<size>")
@click.option("--dry-run", "dry_run", is_flag=True)
@worlds_option
@json_option
@click.pass_context
def import_command(
    ctx: click.Context, server_id: str, source: Path, world: str | None, memory: str | None, dry_run: bool,
    worlds_path: str | None, as_json: bool,
) -> None:
    repo = locate_or_refuse(ctx, worlds_path).path
    storage = records.storage_root(None, os.environ, current_settings().storage)
    try:
        with _outside_refusals():
            done = importing.import_server(repo, server_id, source, storage, world, memory, dry_run)
    except importing.CantImport as error:
        raise Refusal(
            error.title, error.details, condition=error.condition, lead_in=error.lead_in, commands=error.commands,
            code=EXIT_CANNOT_RUN,
        ) from error
    except blueprint.WorldInUse as error:
        raise _world_in_use(error, f"minecraft-assistant server import {server_id} --from {source}") from error
    if as_json:
        emit_json(done.data())
        return
    loader = f"{done.mod_loader[0]} {done.mod_loader[1]}" if done.mod_loader else "none (vanilla)"
    lines = columns([
        ("from", str(done.imported_from)), ("minecraft", done.minecraft), ("mod loader", loader),
        ("world", f"{done.world_id} ({done.world_path})"),
        ("settings", ", ".join(f"{k}={v}" for k, v in done.settings.items()) or "all at Minecraft's defaults"),
    ])
    lines += [_mod_line(m) for m in done.mods]
    lines += [f"not on Modrinth, not imported: {j['file']}" + (f" ({j['mod_id']})" if j["mod_id"] else "")
              for j in done.unknown_jars]
    if done.unknown_jars:
        name = re.sub(r"[^a-z0-9]+", "-", (done.unknown_jars[0]["mod_id"] or "<mod>").lower()).strip("-")
        lines.append("Add each from its download link after importing, such as:")
        lines.append(f"  minecraft-assistant server add-mod {done.server} {name} --url <its download link>")
    lines += [message_line(m) for m in done.messages]
    if dry_run:
        say(f"Would import {done.server}", lines + ["Nothing was written."])
    else:
        say(f"Imported {done.server}", lines + [
            "Nothing on the server changed. Stop the old server, then deploy with:",
            f"  minecraft-assistant server deploy {done.server}",
        ])


FIND_MOD_HELP = """
Find mods for a server, the ones popular modpacks use first

USAGE
  minecraft-assistant server find-mod <server> <what> [flags]

FLAGS
  --limit <n>       How many mods to show (default 10)
  --refresh         Count the modpacks again now, instead of using this week's count
  --worlds <path>   Use this worlds repository
  --json            Print the result as JSON
  -h, --help        Show help for this command

EXAMPLES
  $ minecraft-assistant server find-mod family-survival minimap
  $ minecraft-assistant server find-mod family-survival "recipe viewer" --limit 5
  $ minecraft-assistant server find-mod family-survival performance --json

NOTES
  Searches Modrinth for mods with a build for the server's exact Minecraft
  version and mod loader. Each is shown with the share of the 50 most
  downloaded Modrinth modpacks for that version and loader that include it;
  a community pick is in at least 20% of them, and isn't a library. Nothing
  is curated: the count is evidence, redone after a week. Counting takes a
  minute or two. Add a mod with server add-mod.

EXIT CODES
  0 shown   2 could not run
"""


@group.command("find-mod", help_page=FIND_MOD_HELP)
@click.argument("server_id", metavar="<server>")
@click.argument("query", metavar="<what>")
@click.option("--limit", "limit", default=10, type=click.IntRange(min=1, max=30), metavar="<n>")
@click.option("--refresh", "refresh", is_flag=True)
@worlds_option
@json_option
@click.pass_context
def find_mod_command(
    ctx: click.Context, server_id: str, query: str, limit: int, refresh: bool, worlds_path: str | None, as_json: bool,
) -> None:
    folder, found = _server(ctx, worlds_path, server_id)
    loader = found.minecraft.mod_loader
    if loader is None or found.pack is None:
        raise Refusal(
            "A vanilla server takes no mods", [f"{server_id} has no mod loader"], code=EXIT_CANNOT_RUN,
        )
    in_pack = {m.provider_project_id for m in installed(folder / found.pack) if m.provider_project_id}
    if refresh or packshare.cached(found.minecraft.version, loader.type) is None:
        click.echo(f"Counting the mods in the {packshare.PACKS} most-downloaded {found.minecraft.version} {loader.type} "
                   "modpacks on Modrinth (once a week; a minute or two)", err=True)
    with _outside_refusals():
        result = packshare.find(found.minecraft.version, loader.type, query, in_pack, limit, refresh)
    counted = result.evidence
    if as_json:
        emit_json({
            "server": server_id, "query": query, "minecraft": result.minecraft, "mod_loader": result.mod_loader,
            "evidence": {"packs": len(counted.packs), "counted_at": counted.counted_at},
            "results": result.results, "messages": result.messages,
        })
        return
    loader_name = {"fabric": "Fabric", "neoforge": "NeoForge"}.get(loader.type, loader.type)
    rows = []
    for r in result.results:
        marks = [m for m, on in (("community pick", r["community_pick"]), ("in the pack", r["in_pack"]), ("library", r["library"])) if on]
        share = f"in {r['pack_share']:.0%} of the packs counted" if r["pack_share"] else "in none of the packs counted"
        needs = f", needs {', '.join(r['needs'])} (not in your pack)" if r["needs"] else ""
        rows.append((r["key"], f"{r['name']}: {share}, {_downloads(r['downloads'])} downloads, "
                     f"{r['side']}" + (f" ({', '.join(marks)})" if marks else "") + needs))
    lines = columns(rows) + [message_line(m) for m in result.messages]
    lines.append(f"Looked at: Modrinth only, and the {len(counted.packs)} most-downloaded {result.minecraft} {loader_name} "
                 f"modpacks there, counted {counted.counted_at[:10]}. Good mods can be missing from both.")
    if result.results:
        pick = next((r for r in result.results if r["community_pick"]), None)
        lines += ["Add one by the name on the left:",
                  f"  minecraft-assistant server add-mod {server_id} {pick['key'] if pick else '<mod>'}"]
    say(f'Mods found for "{query}" (Minecraft {result.minecraft}, {loader_name})', lines)


def _downloads(n: int) -> str:
    for size, unit in ((1_000_000_000, "B"), (1_000_000, "M"), (1_000, "K")):
        if n >= size:
            return f"{n / size:.1f}".rstrip("0").rstrip(".") + unit
    return str(n)


def _add_url_mod(
    found: blueprint.Blueprint, packwiz: Packwiz, mod: str, url: str, side: str | None, version: str | None, as_json: bool,
) -> None:
    if version is not None:
        raise Refusal("--url and --version can't be used together", ["the link names the file"], code=EXIT_CANNOT_RUN)
    if not re.fullmatch(r"https?://\S+", url):
        raise Refusal("That isn't a download link", [url], condition="Give an http or https link to the jar.",
                      code=EXIT_CANNOT_RUN)
    if not re.fullmatch(records.ID_PATTERN, mod):
        raise Refusal("That isn't a name for the pack", [mod], condition="Use lowercase words joined by hyphens.",
                      code=EXIT_CANNOT_RUN)
    try:
        with _outside_refusals():
            added = mods.add_url_mod(found, packwiz, mod, url, side)
    except mods.ModrinthLink as error:
        raise Refusal(
            "That's a Modrinth link", [url], lead_in="Add Modrinth mods from Modrinth, with their dependencies and updates",
            commands=[f"minecraft-assistant server add-mod {found.id} <mod>"], code=EXIT_CANNOT_RUN,
        ) from error
    except mods.AlreadyInPack as error:
        raise Refusal("That name is already in the pack", [mod], condition="Choose another name, or remove that mod first.",
                      code=EXIT_CANNOT_RUN) from error
    except mods.DownloadFailed as error:
        raise Refusal("The file couldn't be downloaded", [str(error)], code=EXIT_CANNOT_RUN) from error
    except mods.NotAModJar as error:
        raise Refusal("That isn't a mod", [f"{url} has no Fabric or NeoForge mod metadata"], code=EXIT_CANNOT_RUN) from error
    except mods.WrongLoader as error:
        raise Refusal("That mod is for another loader", [str(error)], code=EXIT_CANNOT_RUN) from error
    if as_json:
        emit_json({"server": found.id, "mods": added.changes.mods, "upgradable": added.changes.upgradable})
        return
    lines = [_mod_line(m) for m in added.changes.mods]
    if added.needs:
        lines.append(f"It says it requires: {', '.join(added.needs)}. Make sure they're in the pack; a test run checks.")
    if added.changes.mods and added.changes.mods[0]["reason"] == "from its URL":
        lines.append("Added from its link: nothing can update it, so replacing it means remove-mod, then add-mod --url.")
    lines.append("The server changes when it's deployed.")
    say("Mods added", lines)


@group.command("add-mod", help_page=ADD_MOD_HELP)
@click.argument("server_id", metavar="<server>")
@click.argument("mod", metavar="<mod>")
@click.option("--version", "version", metavar="<version>")
@click.option("--url", "url", metavar="<url>")
@click.option("--side", "side", type=click.Choice(mods.SIDES), metavar="<side>")
@click.option("--update-dependencies", "update_dependencies", is_flag=True)
@worlds_option
@json_option
@click.pass_context
def add_mod_command(
    ctx: click.Context, server_id: str, mod: str, version: str | None, url: str | None, side: str | None,
    update_dependencies: bool, worlds_path: str | None, as_json: bool,
) -> None:
    folder, found = _server(ctx, worlds_path, server_id)
    packwiz = _pack(ctx, folder, found)
    if url is not None:
        _add_url_mod(found, packwiz, mod, url, side, version, as_json)
        return
    try:
        with _outside_refusals():
            result = mods.add_mod(found, packwiz, mod, side, update_dependencies, version)
    except modrinth.ProjectNotFound as error:
        raise Refusal("No such mod on Modrinth", [mod], code=EXIT_CANNOT_RUN) from error
    except mods.AlreadyAtAnotherVersion as error:
        raise Refusal(
            "That mod is already in the pack", [str(error)],
            lead_in="To change its version, run",
            commands=[f"minecraft-assistant server update-mod {server_id} {mod} --version {version}"],
            code=EXIT_CANNOT_RUN,
        ) from error
    except modrinth.NoCompatibleVersion as error:
        raise Refusal(
            "No build of that mod for this server", [str(error)],
            condition=None if version else "If you want a particular build, even a beta, name it with --version.",
            code=EXIT_CANNOT_RUN,
        ) from error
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
            commands=[f"{ctx.command_path} {server_id} {mod} --update-dependencies"],
            code=EXIT_CANNOT_RUN,
        ) from error
    if as_json:
        emit_json({"server": found.id, "mods": result.mods, "upgradable": result.upgradable})
        return
    lines = [_mod_line(m) for m in result.mods]
    lines += [f"upgradable: {u['name']} {u['from']} -> {u['to']}" for u in result.upgradable]
    changed = result.of("add", "change")
    title = "Mods added" if changed else "Nothing to add"
    if not changed:
        closing = []
    elif all(m["side"] == "client" for m in changed):
        closing = ["Only players need these: deploying records them without restarting the server."]
    else:
        closing = ["The server changes when it's deployed."]
    say(title, lines + closing)


@group.command("update-mod", help_page=UPDATE_MOD_HELP)
@click.argument("server_id", metavar="<server>")
@click.argument("mod", metavar="<mod>")
@click.option("--version", "version", metavar="<version>")
@click.option("--update-dependencies", "update_dependencies", is_flag=True)
@worlds_option
@json_option
@click.pass_context
def update_mod_command(
    ctx: click.Context, server_id: str, mod: str, version: str | None,
    update_dependencies: bool, worlds_path: str | None, as_json: bool,
) -> None:
    folder, found = _server(ctx, worlds_path, server_id)
    packwiz = _pack(ctx, folder, found)
    try:
        with _outside_refusals():
            result = mods.update_mod(found, packwiz, mod, version, update_dependencies)
    except (mods.ModNotInPack, modrinth.ProjectNotFound) as error:
        raise Refusal(
            "That mod isn't in the pack", [mod],
            lead_in="To add it, run", commands=[f"minecraft-assistant server add-mod {server_id} {mod}"],
            code=EXIT_CANNOT_RUN,
        ) from error
    except modrinth.NoCompatibleVersion as error:
        raise Refusal("No such build of that mod for this server", [str(error)], code=EXIT_CANNOT_RUN) from error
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
            commands=[f"{ctx.command_path} {server_id} {mod}" + (f" --version {version}" if version else "")
                      + " --update-dependencies"],
            code=EXIT_CANNOT_RUN,
        ) from error
    if as_json:
        emit_json({"server": found.id, "mods": result.mods})
        return
    changed = result.of("add", "change")
    if not changed:
        say("Already up to date", [_mod_line(m) for m in result.mods])
        return
    lines = [_mod_line(m) for m in result.mods]
    if all(m["side"] == "client" for m in changed):
        lines.append("Only players need these: deploying records them without restarting the server.")
    else:
        lines.append("The server changes when it's deployed, after a world snapshot; server rollback undoes it.")
    say("Mod updated", lines)


@group.command("upgrade", help_page=UPGRADE_HELP)
@click.argument("server_id", metavar="<server>")
@click.option("--minecraft", "minecraft", required=True, metavar="<version>")
@click.option("--mod-loader-version", "mod_loader_version", metavar="<version>")
@click.option("--dry-run", "dry_run", is_flag=True)
@worlds_option
@json_option
@click.pass_context
def upgrade_command(
    ctx: click.Context, server_id: str, minecraft: str, mod_loader_version: str | None, dry_run: bool,
    worlds_path: str | None, as_json: bool,
) -> None:
    folder, found = _server(ctx, worlds_path, server_id)
    packwiz = Packwiz(folder / found.pack) if found.pack else None
    try:
        with _outside_refusals():
            result = mods.upgrade(found, folder, packwiz, minecraft, mod_loader_version, dry_run)
    except UnsupportedVersion as error:
        raise Refusal("That isn't a release version", [str(error)], code=EXIT_CANNOT_RUN) from error
    except mods.NotAnUpgrade as error:
        raise Refusal(
            "That isn't an upgrade", [f"the server runs Minecraft {error.current}; {error.target} isn't newer"],
            condition="A world can't be opened in an older version. Restore an earlier revision with server rollback instead.",
            code=EXIT_CANNOT_RUN,
        ) from error
    except mods.VanillaServer as error:
        raise Refusal("A vanilla server has no mod loader", [f"{server_id} has no mod loader to pin"], code=EXIT_CANNOT_RUN) from error
    except mods.Incompatible as error:
        raise Refusal(
            "Mods that can't be used together",
            [f"{error.mod} can't be used with {error.other}, says Modrinth"], code=EXIT_CANNOT_RUN,
        ) from error
    if as_json:
        emit_json({
            "server": found.id, "dry_run": result.dry_run, "minecraft": result.minecraft, "mod_loader": result.mod_loader,
            "mods": result.mods,
        })
    else:
        lines = [f"minecraft {result.minecraft['from']} -> {result.minecraft['to']}"]
        if result.mod_loader:
            lines.append(f"{result.mod_loader['type']} {result.mod_loader['from']} -> {result.mod_loader['to']}")
        if result.of("no_build"):
            lines += [_mod_line(m) for m in result.of("no_build")]
            lines.append("Nothing was changed. Remove or replace these mods, or wait for builds, then upgrade again.")
            say("Can't upgrade yet", lines)
            ctx.exit(EXIT_FAILED)
        lines += [_mod_line(m) for m in result.mods]
        if result.dry_run:
            lines.append("Nothing was changed: this was a dry run.")
            say("Upgrade worked out", lines)
        else:
            lines.append("The server changes when it's deployed. Test it first: the world can't go back to the old version.")
            say("Server upgraded", lines)
    if result.of("no_build"):
        ctx.exit(EXIT_FAILED)


@group.command("remove-mod", help_page=REMOVE_MOD_HELP)
@click.argument("server_id", metavar="<server>")
@click.argument("mod", metavar="<mod>")
@worlds_option
@json_option
@click.pass_context
def remove_mod_command(ctx: click.Context, server_id: str, mod: str, worlds_path: str | None, as_json: bool) -> None:
    folder, found = _server(ctx, worlds_path, server_id)
    packwiz = _pack(ctx, folder, found)
    try:
        with _outside_refusals():
            result = mods.remove_mod(found, packwiz, mod)
    except (mods.ModNotInPack, modrinth.ProjectNotFound) as error:
        raise Refusal("That mod isn't in the pack", [mod], code=EXIT_CANNOT_RUN) from error
    except mods.StillNeeded as error:
        if as_json:
            emit_json({"server": found.id, "mods": [error.entry]})
        else:
            say("Not removed: other mods need it", [_mod_line(error.entry)])
        ctx.exit(EXIT_FAILED)
    if as_json:
        emit_json({"server": found.id, "mods": result.mods})
        return
    say("Mod removed", [_mod_line(m) for m in result.mods] + ["The server changes when it's deployed."])


def _mod_line(entry: mods.Entry) -> str:
    """One mod in a result, for people."""
    name, before, after, side, reason = entry["name"], entry["from"], entry["to"], entry["side"], entry["reason"]
    action = entry["action"]
    if action == "add":
        return f"added {name} {after} ({side}, {reason})"
    if action == "change":
        return f"updated {name} {before} -> {after} ({side}" + (f", {reason})" if reason else ")")
    if action == "remove":
        return f"removed {name} {before}"
    if action == "no_build":
        return f"{reason}: {name} {before}"
    return f"kept {name} {before}" + (f" ({reason})" if reason else "")


PLAN_HELP = """
Show what deploying a server would do, changing nothing

USAGE
  minecraft-assistant server plan <server> [flags]

FLAGS
  --driver <driver>  Plan for this driver when none is saved: localhost
  --worlds <path>    Use this worlds repository
  --json             Print the plan as JSON
  -h, --help         Show help for this command

EXAMPLES
  $ minecraft-assistant server plan family-survival
  $ minecraft-assistant server plan family-survival --driver localhost --json

NOTES
  Lists the changes since the deployed revision, hand edits found in the
  running server's package, whether the world could be affected and so
  snapshotted first, and anything that blocks a deploy. Then, apart from
  the plan, whether the server is running and who is online right now:
  deploy checks that again just before it starts.

EXIT CODES
  0 planned   2 could not run
"""

TEST_RUN_HELP = """
Try the changes on a disposable copy of the world first

USAGE
  minecraft-assistant server test-run <server> [flags]

FLAGS
  --timeout <seconds>  How long to wait for the server to be ready (default 600)
  --worlds <path>      Use this worlds repository
  --json               Print the record as JSON
  -h, --help           Show help for this command

EXAMPLES
  $ minecraft-assistant server test-run family-survival
  $ minecraft-assistant server test-run family-survival --json

NOTES
  Runs the server as the blueprint now describes it, changes and all, on a
  copy of the world made from a fresh, verified snapshot, on this computer
  with no ports open. It checks that the server gets ready, opens the same
  world, loads the expected mods, loses no entities, and generates a
  brand-new chunk cleanly, and scans the mod jars' dependencies and
  conflicts for both players and the server. The copy and its container
  are always removed. The record is kept in servers/<id>/test-runs/, and a
  deploy of exactly these contents notes that it passed.

EXIT CODES
  0 passed   1 failed   2 could not run
"""

DEPLOY_HELP = """
Deploy a server: snapshot, stop, revision, package, start, check

USAGE
  minecraft-assistant server deploy <server> [flags]

FLAGS
  --driver <driver>          Deploy with this driver, saved for next time if none is: localhost
  --description <text>       What changed, for the history; made from the changes otherwise
  --players-online <ok>      Go ahead while players are online: ok
  --overwrite-hand-edits     Replace hand edits in the server's package with the blueprint
  --timeout <seconds>        How long to wait for the server to be ready (default 600)
  --resume                   Carry on a deploy that's waiting for you, or was interrupted
  --log <file>               The server's log, for the checks when the driver can't read it
  --worlds <path>            Use this worlds repository
  --json                     Print the report as JSON
  -h, --help                 Show help for this command

EXAMPLES
  $ minecraft-assistant server deploy family-survival --driver localhost
  $ minecraft-assistant server deploy family-survival --description "Add Chunky" --json
  $ minecraft-assistant server deploy family-survival --players-online ok

NOTES
  Snapshots the world first when the change could affect it, pausing saving
  if the server is running. Each step is recorded in the history before it
  starts. Afterwards it checks the server is ready, opened the same world,
  and has every expected mod. A failure leaves the server stopped and names
  the snapshot to restore. Refuses while anything blocks the deploy (see
  server plan), or while players are online without --players-online ok.
  A step the driver can't do (every step, with the manual driver) waits for
  you: it prints what to do and exits 3; --resume carries on. When the
  driver can't read the server's log, give it with --log for the checks.

EXIT CODES
  0 deployed   1 failed (the server is left stopped)   2 could not run   3 waiting for you
"""

ROLLBACK_HELP = """
Go back to an earlier revision, and optionally its world

USAGE
  minecraft-assistant server rollback <server> --to <revision> [flags]
  minecraft-assistant server rollback <server> --resume [--log <file>]

FLAGS
  --to <revision>          The revision to go back to, from server history
  --world <choice>         What happens to the world: restore or keep
  --players-online <ok>    Go ahead while players are online: ok
  --description <text>     What this is, for the history; "Roll back to <revision>" otherwise
  --resume                 Carry on a rollback that's waiting for you, or was interrupted
  --log <file>             The server's log, for the checks when the driver can't read it
  --worlds <path>          Use this worlds repository
  --json                   Print the report as JSON
  -h, --help               Show help for this command

EXAMPLES
  $ minecraft-assistant server rollback family-survival --to 20261201T201004Z --world keep
  $ minecraft-assistant server rollback family-survival --to 20261201T201004Z --world restore --json

NOTES
  Makes a new revision with the earlier one's blueprint, pack and config,
  writes them back into the server's folder, and deploys it with the usual
  snapshot, steps and checks. --world is needed when a deploy since then
  could have changed the world: restore puts the world back as it was
  before that deploy, losing play since; keep leaves the world as it is.
  The current world is snapshotted first either way. Refuses while the
  blueprint or pack has changes that haven't been deployed.

EXIT CODES
  0 rolled back   1 failed (the server is left stopped)   2 could not run   3 waiting for you
"""

HISTORY_HELP = """
Show a server's deploys, oldest first

USAGE
  minecraft-assistant server history <server> [flags]

FLAGS
  --worlds <path>  Use this worlds repository
  --json           Print the history's events as stored
  -h, --help       Show help for this command

EXAMPLES
  $ minecraft-assistant server history family-survival
  $ minecraft-assistant server history family-survival --json

NOTES
  One line per deploy: its revision, how it ended, and its description. The
  current revision is the last one deployed. Lines this version can't read
  are skipped with a warning.

EXIT CODES
  0 shown   2 could not run
"""

EXPORT_CLIENT_HELP = """
Make the players' side: a Prism instance and a client pack

USAGE
  minecraft-assistant server export-client <server> --output <dir> --address <host:port> [flags]

FLAGS
  --output <dir>          The folder to write into; made if missing
  --address <host:port>   The address players join, such as example.com or example.com:25566
  --pack-url <url>        Where you'll host the pack; the instance updates from it before each launch
  --worlds <path>         Use this worlds repository
  --json                  Print the result as JSON
  -h, --help              Show help for this command

EXAMPLES
  $ minecraft-assistant server export-client family-survival --output ~/Desktop/family-survival --address example.com
  $ minecraft-assistant server export-client family-survival --output out --address example.com --pack-url https://example.com/family-survival/
  $ minecraft-assistant server export-client family-survival --output out --address example.com:25566 --json

NOTES
  Always made from the deployed revision, never the pack being edited, so
  players never get mods the server doesn't have. Players drag the Prism
  instance (.zip) into Prism Launcher once; before each launch it gets the
  mods, lists this server, and skips the multiplayer warning without
  changing settings the player has made.

  With --pack-url, upload the hosted pack folder's contents to that address
  and players' instances update themselves. Without it, the instance carries
  the pack, and a new revision means a new instance. The .mrpack is for
  other launchers, such as Modrinth App. Files already in the folder are
  never overwritten.

EXIT CODES
  0 written   2 could not run
"""

ADDRESS = re.compile(r"[^\s:]+(:([1-9][0-9]{0,4}))?")
PACK_URL = re.compile(r"https?://[^\s/]+(/\S*)?", re.IGNORECASE)


def _outcome(events: list[dict[str, Any]], current: str | None, deployed: set[str]) -> str:
    """How one deploy ended, for people."""
    last = events[-1]
    rid = last["revision"]
    if rid in deployed:
        return "current" if rid == current else "superseded"
    if last["event"] == "failed":
        if last.get("kind") == "players_online":
            return f"cancelled: {last.get('message', 'players were online')}"
        return f"failed at {last.get('step', 'an unknown step')}: {last.get('message', '')}".rstrip(": ")
    if last["event"] == "waiting":
        return f"waiting for you to {last['step'].replace('_', ' ')}"
    if last["event"] == "step":
        return f"unfinished at {last['step']}"
    return "unfinished"


def _context(ctx: click.Context, worlds_path: str | None, server_id: str, driver: str | None) -> deploy.Context:
    repo = locate_or_refuse(ctx, worlds_path).path
    folder, found = _server(ctx, worlds_path, server_id)
    return deploy.context(repo, folder, found, driver, current_settings(), os.environ)


def _change_line(change: dict[str, object]) -> str:
    """One change for people: add mod chunky 1.4.23, change setting view-distance 10 -> 12."""
    subject = change.get("key")
    action, kind = change["action"], change["kind"]
    value = change.get("version")
    if action == "change":
        detail = f"{change['from']} -> {change['to']}"
    else:
        detail = str(value if value is not None else change.get("to" if action == "add" else "from", ""))
    words = [str(action), str(kind)] + ([str(subject)] if subject else []) + ([detail] if detail else [])
    return " ".join(words)


def _describe(changes: list[dict[str, object]], first: bool) -> str:
    if first:
        return "First deploy"
    parts = []
    for c in changes[:4]:
        subject = c.get("key") or c["kind"]
        parts.append(f"{c['action']} {subject}")
    more = f" and {len(changes) - 4} more" if len(changes) > 4 else ""
    text = "; ".join(parts) + more
    return text[:1].upper() + text[1:] if text else "Redeploy"


@group.command("plan", help_page=PLAN_HELP)
@click.argument("server_id", metavar="<server>")
@click.option("--driver", "driver", metavar="<driver>")
@worlds_option
@json_option
@click.pass_context
def plan_command(ctx: click.Context, server_id: str, driver: str | None, worlds_path: str | None, as_json: bool) -> None:
    context = _context(ctx, worlds_path, server_id, driver)
    with _outside_refusals():
        found = deploy.plan(context)
        now = deploy.status(context, found.service)
    planned = found.data
    if as_json:
        emit_json({"server": context.blueprint.id, "plan": planned, "status": now})
        return
    rows = [
        ("current revision", planned["current_revision"] or "none: never deployed"),
        ("driver", planned["driver"] or "none chosen"),
    ]
    if planned["changes"] or planned["drift"]:  # with nothing to deploy, there's no snapshot to speak of
        rows.append(("snapshot", {"take": "taken first", "client_only": "not needed: only the client pack changes",
                                  "new_world": "not needed: the world doesn't exist yet"}[planned["snapshot"]]))
    lines = columns(rows)
    for change in planned["changes"]:
        lines.append(_change_line(change))
    for entry in planned["drift"]:
        lines.append(f"hand edit: {entry['kind']} {entry['key']}: expected {entry['expected']}, found {entry['found']}")
    found = planned["test_run"]
    lines.append(f"test run: {found['result']} ({found['id']})" if found else "test run: none for these changes")
    for entry in planned["messages"]:
        lines.append(f"{entry['level']}: {entry['text']}")
    for reason in planned["blocked"]:
        lines.append(f"blocked: {reason}")
    say("Ready to deploy" if not planned["blocked"] else "Can't deploy yet", lines)
    say("Right now", columns([
        ("running", {True: "yes", False: "no", None: "unknown"}[now["running"]]),
        ("players online", ", ".join(now["players_online"]) if now["players_online"] else
         "none" if now["players_online"] == [] else "unknown"),
    ]))


@group.command("deploy", help_page=DEPLOY_HELP)
@click.argument("server_id", metavar="<server>")
@click.option("--driver", "driver", metavar="<driver>")
@click.option("--description", "description", metavar="<text>")
@click.option("--players-online", "players_online", type=click.Choice(["ok"]), metavar="<ok>")
@click.option("--overwrite-hand-edits", "overwrite", is_flag=True)
@click.option("--timeout", "timeout", default=600, type=click.IntRange(min=30), metavar="<seconds>")
@click.option("--resume", "resume", is_flag=True)
@click.option("--log", "log_file", type=click.Path(exists=True, dir_okay=False, path_type=Path), metavar="<file>")
@worlds_option
@json_option
@click.pass_context
def deploy_command(
    ctx: click.Context, server_id: str, driver: str | None, description: str | None, players_online: str | None,
    overwrite: bool, timeout: int, resume: bool, log_file: Path | None, worlds_path: str | None, as_json: bool,
) -> None:
    context = _context(ctx, worlds_path, server_id, driver)
    text = description or ""
    if not resume:
        with _outside_refusals():
            planned = deploy.plan(context, overwrite).data
        text = description or _describe(planned["changes"], planned["current_revision"] is None)
    try:
        with _outside_refusals():
            done = deploy.deploy(context, text, players_online == "ok", overwrite, timeout,
                                 resume=resume, log_file=log_file)
    except deploy.Blocked as error:
        raise Refusal("Can't deploy yet", error.reasons, code=EXIT_CANNOT_RUN) from error
    except deploy.PlayersOnline as error:
        raise Refusal(
            "Players are online", [", ".join(error.status["players_online"])],
            condition="Warn them, wait, or go ahead with --players-online ok.", code=EXIT_CANNOT_RUN,
        ) from error
    _deploy_report(ctx, done, as_json, server_id, "Server deployed", "Deploy failed")


def _deploy_report(
    ctx: click.Context, done: deploy.Deployed, as_json: bool, server_id: str, passed: str, failed: str,
) -> None:
    if done.result == "waiting":
        waiting = done.report["waiting"]
        if as_json:
            emit_json(done.report)
        else:
            lines = [f"{n}. {line}" for n, line in enumerate(waiting["instructions"], start=1)]
            again = f"minecraft-assistant server deploy {server_id} --resume"
            if waiting["step"] == "check":
                again += " --log <file>"
            say(f"Waiting for you: {waiting['step'].replace('_', ' ')}", lines + ["When it's done, run:", f"  {again}"])
        ctx.exit(EXIT_WAITING)
    if as_json:
        emit_json(done.report)
    else:
        body = done.report
        rows = [("revision", body["revision"])]
        if "contents_from" in body:
            rows.append(("contents from", body["contents_from"]))
        if "world_from" in body:
            rows.append(("world from", body["world_from"]["id"]))
        rows.append(("snapshot", body["snapshot"]["id"] if "snapshot" in body else f"skipped: {body['snapshot_skipped']}"))
        lines = columns(rows)
        skipped = body.get("snapshot_skipped")
        lines += [f"{s['step']}: " + (f"skipped ({skipped})" if s["step"] == "snapshot" and skipped else s["outcome"])
                  + (" (by you)" if s.get("by") == "you" else "")
                  + (f": {s['message']}" if "message" in s else "") for s in body["steps"]]
        lines += [f"{c['name']}: {c['result']}" + (f" ({c['detail']})" if c.get("detail") else "") for c in body["checks"]]
        if done.passed and body.get("snapshot_skipped") == "client_only":
            lines.append("Only the client pack changed, so the server wasn't restarted.")
            lines.append(f"Give players the new pack: minecraft-assistant server export-client {server_id} --output <dir> --address <host:port>")
        if not done.passed and body.get("snapshot_skipped") == "client_only":
            lines.append("The server wasn't touched and keeps running the previous revision.")
        elif not done.passed and "snapshot" in body:
            lines.append(f"The server is stopped. Restore the world from snapshot {body['snapshot']['id']} if needed.")
        elif not done.passed:
            lines.append("The server is stopped.")
        say(passed if done.passed else failed, lines)
    if not done.passed:
        ctx.exit(EXIT_FAILED)


@group.command("test-run", help_page=TEST_RUN_HELP)
@click.argument("server_id", metavar="<server>")
@click.option("--timeout", "timeout", default=600, type=click.IntRange(min=30), metavar="<seconds>")
@worlds_option
@json_option
@click.pass_context
def test_run_command(ctx: click.Context, server_id: str, timeout: int, worlds_path: str | None, as_json: bool) -> None:
    context = _context(ctx, worlds_path, server_id, None)
    try:
        with _outside_refusals():
            done = testrun.test_run(context, timeout)
    except deploy.Blocked as error:
        raise Refusal("Can't test yet", error.reasons, code=EXIT_CANNOT_RUN) from error
    except DriverFailed as error:
        raise Refusal("The test server couldn't run", [str(error)], code=EXIT_CANNOT_RUN) from error
    if as_json:
        emit_json(done.record)
    else:
        record = done.record
        lines = columns([("test run", done.id), ("snapshot", record["snapshot"]["id"])])
        lines += [_change_line(c) for c in record["changes"]]
        lines += [f"{c['name']}: {c['result']}" + (f" ({c['detail']})" if c.get("detail") else "") for c in record["checks"]]
        lines += [f"{m['level']}: {m['text']}" for m in record["messages"]]
        lines.append("The copy and its server were removed; the real server wasn't touched.")
        say("Test run passed" if done.passed else "Test run failed", lines)
    if not done.passed:
        ctx.exit(EXIT_FAILED)


@group.command("rollback", help_page=ROLLBACK_HELP)
@click.argument("server_id", metavar="<server>")
@click.option("--to", "to", metavar="<revision>")
@click.option("--world", "world_choice", type=click.Choice(["restore", "keep"]), metavar="<choice>")
@click.option("--players-online", "players_online", type=click.Choice(["ok"]), metavar="<ok>")
@click.option("--description", "description", metavar="<text>")
@click.option("--resume", "resume", is_flag=True)
@click.option("--log", "log_file", type=click.Path(exists=True, dir_okay=False, path_type=Path), metavar="<file>")
@worlds_option
@json_option
@click.pass_context
def rollback_command(
    ctx: click.Context, server_id: str, to: str | None, world_choice: str | None, players_online: str | None,
    description: str | None, resume: bool, log_file: Path | None, worlds_path: str | None, as_json: bool,
) -> None:
    context = _context(ctx, worlds_path, server_id, None)
    if not resume and to is None:
        raise Refusal("Which revision?", ["--to <revision> names the revision to go back to"],
                      lead_in="See them with", commands=[f"minecraft-assistant server history {server_id}"],
                      code=EXIT_CANNOT_RUN)
    try:
        with _outside_refusals():
            if resume:
                done = deploy.deploy(context, "", players_online == "ok", resume=True, log_file=log_file)
            else:
                assert to is not None
                done = deploy.rollback(context, to, world_choice, description, players_online == "ok")
    except deploy.Blocked as error:
        raise Refusal("Can't roll back", error.reasons, code=EXIT_CANNOT_RUN) from error
    except deploy.WorldChoiceNeeded as error:
        raise Refusal(
            "Choose what happens to the world",
            [f"a deploy since {error.to} could have changed it; the world as it was is in snapshot {error.snapshot_id}"],
            condition="Use --world restore to put it back, losing play since, or --world keep to keep it as it is.",
            code=EXIT_CANNOT_RUN,
        ) from error
    except deploy.PlayersOnline as error:
        raise Refusal(
            "Players are online", [", ".join(error.status["players_online"])],
            condition="Warn them, wait, or go ahead with --players-online ok.", code=EXIT_CANNOT_RUN,
        ) from error
    _deploy_report(ctx, done, as_json, server_id, "Rolled back", "Rollback failed")


@group.command("history", help_page=HISTORY_HELP)
@click.argument("server_id", metavar="<server>")
@worlds_option
@json_option
@click.pass_context
def history_command(ctx: click.Context, server_id: str, worlds_path: str | None, as_json: bool) -> None:
    folder, _ = _server(ctx, worlds_path, server_id)
    history = revisions.read(folder)
    warnings = [f"warning: {w}" for w in history.warnings]
    if as_json:
        emit_json(history.events)
        if warnings:
            say("Some history lines were skipped", history.warnings)
        return
    if not history.events:
        say("Never deployed", warnings + [f"Deploy it with: minecraft-assistant server deploy {server_id}"])
        return
    by_revision: dict[str, list[dict[str, Any]]] = {}
    rows: list[tuple[str, str, str]] = []
    order: list[str | tuple[str, str]] = []  # a revision, or a test run in its place in time
    for event in history.events:
        if event["event"] == "test_run":
            order.append(("test run", str(event.get("test_run", ""))))
            by_revision.setdefault(f"test run {event.get('test_run', '')}", []).append(event)
            continue
        if event["revision"] not in by_revision:
            order.append(event["revision"])
        by_revision.setdefault(event["revision"], []).append(event)
    deployed = {e["revision"] for e in history.events if e["event"] == "deployed"}
    current = history.current()
    for item in order:
        if isinstance(item, tuple):
            event = by_revision[f"test run {item[1]}"][0]
            rows.append((f"test run {item[1]}", str(event.get("result", "")), ""))
            continue
        events = by_revision[item]
        description = next((e.get("description", "") for e in events if e["event"] == "deploying"), "")
        rows.append((item, description, _outcome(events, current, deployed)))
    first = max(len(rid) for rid, _, _ in rows)
    width = max(len(description) for _, description, _ in rows)
    lines = [f"{rid.ljust(first)}  {description.ljust(width)}  {outcome}".rstrip() for rid, description, outcome in rows]
    say(f"History of {server_id}", lines + warnings)


@group.command("export-client", help_page=EXPORT_CLIENT_HELP)
@click.argument("server_id", metavar="<server>")
@click.option("--output", "output", required=True, type=click.Path(file_okay=False, path_type=Path), metavar="<dir>")
@click.option("--address", "address", required=True, metavar="<host:port>")
@click.option("--pack-url", "pack_url", metavar="<url>")
@worlds_option
@json_option
@click.pass_context
def export_client_command(
    ctx: click.Context, server_id: str, output: Path, address: str, pack_url: str | None, worlds_path: str | None,
    as_json: bool,
) -> None:
    if ADDRESS.fullmatch(address) is None or int(address.partition(":")[2] or 25565) > 65535:
        raise Refusal(
            "That isn't an address players can join", [address],
            condition="Give a host, or host:port, such as example.com:25565.", code=EXIT_CANNOT_RUN,
        )
    if pack_url is not None and PACK_URL.fullmatch(pack_url) is None:
        raise Refusal(
            "That isn't a web address players' launchers can fetch from", [pack_url],
            condition="Give an http or https address, such as https://example.com/family-survival/.",
            code=EXIT_CANNOT_RUN,
        )
    folder, _ = _server(ctx, worlds_path, server_id)
    try:
        with _outside_refusals():
            made = client.export(folder, output.expanduser().resolve(), address, pack_url)
    except (tools.ToolDownloadFailed, tools.ToolChecksumMismatch) as error:
        raise Refusal("packwiz-installer could not be prepared", [str(error)], code=EXIT_CANNOT_RUN) from error
    except client.NeverDeployed as error:
        raise Refusal(
            "The server hasn't been deployed", [f"{server_id} has no deployed revision to export"],
            lead_in="Deploy it first with", commands=[f"minecraft-assistant server deploy {server_id}"],
            code=EXIT_CANNOT_RUN,
        ) from error
    except client.VanillaServer as error:
        raise Refusal(
            "A vanilla server needs no client pack",
            [f"players join with plain Minecraft {error.args[0]} at {address}"], code=EXIT_CANNOT_RUN,
        ) from error
    except client.OutputExists as error:
        raise Refusal(
            "That file already exists", [str(error.path)],
            condition="Files are never overwritten. Choose another --output folder.", code=EXIT_CANNOT_RUN,
        ) from error
    hosted = str(made.hosted_pack) if made.hosted_pack else None
    if as_json:
        emit_json({
            "server": server_id, "revision": made.revision,
            "written": {"prism_instance": str(made.prism_instance), "mrpack": str(made.mrpack), "hosted_pack": hosted},
            "address": address, "pack_url": pack_url,
            "mods": {"client": made.client_mods, "skipped_server_only": made.skipped_server_only},
        })
        return
    rows = [("revision", made.revision), ("Prism instance", str(made.prism_instance)), ("mrpack", str(made.mrpack))]
    if hosted:
        rows.append(("hosted pack", hosted))
    rows += [
        ("address", address),
        ("mods", f"{made.client_mods} for players; {made.skipped_server_only} only the server needs, skipped"),
    ]
    lines = ["Players drag the Prism instance into Prism Launcher once; it gets the mods before each launch.",
             "Tell them the first launch shows nothing for a few minutes while it downloads; they should wait."]
    if hosted:
        lines.append(f"Upload the hosted pack's contents to {pack_url}; instances update from there.")
    else:
        lines.append("Without hosting, a new revision means a new instance.")
    lines.append("The .mrpack is for other launchers.")
    say("Client pack exported", columns(rows) + lines)
