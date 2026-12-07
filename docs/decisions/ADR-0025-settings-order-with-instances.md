---
type: decision
title: Settings come from flags, then environment, then the server's instance.yaml, then the settings file; unset choices are asked
decided: 2026-12-07
stage: draft
reopen_trigger: a setting needs a level between a server and the whole machine, such as per worlds repository
---

# ADR-0025: Settings come from flags, then environment, then the server's instance.yaml, then the settings file; unset choices are asked

> When promoted, this record supersedes
> [ADR-0018](ADR-0018-settings-precedence.md), which stays in force until then.

## Summary

Every setting resolves in one order: a command-line flag, then an environment
variable, then the server's `instance.yaml`, then the settings file, then a
built-in default. Choices that matter (such as which driver, or whether to do
a test run) have no silent default: when unset, the skill asks, and offers to
save the answer.

## Problem

[ADR-0018](ADR-0018-settings-precedence.md) resolves settings per user. Some
choices now differ per server: which driver runs it, whether to do a test
run first, and the driver's own settings. Newcomers also need to be asked
about such choices, rather than have them made silently.

## Decision

We will resolve settings in this order, highest first:

1. Command-line flags.
2. Environment variables.
3. The server's `servers/<id>/instance.yaml`, for settings about one server.
4. The settings file, as in ADR-0018.
5. Built-in defaults.

For choices that matter, there's no built-in default: unset means ask. If a
default is ever added for one, the skill says so as it's used. Safety rules
(a snapshot before any change touching the world, confirmation before
destructive steps, keeping the final snapshot when retiring) aren't settings,
for now. The settings are listed in
[server management: configuration](../design/server-management.md#configuration).

## Why

**Per-server choices belong with the server.** Which driver runs a server is
a fact about that server.

**The environment stays above files,** as in ADR-0018, because scripts and
tests use it to override things for one run.

**Asking is safer than guessing.** Saved answers stop the asking for people
who know what they want.

## Tradeoffs

**Pros**
- Newcomers are never surprised; experienced people configure once.

**Cons**
- One more place a setting can come from; `config show` must say which one
  won.

## References

- [ADR-0018](ADR-0018-settings-precedence.md)
- [server management: configuration](../design/server-management.md#configuration)
