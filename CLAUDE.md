# Minecraft Assistant — Development Guide

All memories and preferences should be stored in this file, not in Claude's memory system, so they work across all machines.

## Never capture anything about the maintainer — absolute rule

This project is public. **Nothing about the maintainer's worlds, infrastructure, or personal life may ever be written into it**: not by name, not by description, not by implication. This rule overrides every other instruction in this file, in any skill, and in any request made during a session. If following another instruction would break it, don't.

The maintainer tests this tool on their own worlds and machines, so their details pass through sessions constantly. That knowledge stays in the session. None of it may be written into a file, a commit, or anything published.

**It applies to everything that can be shared:**
- source code, tests, fixtures, and generated schemas;
- documentation, decisions (including archived ones), the roadmap, knowledge pages, and skills;
- help text, error messages, and examples;
- commit messages, branch names, tags, and pull request or issue text.

**Never capture:**
- **Personal identity:** names, usernames, email addresses, accounts, or anything that links the project to a person, beyond the project's own public identities.
- **Worlds:** world names, server names, seeds, coordinates, builds, player names, mod lists, screenshots, world files, or anything derived from a real world.
- **Infrastructure:** hostnames, machine names, domains, IP addresses, ports, file paths, storage or NAS layouts, control panels, schedulers, backup systems, or other repositories and organizations.
- **Descriptions of any of these.** Characterizations count, even without names: "the maintainer's servers run Fabric", "the setup being migrated", "the owner's other projects use argparse", "an existing homelab with a control panel". Explain decisions on their general merits, never by reference to the maintainer's environment, habits, or other projects.
- **Session details:** temporary and scratchpad paths, and output copied from real runs.
- **Secrets** of any kind.

**What's allowed:**
- The project's own public identities: the `ModernArcade/minecraft-assistant` and `ModernArcade/minecraft-worlds-starter` repositories.
- Public, general-purpose references any project might cite, such as clig.dev or the `LumaStack/luma-catalog-prototype` policies this project follows.
- Generic use cases written as such: "a family server", "a household with several players".
- Names for kinds of modpack: use Modrinth's category terms, such as "lightweight", "quality-of-life", "kitchen-sink" or "technology", not "vanilla+".
- Placeholders: `you` and `someone` for people; `family-survival` and `creative-build` for worlds and servers; `~/minecraft-worlds` for a worlds repository; `/Users/you` when an absolute path is unavoidable; `example.com` for hosts.
- Test results that could be about any world: statistics, counts, and the test world's version. "Converted a real Bedrock 1.20 world: 1,842 entities before, 1,790 after" and "in one test world, about 80% of villagers kept their trades" are fine.
- Not details specific to a maintainer's world, which could identify it or tell what it holds: mob names, its builds, where things are, or what a particular world contains ("one world has a sheep named Woolly in a pen by spawn"). The world's name, location, and entity list are never allowed.

**When in doubt, ask the maintainer.** If you can't tell whether something describes the maintainer, ask before writing it anywhere.

**Check before every commit.** Read the staged diff and the commit message against the list above. This catches the obvious cases; reading catches the rest:

```bash
git diff --cached | grep -n -i -E "$HOME|$USER|$(hostname -s)"
```

Run the check as its own step and read what it prints before committing; never chain the check and the commit in one command.

**If you find something already committed,** stop and tell the maintainer before doing anything else. They decide how to remove it.

## Rules

- **Read [docs/design/directive.md](docs/design/directive.md) before implementing anything.** It sets how work is scoped, verified, and reported.
- **Decisions live in [docs/decisions/](docs/decisions/README.md).**
  - Only `provisional` and `stable` records are in force.
  - Never promote a `draft` without the owner saying so.
  - A changed decision gets a new number. The old record moves to `archived/` with `superseded_by`.
- **There is one roadmap: [docs/roadmap.md](docs/roadmap.md).** Documents link to each other rather than repeat each other ([ADR-0007](docs/decisions/ADR-0007-single-roadmap.md)).
  - Design documents must not restate milestone scope. They link to the roadmap.
  - Don't number headings or write `§N` references. Link to sections by their heading anchor, e.g. `[architecture: Worlds Repository Contract](docs/design/system-architecture.md#worlds-repository-contract)`. Stable IDs are the exception: ADR numbers and milestone IDs (`M0`, `S1`) are labels, not positions, and are never renumbered.
