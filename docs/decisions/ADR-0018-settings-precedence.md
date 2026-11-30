---
type: decision
title: Settings come from flags, then environment, then the settings file, then defaults
decided: 2026-11-30
stage: provisional
reopen_trigger: a setting needs to differ per worlds repository rather than per user
---

# ADR-0018: Settings come from flags, then environment, then the settings file, then defaults

## Summary

Every setting resolves in one order. A command-line flag wins, then an
environment variable, then `~/.config/minecraft-assistant/config.yaml`, then
a built-in default. Without a settings file, the defaults apply. The settings
file may record that the user accepts the Minecraft EULA, so they never have
to type `--accept-eula`.

## Problem

Users were retyping the same flags: the worlds repository, the storage root,
the temporary folder, and EULA acceptance. Trimming will add tunable rules
that need persistent personal defaults.

## Decision

We will resolve settings in this order, highest first:

1. Command-line flags.
2. Environment variables. Only for paths: `MINECRAFT_WORLDS` and
   `MINECRAFT_STORAGE`.
3. The settings file: `$XDG_CONFIG_HOME/minecraft-assistant/config.yaml`,
   defaulting to `~/.config/minecraft-assistant/config.yaml`.
   `MINECRAFT_ASSISTANT_CONFIG` can point to another file.
4. Built-in defaults.

The file format is documented in
[architecture: Settings File](../design/system-architecture.md#settings-file)
and was signed off by the owner ([ADR-0016](ADR-0016-owner-signs-off-data-structures.md)).

Everything has a default except two things:

- **The storage root.** There's no safe guess for where a user's worlds live.
  Only commands that record a world's location need it.
- **Minecraft EULA acceptance.** It must come from the user, either
  `--accept-eula` or `minecraft_eula: accepted` in the settings file. Writing
  it in the settings file is the user's own explicit acceptance, made once.

This was the owner's explicit choice.

## Why

**It's the conventional order.** clig.dev recommends it, so it matches what
users expect from other tools.

**Flags always win.** A one-off override never requires editing a file.

## Tradeoffs

**Cons**
- A value can come from four places. `--json` output and refusals say which
  source a location came from, where that matters.
