# Trimming Java worlds

**Checked:** 2026-11-30, against MCA Selector 2.9 (desk research) and the Minecraft Wiki
**Upstream:** [MCA Selector releases](https://github.com/Querz/mcaselector/releases) · [MCA Selector wiki](https://github.com/Querz/mcaselector/wiki) · [Minecraft Wiki](https://minecraft.wiki/)

Trimming deletes chunks from a world copy. The next time a player comes near
a deleted chunk, Minecraft generates it fresh. That removes clutter such as
stray pillars and abandoned dirt huts, and lets old terrain catch up with
newer world generation.

Trimming has two modes: `minecraft-assistant world trim plan` followed by
`minecraft-assistant world trim apply`, or
MCA Selector's desktop app by hand. The `minecraft-world-trimming` skill
guides both. Details of the tool are in
[the MCA Selector evaluation](../docs/evals/mca-selector.md).

## Minecraft doesn't record who changed a chunk

There is no "edited by a player" flag. A chunk stores which blocks it holds,
not whether a player or world generation placed them. A village door and a
door you placed look identical. Every keep rule is therefore a heuristic.

## Keep rules

| Rule | Keeps | Misses |
|---|---|---|
| Protected regions (coordinates plus a buffer) | Exactly what you marked | Anything you didn't mark |
| Time spent nearby (`InhabitedTime`) | Bases, farms, places people spent time | Things built in passing. Also counts chunks people only lingered near. |

### Not supported yet: rules based on blocks

Keeping chunks that contain particular blocks (player-made blocks such as
beds or rails, or placed marker blocks) is parked
([roadmap](../docs/roadmap.md#later-extensions)). Facts to remember when it
is revisited:

- Generated structures contain "player" blocks: villages have beds and
  chests, and mineshafts have plain rails. A block rule would have to count
  only chunks players have visited.
- Strong signals that never generate naturally: lodestone, which is cheap
  since 1.21.5 and the best marker; powered, detector and activator rails;
  and lit Nether portals (`nether_portal`), which only lighting or travel
  creates.
- MCA Selector 2.9's block filter matches nothing on Minecraft 26.x worlds,
  because 26.x changed how chunks store their block list
  ([trial](../docs/evals/mca-selector.md#hands-on-trial)).

## Converted worlds: time-based rules may not work

A world converted from Bedrock may not carry reliable `InhabitedTime`.
Bedrock tracks it differently, and converters may reset it.

- **Before relying on time-based rules for a converted world, check whether
  it has any time data at all.** If every chunk reports zero, the time rules
  would delete everything that isn't protected or doesn't hold a player-made
  block.
- **For a converted world, protected regions are the safe choice.**
- Chunker's Java output doesn't write `InhabitedTime`, per its source, so
  converted chunks read as zero, and a time-based rule would delete every
  converted chunk not kept by another rule. A world that has been played
  since conversion builds up time again. See
  [the MCA Selector evaluation](../docs/evals/mca-selector.md).

## Check that a rule can work before trusting it

A rule that silently matches nothing keeps nothing. Combined with a delete,
it would remove what it was meant to protect. Before relying on a rule,
check that the world can support it:

- **Time rules:** if no chunk has any `InhabitedTime`, which is typical after
  a conversion, time rules can't distinguish anything.
- **Chunks the tool can't read are kept.** On a 26.x world, MCA Selector
  2.9 couldn't evaluate about a third of the chunks in a test world, mostly
  partly generated ones. They match no query, so they are never deleted. A
  trim reports how many chunks it couldn't evaluate.

## Marking protected areas without hunting for coordinates

From easiest to most hands-on:

1. **Paint them on a map, in MCA Selector's desktop app.** It shows the world
   from above, and you click or drag to select chunks while seeing your bases,
   roads and farms. Selections can be exported to a file, which can become
   protected regions. That bridges the desktop and command-line modes.
2. **Read coordinates in game.** Press F3 at two opposite corners of an area
   and note X and Z. The most precise option, and the most tedious.
3. **Later options:** a web map such as BlueMap to draw areas, importing
   land claims from a claims plugin such as FTB Chunks, or marker blocks once
   block rules are supported.

## MCA Selector's desktop app

Untested here; taken from MCA Selector's wiki for version 2.9.

- **Opening:** File → Open World, choose the world folder, then a dimension.
  **Open only a copy:** deleting is instant, edits the files in place, and has
  no undo.
- **Selecting:** left-drag selects chunks, right-drag deselects, and Shift
  paints. Zoom out to select whole regions.
- **Selection menu:** Invert, Export selection, Import selection, and Delete
  selected chunks. Exported selections work with
  `minecraft-assistant world protect --selection` and with the command-line
  trim's plan files.
- **Filter dialog:** queries such as `InhabitedTime < "5 minutes"`. Don't use
  the block (`Palette`) filter on 26.x worlds; see above.

## After trimming

- Deleted chunks regenerate with the current Minecraft version. Where new
  terrain meets old terrain there can be seams: a cliff edge or an abrupt
  biome change. Protected-region buffers keep the seams away from builds.
- Trim a working copy, load-test it with `minecraft-assistant world test`,
  and keep the snapshot of the original until the trimmed world has been
  played on.
