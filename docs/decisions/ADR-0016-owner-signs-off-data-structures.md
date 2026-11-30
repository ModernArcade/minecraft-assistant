---
type: decision
title: The owner signs off on data structures and schemas before they are implemented
decided: 2026-11-30
stage: provisional
reopen_trigger: sign-off becomes a bottleneck for changes that are clearly backward compatible
---

# ADR-0016: The owner signs off on data structures and schemas before they are implemented

## Summary

Every new or changed data structure needs the owner's sign-off before it is
implemented. That covers anything written to disk, read from a repository, or
offered as a machine-readable contract.

## Problem

The assistant's files outlive any single change:

- world records and markers in a user's worlds repository;
- snapshot manifests;
- evidence reports;
- `--json` output that scripts and agents depend on.

Once written, a format is costly to change, and a changed schema can strand
existing data. The design directive allowed agents to make "minor schema
refinements" alone, so formats could appear without the owner seeing them.

## Decision

Before implementing a new or changed data structure, we will propose it to
the owner and implement it only after the owner signs off. A proposal shows
the structure with a realistic example and explains what each field is for.

This covers:

- files in the worlds repository, such as `minecraft-worlds.yaml` and
  `world.yaml`;
- bundled definitions and catalog records;
- generated files that are kept, such as snapshot manifests, locks and
  evidence reports;
- JSON Schemas in `schemas/`;
- the shape of `--json` output.

It does not cover purely internal Python types that are never written or
exposed.

This was the owner's explicit choice.

## Why

**Data outlives code.** Code can be changed freely; data already written
cannot.

**The owner holds the data.** Worlds-repository content belongs to the user
([ADR-0002](ADR-0002-two-repositories.md)). Its shape should be the owner's
call.

## Tradeoffs

**Cons**
- Each new format waits on a review, even a small one.

## References

- [design/directive.md: Decision-Making Authority](../design/directive.md#decision-making-authority)
