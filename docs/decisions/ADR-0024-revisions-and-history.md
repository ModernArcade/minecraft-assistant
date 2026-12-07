---
type: decision
title: Each deploy freezes a timestamped revision, and one append-only history records everything
decided: 2026-12-07
stage: draft
reopen_trigger: revisions or the history become too large to keep in a worlds repository, or rollbacks need something a revision doesn't hold
---

# ADR-0024: Each deploy freezes a timestamped revision, and one append-only history records everything

## Summary

The blueprint says what's wanted. Each deploy freezes a revision, named by
its UTC time, holding what it was made of, the exact versions, the driver,
the world snapshot taken just before, and the test run results. A revision
never changes; its status lives in one append-only `history.jsonl` per
server, which records deploys, rollbacks, test runs, adopted hand edits and
failures.

## Problem

Rolling back a Minecraft server needs both the configuration and the world as
they were, and knowing what changed when. If records can be edited, they
stop being trustworthy; if they're scattered, nobody can tell what happened.
Records kept in a git worlds repository also must not cause merge conflicts.

## Decision

We will keep revisions and history as described in
[server management: revisions and history](../design/server-management.md#revisions-and-history-decided):

- `servers/<id>/revisions/<UTC time>/revision.yaml`, with `contents/` holding
  the blueprint and config the revision was made of.
- Statuses are events in `history.jsonl`; the current revision is the latest
  one recorded as deployed. A rollback writes a new revision.
- Not stored: the Compose file (regenerated), world files (the snapshot holds
  them), and mod jars that can be downloaded again by version and checksum.
- Retention defaults: 10 revisions and the last 3 world snapshots, both
  settings. Snapshots marked kept, including the final one when retiring a
  server, are never removed by retention.
- Each history event is a complete line, flushed before its step starts. In a
  git worlds repository, `history.jsonl` is marked `merge=union`.

## Why

**Rollback needs configuration and world together.** A revision points at
both.

**Records that never change can be trusted.** Statuses are appended, never
edited into place.

**Timestamps need no coordination.** They're unique, sortable and free of
merge conflicts; Helm's release revisions work the same way.

## Tradeoffs

**Pros**
- Every change has a way back while its snapshot is kept.
- One timeline answers "what happened?".

**Cons**
- A revision whose snapshot has expired can restore configuration, but can't
  undo a world change.
- The worlds repository grows with each deploy, bounded by retention.

## References

- [server management: revisions and history](../design/server-management.md#revisions-and-history-decided)
