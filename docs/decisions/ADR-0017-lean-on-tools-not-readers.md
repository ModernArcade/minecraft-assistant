---
type: decision
title: Lean on established tools; write in-project format readers only when needed and stable
decided: 2026-11-30
stage: provisional
reopen_trigger: an established tool covering a needed capability disappears, or an in-project reader needs repeated fixes
---

# ADR-0017: Lean on established tools; write in-project format readers only when needed and stable

## Summary

Anything that changes with Minecraft releases is handled by established
tools, such as Chunker, je2be, MCA Selector, itzg/minecraft-server and
packwiz. That includes block, item, biome and data-component formats. The
assistant writes its own reader for a Minecraft file format only when the
capability is really needed and no suitable tool exists, or when the format
is small and has stayed stable for years.

## Problem

Several useful features need to read Minecraft's own files: counting entities
for a before-and-after conversion comparison, for example. Every reader the
assistant owns is code that can break when Microsoft changes a format, and it
competes with tools whose maintainers already track every release. The owner
wants the assistant to stay easy to maintain.

## What changes, and what doesn't

**Avoid maintaining anything that changes with Minecraft releases.** Leave it
to established tools such as Chunker, je2be, MCA Selector,
itzg/minecraft-server and packwiz, whose maintainers track every release:

- block ids and block states;
- items and item components (data components);
- biomes and world generation;
- entity data beyond the id: attributes, AI, trades, equipment;
- recipes, loot tables, tags and registries;
- chunk section and palette layouts;
- data-version upgrade (DataFixer) logic.

**Narrow readers are acceptable where the format is stable.** As assessed on
2026-11-30:

| Reader | What it depends on | How often that changes | Risk |
|---|---|---|---|
| Java entity counts (built) | The Anvil region file format and each entity's `id` field | The region format has been stable since 2012. Entities moved to `entities/` once, in 1.17 (2021). LZ4 became an optional chunk compression once, in 1.20.5. | Low. It reads the container and one field, never block or item contents. |
| Bedrock entity counts (not built) | Google's LevelDB file format, Mojang's compression variant, the entity key layout, the `identifier` field | LevelDB has been unchanged for about a decade. Mojang's entity key layout changed once, in 1.18.30. | Low to moderate for the format. About 300 lines of parsing to own and debug, a real cost even if Microsoft never touches it. |

Neither reader touches what changes every release. The Bedrock reader is not
built: nothing needs it yet, and nothing is built speculatively.

## Decision

Before writing an in-project reader for a Minecraft format, we will:

1. Look for an established tool that provides the capability and can be
   driven headlessly.
2. Build a reader only if the capability is really needed, or if the format
   is small and stable. Stable means largely unchanged across several years
   of releases.
3. Keep any reader to the narrowest part of the format, such as a container
   layout and an identifier field. Never interpret block, item or
   data-component contents.

Current readers and their justification:

| Reader | Justification |
|---|---|
| Java `level.dat` and Anvil region files (chunk presence, entity ids) | Container format stable since 2012; reads only presence and `id` |
| Bedrock `level.dat` header and metadata | Small, stable header plus a few named fields |

Bedrock world-database (LevelDB) reading was deferred here until an
external tool had been sought. It was decided in
[ADR-0020](ADR-0020-bedrock-database-reader.md).

This was the owner's explicit choice.

## Why

**Microsoft changes the game constantly; containers rarely.** Tools built for
conversion and editing already absorb per-release changes. Duplicating that
work would create maintenance the project can't sustain.

**Narrow readers stay correct.** Reading only a container and an identifier
avoids the parts of the format that change every release.

## Tradeoffs

**Cons**
- Some useful comparisons wait until a suitable tool is found, such as a
  conversion's before-and-after entity counts for Bedrock sources.

## References

- [design/directive.md: Simplicity Requirements](../design/directive.md#simplicity-requirements)
