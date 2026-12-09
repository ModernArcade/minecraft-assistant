---
name: minecraft-server-management
description: Host and run a Java Minecraft server with the minecraft-assistant CLI, safely, on this computer, on another machine over SSH, or through another driver. Use when someone wants to set up a server for the people they play with, bring in a server they already run, see what a change would do, try it on a copy of the world first, deploy it, roll back, upgrade Minecraft, look back at past deploys, or give players the pack and address to join with. For finding and changing mods, use minecraft-mod-management.
---

# Running a Minecraft server

A server is described by its **blueprint** (`servers/<id>/blueprint.yaml`
in the worlds repository) and, when modded, its **pack** of mods beside it.
Nothing runs until it's **deployed**: each deploy snapshots the world when the
change could affect it, freezes a **revision**, updates the server, starts it,
and checks it. Finding, adding, updating and removing mods is in the
[mod management skill](../minecraft-mod-management/SKILL.md). Read
[the server management design](../../docs/design/server-management.md) when
you need the details.

**Only use commands that exist.** Check `minecraft-assistant server --help`
and each command's `--help`. What exists today:

- Java Edition only: vanilla, Fabric or NeoForge, with mods from Modrinth.
- Drivers: `localhost` (Docker Compose on this computer) and `docker-ssh`
  (Docker Compose on another machine, over SSH). `minecraft-assistant driver list`
  shows the drivers found; `minecraft-assistant driver check <driver>` proves one works
  before it's used on a server, and `minecraft-assistant driver test <driver> --settings <file>`
  tests every step it claims on a throwaway server (tell the person what it
  leaves behind to remove).
- **Not built yet, so never offer them:** moving or retiring a server, other
  drivers, and test runs on the host itself (they run on this computer). If the
  person needs one, say it isn't available yet and help by hand.

