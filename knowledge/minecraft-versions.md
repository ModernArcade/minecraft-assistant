# Minecraft version numbers

Checked against Mojang's Java version manifest and a Bedrock 1.26.66 server
on 2026-11-30.

## Java Edition

- **Before 2026:** `1.major.minor`, ending with **1.21.11** (December 2025).
- **From 2026:** `year.drop.hotfix`. The first 2026 release is **26.1** (March
  2026), followed by hotfixes **26.1.1** and **26.1.2**, then drops **26.2**
  and **26.3**. The hotfix part is left out when it is zero.
- Versions compare numerically by part, so 26.1 is newer than 1.21.11.
  Trailing zeros don't matter: tools may write 26.3 as `26.3.0`.
- **Snapshots, pre-releases, and release candidates** (`25w14a`, `26.4-pre-2`,
  `1.21-rc1`) are test builds. The assistant converts and tests worlds on
  releases only, and refuses anything else.

## Bedrock Edition

Bedrock still uses `1.x.y`, with an optional fourth build number, as in
1.26.66.1. It jumped from **1.21.x** (up to 1.21.130) straight to **1.26.x**
to line up with the year.

## Matching eras across editions

| Bedrock | Java of the same era |
|---|---|
| 1.21.x and earlier, as 1.M.x | 1.M.x |
| 1.26.x | 26.x |

Converting a world to an older era than its own can't carry content added
since: blocks, items, and biomes newer than the target version. The
converter replaces or drops them. `world convert` warns when the target is
older than the source's era. Choose the version your Java server runs; prefer
the same era unless the server needs older, as modded servers often do.

## Why it matters elsewhere

- **Java runtime:** Minecraft 26.x needs Java 25. 1.20.5 to 1.21.11 need
  Java 21. 1.17 to 1.20.4 need Java 17.
- **No downgrades:** a world can be opened by its own version or newer, never
  older. Opening it in a newer version upgrades it permanently.
- **Chunker format names** follow the version: `JAVA_1_21_1`, `JAVA_26_1`,
  `JAVA_26_1_2`.
