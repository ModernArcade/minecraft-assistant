# MCA Selector for Trimming

**Status:** Evaluation — dated snapshot, findings as of 2026-11-30 (not updated as implementation proceeds; see [ADR-0012](../decisions/ADR-0012-living-designs-dated-evals.md))
**Delivery scope:** [roadmap.md](../roadmap.md) · **Decisions:** [decisions/](../decisions/README.md)

Desk research for roadmap M4. Nothing was downloaded or run. Claims are
tagged **documented** (project docs or the Minecraft Wiki), **source** (read in
code), **reported** (issues), or **unknown**. The broader tool comparison is in
[world-trimming-tools.md](world-trimming-tools.md).

## Release

- **2.9**, released 2026-09-15, supports Minecraft up to 26.3. Earlier releases:
  2.8 (26.2) and 2.7 (26.1). The jar is `mcaselector-2.9.jar`, SHA-256
  `8e35eaa6a5119ce711b53530c22aaac531332e8fdffda2357d16eb6f52327267`. MIT
  licensed. (documented)
- Needs Java 21 or newer. The plain jar excludes JavaFX; the native installers
  bundle it. (documented, source)

## Headless mode

Any command-line argument switches to CLI mode:
`java -jar mcaselector.jar --mode <mode> --world <dir> …`. (documented)

| Mode | Use |
|---|---|
| `select --query "<q>" --output sel.csv [--radius N]` | Writes matching chunks to a selection file |
| `delete --query "<q>"` or `--selection sel.csv` | Deletes in place. No dry run, no confirmation |
| `export --output <dir>` | Copies chunks out |
| `defragment` | Removes empty space from region files |

- `select`, `delete`, `export`, `import` and `defragment` don't touch JavaFX, so
  they should run on a plain Java runtime without a display. (source; one open
  issue reports a display error, but in `cache` mode, which needs JavaFX by
  design) **Unverified hands-on.**
- **It always exits with code 0**, even on failure. Errors are printed as
  `error: …` on standard output. (source)
- No count or inspect mode. A selection file lists whole regions as one line,
  so counting lines doesn't count chunks. (source)

## Query language

`<Field> <comparator> <value>`, combined with `AND` and `OR` (AND binds
tighter). Parentheses group conditions, and `!( … )` negates a group.
(documented, source)

| Field | Notes |
|---|---|
| `InhabitedTime` | Ticks, or a duration such as `"5 minutes"` |
| `Palette` | `intersects` (any of), `contains` (all of), `=` |
| `Entities`, `Structures` | `intersects` and `contains`. `Structures` matches references only |
| `xPos`, `zPos`, `Circle`, `Selection` | Coordinates and existing selections |
| `LastUpdate`, `DataVersion`, `Status`, and others | |

- **Block lists have no wildcards or patterns.** `*_bed` doesn't work; every
  bed must be listed. (source)
- **Unknown block names are silently dropped.** A typo quietly weakens a
  protection rule. Names are checked against a `blocks.json` bundled in the
  jar. (source)

## Selection files

Semicolon-separated lines. `rx;rz` selects a whole region; `rx;rz;cx;cz`
selects one chunk. An optional first line, `inverted`, inverts the selection.
No comments or blank lines. The desktop app's Export selection writes the
same format, so a selection painted on the map can drive a headless delete.
(documented, source)

## Desktop app

File → Open World, choose a dimension. Left-drag selects chunks, right-drag
deselects, and Shift paints. The Selection menu offers invert, export,
import, delete and export chunks. The filter dialog shows its query as text
that can be copied into `--query`. **Deleting is instant and irreversible,
and edits the world files in place.** No undo is documented. (documented)

## Blocks that generate naturally

