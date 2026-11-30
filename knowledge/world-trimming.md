# Trimming Java worlds

**Checked:** 2026-11-30, against MCA Selector 2.9 (desk research) and the Minecraft Wiki
**Upstream:** [MCA Selector releases](https://github.com/Querz/mcaselector/releases) · [MCA Selector wiki](https://github.com/Querz/mcaselector/wiki) · [Minecraft Wiki](https://minecraft.wiki/)

Trimming deletes chunks from a world copy. The next time a player comes near
a deleted chunk, Minecraft generates it fresh. That removes clutter such as
stray pillars and abandoned dirt huts, and lets old terrain catch up with
newer world generation.

This page collects what we know so far. The MCA Selector research for
roadmap M4 will add the tool walkthrough.

## Minecraft doesn't record who changed a chunk

There is no "edited by a player" flag. A chunk stores which blocks it holds,
not whether a player or world generation placed them. A village door and a
door you placed look identical. Every keep rule is therefore a heuristic.

## Keep rules

| Rule | Keeps | Misses |
|---|---|---|
| Protected regions (coordinates plus a buffer) | Exactly what you marked | Anything you didn't mark |
| Time spent nearby (`InhabitedTime`) | Bases, farms, places people spent time | Things built in passing. Also counts chunks people only lingered near. |
| Player-made blocks | Builds that contain those blocks | Edits made only with natural blocks: dug holes, dirt pillars, removed grass |

### Generated structures contain "player" blocks

Villages generate beds, doors and chests. Dungeons, temples and shipwrecks
generate chests. Mineshafts generate plain rails across huge underground
areas. A block rule on its own keeps all of these.

The fix is to count player-made blocks only in chunks where players have
spent at least a little time. Placing a block requires a player nearby, which
raises `InhabitedTime`. A never-visited village has none, so it gets trimmed.
A visited village keeps its generated blocks.

Blocks that never generate naturally are the strongest signals: powered,
detector and activator rails, signs, and shulker boxes. Name block families
by pattern (`*_bed`, `*_sign`) rather than listing each wood type, so new
variants are caught without updating a list.

### Lit Nether portals are a player signal

- The purple portal block (`nether_portal`) only exists when a portal is lit.
- Ruined portals generate naturally but unlit: obsidian, crying obsidian,
  netherrack, magma and gold, never the lit block.
- Travelling through a portal makes the game create a matching lit portal on
  the other side. That is player-caused too.

So a chunk containing `nether_portal` means someone lit or used a portal
there. Confirmed against the Minecraft Wiki
([Ruined portal](https://minecraft.wiki/w/Ruined_portal),
[Nether portal](https://minecraft.wiki/w/Nether_portal_(block))).

### Good marker blocks

To mark a chunk to keep by placing a block, use one that never generates
naturally. **Lodestone** is the best choice. World generation never places it;
it appears only as chest loot. Since 1.21.5 its recipe uses an iron ingot
instead of netherite, so it's cheap.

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

- **Block rules:** every overworld has bedrock in its full chunks. If a
  `bedrock` query finds no chunks, block filtering is broken for this world.
  As of 2026-11-30, MCA Selector 2.9's block filter matches nothing on
  Minecraft 26.x worlds, because 26.x changed how chunks store their block
  list. This affects the desktop app's filter too.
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
2. **Marker blocks, placed in game.** Walk around and place a marker block at
   everything you want kept. A trim rule keeps every chunk containing the
   marker, plus a buffer. MCA Selector can already select chunks by the blocks
   they contain. The marker must be a block that never generates naturally;
   which block to use is still to be decided.
3. **Read coordinates in game.** Press F3 at two opposite corners of an area
   and note X and Z. The most precise option, and the most tedious.
4. **Later options:** a web map such as BlueMap to draw areas, or importing
   land claims from a claims plugin such as FTB Chunks. Useful once servers
   are involved.

## After trimming

- Deleted chunks regenerate with the current Minecraft version. Where new
  terrain meets old terrain there can be seams: a cliff edge or an abrupt
  biome change. Protected-region buffers keep the seams away from builds.
- Trim a working copy, load-test it with `minecraft-assistant world test`,
  and keep the snapshot of the original until the trimmed world has been
  played on.
