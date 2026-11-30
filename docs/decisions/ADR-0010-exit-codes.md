---
type: decision
title: Exit codes are 0 fine, 1 failed, 2 could not run
decided: 2026-11-30
stage: provisional
reopen_trigger: a caller needs to tell two outcomes apart that currently share a code
---

# ADR-0010: Exit codes are 0 fine, 1 failed, 2 could not run

## Summary

Every `minecraft-assistant` command uses the same exit codes, defined in one
place.

## Problem

The command-line-interface bundle asks for one exit-code list per tool. It
leaves the meanings to the tool.

## Decision

We will use these codes in every command:

| Code | Meaning | Examples |
| --- | --- | --- |
| `0` | fine, **including nothing to do** | a render that changed nothing; a check with warnings only |
| `1` | the command ran but something failed, was refused, or is out of sync | `pack check` found a missing dependency; a startup test failed; a write was refused to protect personal configuration |
| `2` | the command could not run | bad usage; no worlds repository found; a required tool such as packwiz or Docker is missing |

The numbers are defined once in the CLI package. Code never exits with a bare
number. Each command's `--help` lists the codes it can return.

## Why

**A caller can act on the code alone.** `1` means look at the result and fix
the content. `2` means fix the invocation or the environment first.

**A published convention.** The table follows the command-line-interface
bundle's exit-codes policy, so scripts written against other tools that follow
it behave the same here.

## Tradeoffs

**Cons**
- `1` covers several outcomes. New codes are appended when a caller needs to
  tell them apart, never redefined.

## References

- [exit-codes policy](https://github.com/LumaStack/luma-catalog-prototype/blob/main/catalog/bundles/command-line-interface/policy/exit-codes.md)