Starting, stopping and reading logs are done with `docker compose`, not this
CLI (see [Running the server by hand](#running-the-server-by-hand)).

## How to work

- **Clarify intent first.** If a request is ambiguous, restate it in full,
  proper terms ("add the Create mod to family-survival, for everyone, and
  restart it") and ask whether that's what they meant.
- **Unset means ask.** If no setting covers a choice that matters, ask, say
  in a line why it matters, and recommend an answer. Never choose silently.
- **Never assume who's playing.** Say "the people you play with" or
  "players" unless the person said otherwise.
- **Show plans in plain words,** not files: read `server plan` and say what
  will change.
- **A snapshot is never a backup.** After a deploy takes one, say it protects
  against mistakes (a bad mod, a broken change), not against losing this
  computer or its disk. Suggest pointing `snapshots_dir` at another disk or a
  backed-up folder (`minecraft-assistant config show` shows where it is).
- **Don't accept the Minecraft EULA for the person.** Servers need it
  (https://aka.ms/MinecraftEULA). Ask once; when they accept, add
  `minecraft_eula: accepted` to their settings file
  ([install guide: Save your settings](../../docs/install.md#save-your-settings)).

## Setting up a server

1. **Edition.** Explain before asking: only Java Edition has mods; it runs on
   computers and is easy to host yourself. Bedrock runs on almost everything
   else and is most simply hosted with Minecraft Realms. Recommend Java when
   all else is equal. Bedrock servers aren't supported.
2. **Where it runs.** Ask which computer should host it when there's a
   choice (this one, or another such as a gaming PC). The host must stay on
   and awake while people play, so a laptop that sleeps or leaves the house
   is a poor host. Another machine is reached with the `docker-ssh` driver
   (below), which needs SSH and Docker there.
3. **Check what exists.** `minecraft-assistant server --help` lists the
   commands; look in the worlds repository's `servers/` for servers already
   set up. If one exists, offer to use it (add mods to it) rather than making
   a second one: a second server needs its own world and its own port.
4. **Situation check on the host:** Docker is running (`docker info`),
   there's enough free memory for the server, and the port (25565 unless
   changed) is free. Players need to be on the same home network, or the
   person needs to set up access from outside, which this tool doesn't do.
   **Each player needs their own Minecraft: Java Edition account** to join.
5. **The world.** A server plays a world recorded in the worlds repository.
   Record an existing Java world with `minecraft-assistant world add <path> --id <id>`.
   For a brand-new world, use `--new-world` in the next step. Ask whether
   they want a random world or have a seed in mind (from a seed website, or
   another world), and pass it with `--seed`. The seed only matters when the
   world is made: changing it later does nothing to an existing world.
6. **Create the blueprint:**
   `minecraft-assistant server create <server> --world <world> --minecraft <version> --memory <size>`,
   adding `--mod-loader fabric` or `--mod-loader neoforge` for a modded
   server, and `--new-world` (with `--seed <seed>` if they chose one) for a
   new world. Use the world's own Minecraft version: opening a world in a newer
   version can't be undone.
7. **Add mods** ([mod management skill](../minecraft-mod-management/SKILL.md)), then **plan and deploy** (below). The first deploy
   asks which driver. Explain the choices and confirm:
   - `localhost`: Docker on this computer. Pass `--driver localhost`.
   - `docker-ssh`: Docker on another machine the person can reach with
     `ssh`. Write `driver: docker-ssh` and `driver_settings: {host: …}` in the
     server's `instance.yaml` (see the
     [driver's settings](../../docs/design/server-management.md#the-docker-over-ssh-driver-decided)),
     then run `minecraft-assistant driver check docker-ssh`. **Say plainly:**
     whoever can use Docker on that machine can do anything on it. Recommend a
     dedicated user with rootless Docker, or an SSH key limited to one command
     ([access and trust](../../docs/design/server-management.md#access-and-trust-decided)).
   The choice is saved for next time. With `localhost`, the server is tied
   to this computer by a random id, so it can't be started from another
   computer by mistake. The first time a server is deployed on a computer,
   offer to name the computer for messages: add `name: gaming PC` (their
   words) to the `machine.yaml` that `minecraft-assistant config show` points
   to. The name stays on that computer and is never shared.
8. **Give players the client side** (below).

## Changing mods

Finding, adding, updating and removing mods, and what each does to the world,
is in the [mod management skill](../minecraft-mod-management/SKILL.md). Come
back here to test the change and deploy it. When only players' mods changed,
the deploy records them without a snapshot or restart, and players online
don't matter; give players the new pack afterwards.

## Bringing in a server that already exists

When someone already runs a server, import it rather than starting over:
`minecraft-assistant server import <server> --from <folder> --dry-run` first,
then without `--dry-run`. The folder is the one the server runs in (it holds
`server.properties`); for a server elsewhere, copy that folder here first. It
only reads the folder.

- **Go through the dry run with the person:** the versions, each mod, the
  settings, and especially **jars not on Modrinth**. Those aren't imported:
  help find each one's download link (the mod's GitHub releases, or its
  CurseForge file page), and add it after importing with
  `server add-mod <server> <mod> --url <link>`. Without that, the server
  would lose them.
- **Memory:** when the folder doesn't say, ask how much the server has now
  and pass `--memory`. A server run in Docker with `itzg/minecraft-server`
  keeps it in the container's `MEMORY` setting:
  `docker inspect <container> --format '{{json .Config.Env}}'` shows it.
- **A world kept elsewhere:** a server run in Docker often has an empty
  `world/` folder, because its world is mounted from another folder.
  `docker inspect <container> --format '{{json .Mounts}}'` shows where (the
  folder mounted at `/data/world`). Record that world with `world add` (or copy
  it into storage first) and import with `--world <world>`.
- **The world** is recorded where it is, so it must be under the storage
  root. When it isn't, the refusal lists the commands to copy it in; a copy
  means the old server's later play isn't in it, so copy it after stopping
  the old server.
- **Cutting over:** nothing changes until `server deploy`. The old and new
  servers would use the same world, so stop the old one for good first, and
  never run both: each would save over the other's changes. For a Docker
  container, stop it and turn off its restart
  (`docker update --restart=no <container>`), or `docker compose down` in its
  folder. **Stop it before copying its world,** so the copy has all the play.
  The first deploy snapshots the world.
- Mods only players use (Sodium, minimaps) aren't on a server, so they aren't
  imported; offer to add them afterwards
  ([mod management skill](../minecraft-mod-management/SKILL.md)).

## Test runs

`minecraft-assistant server test-run <server>` tries the changes on a disposable
copy of the world, on this computer, before the real server is touched. It
checks the server starts, opens the same world, loads the expected mods,
loses no entities, and generates a brand-new chunk cleanly, and scans the
mod jars for missing dependencies and conflicts, including mods only
players run, which a server start never checks.

- **Ask before each change that reaches the server,** unless `test_run_mode`
  is `always` or `never`: the server's `instance.yaml` wins, then the
  settings file (`minecraft-assistant config show` lists it). Say in a line why it matters, and recommend:
  - **yes** for a lived-in world, and for any mod added, updated or removed;
  - **no** for a brand-new world (it refuses anyway: nothing to protect), or
    a settings change like the message of the day.
  After asking, offer to save the answer as `test_run_mode`, for this server
  (`instance.yaml`) or for all of them (the settings file).
- It takes a minute or two, and a snapshot of the world.
- **Read the failures with the person,** most serious first: the jar scan's
  errors name the mod and what it needs; "nothing was lost" errors name the
  mob; a kind of entity gone entirely usually means a mod that adds it was
  removed. Warnings about a few mobs gone are usually mobs dying while the
  copy ran; say so.
- A failed test run doesn't block a deploy. Recommend fixing the problem
  (update or remove the mod) and testing again. If they deploy anyway, say
  plainly what's at risk.
- `plan` shows whether the changes about to be deployed passed a test run;
  any change since means testing again.

## Planning and deploying

1. `minecraft-assistant server plan <server>` shows the changes since the
   deployed revision, hand edits, whether a snapshot will be taken, anything
   that blocks a deploy, and, separately, whether the server is running and
   who is online right now. Read it to the person in plain words.
2. **Hand edits** (someone changed the server's `compose.yaml` in Minecraft
   Assistant's part): ask whether to keep them or overwrite them. To keep one,
   put it in the blueprint (a setting goes under `settings:`), then plan
   again. To overwrite, deploy with `--overwrite-hand-edits`. Recommend
   keeping when it's unclear who made the edit or why.
3. **Players online:** ask whether to warn them and count down, wait until
   nobody's on, or go ahead now. To warn, send a message (see
   [Running the server by hand](#running-the-server-by-hand)), wait, then
   deploy with `--players-online ok`. Deploy checks again just before it
   starts and before it stops the server, since people come and go.
4. `minecraft-assistant server deploy <server> --description "<what changed>"`.
   Write the description like a short commit message.
5. **Read the result.** Every check must pass: server ready, the same world
   loaded (or a new one created), the expected mods installed. Say what
   wasn't checked: gameplay, and whether each mod works in game.
6. **If it failed,** the server is left stopped and the report names the
   snapshot. Roll back (below) to the revision that last worked.

## Upgrading Minecraft

1. **Clarify intent, and keep it to one change:** an upgrade on its own,
   never with a move or a batch of new mods.
2. `minecraft-assistant server upgrade <server> --minecraft <version> --dry-run`
   shows what would change: the mod loader, each mod's new release, and any
   mod with no build for the version yet. Those block the upgrade: ask
   whether to wait, remove them (say what's lost), or find a replacement.
3. Run it without `--dry-run`, then **strongly recommend a test run**.
4. Deploy. **Say plainly before deploying:** once the world opens in the new
   version, it can't go back to the old one. The way back is
   `minecraft-assistant server rollback <server> --to <revision> --world restore`,
   which loses play since the upgrade.
5. After the deploy, export the client pack again
   (`minecraft-assistant server export-client <server> --output <dir> --address <host:port>`):
   players need the new version and mods. A hosted pack brings the instance's
   Minecraft and loader versions along; without hosting, players import the
   new zip.

## When a step waits for the person

With the `manual` driver every step is done by the person; with another
driver, any step it can't do. Deploy then stops with exit code 3 and prints
the exact instructions (`--json` gives them as `waiting.instructions`).

- Walk the person through them one at a time, in plain words, and wait until
  they say each is done. Never claim a step is done for them.
- Then run `minecraft-assistant server deploy <server> --resume` (or
  `minecraft-assistant server rollback <server> --resume` for a rollback).
- For the checks, the driver may not be able to read the server's log: ask
  the person to save it to a file once the server says `Done`, then resume
  with `--log <file>`. The checks fail without it; never pass them on the
  person's word.
- A new deploy is refused while one is waiting: finish it first.
- The manual driver needs the world's path on the server's machine:
  `driver_settings: {world_path: …}` in the server's `instance.yaml`.

## Rolling back

`minecraft-assistant server rollback <server> --to <revision> --world restore`
(or `--world keep`) deploys a new revision with an earlier revision's
blueprint, pack and config. Find the revision with
`minecraft-assistant server history <server>`: usually the last one marked
`current` or `superseded` before things went wrong.

- **Ask about the world** whenever the command asks for `--world`, and
  explain both choices:
  - `restore` puts the world back as it was before the first deploy since
    then. **Everything played since is lost**: builds, items, exploration.
    Right when the world itself was harmed, or a mod people built with must
    go and its blocks would otherwise vanish.
  - `keep` leaves the world as it is and only puts the configuration back.
    Right for a bad setting or a mod that crashes the server. Removing a mod
    people built with deletes what they built with it; say so.

  Recommend `keep` unless the world was harmed. The current world is
  snapshotted first either way, so `restore` can itself be undone.
- It refuses while the blueprint or pack has changes that haven't been
  deployed: ask whether to deploy them or undo them first.
- Players online, and the checks, work as for a deploy.

**When the last change was itself a rollback,** "go back to before" means
undoing that rollback: rolling back again to the revision it replaced. Say so
before doing it, and check it would really help: a rollback that took a mod
out usually isn't what made things worse. A rollback's description says what
it changed ("Roll back to …: removed chunky 1.4.27; world restored"), and
`minecraft-assistant server history <server> --json` gives every revision's
`changes` as data, even when a person wrote the description. Recommend
`--world keep`, so nothing played since is lost.

`minecraft-assistant server history <server>` lists every deploy and how it
ended.

## Giving players the client side

After each deploy that changes mods, run
`minecraft-assistant server export-client <server> --output <dir> --address <host:port>`
(add `--pack-url <url>` when the pack will be hosted). It's always made from
the deployed revision, so players never get mods the server doesn't have.

- **The address** for players on the same home network is this computer's
  local address and the server's port (leave the port out when it's 25565).
  Find it with `ipconfig getifaddr en0` on macOS, `hostname -I` on Linux, or
  `ipconfig` on Windows.
- **Name it for players first.** The instance file is named after the
  server's `name` in its blueprint (the id when there's none), and Prism
  suggests that as the instance's name. If the blueprint has no `name`,
  ask what players should see, such as "Family Survival", and add
  `name: Family Survival` to `blueprint.yaml` before exporting.
- **Export into a new folder each time** (for example one named after the
  revision): files are never overwritten, so a second export into the same
  folder is refused.
- **The Prism instance (`<name>.zip`) is what players get.** They install
  [Prism Launcher](../../knowledge/prism-launcher.md), sign in, and drag the
  zip onto its window, once. Before each launch it fetches the mods, lists
  this server in the multiplayer menu, and skips the online-play warning;
  settings the player changes are kept. **Warn players: the first launch
  looks like nothing is happening for a few minutes** while it downloads
  everything; they should wait, not click Launch again. Point them to the
  player steps in [Prism Launcher](../../knowledge/prism-launcher.md#joining-a-server-with-its-instance),
  which also say what to pick in Prism's import window.
- **The `.mrpack`** is only for players who use another launcher (Modrinth
  App, ATLauncher). It lists the server too, but players click past the
  online-play warning once.
- A vanilla server needs no client pack: players join with plain Minecraft
  of the same version.

**Help the person choose how to share it.** This tool never uploads or sends
anything. Offer these in order, and recommend the first one that fits:

1. **Host it on a machine they run** (a home server or NAS) with a small
   static file server. Advanced: players outside the home need port
   forwarding, which exposes that machine, so say so. Export with
   `--pack-url` set to where the hosted pack folder will be served, and
   upload the folder's contents there after each export. Players' instances
   update themselves.
2. **GitHub Pages**: the easiest hosting, and free, but public: anyone can see
   the mod list and the server's address. Ask whether that's all right
   before suggesting it. Same `--pack-url` steps; instances update
   themselves.
3. **No hosting**: send the zip by a chat app, email or a file share. Easy,
   but each new revision means players import a new zip, which makes a new
   instance. Their worlds live on the server, so nothing is lost but their
   game settings.

The zip only has to be shared once when the pack is hosted; after that, only
upload the new hosted pack. A new zip is needed only when moving to hosting.

## One world, one server

Two servers must never play the same world: each saves over the other's
changes, and builds, items and whole areas can be lost. `server create` and
`server import` refuse a world another server already plays, and
`worlds check` flags it. When that refusal comes up, **ask what the person
meant**, and explain why it matters:

- **A second server** (to try something, or a separate game): it needs its
  own copy of the world. Copy it with `world copy`, record the copy with
  `world add`, and use that with `--world`. Say the copy starts from now and
  the two worlds go their own ways from then on.
- **This server replaces the other one:** that isn't supported yet (retiring a
  server comes later). Say so, and don't work around it by editing
  blueprints.

## When a player can't join

Check the server first, then the player's side. Read the server's log (see
[Running the server by hand](#running-the-server-by-hand)) right after they
try: no line about them at all means their game stopped before reaching the
server.

The usual causes, most likely first:

1. **Not using the server's pack.** A modded server needs its mods on the
   player's computer too: the plain Minecraft launcher, or an old instance,
   gets "mod mismatch", "incompatible" or version errors. Give them the
   current Prism instance (below), especially after a deploy that changed
   mods.
2. **The wrong Minecraft version.** It must match the server's exactly.
3. **Bedrock Edition** (tablets, consoles, phones) can't join a Java server.
4. **Not on the same home network.** The address only works at home;
   playing from elsewhere needs access from outside, which this tool doesn't
   set up. Say so plainly.
5. **The server isn't running or ready:** `server plan` shows whether it's
   running; the log shows `Done` when it's ready.
6. **A whitelist or ban:** the log names the player when they're turned away.

Ask for the exact error text (a photo of the screen works) when the cause
isn't clear.

## When the server is slow

Before suggesting a rollback, look for the cause. The server's log says
`Can't keep up!` when it falls behind; note when it started. The usual
causes are in the world, not the mods: big farms with many animals or
items, lots of loaded chunks, or too little memory for the mods. Ask what
changed in game around then. Roll back only when the slowness started with
a deploy, and say which change you'd undo.

## Running the server by hand

The localhost driver keeps each server in the data folder:
`~/.local/share/minecraft-assistant/servers/<id>/` (under `$XDG_DATA_HOME`
when that's set), holding `compose.yaml`, `config/` and `data/`. The world
itself stays where its world profile says. Show people where their world is
when they need it.

```bash
cd ~/.local/share/minecraft-assistant/servers/family-survival
docker compose ps                                    # running?
docker compose logs --tail 100 minecraft             # recent log
docker compose exec minecraft rcon-cli list          # who's online
docker compose exec minecraft rcon-cli "say Restarting in 5 minutes for a new mod"
docker compose stop                                  # stop
docker compose up --detach                           # start
```

Never edit Minecraft Assistant's part of `compose.yaml` by hand (the server
type and version, the mods, the `server.properties` settings, and the
`x-minecraft-assistant` block): change the blueprint and deploy. Everything
else in that file, such as memory, restart policy or extra environment, is
set sensibly at first and is then the person's to change.
