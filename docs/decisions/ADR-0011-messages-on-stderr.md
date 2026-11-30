---
type: decision
title: Messages go to stderr, data to stdout
decided: 2026-11-30
stage: provisional
reopen_trigger: someone needs a human report from a command as machine-readable data
---

# ADR-0011: Messages go to stderr, data to stdout

## Summary

Only the answer someone asked for goes to stdout. Examples are a listing, a
record, a rendered file printed with `-`, or `--json` output. Progress,
reports, warnings and refusals go to stderr.

## Problem

Agents and scripts will drive this CLI as often as people do. If a command's
answer is mixed with messages, callers have to strip the messages out.

## Decision

We will route data to stdout and everything about the run to stderr, through
shared output helpers. Refusals follow the output-patterns shape: a heading,
indented detail, then a lead-in ending in a colon with the resolving command
indented beneath it. `--json` is offered wherever a command returns data. Its
fields are only ever added, never changed.

## Why

**Callers get clean answers.** `$(minecraft-assistant ...)` and pipes work
without filtering.

**A published convention.** This follows the command-line-interface bundle's
output-patterns policy.

## Tradeoffs

**Cons**
- Capturing a human report needs `2>&1`.

## References

- [output-patterns policy](https://github.com/LumaStack/luma-catalog-prototype/blob/main/catalog/bundles/command-line-interface/policy/output-patterns.md)
