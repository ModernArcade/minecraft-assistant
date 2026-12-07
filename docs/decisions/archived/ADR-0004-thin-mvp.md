---
type: decision
title: The MVP is a thin vertical slice: one definition generates a server's Compose file and client artifacts
decided: 2026-11-30
stage: archived
superseded_by: ADR-0013
reopen_trigger: the slice is complete, or real use shows a capability the slice is missing
---

# ADR-0004: The MVP is a thin vertical slice: one definition generates a server's Compose file and client artifacts

## Summary

The MVP covers modded Java servers on `itzg/minecraft-server` and Modrinth mods
in one packwiz pack per server. From a single definition it generates the
Compose file and the client artifacts, and it adds a lock and a disposable
startup test. Most of the MVP capability list in the component designs is
deferred.

## Problem

The architecture and the three component designs together listed more than
twenty "required" MVP capabilities. These included profile composition with
eight precedence levels, a four-stage Pack → Lock → Release → Instance chain,
nine recommendation statuses, a nine-operation provider interface, and about
26 skills. The same documents also warned against speculative abstraction.
Meanwhile, hand-maintained setups suffer mainly from duplicated facts: mod lists, ports and versions are maintained in several files.

## Decision

We will build the MVP and its milestones as defined in
[roadmap: MVP](../../roadmap.md#mvp). Capabilities outside that scope are
classified in [roadmap: After the MVP](../../roadmap.md#after-the-mvp). They stay in the
designs as intended behavior, not as delivery commitments.

## Why

**It solves a real problem first.** Removing duplicated facts from
hand-maintained servers is a common need. The deferred capabilities are not yet needed.

**Real use is the test.** Running real modded servers exercises the
design harder than reference examples do.

## Tradeoffs

**Pros**
- Useful early. Every abstraction added is justified by a real need.

**Cons**
- The component designs describe more than is built, so readers must check
  the roadmap for scope.

## References

- [design/directive.md Simplicity Requirements](../../design/directive.md#simplicity-requirements)
