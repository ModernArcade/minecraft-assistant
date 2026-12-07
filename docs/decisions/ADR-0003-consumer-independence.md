---
type: decision
title: The assistant knows no particular infrastructure, and reaches it only through drivers
decided: 2026-12-07
stage: provisional
reopen_trigger: a capability can't be delivered through a driver step, or a built-in driver needs to know about one particular setup
---

# ADR-0003: The assistant knows no particular infrastructure, and reaches it only through drivers

> Rewritten in place on 2026-12-07, by the owner's choice while the project is
> young, instead of being superseded. The first version said the assistant
> writes generated artifacts only to a caller-supplied output path, and that
> whatever consumes them applies them. Drivers replace that.

## Summary

`minecraft-assistant` never references, detects, or is written for any
particular deployment repository, host, scheduler or control panel. It reaches
infrastructure only through drivers: two generic built-in ones, and external
drivers that speak a documented protocol and live wherever their authors keep
them.

## Problem

People run Minecraft servers in many ways: by hand, with Docker Compose on one
computer, with configuration-management tools, on a cluster, or behind a
control panel. Minecraft Assistant knows the Minecraft side of a server: its
versions, its mods, and the safe order of steps. It needs to carry those steps
out on whatever setup a person has, without being tied to one setup, and
without learning anything about a setup beyond what it's told.

## Decision

We will reach infrastructure only through drivers
([server management: Drivers](../design/server-management.md#drivers-decided)):

- No code, documentation or tests reference a particular deployment
  repository, host, scheduler or control panel.
- The built-in drivers are generic only: manual (the person does each step
  when asked) and localhost (Docker on this computer).
- Every other setup is reached through an external driver: a separate program
  speaking the documented driver protocol. A driver for a private setup stays
  private.
- The assistant never scans or discovers infrastructure. It knows a setup only
  through what a driver's `describe` reports, and passes driver settings
  through without reading them.
- Files it writes go only to explicitly supplied paths, or to the server's own
  folder in the worlds repository.

## Why

**Portability.** The assistant stays usable by anyone, with any setup, and
works even where no driver exists yet: the manual driver asks the person.

**Infrastructure tools already own operations.** Scheduling, backups,
networking and resources stay theirs. A driver lets them carry out the
assistant's steps their own way.

**Privacy.** A setup is described only to its own driver. Nothing about it
needs to enter this project.

## Tradeoffs

**Pros**
- No setup-specific code paths or configuration in the assistant.
- Drivers can be written in any language, and checked by the driver test suite.

**Cons**
- Each kind of infrastructure needs its own driver. Until one exists, the
  manual driver asks the person to do each step.
- The driver protocol must be kept stable, and versioned when it changes.

## References

- [server management: Drivers](../design/server-management.md#drivers-decided)
- [architecture: Deployment Artifacts Remain Independent](../design/system-architecture.md#deployment-artifacts-remain-independent)
