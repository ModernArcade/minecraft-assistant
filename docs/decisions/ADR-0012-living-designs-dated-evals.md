---
type: decision
title: Designs stay current with the implementation; evaluations are dated snapshots
decided: 2026-11-30
stage: provisional
reopen_trigger: an evaluation's findings are relied on after they have gone stale, or keeping designs current becomes a bottleneck
---

# ADR-0012: Designs stay current with the implementation; evaluations are dated snapshots

## Summary

Design documents describe the system as it is meant to be built. They are kept
up to date as implementation proceeds. Evaluations record what was found about
external tools on a given date. They may fall behind, and their date makes that
visible.

## Problem

All the documents started as drafts written before any code existed. Without a
rule, there are two failure modes. Design documents drift away from what is
actually built. Or effort goes into continually refreshing tool evaluations
that are only needed when a tool choice is reopened.

## Decision

We will treat the two kinds of document differently:

- **Designs** (`docs/design/`) are living documents. A change that alters
  behavior, a contract, a schema, or ownership updates the affected design
  in the same change. Designs never describe planned behavior as implemented.
- **Evaluations** (`docs/evals/`) are dated snapshots. Each states the date its
  findings were gathered. They are not updated as the implementation proceeds.
  When a tool decision is reopened, a fresh or updated evaluation is written
  with a new date.

This was the owner's explicit choice.

## Why

**Designs are what implementers and agents read.** If they are stale, they
mislead the next change.

**Tool landscapes change constantly.** A dated snapshot is honest about its age.
Keeping one continuously current would cost effort without demand.

## Tradeoffs

**Pros**
- Readers can trust designs as current, and can judge an evaluation's freshness
  from its date.

**Cons**
- Every implementation change carries a documentation update.
- A reader must check an evaluation's date before relying on it.
