---
type: decision
title: Keep decisions in docs/decisions/
decided: 2026-11-30
stage: provisional
reopen_trigger: this project adopts a tool that reads decision records from a fixed location
---

# ADR-0001: Keep decisions in docs/decisions/

## Summary

This project keeps its decision records in `docs/decisions/`, one file per
decision.

## Problem

Decisions were spread across five draft design documents. Each document had its own
"decisions" and "MVP" tables, and they disagreed with one another. A reader
couldn't tell which statements were settled and which were illustrative. The
command-line-interface bundle also only lets a recorded decision overrule
clig.dev.

## Decision

We will keep decisions in `docs/decisions/` as `ADR-NNNN-<slug>.md`. Records
use the decision-records bundle's template and stage ladder, as described in
[README.md](README.md). Design documents link to records rather than restating
decisions. This was the owner's explicit choice.

## Why

**One place to look.** A decision has one authoritative statement. Designs
explain how it is applied.

**A published convention.** The records follow the decision-records bundle, so
readers who know it find decisions where they expect them.

## Tradeoffs

**Pros**
- Each decision can be linked to, staged, and superseded on its own.

**Cons**
- Tools that follow the decision-records procedure won't find these records
  without being told where they are.

## Revisit When

- This project adopts a tool that reads decision records from a fixed location.

## References

- [decision-records bundle](https://github.com/LumaStack/luma-catalog-prototype/tree/main/catalog/bundles/decision-records)
