---
name: minecraft-world-trimming
description: Help someone trim a Java Minecraft world, deleting unwanted chunks so they regenerate fresh, either with the minecraft-assistant command line or by guiding them through MCA Selector's desktop app. Use when someone wants to shrink a world, clean up stray pillars or abandoned builds, reset unexplored areas, refresh terrain after an upgrade, or decide which parts of a world to keep.
---

# Trimming a Java world

Trimming deletes chunks. The next time a player comes near a deleted chunk,
Minecraft generates it fresh. Your job is the judgment: help the user decide
what to keep, choose a mode, and review the result with them. Read
[how trimming works](../../knowledge/world-trimming.md) first, and check its
**Upstream** links for MCA Selector releases newer than its **Checked** date
([ADR-0019](../../docs/decisions/ADR-0019-dated-knowledge.md)).

**Only use commands that exist.** Check `minecraft-assistant world trim --help`
and each command's `--help` before using a flag.

## Rules you must follow

- **Never trim the only copy, or a live world.** The command line always
  trims a copy. In the desktop app, open only a copy made with
  `minecraft-assistant world copy`: the app deletes instantly, in place, with
  no undo.
- **Make sure a verified snapshot of the original exists** before anything is
  deleted.
- **Put disposable work in the scratch folder:** test conversions,
  workbench copies made to try something, test schematics. `minecraft-assistant
  config show` gives it as `scratch_dir`. Don't ask where such work should go.
- **Don't accept the Minecraft EULA for the user.** Servers need it
  (https://aka.ms/MinecraftEULA). Ask once. When the user accepts, add
  `minecraft_eula: accepted` to their settings file
  ([install guide: Save your settings](../../docs/install.md#save-your-settings)),
  so they aren't asked again. Use `--accept-eula` only when they'd rather
  accept for a single run.

## Decide what to keep

Ask about their bases, farms, roads, rail lines, portals and anything else
they care about, in every dimension.

- **Protected areas** are kept exactly, plus a buffer (default 32 blocks).
  Help them mark each one, from easiest to most precise:
  - **Paint it in MCA Selector**, then add it:
    `minecraft-assistant world protect <world-id> --name <id> --selection <file>`.
    In the app, select chunks with left-drag, then Selection → Export
    selection.
  - **Use coordinates** from F3 in game:
    `minecraft-assistant world protect <world-id> --name <id> --from <x,z> --to <x,z>`.
- **Time spent nearby:** chunks players spent at least 5 minutes near are
  kept, a default set in the settings file. Check that the world has play
  time recorded with `minecraft-assistant world inspect <path> --play-time`.
  **Converted worlds have none**, so only protected areas apply to them; make
  sure the user knows that.
- Rules based on blocks (beds, rails, marker blocks) are not supported. If
  asked, explain why, using the knowledge page.

Protected areas need a recorded world: `minecraft-assistant world add <path> --id <id>`.

## Command-line mode

1. Stop the server.
2. Plan: `minecraft-assistant world trim plan <path> --output <plan-folder>`.
   Nothing is deleted.
3. Review the plan with the user: what will be deleted and kept per
   dimension, any warnings, and the unreadable chunks, which are always kept.
   To see it on a map, open the world in MCA Selector and use Selection →
   Import selection with the dimension's `.csv` from the plan folder.
4. Apply it to a copy:
   `minecraft-assistant world trim apply <path> --plan <plan-folder> --output <new-folder>`.
   It takes a verified snapshot first, into `snapshots_dir`.
   Add `--id <id>` to record the trimmed world, linked to the original.
5. All five checks must pass. A failed check means the trimmed copy must not
   be used.

## Desktop mode, done by hand in MCA Selector

1. Stop the server, then
   `minecraft-assistant world snapshot <path>` and
   `minecraft-assistant world copy <path> --output <copy>`.
2. In MCA Selector: File → Open World, choose **the copy**, and pick the
   dimension.
3. Select the chunks to **keep**: left-drag to select, right-drag to
   deselect, Shift to paint. Selection → Import selection can load a
   protected area's `.csv` from the worlds repository.
4. Selection → Invert, so the chunks to delete are selected, then
   Selection → Delete selected chunks. It deletes immediately.
5. **On Minecraft 26.x worlds, don't use the app's block ("Palette")
   filter.** As of MCA Selector 2.9 it matches nothing on 26.x. The time
   filter (`InhabitedTime`) works.
6. Check the result: `minecraft-assistant world test <copy>`, then record it
   with `minecraft-assistant world add <copy> --id <id> --parent <original-id>`.

## Afterwards

- Deleted chunks regenerate with the current Minecraft version, so seams can
  appear at the borders. Buffers keep them away from builds.
- Keep the original snapshot until the trimmed world has been played on for a
  while.
- Report what was checked and what wasn't. A passed load test means the world
  opened and loaded around spawn; builds should still be visited in game.
