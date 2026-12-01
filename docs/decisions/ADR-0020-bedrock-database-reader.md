---
type: decision
title: Read Bedrock world databases with a small read-only reader of our own
decided: 2026-12-01
stage: provisional
reopen_trigger: Mojang changes the database's file or compression format, the reader needs repeated fixes, or an open-source library that installs everywhere covers it
---

# ADR-0020: Read Bedrock world databases with a small read-only reader of our own

## Summary

The assistant will read Bedrock world databases (`db/`) with a small,
read-only Python reader of its own. It lists records and decodes their
little-endian NBT. It never interprets blocks, and never writes. This
replaces the "deferred" Bedrock reading in
[ADR-0017](ADR-0017-lean-on-tools-not-readers.md), following the
[directive's guidance on building our own](../design/directive.md#skills-and-deterministic-tools).

## Problem

Debugging and testing conversions needs to look inside Bedrock worlds. For
example, a conversion left holes in the Java output, and the cause was only
confirmed by listing the Bedrock records at the same positions. Today the
assistant can read a Bedrock world's `level.dat` but not its database.

ADR-0017 deferred database reading until an external tool was found. The
search found:

| Option | For | Against |
|---|---|---|
| Amulet's `amulet-leveldb` (Python) | Maintained; used by the Amulet editor | Not open source: its licence forbids commercial use and competing with Amulet, which doesn't fit an MIT project. No prebuilt package for Linux on ARM. |
| A Go library such as Dragonfly's LevelDB fork, run in a container | Open source; maintained | A container image to build, pin and update, and an interface to it, for a few hundred lines of reading |
| A reader of our own | No dependency; runs on every system | Code we own |

## Decision

We will write a read-only Bedrock database reader in Python, limited to:

1. **The storage container:** Google's LevelDB table (`.ldb`) and log (`.log`)
   files, with Mojang's zlib compression, resolved to the live value of each
   key.
2. **Record keys:** chunk position, dimension and record type, so a tool can
   list which records a chunk has.
3. **Little-endian NBT values:** decoded into plain Python values, for
   records stored as NBT, such as block entities and entities. Bedrock's NBT
   strings are plain UTF-8 and may hold NUL, which Java NBT libraries such
   as pynbt reject, so the reader has its own small decoder.

It will not interpret sub-chunk block storage, block states, items or
biomes; those stay with established tools. It opens files for reading only.
It is covered by automated tests on small synthetic databases.

First uses: a debugging command that summarises the records in an area,
comparing a source world with its conversion, and test fixtures.

## Why

**It matches the directive's conditions for building our own:**

- **Stable:** the LevelDB file format has been unchanged for about a decade.
  Mojang's additions are compression types. The chunk key layout changed
  once, in 1.18.30.
- **Small and focused:** under 400 lines: the storage format and an NBT
  decoder, a format unchanged for over a decade. A reader of this kind was
  written and used to confirm the empty-chunk cause.
- **Low maintenance:** what changes every release (block and item formats) is
  outside its scope. Automated tests cover it; no manual testing is needed.
- **The alternatives cost more to keep:** a non-open-source licence, or a
  container plus an interface to maintain, for a light reading job.

## Tradeoffs

**Pros**
- Works anywhere Python runs, with no extra install.
- Read-only by construction.

**Cons**
- We own the code, and must fix it if Mojang changes compression or key
  layout.
- It doesn't repair or write databases. That stays out of scope.

## References

- [ADR-0017: Lean on established tools](ADR-0017-lean-on-tools-not-readers.md)
- [knowledge/world-conversion.md: Chunker leaves empty chunks](../../knowledge/world-conversion.md#chunker-leaves-empty-chunks)
- [LevelDB table format](https://github.com/google/leveldb/blob/main/doc/table_format.md) · [log format](https://github.com/google/leveldb/blob/main/doc/log_format.md)
- [Bedrock level format](https://minecraft.wiki/w/Bedrock_Edition_level_format)
