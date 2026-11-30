---
type: decision
title: Chunker is the assistant's Bedrock to Java converter; other converters are manual and documented
decided: 2026-11-30
stage: provisional
reopen_trigger: Chunker drops a capability a supported workflow needs, or a maintained open-source converter that preserves mobs appears
---

# ADR-0015: Chunker is the assistant's Bedrock to Java converter; other converters are manual and documented

## Summary

`minecraft-assistant world convert` uses Chunker only. je2be is not part of
the assistant. A user who needs mobs preserved can run je2be by hand,
following a documented procedure that wraps the run in the assistant's
snapshot, inspection, recording and load-test commands.

## Problem

The [converter evaluation](../evals/bedrock-to-java-converters.md) found that
no tool has every desired property:

- **Chunker** is actively maintained, has a released CLI, and writes any
  Java version. It discards every mob (villagers, pets, named mobs, armor
  stands, minecarts), and its maintainers have declined to change that.
- **je2be** preserves mobs according to its source, but its upstream is
  dormant. It writes only Java 1.21.10, has no released CLI, and its support
  for current Bedrock input is unknown.

Supporting both would double the integration, pinning and testing work for an
occasional operation. The owner also did not want the assistant to depend on
an unproven tool.

## Decision

We will make Chunker the only converter the assistant runs.

je2be, or any other converter, may be used manually. The world-management
skill and a knowledge page describe how to do so safely:

1. `world snapshot` and `world inspect` the source.
2. Run the converter by hand on a copy, at a pinned version or commit.
3. Record the result with `world add --parent` and compare entity counts with
   `world inspect`.
4. Check it loads with `world test`.

The assistant contains no code that builds or runs je2be.

This was the owner's explicit choice.

## Why

**One maintained tool.** Chunker is current, flexible about versions, and
released with a CLI, so it suits a repeatable command.

**Mobs remain possible where they matter.** The owner can make a one-off je2be
conversion of a world whose mobs matter. The assistant's other commands work
on any world, so that conversion still gets the same safety net and evidence.

## Tradeoffs

**Pros**
- One converter to pin, test and support.
- No dependency on a dormant single-maintainer project.

**Cons**
- Conversions run by the assistant lose all mobs. The skill must say so
  before converting, and help the user note which mobs to recreate.
- A manual je2be conversion relies on the user to build and run it.

## Alternatives

- **je2be as the default.** It preserves mobs, but writes only 1.21.10, is
  dormant, and has no released CLI.
- **Trial gate.** A contained je2be trial with Chunker as the fallback. This
  was unnecessary once je2be was kept out of the assistant.
- **Both converters.** Rejected as twice the work for an occasional operation.
