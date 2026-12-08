---
type: decision
title: Drivers carry out each step; a driver is a program called once per step, with JSON in and out
decided: 2026-12-07
stage: draft
reopen_trigger: a step needs a long-running conversation that a program called per step can't support, or drivers can't be made safe to repeat
---

# ADR-0023: Drivers carry out each step; a driver is a program called once per step, with JSON in and out

## Summary

Minecraft Assistant decides what happens and in what order; a driver carries
out each step on one kind of setup. Two drivers are built in (manual and
localhost). Others are separate programs named
`minecraft-assistant-driver-<name>`, called once per step with JSON on input
and output. Only `describe` is required; anything a driver can't do falls
back to the manual way, said aloud.

## Problem

Every setup stops, starts, snapshots and deploys servers differently, and
some can do far more than others. Minecraft Assistant needs one way to carry
out its procedures on all of them, that people can extend for their own
setups without changing Minecraft Assistant, and that stays honest about
what each setup can do.

## Decision

We will use drivers as described in
[server management: drivers](../design/server-management.md#drivers-decided):

- The steps: describe, list servers, status, mark and unmark busy, stop,
  start, console, logs, snapshot, restore, read package, deploy package,
  remove deployment, export and import a world, an optional test run on the
  host, publish and notify.
- A driver is a program called once per step, with JSON in and out, found on
  the `PATH` or by a path in the settings file. The built-in localhost
  driver starts as plain internal code; the protocol is built when a real
  second driver exists to prove it.
- Every result has an outcome kind: failed, not_supported, unreachable,
  busy or refused. Every step is safe to repeat, keyed by an operation id.
- Destructive steps are confirmed by the person first; a driver may still
  refuse. Results never contain secrets.
- Drivers state their protocol version. A test suite, run against a
  throwaway server, checks any driver; passing it is advisory.

## Why

**Any language, any setup.** A program per step can be a shell script or a
wrapper around an existing tool, the way git credential helpers and kubectl
plugins work.

**Uneven setups still work.** Falling back to the manual way means a driver
can start tiny and grow.

**Easy to test.** Each step is independent, so the test suite runs a driver
with known inputs and checks its outputs.

## Tradeoffs

**Pros**
- Private setups get private drivers; nothing about them enters this project.
- Every step's outcome is explicit, so failures are explained, not guessed.

**Cons**
- The protocol must stay stable, and be versioned when it changes.
- Starting a program per step is slower than a long-running connection; the
  steps are few, so this doesn't matter.

## Alternatives

- **A long-running driver process** (JSON-RPC): more machinery than a few
  steps per change need.
- **A web service:** needs a running server and authentication.
- **Python plugins:** Python only, and a broken plugin can break the
  assistant.

## References

- [ADR-0003](ADR-0003-consumer-independence.md)
- [server management: drivers](../design/server-management.md#drivers-decided)
