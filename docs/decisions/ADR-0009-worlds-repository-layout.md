---
type: decision
title: A worlds repository keeps each server's content in one folder, and records worlds separately
decided: 2026-11-30
stage: provisional
reopen_trigger: a server's content needs to be shared across folders, or worlds become first-class records separate from servers
---

# ADR-0009: A worlds repository keeps each server's content in one folder, and records worlds separately

## Summary

A worlds repository is marked by `minecraft-worlds.yaml`. Each server lives in
`servers/<id>/`, holding:

- its definition;
- its packwiz pack;
- its configuration files;
- its datapacks;
- its client launcher metadata.

Datapacks used by several servers live in `shared/`. Each world is recorded in
`worlds/<id>/world.yaml`. The record holds metadata only: identity, edition,
version, location relative to a machine-supplied storage root, parent world,
and protected regions. The world files themselves stay in external storage.

## Problem

In a typical hand-maintained setup, a server's pieces are spread over several
directories. The packwiz pack, the Compose file, the client instance metadata
and the multiplayer server list are all separate. They are paired only by
naming convention, and every change has to be mirrored across them.

## Decision

We will use the layout in
[architecture: Worlds Repository Contract](../design/system-architecture.md#worlds-repository-contract),
and locate the repository by `--worlds`, then `MINECRAFT_WORLDS`, then the
nearest ancestor of the current directory that contains the marker file.

## Why

**What changes together lives together.** A server's mods, configuration and
client metadata change as a unit.

**A world is not a server.** A world can move between servers, be converted,
or be trimmed into a new world. A separate record keeps its identity and
lineage stable through all of these.

## Tradeoffs

**Cons**
- A server that hosts a world references it by id, which is one more link
  to validate.
