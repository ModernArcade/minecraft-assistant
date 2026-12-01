---
type: decision
title: Shared example content lives in a starter worlds repository, minecraft-worlds-starter
decided: 2026-12-01
stage: provisional
reopen_trigger: the starter needs code of its own beyond validation, or its content outgrows one repository
---

# ADR-0021: Shared example content lives in a starter worlds repository, minecraft-worlds-starter

## Summary

Reusable example content, such as modpacks, structures and recommended worlds,
lives in its own public repository, `ModernArcade/minecraft-worlds-starter`.
It is an ordinary worlds repository and a GitHub template: people start their
own worlds repository from it and change it freely. The assistant repository
holds no example worlds repository.

## Problem

The designs planned a "bundled reference worlds repository" at
`examples/minecraft-worlds/` in the assistant, for example packwiz modpacks.
Nothing used it: it held only the marker file, which the README already shows
how to create. Meanwhile the content worth sharing (packs, structures,
recommended worlds) is content, not management behavior, and some of it,
such as world files, is too large for the assistant's repository.

## Decision

We will:

1. Remove `examples/` from the assistant.
2. Keep `ModernArcade/minecraft-worlds-starter` as a worlds repository like
   any other, marked as a GitHub template. It was created on 2026-12-01 at
   the owner's request as a placeholder: a valid, empty worlds repository
   with a README saying what is planned.
3. Add content as each kind becomes supported:
   - **packs:** packwiz modpacks, which hold only links to Modrinth, never
     mod files;
   - **structures:** schematics made for the starter, under an open licence,
     or third-party builds only with their author's permission;
   - **recommended worlds:** downloads attached to the starter's releases,
     each recorded with a checksum, since world files don't belong in git.
4. Keep the dependency one way. The starter's own checks run
   `minecraft-assistant worlds check` and the other validation commands. The
   assistant's code and tests never read the starter
   ([ADR-0003](ADR-0003-consumer-independence.md)). The README may link to
   it as a way to begin.

Nothing in the starter comes from anyone's own worlds: everything is made
for it or licensed for it.

## Why

**Content belongs in a worlds repository.** The two-repository split puts
behavior in the assistant and content in a worlds repository
([ADR-0002](ADR-0002-two-repositories.md)). A shared starter is the same
kind of repository, published.

**A template is the easiest start.** "Use this template" gives someone a
working worlds repository, with packs and structures to try, in one step.
Their copy is theirs to change, and it never has to merge with the starter.

**Large files stay out of git.** Releases hold world downloads; records with
checksums let the assistant verify them.

## Tradeoffs

**Pros**
- The assistant stays small, and its tests depend only on fixtures.
- The starter is exercised exactly as users use a worlds repository.

**Cons**
- A second public repository to maintain, with its own licences to track.
- Its content can only be added as the formats it uses are signed off
  ([ADR-0016](ADR-0016-owner-signs-off-data-structures.md)).

## Alternatives

- **Keep `examples/minecraft-worlds/` in the assistant.** Ties content to the
  tool's releases, and can't hold worlds.
- **No shared examples.** Leaves every user to start from an empty folder.
