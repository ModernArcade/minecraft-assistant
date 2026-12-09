# Decisions

One record per decision, named `ADR-NNNN-<slug>.md` with the next unused
four-digit number. Records follow the
[decision-records](https://github.com/LumaStack/luma-catalog-prototype/tree/main/catalog/bundles/decision-records)
bundle. Summary, Problem, Decision and Why are required. The other sections
appear only when they have something real in them.

**`stage` says how settled a record is and what may be edited:**

| `stage` | means | what you may edit |
| --- | --- | --- |
| `draft` | proposed, not yet decided | anything. Citing it is discouraged |
| `provisional` | decided and in force, on trial | the explanation, not the decision |
| `stable` | settled | the explanation only, with approval |
| `archived` | no longer the answer | nothing. It moves to `archived/` |

**A record leaves `draft` only when its owner says so.** Using a draft does not
promote it. Under the
[command-line-interface](https://github.com/LumaStack/luma-catalog-prototype/tree/main/catalog/bundles/command-line-interface)
bundle, only a `provisional` or `stable` record can overrule clig.dev.

**A changed decision gets a new number.** Archive the old record with
`superseded_by` pointing at the new one. Never reverse a position under the
number it was decided under.

## Records

| Record | Stage |
| --- | --- |
| [ADR-0001 Keep decisions in docs/decisions/](ADR-0001-decisions-in-docs.md) | provisional |
| [ADR-0002 Split the system into an assistant repository and a worlds repository](ADR-0002-two-repositories.md) | provisional |
| [ADR-0003 The assistant knows no particular infrastructure, and reaches it only through drivers](ADR-0003-consumer-independence.md) | provisional |
| [ADR-0005 Build with Python, uv, Click and pydantic](ADR-0005-python-stack.md) | provisional |
| [ADR-0006 The CLI is named minecraft-assistant](ADR-0006-cli-name.md) | provisional |
| [ADR-0007 One roadmap in docs/roadmap.md; documents reference rather than repeat](ADR-0007-single-roadmap.md) | provisional |
| [ADR-0008 Generate the server mod list from the packwiz pack](ADR-0008-server-mods-from-packwiz.md) | draft |
| [ADR-0009 A worlds repository keeps each server's content in one folder, and records worlds separately](ADR-0009-worlds-repository-layout.md) | provisional |
| [ADR-0010 Exit codes are 0 fine, 1 failed, 2 could not run](ADR-0010-exit-codes.md) | provisional |
| [ADR-0011 Messages go to stderr, data to stdout](ADR-0011-messages-on-stderr.md) | provisional |
| [ADR-0012 Designs stay current with the implementation; evaluations are dated snapshots](ADR-0012-living-designs-dated-evals.md) | provisional |
| [ADR-0013 The MVP delivers Java world workflows first; server migration follows](ADR-0013-world-workflows-first.md) | provisional |
| [ADR-0014 Run external Java tools in pinned Docker containers](ADR-0014-java-tools-in-docker.md) | provisional |
| [ADR-0015 Chunker is the assistant's Bedrock to Java converter; other converters are manual and documented](ADR-0015-chunker-converter.md) | provisional |
| [ADR-0016 The owner signs off on data structures and schemas before they are implemented](ADR-0016-owner-signs-off-data-structures.md) | provisional |
| [ADR-0017 Lean on established tools; write in-project format readers only when needed and stable](ADR-0017-lean-on-tools-not-readers.md) | provisional |
| [ADR-0018 Settings come from flags, then environment, then the settings file, then defaults](ADR-0018-settings-precedence.md) | provisional |
| [ADR-0019 Knowledge pages are dated and name their upstream sources; skills check upstream for newer changes](ADR-0019-dated-knowledge.md) | provisional |
| [ADR-0020 Read Bedrock world databases with a small read-only reader of our own](ADR-0020-bedrock-database-reader.md) | provisional |
| [ADR-0021 Shared example content lives in a starter worlds repository, minecraft-worlds-starter](ADR-0021-starter-worlds-repository.md) | provisional |
| [ADR-0022 Minecraft Assistant owns a server's Minecraft truth; it creates the Compose file, hands it over, and stays in its lane](ADR-0022-minecraft-truth-and-lanes.md) | draft |
| [ADR-0023 Drivers carry out each step; a driver is a program called once per step, with JSON in and out](ADR-0023-drivers.md) | draft |
| [ADR-0024 Each deploy freezes a timestamped revision, and one append-only history records everything](ADR-0024-revisions-and-history.md) | draft |
| [ADR-0025 Settings come from flags, then environment, then the server's instance.yaml, then the settings file; unset choices are asked](ADR-0025-settings-order-with-instances.md) | draft |
| [ADR-0026 packwiz is built from a pinned version on first use, and run directly](ADR-0026-packwiz-built-from-pinned-source.md) | draft |
| [ADR-0027 Community picks come from evidence, not curation](ADR-0027-community-picks-from-evidence.md) | draft |

## Archived

| Record | Superseded by |
| --- | --- |
| [ADR-0004 The MVP is a thin vertical slice: one definition generates a server's Compose file and client artifacts](archived/ADR-0004-thin-mvp.md) | ADR-0013 |