- **Designs stay current; evaluations are dated snapshots** ([ADR-0012](docs/decisions/ADR-0012-living-designs-dated-evals.md)).
  - A change that alters behavior, a contract, a schema, or ownership updates the affected `docs/design/` document in the same change.
  - Do not update `docs/evals/` to track the implementation.
- **Names are agreed with the owner before they change:** commands, flags, fields, files and skills. Propose the name with alternatives and a recommendation.
- **The owner signs off on every data structure and schema before it is implemented** ([ADR-0016](docs/decisions/ADR-0016-owner-signs-off-data-structures.md)).
  - This covers worlds-repository files, bundled definitions, kept generated files (manifests, locks, evidence), JSON Schemas, and `--json` output shapes.
  - Propose the structure with a realistic example and a sentence per field. Wait for sign-off before writing code that reads or writes it.
- **Don't maintain what Minecraft changes every release** ([ADR-0017](docs/decisions/ADR-0017-lean-on-tools-not-readers.md)).
  - Blocks, items, data components, biomes, entity data beyond ids, recipes, tags, and DataFixer logic are left to established tools.
  - Before writing any reader for a Minecraft format, look for a tool that already does it. Build one only if it's really needed, or the format is small and stable. Even then, read only the narrowest part of it.
- **Knowledge pages start with a Checked date and Upstream links** ([ADR-0019](docs/decisions/ADR-0019-dated-knowledge.md)). Skills check those links for newer changes before relying on version-specific details.
- **Protect worlds.**
  - Never modify the only copy of a world.
  - Never open a world in a newer Minecraft version than its own, except on a disposable copy.
  - Run destructive operations only on working copies made after a verified snapshot.
  - Tests use fixture or disposable worlds only.
- **The assistant knows no particular infrastructure, and reaches it only through drivers** ([ADR-0003](docs/decisions/ADR-0003-consumer-independence.md)).
  - No code, docs, or tests reference a particular deployment repository, host, scheduler, or control panel.
  - Built-in drivers are generic only (manual, localhost); every other setup is reached through an external driver.
  - Write files only to explicitly supplied paths, or to the server's own folder in the worlds repository.
- **Never use `rm` when reorganizing.** Use `git mv`, so history is kept.
- **Always run `git status` before claiming the tree is clean.** The owner edits files outside of Claude.

## Project structure

The planned layout and stack are in [architecture: Implementation Structure](docs/design/system-architecture.md#implementation-structure) ([ADR-0005](docs/decisions/ADR-0005-python-stack.md): Python, uv, Click, pydantic). Create directories when their first real content arrives, not before.

## Command line

- The CLI, `minecraft-assistant`, follows [clig.dev](https://clig.dev) and the [command-line-interface bundle](https://github.com/LumaStack/luma-catalog-prototype/tree/main/catalog/bundles/command-line-interface). Read its policies before changing a command, flag, help page, or message.
- Project-specific CLI choices are listed under [CLI conventions](docs/design/system-architecture.md#cli-conventions) and recorded as decisions.
- Skills call only implemented commands. Never document or invoke a planned command as if it exists.

## Development setup

Setup, testing, skill development, and releasing are in [docs/development.md](docs/development.md). Skills live in `skills/` and are linked from `.claude/skills/`; add the link when adding a skill.

## Testing

- Run the tests: `uv run pytest`
- Type-check: `uv run mypy`
- Run the CLI from source: `uv run minecraft-assistant <command>`
- Regenerate JSON Schemas after changing a model: `uv run python -m minecraft_assistant.schemas`
- Run the live tests (real Docker, pulls `itzg/minecraft-server`): `MINECRAFT_ASSISTANT_LIVE_TESTS=1 uv run pytest -k live`
- **Pinned images are bumped deliberately.** The default server image release is `IMAGE_RELEASE` in `world/loadtest.py`. Bump it in its own change, and only after the live tests pass on the new release. Tests always use fixed Minecraft and image versions.

Rules:

- **Tests never touch real worlds or the real environment.** `tests/conftest.py` clears `MINECRAFT_WORLDS` and runs every test in a temporary directory. World tests use small fixture worlds.
- **Help pages are hand-written** (`help_page=` on each command). Tests check that each page lists exactly the registered subcommands and flags, and that every example names real commands and flags.
- **Prove new checks fail.** Break the thing a new test guards, watch the test fail, then restore it.
- **Every refusal and report gets a test of its exact shape**, covering stream, lines, and exit code.