| Block | Placed by world generation? |
|---|---|
| `lodestone` | **No**; only found as chest loot. Its recipe uses an iron ingot instead of netherite since 1.21.5, so it's cheap |
| `powered_rail`, `detector_rail`, `activator_rail` | **No**; loot only |
| shulker boxes | No natural placement found (partial read) |
| `jukebox` | No natural placement listed (partial read) |
| `nether_portal` (lit) | Not in ruined portals. Travel creates a lit portal at the destination, which is still player-caused |
| plain `rail` | Yes: mineshafts and woodland mansions |
| beds | Yes: villages, igloos, trial chambers |
| signs | Yes: igloos, taiga villages |
| chests | Yes: many structures |
| `trapped_chest` | Yes: woodland mansions |
| barrels | Yes: villages, trial chambers, camps |
| concrete | Red and white in trial chambers |
| wool | Yes, in several structures |

## InhabitedTime

- Counts the ticks players have spent in or near a chunk. It rises faster
  with more players. The exact radius is unclear, and updates are reported as
  erratic. (documented, reported)
- **Chunker's Java writers don't write it** (source; the writers for 1.19.3
  and later were not checked). Converted chunks therefore read as zero, so a
  time-based trim would delete every converted chunk.
- Bedrock has no equivalent per-chunk field. (documented)

## Hands-on trial

Run on 2026-11-30 with MCA Selector 2.9 in `eclipse-temurin:21.0.13_9-jre`:
no JavaFX, no display, no network. It used freshly generated worlds, one at
1.21.1 and one at 26.3, with a 6×6-chunk area force-loaded and no players.

| Question | Result |
|---|---|
| Headless in a plain Java container | **Works**, if `HOME` is writable. It writes a cache there |
| Exit code on failure | **Always 0**, including for a bad query or an unknown mode. Errors appear only as `error:` lines |
| Finds 26.x worlds by itself | **No.** It reports "no region folder detected". Pass `--region`, `--entities` and `--poi` for `dimensions/minecraft/overworld/` explicitly |
| Misspelled block name | **Refused with an error.** The desk research said names are silently dropped; that is not true in 2.9 |
| Block or entity names containing `_` | Must be double-quoted: `Palette intersects "nether_portal"`. Several names go in one quoted, comma-separated list |
| `--radius 2` | Widens the selection in a circle: 1 chunk becomes 21 |
| `Entities intersects "chest_minecart"` on 26.3 | Works, and finds the generated mineshaft's chest minecarts |
| Lodestone or lit portals in a fresh world | None |
| `InhabitedTime` in a world no player has entered | 0 everywhere |
| **`Palette` filter on 26.3** | **Matches nothing, with no error.** 26.x section palettes store plain strings, or compounds keyed `id` instead of `Name`; 2.9 still reads `Name`. It works on 1.21.1. A block rule on a 26.x world would silently keep nothing |
| Selection lines vs chunks | A fully matched region is one `rx;rz` line, so line counts aren't chunk counts |
| Chunks it can evaluate on 26.3 | **Not all.** A coordinate query outside an 8×8 area matched 1,042 of the 1,489 chunks there, with no error. The other 447, mostly partly generated, match no query in either direction, so they are never deleted |
| `delete --selection` from a `select` file | Deletes exactly the selected chunks |
| `defragment` mode | **Not in 2.9** ("invalid mode"); the wiki is out of date |
| Deleted copy loads | Yes. `world test` passed all four checks on the trimmed 26.3 copy |

## Assessment

A headless trim is feasible with `select`, then `delete --selection`, then
`defragment`, on a working copy, if it is wrapped defensively. The trial adds
these requirements: pass the dimension folders explicitly, quote names, and
self-check every filter before trusting it, and report how many chunks the filter could not evaluate. Those chunks are kept. Every overworld has bedrock in its
full chunks, so a `bedrock` query that matches nothing means block filtering is
broken for that world.

- pin the jar by checksum;
- treat any `error:` line as failure;
- validate block names before building a query.

Never use `cache` or `image`, which need a display.

**Questions only a hands-on test can settle:**

1. Do `select` and `delete` run in a plain Java container with no display?
2. Does `--radius` widen the selection?
3. Do 26.x worlds parse correctly?
4. Does the `Entities` filter read the 1.17+ `entities/` folder?
5. What do real Chunker conversions carry for `InhabitedTime`?
6. Does a marker block such as lodestone ever appear in a freshly generated,
   unplayed world?
