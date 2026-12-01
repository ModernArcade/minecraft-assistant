---
name: minecraft-structure-management
description: Copy a building or other structure from one Java Minecraft world to another with WorldEdit, using the minecraft-assistant workbench so the original worlds are never touched. Use when someone wants to move, duplicate, or bring a build from one world into another, save a build as a schematic, or asks how WorldEdit copying works.
---

# Copying structures between Java worlds

The workbench commands (`minecraft-assistant world workbench start` and
`minecraft-assistant world workbench stop`) give the user a disposable
WorldEdit server on a copy of a world. **The user does the copying in game;
you guide them.** Read
[how structure copying works](../../knowledge/structure-copying.md), and check
its **Upstream** links for WorldEdit releases newer than its **Checked** date
([ADR-0019](../../docs/decisions/ADR-0019-dated-knowledge.md)).

**Only use commands that exist.** Check
`minecraft-assistant world workbench --help` and each command's `--help`.

## Before starting

- **Both worlds must be Java, and free of blocks from mods.** The workbench
  refuses modded worlds, because a server without those mods would delete
  their blocks. Don't suggest working around this.
- **Stop any server running either world.**
- **Put disposable work in the scratch folder:** test conversions,
  workbench copies made to try something, test schematics. `minecraft-assistant
  config show` gives it as `scratch_dir`. Don't ask where such work should go.
- **Don't accept the Minecraft EULA for the user.** Servers need it
  (https://aka.ms/MinecraftEULA). Ask once. When the user accepts, add
  `minecraft_eula: accepted` to their settings file
  ([install guide: Save your settings](../../docs/install.md#save-your-settings)),
  so they aren't asked again. Use `--accept-eula` only when they'd rather
  accept for a single run.
- **Find the user's Minecraft username.** The workbench makes that player
  operator. Follow these steps in order:
  1. If `minecraft-assistant config show` lists `minecraft_player`, use it.
  2. Otherwise look for it in the game's logs: the line
     `Setting user: <name>` in `logs/latest.log` of each Prism instance, or
     of the official launcher's game folder
     ([where they are](../../knowledge/debugging-in-game.md#where-the-screenshots-and-logs-are)).
     Read only that line, with a search such as
     `grep -h "Setting user:" <folder>/logs/latest.log`, never the
     launcher's account files, which hold sign-in tokens.
  3. **Ask the user to confirm it**: "Your Minecraft username looks like
     <name>. Is that right?" If several names turn up, list them and ask
     which. If none does, ask for it.
  4. Once confirmed, offer to save it as `minecraft_player` in their settings
     file ([install guide: Save your settings](../../docs/install.md#save-your-settings)),
     so it isn't asked again. Otherwise pass it with `--op`.

  The username is the user's own information: use it in the session only,
  never write it anywhere else.
- The workbench needs a normal Java client at the same version as the world.
  Suggest the optional WorldEdit CUI client mod (Fabric). It outlines the
  selection in game, which makes checking it easy.

- **Always give in-game commands ready to copy and paste**: in a code block,
  one command per line, with the real names and numbers filled in
  (`//schem load gazebo-azalea`, not `//schem load <name>`), and a line
  before it saying where to stand. Players type these into chat, so a typo
  costs a retry.

## Copying a building

1. **Source world:**
   `minecraft-assistant world workbench start <source> --output <work-folder-a>`.
   The user joins the printed address (Multiplayer → Direct Connection).
2. `workbench start` prints a short WorldEdit cheatsheet. Show it to the
   user before they start, and keep to its commands where you can. Then
   guide them in game:
   - stand at a spot that will be easy to match in the destination, such as
     the front door, because pastes are placed relative to where they stand;
   - **Explain the ways to select the build, then ask which one they want
     to use.** The methods are in
     [Selecting a build](../../knowledge/structure-copying.md#selecting-a-build):
     the wand (touch each corner), looking at a block (`//hpos1` and
     `//hpos2`), where they stand (`//pos1` and `//pos2`), and typed
     coordinates. Give each method's strength in one line, recommend the wand
     unless the build is huge or the corners are hard to reach, and wait for
     their choice. Then guide them through that method only.
   - Whatever the method, the box must cover the build from its lowest to its
     highest block. Suggest `//expand vert` if they're unsure about
     foundations, and `//size` to check before copying;
   - `//copy`, or `//copy -e` to include armor stands, item frames and
     villagers;
   - `//schem save <name>`.
3. `minecraft-assistant world workbench stop <work-folder-a>`.
4. **Destination world:**
   `minecraft-assistant world workbench start <destination> --output <work-folder-b>`.
   In game:
   - **Explain the ways to preview the paste, then ask which one they want.**
     The options are in
     [Previewing before you paste](../../knowledge/structure-copying.md#previewing-before-you-paste):
     paste and undo (the default, safe on the copy), outlining the paste with
     WorldEdit CUI, and a Litematica ghost preview. For Litematica, say it goes
     on their own client, and that loading WorldEdit `.schem` files is
     reported as unreliable. Wait for their choice;
   - stand where the reference spot should go;
   - `//schem load <name>`;
   - `//rotate 90` if needed;
   - `//paste -a` to keep the existing terrain around it (add `-e` for
     entities);
   - look it over, and `//undo` if it's wrong.
5. `minecraft-assistant world workbench stop <work-folder-b>`.
6. Check and record the result:
   - `minecraft-assistant world test <work-folder-b>`;
   - `minecraft-assistant world add <work-folder-b> --id <id> --parent <destination-id>`.
7. The user decides when to swap the edited copy in for the real world.
   Suggest they keep a snapshot of the original:
   `minecraft-assistant world snapshot <destination>`.

## Afterwards

- Schematics stay in the shared folder (`structures/` in the worlds
  repository by default), so they can be pasted again later.
- **Offer to anchor a saved structure at a corner**, so it pastes where the
  user expects. Ask two things: which corner they'd like to stand on
  (north-east unless they'd rather north-west, south-west, or south-east; F3
  shows which way they face), and whether the build includes ground under it, and how many
  layers. `structure anchor` reports how full the bottom layer is: a full one
  is usually ground, so ask about it, and if it warns, take that up with the
  user. Then `minecraft-assistant structure anchor <schematic> --output <folder> --ground <layers> --air-above 1`, adding `--corner <corner>` for any corner but north-east. The layer of air clears whatever is above the build when it's pasted; leave it out only if the user wants to keep what's there.
  With ground, they stand on the corner's ground block to paste, using plain
  `//paste` so the build's ground replaces theirs; without, they stand at the
  corner.
- **To share a structure, always scrub it first; never share an original.**
  `minecraft-assistant structure scrub <schematic> --output <folder>` writes
  a copy without where and when it was saved, into the folder it's going to.
  Keep the original: it can be pasted back at its exact spot. A scrubbed
  copy can't, so don't scrub the only copy.
- Tell the user what was and wasn't checked. A passed load test means the
  world opens. Looking at the build in game is how they know the paste is
  right.
