---
type: decision
title: Knowledge pages are dated and name their upstream sources; skills check upstream for newer changes
decided: 2026-11-30
stage: provisional
reopen_trigger: upstream checks become too slow or noisy to run when a skill is used
---

# ADR-0019: Knowledge pages are dated and name their upstream sources; skills check upstream for newer changes

## Summary

Every knowledge page starts with the date its facts were last verified and
links to where its subject announces changes. Before a skill relies on
version-specific details from a page, it checks those links for anything
newer than the date, and tells the user what changed.

## Problem

Knowledge pages record facts about other people's tools and about Minecraft:
command-line flags, filter syntax, version numbering. Those facts go stale
whenever upstream releases. A stale page leads an agent to give wrong
instructions, but keeping every page continuously current isn't sustainable
([ADR-0017](ADR-0017-lean-on-tools-not-readers.md)).

## Decision

We will start every page in `knowledge/` with:

```markdown
**Checked:** <date>, against <what was verified, such as a tool version>
**Upstream:** [releases](<url>) · [docs](<url>)
```

Before relying on version-specific details from a page, a skill opens its
upstream links. If anything was released after the **Checked** date, the skill
reads what changed and tells the user how it affects the procedure, for
example: "MCA Selector 2.10 changed the filter syntax since these notes were
written; here's the new form." A page is updated when it is found to be
wrong, not on a schedule.

This was the owner's explicit choice.

## Why

**Honest about freshness.** Readers and agents can see how old the facts are.

**The gap is filled when it matters.** Checking upstream at the moment of use
costs far less than keeping every page current.

## Tradeoffs

**Cons**
- Skills need network access to check upstream. Without it, they say the
  page may be out of date.
