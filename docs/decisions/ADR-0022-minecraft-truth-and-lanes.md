---
type: decision
title: Minecraft Assistant owns a server's Minecraft truth; it creates the Compose file, hands it over, and stays in its lane
decided: 2026-12-07
stage: draft
reopen_trigger: infrastructure tools can't leave Minecraft Assistant's lane alone, or a value turns out to belong on both sides
---

# ADR-0022: Minecraft Assistant owns a server's Minecraft truth; it creates the Compose file, hands it over, and stays in its lane

## Summary

A server's knowledge splits into Minecraft truth (version, mod loader, mods,
settings, which world, what it expects and recommends), kept in a server
blueprint, and deployment truth (hosts, ports, memory allocated, networks,
schedules, backups, secrets), kept by the infrastructure tool. Minecraft
Assistant creates a complete Compose file from the blueprint and hands it
over. Afterwards it changes only its own lane of that file, in place, and
only advises on the rest.

## Problem

Generic deployment tools don't know Minecraft: how much memory a modded
server needs, which Java a version requires, or that rolling back an upgrade
needs the old world as well as the old configuration. Minecraft Assistant
doesn't know a person's infrastructure, and shouldn't
([ADR-0003](ADR-0003-consumer-independence.md)). If both sides keep a copy of
the same value, they drift apart; if Minecraft Assistant owns the whole
deployment file, it takes over decisions that belong to the infrastructure.

## Decision

We will split ownership by kind of knowledge, as described in
[server management: the central idea](../design/server-management.md#the-central-idea-minecraft-truth-and-deployment-truth)
and [server management: server package](../design/server-management.md#server-package-create-hand-over-stay-in-lane):

- The blueprint holds the Minecraft truth. It never holds hosts, outside
  ports, allocated memory, schedules, backups, secrets or which driver.
- Minecraft Assistant creates a complete, runnable Compose file on
  `itzg/minecraft-server`. From then on the infrastructure tool owns it.
- Minecraft Assistant's lane: the Minecraft settings in `environment`, the
  config mount, its `x-minecraft-assistant` block (inside the service), and
  the image only when the Java version must change. Everything else is the
  infrastructure tool's.
- Outside its lane, Minecraft Assistant advises and never imposes, and the
  infrastructure tool's decisions win.
- Hand edits inside its lane are drift: noticed, and the person decides
  whether to keep them (adopted into a new revision) or overwrite them.

## Why

**Each side decides what it knows.** Minecraft Assistant knows what the
server needs; the infrastructure tool knows what the hosts can give.

**No new language.** Compose is an open specification that already describes
volumes, ports, health checks and stopping; only what it can't say goes in
the extension block.

**No value in two places.** "4G recommended" is advice; "4G allocated" is a
decision. Keeping them apart prevents drift.

## Tradeoffs

**Pros**
- Works with infrastructure that already exists, without taking it over.
- Drift is only ever about Minecraft settings, so it's easy to explain.

**Cons**
- Infrastructure tools that regenerate the whole Compose file from their own
  templates would erase the lane; they must take the Minecraft settings from
  Minecraft Assistant instead.
- The lane depends on one server image's environment variables.

## Alternatives

- **Minecraft Assistant owns the whole deployment.** Simple, but it takes
  over decisions that aren't its own, and fits only setups it controls.
- **Its own container description, translated by each tool.** A second
  language to maintain.
- **A separate override file on top of Minecraft Assistant's file.** Two
  files, and Compose adds lists together unless told otherwise.

## References

- [server management design](../design/server-management.md)
