---
type: decision
title: The CLI is named minecraft-assistant
decided: 2026-11-30
stage: provisional
reopen_trigger: the name collides with another installed tool, or typing it becomes a real burden
---

# ADR-0006: The CLI is named minecraft-assistant

## Summary

The executable is `minecraft-assistant`, the same as the repository and the
Python distribution. The import package is `minecraft_assistant`.

## Problem

The designs used the provisional name `mctoolkit`, from a time when the project
was called "Minecraft Toolkit".

## Decision

We will name the executable `minecraft-assistant`. This was the owner's
explicit choice.

## Why

**No ambiguity.** One name for the repository, package and command.
**It avoids a real collision.** `mca` is also the name of the Java region-file
format and of MCA Selector, which the assistant drives.

## Tradeoffs

**Cons**
- Long to type. Users can define a shell alias.

## Alternatives

- `mcassist`, which is shorter.
- `mca`, which collides with the region-file format and MCA Selector.
