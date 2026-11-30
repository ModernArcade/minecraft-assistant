---
type: decision
title: One roadmap in docs/roadmap.md; documents reference rather than repeat
decided: 2026-11-30
stage: provisional
reopen_trigger: the project adopts a work-tracking tool
---

# ADR-0007: One roadmap in docs/roadmap.md; documents reference rather than repeat

## Summary

Delivery scope, milestones and open investigations live only in
[roadmap.md](../roadmap.md). The directive, the architecture and the component
designs link to it instead of keeping their own phases and MVP tables.

## Problem

Six documents each had their own implementation phases, MVP tables and
definitions of done. Their scope and ordering disagreed.

## Decision

We will keep one roadmap in `docs/roadmap.md`. The rule that documents link
rather than repeat applies to all documentation:

- **Decisions** live in `docs/decisions/` ([ADR-0001](ADR-0001-decisions-in-docs.md)).
- **Ownership and principles** live in the architecture.
- **Component behavior** lives in the component designs.
- **Tool findings** live in the evaluations.

This was the owner's explicit choice.

## Why

**One answer per question.** A reader asking "what are we building now?" has
one place to look.

## Tradeoffs

**Cons**
- Component designs describe more capability than is scheduled. Readers
  must check the roadmap for what is in scope.

## Revisit When

- The project adopts a backlog tool. Milestones may then become work items,
  with the roadmap keeping only sequencing.
