# Copying structures between Java worlds

**Checked:** 2026-11-30, against WorldEdit 7.3.8 (Minecraft 1.21.1) and 7.4.6 (26.3) for Fabric
**Upstream:** [WorldEdit releases](https://modrinth.com/plugin/worldedit/versions) · [WorldEdit documentation](https://worldedit.enginehub.org/en/latest/)

WorldEdit doesn't move things between worlds directly. It goes through a
**schematic**, a file holding a copied area.

## How WorldEdit copies

- **Selecting:** `//wand` gives a wooden axe. Left-click a block to set
  pos1 and right-click to set pos2. `//hpos1` and `//hpos2` use the block
  you're looking at; `//pos1` and `//pos2` use the block you stand on.
  `//expand vert` extends the selection to the world's full height. The
  optional client mod WorldEdit CUI outlines the selection in game.
- `//copy` copies the selected area
  to your clipboard on that server: blocks with their orientation, chest
  contents, sign text and banner patterns. `//copy -e` also copies entities
  such as armor stands, item frames and villagers.
- `//schem save <name>` writes the clipboard to a `.schem` file in the
  server's schematics folder. `//schem load <name>` reads it back.
- `//paste` places the clipboard relative to where you stand, the same way it
  was relative to you when you copied it. So **where you stand when copying
  matters.**
  - `//paste -a` skips air, so the paste doesn't carve an empty box into the
    destination.
  - `//paste -e` includes entities.
- `//rotate 90` and `//flip` change orientation before pasting. `//undo`
  reverses the last change.

Moving between worlds depends on where they are:

| Situation | How |
|---|---|
| Single player, WorldEdit as a client mod | Save a schematic, quit, open the other world, load it |
| Both worlds on one server | Teleport between them. Needs a multi-world plugin such as Multiverse on Paper; vanilla, Fabric and NeoForge servers run one world each |
| Two servers | Save on one, copy the `.schem` file to the other server's schematics folder, load it there |

## The workbench

`minecraft-assistant world workbench start` makes a verified copy of a world
and opens it on a disposable server with only Fabric API and WorldEdit, at
exactly the world's own version. Every workbench shares one schematics folder.
By default it's `structures/` in the worlds repository, so schematics are
kept and versioned. A copy from world A to world B is two workbench sessions,
one on each world. The original worlds are never opened.

## Limits

- **Mods:** a world or schematic containing blocks from mods needs those mods
  wherever it's opened or pasted; otherwise the blocks are deleted. The
  workbench refuses worlds whose data packs name a mod.
- **Versions:** WorldEdit upgrades schematics from older versions when
  pasting into newer worlds. Newer into older is not supported.
- **Size:** very large areas need more memory. Split them, or use
  FastAsyncWorldEdit.
- **Things outside the copied area don't come along:** map item contents,
  scoreboards, and villagers' links to beds or job sites outside the box.
- **`WasModded`:** opening a world on any non-vanilla server, including the
  workbench, sets `WasModded` in `level.dat`. It has no effect on gameplay or
  Java advancements. Resetting it is a possible later feature.
