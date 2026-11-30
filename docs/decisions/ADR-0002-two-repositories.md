---
type: decision
title: Split the system into an assistant repository and a worlds repository
decided: 2026-11-30
stage: provisional
reopen_trigger: a user needs more than one active worlds repository, or content needs independent sharing that one worlds repository can't provide
---

# ADR-0002: Split the system into an assistant repository and a worlds repository

## Summary

All management behavior lives in `minecraft-assistant`. A user's declarative
Minecraft content lives in one worlds repository, conventionally named
`minecraft-worlds`. These two repositories replace the earlier model of a
"core project + user workspace + external libraries".

## Problem

Earlier drafts of the architecture described an optional "user workspace" and
any number of "external libraries", discovered through namespaced
configuration. The component designs assumed instead that everything lived in a
single `minecraft/` repository. Neither model said where a user's actual server
definitions and modpacks live, or which repository may contain logic.

## Decision

We will have two repositories:

- **`minecraft-assistant`:** code, CLI, schemas, Agent Skills, knowledge,
  curated catalog, taxonomy, bundled reference definitions, tests.
- **Worlds repository:** server definitions, packwiz modpacks, server
  configuration, datapacks, personal catalog additions, world metadata,
  protected regions, personal knowledge. It is declarative and contains no
  management logic.

One worlds repository is active at a time. The assistant works without one.
Large and persistent data stays in external storage. Credentials stay in
external secret management.

The details are in
[architecture: Repositories and Ownership](../design/system-architecture.md#repositories-and-ownership).

## Why

**Ownership differs.** Code and general knowledge are shared and upgraded on
the project's schedule. Personal servers and worlds belong to the user and
change on theirs.

**One worlds repository covers the real need.** A household's packs, configs
and world metadata don't need separate repositories or a library-discovery
mechanism.

## Tradeoffs

**Pros**
- No workspace configuration file and no library resolver to build.
- A user's whole Minecraft setup is one repository they own.

**Cons**
- Sharing packs between unrelated users needs a later extension
  (additional pack directories).

## Alternatives

- **Core + workspace + external libraries.** More flexible, but it builds
  discovery and namespacing for libraries that don't yet exist.
- **One repository for everything.** Simplest to start, but it mixes personal
  data into shared code. Upgrades would then risk overwriting personal content.

## References

- [design/directive.md Established Architectural Decisions](../design/directive.md#established-architectural-decisions)
