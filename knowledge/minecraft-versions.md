# Minecraft version numbers

**Checked:** 2026-11-30, against Mojang's version manifest (latest Java release 26.3) and a Bedrock 1.26.66 server
**Upstream:** [Java version manifest](https://piston-meta.mojang.com/mc/game/version_manifest_v2.json) · [Java Edition version history](https://minecraft.wiki/w/Java_Edition_version_history) · [Bedrock Edition version history](https://minecraft.wiki/w/Bedrock_Edition_version_history)


## Java Edition

- **Before 2026:** `1.major.minor`, ending with **1.21.11** (December 2025).
- **From 2026:** `year.drop.hotfix`. The first 2026 release is **26.1** (March
  2026), followed by hotfixes **26.1.1** and **26.1.2**, then drops **26.2**
  and **26.3**. The hotfix part is left out when it is zero.
- Versions compare numerically by part, so 26.1 is newer than 1.21.11.
  Trailing zeros don't matter: tools may write 26.3 as `26.3.0`.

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
