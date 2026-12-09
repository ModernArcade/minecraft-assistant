---
type: decision
title: Community picks come from evidence, not curation
decided: 2026-12-09
stage: draft
reopen_trigger: the counted modpacks stop reflecting what people use, or a hand-picked signal is wanted beside them
---

# ADR-0027: Community picks come from evidence, not curation

## Summary

Minecraft Assistant keeps no list of recommended mods. A community pick is a
mod that many of the most popular Modrinth modpacks for the same Minecraft
version and mod loader include. It's counted on demand, dated, and always
shown with its evidence. The agent supplies the vocabulary for a search; the
tool supplies the evidence.

## Problem

People adding mods want to know which ones are the usual choice: which
minimap, which performance mods. Modrinth's search ranks by text match, so
small mods with the right words in their names come first. A hand-curated
catalog would answer the question, but someone has to keep it current, and
it goes stale with every Minecraft release ([ADR-0017](ADR-0017-lean-on-tools-not-readers.md)).

## Decision

We will rank mods by what modpack authors chose:

- For a Minecraft version and mod loader, the 50 most-downloaded Modrinth
  modpacks are read, and each mod they include is counted. The count is
  cached on this computer for a week, never kept in a worlds repository.
- `server find-mod` searches Modrinth for the server's version and loader
  and ranks the results by that share, then by downloads. A mod in at least
  20% of the counted packs, and not a library, is a **community pick**.
  Libraries are never picks: packs include them as dependencies, not as
  choices.
- When no result is a pick, it says so: the choice is a matter of taste.
- Words that don't match a mod's own description (a "recipe viewer" is JEI,
  REI or EMI) are the agent's to supply, by searching for the names it knows.
- Hand-picked recommendations, such as editors' picks, are not part of this.
  If they're wanted later, they're a separate, labeled signal with their own
  decision, and never change what a community pick means.

## Why

**No upkeep.** The evidence follows each Minecraft version and loader by
itself, and nobody maintains a list.

**Honest.** The share is shown with every result, with when it was counted,
and "no pick" is an answer.

**Better ranking.** In a trial on 1.21.1, searching "performance" put tiny
mods first by text match; ranked by pack share, the mods most packs use came
first.

## Tradeoffs

**Pros**
- Works for any version and loader with no list to keep.
- Distinguishes mods with similar downloads but very different adoption.

**Cons**
- The most-downloaded packs lean toward performance and lightweight,
  quality-of-life play, so content mods rarely become picks.
- Counting takes a minute or two, once a week, and about 150 requests.
- Modrinth only.

## Alternatives

- **A curated catalog of recommended projects** (the earlier design): the
  upkeep this decision avoids.
- **Downloads alone:** favors old and bundled mods, and can't tell a mod
  people choose from one packs pull in.

## References

- [ADR-0017](ADR-0017-lean-on-tools-not-readers.md)
- [server management: the commands](../design/server-management.md)
