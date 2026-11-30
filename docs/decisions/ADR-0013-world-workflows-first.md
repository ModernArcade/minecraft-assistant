---
type: decision
title: The MVP delivers Java world workflows first; server migration follows
decided: 2026-11-30
stage: provisional
reopen_trigger: the world workflows are complete, or one of them turns out to need server-management capabilities scheduled after the MVP
---

# ADR-0013: The MVP delivers Java world workflows first; server migration follows

## Summary

The MVP covers three workflows:

- converting a Bedrock world to Java;
- trimming a Java world;
- copying structures from one Java world to another Java world.

It also includes the foundations those workflows need. Migrating hand-maintained
packwiz + itzg servers becomes the next milestone group. This record supersedes
[ADR-0004](archived/ADR-0004-thin-mvp.md).

## Problem

[ADR-0004](archived/ADR-0004-thin-mvp.md) made server migration the MVP. The
most immediate needs are world workflows, and these were classified as
early or later extensions. The owner also asked not to skip foundations the
world workflows depend on.

## Decision

The MVP will deliver the milestones in [roadmap: MVP](../roadmap.md#mvp), in
this order:

1. Foundations.
2. World records and safety.
3. A disposable test server.
4. Conversion.
5. Trimming.
6. Structure copy.

Structure copying is strictly Java world to Java world. It runs against working
copies on a disposable WorldEdit server, never against a live world. Server
migration, packwiz integration, client artifacts and the catalog move to
[roadmap: Next: server management](../roadmap.md#next-server-management). This was the owner's
choice. It is also the easier path:

- Each world milestone mostly wraps one established tool on a copy of a world.
- Structure copying needs only server-side mods, so it doesn't need packwiz.

## Why

**These are needed first.** Converting, trimming and moving builds are common,
self-contained jobs that are useful without any server management.

**The foundations are shared.** World records, snapshots and the disposable
startup test serve every later capability, including server migration.

**Smaller steps.** Each milestone is useful on its own. Server migration is the
hardest work in the plan: exact rendering of complex hand-written deployments,
packwiz side rules, dependency scanning and client artifacts.

## Tradeoffs

**Pros**
- Useful capability after each milestone.
- No dependency on packwiz for the MVP.

**Cons**
- The duplicated mod lists in the existing server setup remain until the next
  milestone group.

## Alternatives

- **Server migration first** ([ADR-0004](archived/ADR-0004-thin-mvp.md)).
  This delays the most needed workflows behind the hardest work.
- **Both in the MVP.** This makes the MVP large enough to delay its completion.
