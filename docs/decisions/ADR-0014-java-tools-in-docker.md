---
type: decision
title: Run external Java tools in pinned Docker containers
decided: 2026-11-30
stage: provisional
reopen_trigger: a tool can't run headless in a container, or Docker becomes unavailable for a supported user
---

# ADR-0014: Run external Java tools in pinned Docker containers

## Summary

The assistant runs Java-based Minecraft tools (Chunker, MCA Selector) as pinned
jars inside a Java runtime container. It does not require a local Java
installation.

## Problem

World conversion and trimming depend on Java applications. Each needs a
compatible Java runtime and a pinned tool version. Reproducible results require
the same tool and runtime on every machine.

## Decision

We will run each external Java tool in a container:

- **Runtime:** a pinned Java runtime image.
- **Tool:** a pinned tool version, recorded in operation evidence.
- **Mounts:** only the input working copy and the output directory. The source
  world is mounted read-only where the tool allows it.

Docker is already required for the disposable test server. This was the owner's
choice.

## Why

**No local Java to manage.** The runtime version is part of the pinned
container, not the user's machine.

**Isolation.** A tool can reach only the directories it is given.

**One prerequisite.** World work and server testing both need only Docker.

## Tradeoffs

**Cons**
- Docker is required for world operations, not just for servers.
- Tools that expect a display (MCA Selector is a JavaFX application) must be
  verified to run headless in a container. See
  [roadmap: Open Decisions and Investigations](../roadmap.md#open-decisions-and-investigations).

## Alternatives

- **Local Java.** No Docker needed for world work, but the runtime version
  varies between machines.
- **Auto-detect.** Flexible, but two execution paths to test.
