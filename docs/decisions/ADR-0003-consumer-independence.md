---
type: decision
title: The assistant knows nothing about the systems that consume it
decided: 2026-11-30
stage: provisional
reopen_trigger: a deployment capability can't be delivered through an explicit output path and standard artifacts
---

# ADR-0003: The assistant knows nothing about the systems that consume it

## Summary

`minecraft-assistant` never references, detects, or writes into any particular
deployment repository, host, scheduler or control panel. Consumers call the
assistant and read from the assistant and worlds repositories themselves.

## Problem

A typical consumer is an infrastructure repository that already runs servers,
schedules them, backs them up and keeps their images updated. Rendering straight
into one such repository's layout would be convenient. It would also tie the
assistant to that one setup, and make it useless to anyone else.

## Decision

We will write generated artifacts only to an output path supplied by the
caller. Host-specific values, such as data paths, are left as variables for the
consumer to supply. Integration with a consumer
is documented generically ("render into your deployment repository") and
implemented in the consumer.

## Why

**Portability.** The assistant stays usable by anyone, with any deployment
setup.

**The consumer already owns operations.** Scheduling, backups and image updates
already work there. The assistant shouldn't compete with them.

## Tradeoffs

**Pros**
- No consumer-specific code paths or configuration in the assistant.

**Cons**
- Each consumer writes its own small integration, for example a script that
  renders each server into its own directories.

## References

- [architecture: Deployment Artifacts Remain Independent](../design/system-architecture.md#deployment-artifacts-remain-independent)
