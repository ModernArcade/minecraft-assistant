---
type: decision
title: Generate the server mod list from the packwiz pack
decided: 2026-11-30
stage: draft
reopen_trigger: itzg's PACKWIZ_URL is verified to handle every content type the servers use
---

# ADR-0008: Generate the server mod list from the packwiz pack

## Summary

Each server has one packwiz pack. The assistant generates the server's
`MODRINTH_PROJECTS` (`slug:versionID`) and `MODS` (direct URLs) from that pack's
metafiles. Nobody maintains a server mod list by hand.

## Problem

In a typical hand-maintained setup, each server's mod list is maintained twice: once
in the packwiz client pack and once in the Compose file's `MODRINTH_PROJECTS`.
Every version change must be mirrored by hand. Drift between the two has
repeatedly caused "mod mismatch" join failures and crash loops.

## Decision

We will treat the packwiz pack as the single mod list. The assistant will
render the server's mod environment variables from it:

- Mods tagged client-only are excluded.
- Datapack-type projects are passed through for itzg to install into
  `world/datapacks`.

## Why

**It is the proven mechanism.** `itzg/minecraft-server` already installs mods
this way. The only change is where the list comes from.

**Generated deployments stay self-contained.** The server does not need the
pack URL to be published and reachable at start time.

## Tradeoffs

**Pros**
- One source of truth with no change to the runtime mechanism.

**Cons**
- A mod change still requires re-rendering the Compose file.

## Alternatives

- **itzg `PACKWIZ_URL`.** The server installs directly from the published pack.
  This avoids re-rendering, but makes server start depend on the pack URL. Its
  handling of datapack-type projects is also unverified. It will be evaluated
  later (see the [roadmap](../roadmap.md#4-open-decisions-and-investigations)).

Disposable server definitions that clients never need to match may list
server-side mods directly in the definition, with no packwiz pack. An example
is the WorldEdit workbench used for structure copying. There is no client mod
list for them to drift from.

## Assumptions

- itzg still recognizes datapack-type Modrinth projects when they arrive in a
  generated list. This must be verified in roadmap M2.
