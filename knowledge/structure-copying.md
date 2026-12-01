# Copying structures between Java worlds

**Checked:** 2026-11-30, against WorldEdit 7.3.8 (Minecraft 1.21.1) and 7.4.6 (26.3) for Fabric, and Litematica 0.19.61 (1.21.1) and 0.29.2 (26.3)
**Upstream:** [WorldEdit releases](https://modrinth.com/plugin/worldedit/versions) · [WorldEdit documentation](https://worldedit.enginehub.org/en/latest/) · [Litematica releases](https://modrinth.com/mod/litematica/versions) · [Litematica issues](https://github.com/maruohon/litematica/issues)

WorldEdit doesn't move things between worlds directly. It goes through a
**schematic**, a file holding a copied area.

## How WorldEdit copies

- **Selecting:** mark two opposite corners of a box around the build. See
  [Selecting a build](#selecting-a-build) for the ways to do it.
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

## Selecting a build

A selection is a box defined by two opposite corners, **pos1** and **pos2**.
Every method sets those two corners; they differ in how you point at them.

| Method | How | Best for | Watch out |
|---|---|---|---|
| **The wand** | `//wand` gives a wooden axe. Left-click a block for pos1, right-click a block for pos2 | Most builds. You touch the exact corner blocks | You must reach both corners. Clicking breaks nothing while holding the wand |
| **Looking at a block** | `//hpos1`, then `//hpos2`, while looking at each corner block | Tall or wide builds, and corners that are hard to reach | Easy to hit the wrong block at long range. Check the size afterwards |
| **Where you stand** | Stand on a corner block, then `//pos1`; move, then `//pos2` | Flying around a build in creative | Selects the block at your feet, so climb or fly to each corner |
| **Typed coordinates** | `//pos1 120,60,-340` and `//pos2 160,95,-300`, with x,y,z from F3 | Exact boxes, or corners you've written down | Coordinates are easy to mistype. Check the size afterwards |

Adjusting a selection, whichever method you used:

- `//size` shows the selection's size and number of blocks: a quick check
  before copying.
- `//expand vert` stretches the box from the bottom of the world to the top,
  when you're unsure how deep foundations or basements go. `//expand 5 up`,
  `//expand 3 north` and similar grow one side; `//contract` shrinks one.
- `//shift 2 east` moves the whole box without changing its size.

**Seeing the selection:** the optional client mod **WorldEdit CUI** (for
Fabric) outlines the box in game. It's installed on your own client only.
Without it, chat reports the size after each corner is set.

## Previewing before you paste

| Option | How | Good for | Watch out |
|---|---|---|---|
| **Paste and undo** (the default) | `//paste -a`, look at it, `//undo` if wrong, move, paste again | Most builds. On a workbench copy every attempt is safe | Can get tedious for large or fiddly placements |
| **Outline the paste** | `//paste -a -s` selects the pasted area; WorldEdit CUI then outlines it | Checking exactly what a paste covered before deciding to keep it | Needs the WorldEdit CUI client mod to see the outline |
| **Litematica ghost preview** | A client-side Fabric mod, with MaLiLib. Load the schematic and it appears as a see-through ghost you can move and rotate before anything is placed | Big or fiddly placements, such as fitting into terrain or a street grid; rebuilding by hand in survival, with a materials list | Installed on your own client at the world's version, never on the server. **Loading WorldEdit `.schem` files is reported as unreliable** (open upstream issues); untested here. Litematica works best with its own `.litematic` files |

With Litematica, once the ghost is where it should be, either stand at the
matching spot and `//paste -a`, or build it by hand following the ghost.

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

## Where a paste lands

`//copy` remembers where you stood, relative to the build: the anchor. Every
paste puts the build back with the same relative position from where you
stand then, so a copy made while standing one block up pastes one block low.
`minecraft-assistant structure anchor` writes a copy anchored at a corner
you choose. If the build includes ground layers, you stand on that corner's
ground block and the build's ground replaces yours; if it doesn't, you stand
at the corner and the build sits on the ground.

## Sharing a structure

A schematic saved with `//schem save` holds more than the build: WorldEdit
records the coordinates it was copied from and the date, and the format can
also hold an author and a name. In your own worlds repository that's useful:
`//paste -o` pastes a build back at exactly its original spot. Shared, it
tells others where the build is in your world.

Keep originals as saved, and share a scrubbed copy:
`minecraft-assistant structure scrub <schematic> --output <folder>` writes
one with those fields removed and the blocks untouched. Mark the file you
share, not the one you keep: every save starts out unscrubbed.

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
