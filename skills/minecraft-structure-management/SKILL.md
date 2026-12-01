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
- **Don't accept the Minecraft EULA for the user.** It's their choice, made
  with `--accept-eula` or in the settings file.
- The workbench needs the user's Minecraft username, given with `--op` or as
  `minecraft_player` in the settings file, and a normal Java client at the
  same version as the world. Suggest the optional WorldEdit CUI client mod
  (Fabric). It outlines the selection in game, which makes checking it easy.

## Copying a building

1. **Source world:**
   `minecraft-assistant world workbench start <source> --output <work-folder-a>`.
   The user joins the printed address (Multiplayer → Direct Connection).
2. Guide them in game:
   - stand at a spot that will be easy to match in the destination, such as
     the front door, because pastes are placed relative to where they stand;
   - `//wand` for a wooden axe, then **left-click** one corner block (pos1)
     and **right-click** the opposite corner block (pos2), covering the build
     from its lowest to its highest block. `//hpos1` and `//hpos2` select the
     block being looked at, for far corners. `//expand vert` covers the full
     height when unsure about foundations. Chat reports the selection size
     after each click;
   - `//copy`, or `//copy -e` to include armor stands, item frames and
     villagers;
   - `//schem save <name>`.
3. `minecraft-assistant world workbench stop <work-folder-a>`.
4. **Destination world:**
   `minecraft-assistant world workbench start <destination> --output <work-folder-b>`.
   In game:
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
   `minecraft-assistant world snapshot <destination> --output <dir>`.

## Afterwards

- Schematics stay in the shared folder (`structures/` in the worlds
  repository by default), so they can be pasted again later.
- Tell the user what was and wasn't checked. A passed load test means the
  world opens. Looking at the build in game is how they know the paste is
  right.
