---
type: decision
title: Build with Python, uv, Click and pydantic
decided: 2026-11-30
stage: provisional
reopen_trigger: distribution as a single binary becomes a requirement, or Click/pydantic block a CLI-guideline requirement
---

# ADR-0005: Build with Python, uv, Click and pydantic

## Summary

The assistant is a Python package. uv manages its project, environment and lock
file. Click provides the CLI. pydantic models define the data and generate the
JSON Schema files.

## Problem

The directive prefers the project's established language and frameworks, but
this repository started empty. The work is mostly structured files
(YAML, TOML, JSON), HTTP calls to Modrinth, and running external tools
(packwiz, Docker Compose, Java utilities).

## Decision

We will use:

- **Python with uv.** uv handles the interpreter, dependencies, and tool
  installs in one fast tool.
- **Click** for the CLI.
- **pydantic v2** for data models. JSON Schema files are generated from the
  models and checked in, so schema and code can't drift apart.

Supporting libraries are ordinary implementation choices, listed in
[architecture: Implementation Structure](../design/system-architecture.md#implementation-structure).

## Why

**Click fits this CLI's requirements.** The tool will have about 20 commands in
groups. They share options (`--worlds`, `--json`) and must follow the
command-line-interface bundle:

- one exit-code table;
- parser errors translated before they reach command code;
- a custom help layout;
- a test for every message.

Click's command groups, exception-based error handling, overridable help
formatting and `CliRunner` test harness each handle one of these directly.
argparse needs a subclass or a workaround for each.

**pydantic gives one definition for validation and schema.** The directive
asks for JSON Schema. Generating it from the models means one definition, not
two to keep in step.

## Tradeoffs

**Pros**
- Less custom CLI plumbing to write, test and maintain.
- Schemas can't drift from the code that reads the files.

**Cons**
- Two runtime dependencies that a stdlib-only approach would avoid.

## Alternatives

- **argparse.** No dependency. It works, but needs custom error, help and testing layers at this CLI's size.
  It remains the right choice for small CLIs.
- **Typer.** Least code per command, but its Rich-styled default help would
  have to be overridden on top of Click's.
- **dataclasses with hand-written JSON Schema.** No dependency, but two
  definitions of every file format.
