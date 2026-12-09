---
name: minecraft-mod-management
description: Find, choose, add, update and remove the mods in a Java Minecraft server's pack with the minecraft-assistant CLI. Use when someone wants a kind of mod ("a minimap", "better performance", "backpacks"), asks which mod is the usual choice, wants to add, update or remove a mod, a particular build or beta, or a mod that isn't on Modrinth, or asks what changing a mod does to their world and builds.
---

# Choosing and changing mods

Mods live in a server's **pack**, beside its blueprint in the worlds
repository (`servers/<id>/pack/`), so every mod command names the server. The
pack is the one list both sides come from: the server's mods and the players'
client pack. **Nothing changes on the server until it's deployed**: after a
change, test and deploy it with the
[server management skill](../minecraft-server-management/SKILL.md).

**Only use commands that exist.** Check `minecraft-assistant server --help`
and each command's `--help`. What exists today:

- Fabric and NeoForge servers, with mods from Modrinth, or from a direct
  download link. Not Forge, and no CurseForge search.
- `find-mod`, `add-mod`, `update-mod` and `remove-mod`. Moving a server to a
  newer Minecraft, which changes every mod, is `server upgrade`, in the
  server management skill.

## How to work

- **Clarify intent first.** Restate the request in full, proper terms ("add
  Xaero's Minimap to family-survival, for players only") and ask whether
  that's what they meant.
- **Never assume who's playing.** Say "the people you play with" or
  "players" unless the person said otherwise.
- **Say what a change does to the world** before making it (below); the
  person decides.
- **Say what was looked at.** `find-mod` searches Modrinth only, and counts
  only the 50 most popular modpacks there. Present results as what was found
  there, never as everything that exists: a mod in none of the packs counted
  can still be good and widely used, and a good mod can be missing from
  Modrinth entirely.

## Finding a mod

When someone wants a kind of mod rather than a named one, run
`minecraft-assistant server find-mod <server> "<what>"`. It searches
Modrinth for mods with a build for the server's exact version and loader,
and ranks them by how many popular modpacks for that version and loader
include each.

- A **community pick** is in at least 20% of them: say it's what many pack
  authors chose, not a judgment of quality. Libraries are never picks.
- When there's no pick, say the choice is a matter of taste, and help weigh
  the options: what each does, how widely it's used, its side.
- **If the words miss,** search for the names you know: a "recipe viewer" is
  JEI, REI or EMI; "performance" mods include Sodium and Lithium.
- **"needs X (not in your pack)"** means the mod requires another mod that
  isn't a library, usually the base mod it's an add-on for (a Cobblemon or
  Create add-on, say). Adding it adds that too: say so, and ask whether they
  want the base mod, rather than suggesting it as if it stood alone.
- The first search in a week counts the modpacks, which takes a minute or two.

## Adding a mod

- `minecraft-assistant server add-mod <server> <mod>` adds the newest release
  for the server's exact Minecraft version and mod loader, with the mods it
  needs. Use the Modrinth project slug (`sodium`, `create-fabric`), as
  `find-mod` shows it.
- **A particular build,** such as a beta the person asks for:
  `--version <version>`. Say plainly that a beta can be less stable.
- **Side:** the default is `both`, unless Modrinth says one side isn't
  supported; a mod that another requires goes wherever that one goes, so a
  library a players' mod needs reaches players. Modrinth's side data can be
  wrong. If the person knows a mod is only for players' computers (a
  minimap, shaders, Sodium) or only for the server, pass `--side client` or
  `--side server`.
- **Mods not on Modrinth:** `minecraft-assistant server add-mod <server> <mod> --url <link>`
  adds a mod from its direct download link, such as a GitHub release or a
  CurseForge file's download link; `<mod>` is its name in the pack. If the
  same file is on Modrinth, it's taken from there. Otherwise say plainly:
  nothing adds what it requires (the output lists them; check they're in the
  pack), nothing can update it, and **a test run** is the way to check it.
  Prefer the Modrinth version of a mod whenever one exists.
- A refusal that a dependency needs updating names `--update-dependencies`.
  Ask first: updating a mod can change what's been built with it.
- A refusal that two mods can't be used together comes from Modrinth: say so,
  and help choose one.

## Updating a mod

`minecraft-assistant server update-mod <server> <mod>` moves a mod to its
newest release for the server, keeping its side; `--version <version>` picks
an exact one, even an older one when the newest misbehaves. `add-mod`
reports when a newer release exists.

Say plainly: an update can change what's been built with the mod, a
world-generation mod's changes only reach chunks generated from now on, and
`server rollback` is the way back while the deploy's snapshot is kept. A mod
added from a link can't be updated: remove it, then add the new link.

## Removing a mod

`minecraft-assistant server remove-mod <server> <mod>` refuses while another
mod needs it. **Say plainly before removing:** once people have used a mod,
removing it deletes everything built with it, and the way back is restoring
the world snapshot, losing play since.

## What a change does to the world

- **World-generation mods** only change chunks generated from now on; the
  world already explored stays as it was.
- **Removing a mod** deletes its blocks, items and creatures from the world.
- **Players' mods** (`client` side) don't touch the server: the deploy
  records them without a snapshot or restart, and players online don't
  matter. A mod moved from `both` to `client` still changes the server, which
  drops it.

## After a change

Recommend a test run for any mod added, updated or removed in a lived-in
world, then deploy, then give players the new pack: all three are in the
[server management skill](../minecraft-server-management/SKILL.md).
