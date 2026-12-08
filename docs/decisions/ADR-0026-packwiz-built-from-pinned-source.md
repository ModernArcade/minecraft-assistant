---
type: decision
title: packwiz is built from a pinned version on first use, and run directly
decided: 2026-12-07
stage: draft
reopen_trigger: packwiz publishes pinned release binaries, or building it on first use proves unreliable
---

# ADR-0026: packwiz is built from a pinned version on first use, and run directly

## Summary

Minecraft Assistant uses packwiz itself to manage a server's pack. packwiz
publishes no releases, so it is built once from a pinned version, in a
pinned Go container, for the computer it runs on, and cached like the other
pinned tools. Go verifies the source against its public checksum database.
The built program then runs directly.

## Problem

The mod list is a packwiz pack, and clients such as packwiz-installer read
it, so the pack must be exactly what packwiz writes. The project's pinned
tools are release files checked by SHA-256 ([ADR-0014](ADR-0014-java-tools-in-docker.md)),
but packwiz has no releases, only source and nightly builds.

## Decision

We will build packwiz on first use:

- A pinned Go image runs `go install` for a pinned packwiz version, for the
  host's operating system and processor, with C disabled so the result is a
  single self-contained program.
- Go checks the source against sum.golang.org, which plays the role a
  SHA-256 pin plays for downloaded tools.
- The program is cached in the tool cache, keyed by its version, and run
  directly afterwards.
- Both pins (packwiz and the Go image) are bumped deliberately, in their own
  change, after the tests pass.

## Why

**The real tool keeps the format right.** Writing the pack files ourselves
would mean keeping our own copy of packwiz's format compatible with every
client that reads it.

**Our code stays small.** Minecraft Assistant adds only what packwiz doesn't
do: checking builds, deciding sides, and generating the server's mod list.

## Tradeoffs

**Pros**
- The exact tool, pinned and verified.
- No container per command once it's built.

**Cons**
- The first use takes about a minute and needs Docker.
- Two pins to bump instead of one.

## Alternatives

- **Write the pack files ourselves.** Roughly 300–400 lines to own, and
  compatibility with packwiz-installer to keep forever.
- **Nightly CI builds.** Not pinned releases, and they expire.

## References

- [ADR-0014](ADR-0014-java-tools-in-docker.md)
- [ADR-0017](ADR-0017-lean-on-tools-not-readers.md)
