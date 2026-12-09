# Minecraft Assistant — Overall System Architecture and Ownership Model

**Version:** 0.4  
**Category:** Minecraft / Agentic Engineering / Infrastructure / Knowledge Management
**Status:** Proposed Architecture  
**Delivery scope:** [roadmap.md](../roadmap.md) · **Decisions:** [decisions/](../decisions/README.md)

---

# Vision and Scope

## Executive Summary

The Minecraft Assistant provides a reusable knowledge base, software management framework, operational toolset, and agentic assistant for managing Minecraft environments.

The project brings together existing Minecraft tools, curated knowledge, structured configuration, reusable procedures, and agentic capabilities into a cohesive system.

The assistant should support:

- Minecraft research and technical knowledge.
- Mod and modpack discovery.
- Software evaluation and recommendations.
- Compatibility analysis.
- Reproducible modpack management.
- Minecraft client management.
- Complete server deployment definitions.
- Docker-based Minecraft deployments.
- World inspection, conversion, trimming, and migration.
- Server administration and troubleshooting.
- Backup and recovery.
- Automated compatibility and deployment testing.
- Optional future structure and asset management.

The system should be useful to both human administrators and AI agents.

The assistant must distinguish between generally reusable functionality and information belonging to individual users, families, communities, and infrastructure environments.

The assistant should contain portable capabilities, general knowledge, and curated recommendations. Reusable example content lives in a starter worlds repository ([ADR-0021](../decisions/ADR-0021-starter-worlds-repository.md)).

Personal configurations, deployment instances, world inventories, operational records, and persistent Minecraft assets should be independently maintainable.

The architecture should enable this separation without introducing unnecessary repositories, services, frameworks, or abstraction layers.

## Product Vision

The assistant should eventually enable a user to make requests such as:

- Recommend the best mods for a particular gameplay experience.
- Find a suitable modpack for a specific Minecraft version.
- Design a Minecraft server for a family.
- Generate a complete Docker Compose deployment.
- Create a compatible Prism Launcher client.
- Inspect an existing Minecraft world.
- Convert a Bedrock world to Java.
- Trim unused portions of a world.
- Identify which servers require updates.
- Diagnose a Minecraft server crash.
- Evaluate whether a proposed upgrade is safe.
- Back up and restore a Minecraft environment.

Advanced future capabilities may include:

- Managing a reusable library of Minecraft buildings.
- Extracting structures from existing worlds.
- Discovering compatible structures from external libraries.
- Generating and placing buildings using AI.
- Managing large collections of Minecraft assets.
- Operating autonomous Minecraft gameplay agents.

The assistant should not require an AI agent to perform deterministic operations.

Agents provide expertise, reasoning, coordination, and assistance. Established tools and independently usable interfaces provide execution.

## Architectural Priorities

The following priorities should guide implementation, in approximately this order:

1. Protect irreplaceable Minecraft data.
2. Maintain a simple and understandable architecture.
3. Reuse established Minecraft software.
4. Separate reusable functionality from personal data.
5. Support reproducible software configurations.
6. Maintain portable Agent Skills.
7. Preserve explicit data ownership.
8. Support user-owned definitions kept outside the assistant.
9. Collect evidence rather than make unsupported compatibility claims.
10. Introduce complexity only when demonstrated requirements justify it.
11. Support streamlined upgrade paths

## Non-Goals

The project will not initially attempt to:

- Become a comprehensive Minecraft mod provider.
- Replace Modrinth or CurseForge.
- Replace packwiz.
- Replace Prism Launcher.
- Replace Docker Compose.
- Implement a Minecraft server runtime.
- Replace existing world-editing engines.
- Become a centralized Minecraft hosting service.
- Become a comprehensive infrastructure management platform.
- Require a persistent database server.
- Require an AI agent runtime.
- Require an MCP server.
- Require a graphical interface.
- Build a comprehensive structure and asset library during the MVP.
- Introduce independent services for every architectural responsibility.

---

# Existing Designs and Findings

## Existing Design Coverage

The following areas have already been addressed through architectural designs or technology evaluations.

| Area | Existing Coverage |
|---|---|
| Hybrid Mod Management | Detailed architectural design |
| Deployment Packs | Detailed architectural design |
| Agent Skills | Detailed architectural design |
| World conversion | Technology evaluation |
| World trimming | Technology evaluation |
| Structure migration | Technology evaluation and operational guidance |
| Modded Minecraft clients | Technology evaluation |
| Minecraft MCP servers | Technology evaluation |
| Backup and recovery | Requirements within existing designs |
| Server administration | Partial coverage |
| Testing and verification | Partial coverage |
| Security and authorization | Partial coverage |
| Operational integrations | Partial coverage |

These documents provide useful foundations but do not independently establish the overall system ownership model.

## Existing Technology Findings

Established Minecraft and infrastructure tools already provide significant functionality.

| Responsibility | Existing Technology |
|---|---|
| Software repositories | Modrinth, CurseForge |
| Modpack management | packwiz |
| Client management | Prism Launcher |
| Java server deployment | Docker, Docker Compose, itzg Minecraft Server |
| World conversion | Chunker, je2be |
| World trimming | MCA Selector |
| Offline world editing | Amulet |
| Structure editing | WorldEdit |
| Structure previews | Litematica |
| Terrain pre-generation | Chunky |
| Performance profiling | Spark |
| Crossplay | Geyser, Floodgate |
| Permissions | LuckPerms |
| Remote server commands | RCON |
| Configuration versioning | Git |
| Structured validation | JSON Schema |
| Agent procedures | Agent Skills |

The framework should primarily provide integration, coordination, curation, validation, and reusable workflows over these technologies.

## Remaining Architectural Gaps

The preceding designs identify several areas requiring additional architectural decisions.

| Area | Remaining Gap |
|---|---|
| Overall architecture | Component ownership and integration boundaries |
| Repository ownership | Separation of assistant and user-owned information ([ADR-0002](../decisions/ADR-0002-two-repositories.md)) |
| World management | First-class world identity and lifecycle |
| Environment inventory | Tracking actual servers, clients, and worlds |
| Artifact management | Storage, integrity, provenance, and retention |
| Tool integration | Consistent discovery and invocation of existing tools |
| Testing | Reusable isolated compatibility and deployment testing |
| Backup and recovery | Recovery contracts and verification |
| Server operations | Ongoing management of deployed environments |
| Knowledge management | Organization and maintenance of reusable knowledge |
| Structure and asset management | Advanced future reusable asset libraries |
| Security | Independent enforcement of operational restrictions |

These are architectural concerns, not necessarily separate software subsystems.

Some may initially require only a directory convention, structured metadata, and a documented procedure.

---

# Architectural Principles

## Separation by Ownership and Lifecycle

Components should be separated when they have meaningfully different:

- Owners.
- Permissions.
- Privacy requirements.
- Lifecycles.
- Storage requirements.
- Distribution requirements.
- Portability requirements.
- Release schedules.

Components should not be separated merely because they perform different functions.

For example:

- Mod discovery and Deployment Pack resolution are distinct responsibilities but may reside in the same Python package.
- Personal world data and general Minecraft knowledge have different ownership and storage requirements and should remain separate.
- A structure library may be consumed by the assistant without being owned or maintained by the assistant project.

## Shared Framework, Independent User Data

The Minecraft Assistant must not assume that the repository containing its implementation is also the repository containing a user's Minecraft environment.

The framework should be independently installable and updateable.

User data must remain independently maintainable.

Updating, reinstalling, or replacing the assistant must not require moving or recreating personal Minecraft data.

## Local-First Architecture

Prefer:

- Local files.
- Git-versioned definitions.
- Existing command-line tools.
- Configurable filesystem locations.
- Existing infrastructure providers.
- Human-readable configuration.
- Independently usable generated artifacts.

Avoid introducing centralized services unless a demonstrated requirement cannot be satisfied adequately through local tooling.

## Reference Rather Than Replicate

External software repositories remain authoritative for current upstream information.

The assistant should reference external software, packs, artifacts, worlds, and libraries rather than unnecessarily copy them.

## Prefer Composition Over Deep Inheritance

Reusable profiles, explicit references, and configuration composition should be preferred over deep inheritance hierarchies.

External content should be consumed through well-defined formats and locations.

Avoid creating a complex extension framework simply to load files from another directory.

## One Authoritative Source per Concern

Each piece of information should have a clear authoritative owner.

Examples:

- Upstream release metadata belongs to upstream repositories.
- Curated recommendations belong to the catalog.
- Managed modpack configuration belongs to packwiz.
- Deployment intent belongs to Deployment Packs.
- Actual deployment configuration belongs to instances.
- Actual world data belongs to world storage.
- Runtime observations belong to operational records.
- User preferences belong to the worlds repository.

## Optional Capabilities Remain Optional

The assistant should remain useful when optional capabilities are unavailable.

Examples:

- Mod discovery should not require Docker.
- Deployment Pack authoring should not require an existing Minecraft server.
- World conversion should not require a structure library.
- Agent Skills should not require an MCP server.
- Research should not require a worlds repository.
- Vanilla deployment should not require CurseForge credentials.

## Independent Execution and Verification

Agent Skills guide behavior.

Tools perform operations.

Authorization systems constrain operations.

Verification establishes whether operations succeeded.

These responsibilities must remain distinguishable even when implemented within the same application.

## Progressive Complexity

Begin with the simplest implementation that satisfies the requirement.

Examples:

| Initial Implementation | Possible Later Evolution |
|---|---|
| YAML files | Generated SQLite index |
| Local directory discovery | Remote library discovery |
| Explicit provider mappings | Capability-based provider registry |
| CLI commands | Optional MCP interface |
| Manual operational hooks | Automated lifecycle integration |
| Local test containers | Dedicated compatibility lab |
| One worlds repository | Additional pack directories and shared libraries |
| External filesystem references | Artifact storage providers |

Do not implement the later evolution until it solves an actual problem.

---

# Overall System Architecture

## Logical Architecture

```text
Human Administrator / AI Agent
              |
              v
     Interaction Interfaces
     CLI / Skills / Optional MCP
              |
              v
     Minecraft Management Capabilities
              |
    +---------+---------+----------+
    |                   |          |
 Knowledge         Mod Management  Deployment Packs
    |                   |          |
    +-------------------+----------+
              |
    World Management / Operations
    Inventory / Testing / Recovery
              |
              v
      Existing Tools and Providers
              |
              v
         Minecraft Environments


Cross-cutting responsibilities:

- Worlds-repository discovery
- Data ownership
- Artifact management
- Security and authorization
- Verification
- Observability
```

This diagram describes logical relationships.

It does not require separate applications, network services, or runtime processes.

## Architectural Components

| Component | Responsibility | Initial Scope |
|---|---|---|
| Knowledge Base | General technical knowledge | Core |
| Curated Catalog | Selected projects and recommendations | Core |
| Hybrid Mod Management | Discovery, compatibility, resolution | Core |
| Deployment Pack Management | Complete environment definitions | Core |
| Agent Skills | Reusable agent procedures | Core |
| Worlds Repository Support | Discovery, validation, and maintenance of user content | Core |
| Tool Integration | Access to established Minecraft tools | Core |
| Testing and Verification | Validate generated and running configurations | Core |
| World Management | Inspect and manage persistent worlds | Incremental |
| Environment Inventory | Track actual installations | Incremental |
| Artifact Management | Manage references, integrity, and storage | Incremental |
| Server Operations | Maintain running environments | Incremental |
| Backup and Recovery | Protect and restore persistent state | Incremental |
| Structure and Asset Library | Manage reusable Minecraft creations | Advanced future |
| Autonomous Gameplay | AI-controlled Minecraft players | Advanced future |

## Relationship to Existing Agentic Engineering Architecture

The assistant may be used within a broader Agentic Engineering System.

It should not recreate general-purpose responsibilities such as:

- Agent scheduling.
- Work management.
- Identity management.
- General-purpose observability.
- Policy enforcement.
- Secret management.
- Infrastructure provisioning.
- Agent communication.
- Artifact delivery.

Where such capabilities already exist, integrate with them.

The Minecraft Assistant supplies domain-specific knowledge, capabilities, workflows, and providers.

---

# Repositories and Ownership

## Ownership Model

The system uses two repositories plus external storage.

| Location | Owns |
|---|---|
| `minecraft-assistant` | All management behavior. This includes source code, the CLI, schemas, Agent Skills, general knowledge, the curated catalog, the taxonomy, bundled reference definitions, tests, and synthetic fixtures. |
| Worlds repository (conventionally `minecraft-worlds`) | A user's declarative Minecraft content. This includes server definitions (Deployment Packs), packwiz modpacks, server configuration files, datapacks, personal catalog additions, world metadata, protected regions, and personal knowledge. |
| External storage | World files, player data, backups, downloaded binaries, caches, generated releases, and logs. |
| External secret management | Credentials. |

Rules:

- The assistant is useful without a worlds repository.
- One worlds repository is active at a time.
- The worlds repository contains no management logic. It must not hold scripts that duplicate assistant behavior. Gameplay-specific executable content, such as datapacks and mod configuration, counts as content, not management logic.
- The assistant creates, validates, and maintains supported worlds-repository content. It never silently overwrites personal configuration. It never migrates a worlds-repository schema automatically.
- Both repositories are versioned and upgraded independently. Upgrading the assistant never requires moving or recreating worlds-repository content.
- The assistant has no knowledge of any particular consumer, such as an infrastructure repository, host, or control panel. Consumers invoke the assistant and read from both repositories. The assistant writes generated artifacts only to an explicitly supplied output path.

These categories describe ownership and storage boundaries. They do not imply separate applications or services.

## Ownership Decision Framework

| Question | Destination |
|---|---|
| Is this reusable implementation code, schema, or procedure? | `minecraft-assistant` |
| Is this generally applicable Minecraft knowledge? | `minecraft-assistant` |
| Would most users benefit from this recommendation? | `minecraft-assistant` catalog |
| Is this a portable, generally useful example? | `minecraft-assistant` reference definitions |
| Does this describe a particular person's server, client, world, or preferences? | Worlds repository |
| Is this large binary or persistent runtime data? | External storage |
| Is this a credential? | External secret management |
| Can this be regenerated safely? | Generated output or cache |
| Is this specific to how one deployment target operates (hosts, schedulers, panels)? | The consumer, outside both repositories |

If ownership is unclear, keep the data out of `minecraft-assistant` until it has been shown to be generally reusable.

## Ownership Examples

| Information or Asset | Location |
|---|---|
| Evaluation of Prism Launcher | Assistant knowledge base |
| Preference for Prism Launcher | Assistant catalog recommendation |
| Generic Vanilla or Fabric server definition | Assistant reference definitions |
| A family's Fabric server definition and its packwiz modpack | Worlds repository |
| A server's mod configuration files and custom datapacks | Worlds repository |
| Protected regions in a family world | Worlds repository |
| Minecraft world files | External storage |
| General instructions for chunk trimming | Assistant knowledge and skills |
| Docker host address and data paths | Consumer (supplied at render or deploy time) |
| CurseForge API key | External secret management |
| Downloaded mod JAR | Cache |
| Startup-test evidence for a reference definition | Assistant (reference evidence) |
| Startup-test evidence for a personal server | Worlds repository or configured output |

---

# Repository Organization

## Implementation Structure

### Technology

| Concern | Choice |
|---|---|
| Language | Python 3.12+ |
| Project, environments, lock file | uv |
| CLI framework | Click |
| Data models and validation | pydantic v2. JSON Schema files are generated from the models (`uv run python -m minecraft_assistant.schemas`) and checked in. A test fails when they drift. |
| YAML | ruamel.yaml, round-trip mode, so assistant edits to worlds-repository files preserve comments and ordering |
| NBT (world files) | PyNBT (MIT), for Java and Bedrock `level.dat` and chunk data. Anvil region files are parsed in-project. |
| TOML (packwiz) | `tomllib` for reading. packwiz itself performs writes. |
| HTTP (Modrinth) | httpx |
| Tests | pytest. Click's `CliRunner` tests command output and exit codes. |
| Type checking | mypy |
| Rendering | Python data structures serialized to YAML. There is no templating engine. |

### Repository layout

```text
minecraft-assistant/
├── pyproject.toml
├── uv.lock
├── src/minecraft_assistant/
│   ├── cli/            # Click groups, help formatting, exit codes, output helpers
│   ├── worlds.py       # worlds-repository discovery and validation
│   ├── paths.py        # path safety
│   ├── containers.py   # pinned tool containers
│   ├── world/          # reading Java and Bedrock worlds (inspection)
│   ├── server/         # server definition model, Compose rendering, locks, startup tests
│   ├── packwiz.py      # packwiz invocation and metafile parsing
│   ├── modrinth.py     # Modrinth API client
│   └── catalog.py      # curated catalog loading, validation, query
├── schemas/            # generated JSON Schema (worlds repository, server definition, catalog)
├── catalog/            # curated project YAML + taxonomy
├── knowledge/          # Markdown knowledge base
├── skills/             # canonical Agent Skills (SKILL.md folders)
├── docs/               # architecture, designs, evaluations, roadmap
└── tests/
```

Directories are created when their first real content arrives, not before. Modules split when they grow, not in advance.

## Worlds Repository Contract

A worlds repository is any directory containing a `minecraft-worlds.yaml` marker file. The marker currently holds only `schema_version: 1`. Unknown settings are rejected, so a typo can't pass silently. Shared defaults are added to the schema when a command first uses them. `minecraft-assistant worlds check` validates the marker, then every server's `blueprint.yaml` and `instance.yaml` ([server management](server-management.md#server-blueprint)). Its JSON Schema is `schemas/minecraft-worlds.schema.json`. With `--json` it reports `path`, `source`, `valid`, and `messages` in the shared format below, each with a `file` relative to the repository; `valid` is false only when a message is an `error`, so warnings never fail the check. `world snapshot` and `world verify` report their verification `messages` the same way.

The world record format is in [World Metadata](#world-metadata). `minecraft-assistant world add` writes new records and never overwrites one.

Proposed initial layout (confirm during roadmap M0):

```text
minecraft-worlds/
├── minecraft-worlds.yaml        # marker: schema_version (shared defaults are added when a command uses them)
├── worlds/
│   └── <id>/
│       └── world.yaml           # identity, edition, version, location, parent world, protected regions
├── shared/
│   └── datapacks/               # datapacks mounted into several servers
└── servers/
    └── <id>/
        ├── server.yaml          # server definition (MVP form of a Deployment Pack); being redesigned, see server-management.md
        ├── pack/                # packwiz pack — the single mod list for client and server
        ├── config/              # server-side mod configuration
        ├── datapacks/
        └── client/              # client launcher instance name and icon
```

Each server's content lives together in one folder. Nothing else needs to be kept in sync with it.

Worlds are recorded separately from servers, because a world can move between servers ([World Management](#world-management)). A `world.yaml` holds metadata only. World files stay in external storage, located relative to a storage root that each machine supplies, so machine paths never enter the worlds repository.

The assistant locates the worlds repository in this order:

1. The `--worlds <path>` option.
2. The `MINECRAFT_WORLDS` environment variable.
3. The nearest ancestor of the current directory that contains `minecraft-worlds.yaml`.

Commands that need a worlds repository and cannot find one refuse. The refusal names the ways to supply one. Commands that do not need one, such as research, catalog queries, and Modrinth search, never look for it.

Relative paths resolve against the file that declares them. References must not escape the worlds repository except through explicitly configured storage roots.

## Settings File

Settings resolve in this order, highest first ([ADR-0018](../decisions/ADR-0018-settings-precedence.md)):

1. Command-line flags.
2. Environment variables, for paths only.
3. The settings file.
4. Built-in defaults.

The settings file is `$XDG_CONFIG_HOME/minecraft-assistant/config.yaml`, defaulting to `~/.config/minecraft-assistant/config.yaml`. `MINECRAFT_ASSISTANT_CONFIG` can point to another file. Without a file, defaults apply. The format was signed off by the owner on 2026-11-30 ([ADR-0016](../decisions/ADR-0016-owner-signs-off-data-structures.md)), and its schema is `schemas/config.schema.json`.

```yaml
schema_version: 1                     # optional
worlds: ~/minecraft-worlds            # flag --worlds;   env MINECRAFT_WORLDS
storage: ~/minecraft/worlds           # flag --storage;  env MINECRAFT_STORAGE
tmp_dir: /Volumes/scratch             # flag --tmp-dir
minecraft_eula: accepted              # instead of --accept-eula on every command
minecraft_player: you                 # made operator on workbench servers; flag --op
schematics_dir: ~/minecraft/schematics  # shared WorldEdit schematics; default structures/ in the worlds repository
scratch_dir: ~/scratch/minecraft-assistant  # disposable work kept until you delete it; default scratch/ in the tool's cache
snapshots_dir: /Volumes/backup/snapshots     # flag --snapshot-dir, or --output on world snapshot; default snapshots/ in the tool's data folder
conversions_dir: ~/minecraft/worlds/converted  # world convert without --output; default conversions/ in the tool's data folder
test_run_mode: ask                             # ask, always or never: test changes before deploying; a server's instance.yaml wins
max_forced_chunks: 256                         # most chunks world simulate keeps loaded

trim:
  min_inhabited_minutes: 5            # keep chunks players spent at least this long near; 0 turns the rule off
  buffer_blocks: 32                   # buffer around protected areas that don't set their own
```

Every setting is optional. Unknown settings are rejected, so a typo can't pass silently. Everything has a default except the storage root, which is needed only to record a world's location, and EULA acceptance, which only the user can give.

`tmp_dir` holds files a command deletes before it finishes. `scratch_dir` holds disposable work the user keeps until they delete it, such as test conversions, workbench copies made to try things out, and test schematics. It defaults to `scratch/` in the tool's cache (`$XDG_CACHE_HOME/minecraft-assistant`, or `MINECRAFT_ASSISTANT_CACHE`), and skills put such work there instead of asking where it goes.

`snapshots_dir` and `conversions_dir` hold things the user needs to keep, so they default to the tool's data folder, `$XDG_DATA_HOME/minecraft-assistant` (normally `~/.local/share/minecraft-assistant`): not the cache, which may be cleared, and not the settings folder, which is meant for small files. Commands that take a snapshot first (`world convert`, `world trim apply`, `world items fix`) snapshot into `snapshots_dir` unless given `--snapshot-dir` or an existing `--snapshot`; giving both is refused. `world convert` without `--output` writes to `<conversions_dir>/<source folder>-java-<version>`. Recording with `--id` still needs the output inside the storage root.

`minecraft-assistant config show` lists every setting the file accepts, resolved as commands resolve it (without flags, since it has none), and where each value comes from. The output was signed off by the owner (ADR-0016).

```json
// config show --json
{
  "file": "/Users/you/.config/minecraft-assistant/config.yaml",
  "file_exists": true,
  "settings": {
    "worlds": { "value": "/Users/you/minecraft-worlds", "source": "environment" },
    "storage": { "value": null, "source": "unset" },
    "tmp_dir": { "value": null, "source": "default", "note": "the system's temporary folder" },
    "scratch_dir": { "value": "/Users/you/scratch/minecraft-assistant", "source": "file" },
    "trim.buffer_blocks": { "value": 32, "source": "default" }
  }
}
```

- `file`: the settings file in use; `file_exists` says whether it is there.
- `settings`: every setting the file accepts, keyed by its name, with nested ones dotted.
- `value`: the resolved value, paths expanded. `null` when unset, or when the default depends on where a command runs.
- `source`: `environment`, `file`, `default`, or `unset`.
- `note`: what the default is, when `value` is `null` but a default applies.

## Read and Write Behavior

| Location | Normal Write Behavior |
|---|---|
| Installed assistant | Read-only |
| Assistant development checkout | Writable only by authoring operations that are intentionally run against it |
| Worlds repository | Writable only by commands whose purpose is to change it. Personal configuration is never silently overwritten. |
| Explicit output path | Writable |
| Cache | Writable and disposable |
| World storage | Restricted per operation. See [World Management](#world-management). |
| Backup storage | Restricted per provider |

Reading a location never implies permission to modify it.

## Deployment Pack Sources

The assistant owns the Deployment Pack contract: schemas, validation, resolution, rendering, and testing. It does not need to own the packs.

| Source | Identifier prefix | Scope |
|---|---|---|
| Bundled reference definitions | `core:` | MVP |
| Worlds repository | `worlds:` | MVP |
| Additional configured pack directories | `<namespace>:` | Later extension. See the [roadmap](../roadmap.md). |

Rules:

- Bundled reference definitions stay few. They demonstrate correct usage, support tests, and provide starting points. Gameplay-specific packs belong in worlds repositories.
- An unqualified identifier is accepted when it resolves unambiguously. Conflicting definitions are never silently chosen between.
- A resolved deployment records its source, path, content hash, and Git revision where one is available.
- All sources use the same schema.
- Pack definitions are declarative and untrusted until validated. They cannot authorize arbitrary shell execution, privileged containers, arbitrary host mounts, credential access, production deployment, or destructive world operations.

## Deployment Artifacts Remain Independent

Generated deployments are usable without the assistant installed or running. A consumer can:

1. Render a server definition to an output directory.
2. Copy or commit the output into its own deployment repository.
3. Supply environment-specific values, such as data paths, through standard mechanisms.
4. Operate it with standard Docker Compose tooling.

The assistant is a management and engineering layer. It is not a runtime dependency of Minecraft.

---

# Knowledge Base Architecture

## Knowledge Management Responsibilities

The knowledge base should preserve useful Minecraft understanding independently of particular agent sessions.

It should contain:

- Technical reference information.
- Research findings.
- Technology evaluations.
- Recommendations.
- Architectural decisions.
- Implementation designs.
- Operational guides.
- Troubleshooting information.
- Compatibility evidence.
- Known limitations.

Skills should consume this knowledge rather than duplicate it.

## Findings vs. Recommendations

Maintain an explicit separation.

**Findings** describe:

- Documented upstream behavior.
- Observed functionality.
- Research evidence.
- Test results.
- Known limitations.
- Unresolved information.

**Recommendations** describe:

- Preferred technologies.
- Proposed approaches.
- Engineering decisions.
- Selection rationale.
- Contextual suitability.

A new finding should not automatically change an approved recommendation.

## Knowledge Organization

Prefer a domain-oriented organization rather than a deep hierarchy based exclusively on document types.

Example:

```text
knowledge/
├── architecture/
├── design/
├── clients/
├── servers/
├── mods/
├── modpacks/
├── world-management/
├── structure-management/
├── operations/
└── agentic-tooling/
```

Individual documents can identify their type using headings or lightweight front matter.

This allows related information to remain together.

Do not reorganize existing documents merely to satisfy a theoretical taxonomy.

## Knowledge Metadata

Where useful, documents may include:

```yaml
---
type: evaluation
status: reviewed
last_reviewed: "2026-11-30"

applies_to:
  editions:
    - java

related:
  - minecraft-hybrid-mod-management
---
```

Potential metadata includes:

- Document type.
- Review status.
- Review date.
- Applicable Minecraft editions.
- Applicable versions.
- Relevant technologies.
- Supporting references.
- Superseded documents.

Do not require extensive metadata for every simple knowledge document.

## Knowledge Discovery

Initial knowledge discovery should use:

- Meaningful filenames.
- Directory organization.
- Markdown headings.
- Cross-references.
- Repository text search.
- Agent Skill references.

A generated index may be introduced when useful.

Vector databases, embeddings, and dedicated retrieval services are not MVP requirements.

## Shared vs. Personal Knowledge

General knowledge belongs in the assistant.

Examples:

- How to convert Minecraft worlds.
- Differences between server implementations.
- How packwiz manages modpacks.
- How to configure crossplay.

Personal knowledge belongs in the worlds repository.

Examples:

- Why a particular family selected a modpack.
- A known issue involving a private server.
- The history of a particular world.
- The location of important structures.
- Private infrastructure troubleshooting notes.

Useful generalized findings may be contributed from a worlds repository back to the assistant after review and removal of personal information.

---

# Hybrid Mod Management

## Responsibility

Hybrid Mod Management remains the authoritative component for Minecraft software discovery, curation, evaluation, compatibility analysis, and release selection.

Its implementation is defined in the separate Hybrid Mod Management design.

## Shared and Personal Catalogs

> The shared curated catalog is replaced by community picks counted from popular modpacks ([ADR-0027](../decisions/ADR-0027-community-picks-from-evidence.md), draft). Personal catalogs below aren't decided by it.

The assistant provides a curated general-purpose catalog.

A worlds repository may optionally provide:

- Additional project records.
- Personal recommendations.
- Custom collections.
- Private compatibility findings.

The framework should support querying both sources.

Do not require users to fork or modify the shared catalog to maintain personal preferences.

## Catalog Composition

Initially, prefer explicit source-aware querying over complex merging.

For example:

- Core catalog recommendations remain identifiable as core recommendations.
- Personal recommendations remain identifiable as personal recommendations.
- Verified identities may be reconciled across sources.
- Conflicting facts remain visible.
- User preferences may affect selection without overwriting shared findings.

A personal recommendation may take precedence for that user's requested environment.

It must not silently become a universal recommendation.

## Managed Modpacks

Managed modpacks may reside in:

- The starter worlds repository for reusable examples ([ADR-0021](../decisions/ADR-0021-starter-worlds-repository.md)).
- The worlds repository for a user's own modpacks.

Use packwiz as the preferred authoritative format.

The framework should consume modpacks by reference rather than assume they are stored beneath its own repository root.

---

# Deployment Management

## Responsibility

Deployment Management is responsible for translating a reusable Minecraft environment definition into deployable artifacts.

The separate Deployment Packs design remains authoritative for its detailed behavior.

The architecture defined here adds external source discovery and ownership separation.

## Deployment Domain Model

```text
Deployment Pack
       |
       v
Deployment Lock
       |
       v
Deployment Release
       |
       v
Deployment Instance
       |
       v
Persistent Minecraft World
```

Each entity has a separate lifecycle.

A Deployment Pack may produce multiple releases.

A release may be deployed into multiple instances.

A world may be migrated between compatible instances.

## Core Deployment Responsibilities

- Pack discovery.
- Pack validation.
- Profile composition.
- Runtime selection.
- Software resolution integration.
- Container image resolution.
- Deployment locking.
- Docker Compose rendering.
- Client artifact generation.
- Isolated deployment testing.
- Release packaging.
- Instance-specific rendering.

Production orchestration may remain a later extension.

---

# World Management

## World Management Overview

Minecraft worlds are among the most valuable persistent assets managed by the assistant.

A world may contain years of player-created content that cannot be reproduced simply by reinstalling Minecraft.

Worlds must therefore be treated as first-class entities independently of servers.

**A server hosts a world. A world is not a server.**

## Initial World Management Scope

The initial implementation should support practical world-management workflows using established tools.

| Capability | Initial Priority |
|---|---|
| World inspection | High |
| World identity and metadata | High |
| World conversion | High |
| World trimming | High |
| Protected region definitions | High |
| Migration planning | High |
| Backup prerequisites | High |
| World validation | High |
| World lineage tracking | Medium |
| World archival | Medium |
| World visualization | Later |
| Advanced world comparison | Later |
| Automated world repair | Later |
| Shared world-template libraries | Future |

A full world-management platform is not required for the initial implementation.

## World Metadata

World metadata belongs to the worlds repository. Actual world files belong to configured storage.

The formats below were signed off by the owner on 2026-11-30 ([ADR-0016](../decisions/ADR-0016-owner-signs-off-data-structures.md)). They change only with a new sign-off. Their JSON Schemas are in `schemas/`.

### World record

`worlds/<id>/world.yaml` holds only facts that don't drift. Observed state, such as the Minecraft version, changes whenever a server opens the world. It is read with `world inspect`, never stored.

```yaml
schema_version: 1
id: family-java-trimmed          # lowercase words joined by single hyphens
name: Family Survival            # optional display name
edition: java                    # java | bedrock
location: family-java-trimmed    # world folder, relative to this machine's storage root
parent: family-java              # optional: the recorded world this one was made from
protected_regions:
  - id: town
    dimension: minecraft:overworld
    corner_a: [-500, -500]       # inclusive block x, z
    corner_b: [500, 500]
    buffer_blocks: 64            # optional; otherwise the settings default (trim.buffer_blocks)
    note: Main village and farms # optional
  - id: rail-line
    dimension: minecraft:overworld
    selection: protected/rail-line.csv   # painted in MCA Selector; instead of corners
```

An area is either two corners or a painted selection, never both. A selection is stored beside the record in MCA Selector's own format, so it can be reopened and edited there. `world protect` adds areas. An area's own `buffer_blocks` wins over the settings default. Buffers are in blocks and rounded up to whole chunks, because trimming works in chunks.

Each conversion or trim produces a new record whose `parent` links back, so a world's history is a chain of records. Block corners convert to chunks by floor division (block -1 is in chunk -1). Dimensions use namespaced ids such as `minecraft:the_nether`.

### Content fingerprint

`content_sha256` identifies an exact state of a world's files. It is the SHA-256 of `sha256sum`-style lines (`<file sha256>  <relative path>`), sorted by path. Snapshots and load tests of the same state share the same fingerprint. Any change to the files, from play, a server, or another tool, changes it. Stored facts about a world are never trusted. Commands inspect and fingerprint the world when they act on it.

### Snapshot manifest

Each snapshot is `<folder>-<UTC timestamp>.tar.gz` with a `<folder>-<UTC timestamp>.manifest.json` beside it:

```json
{
  "format": 1,
  "source_name": "family-survival",
  "created": "20261130T204001Z",
  "archive": "family-survival-20261130T204001Z.tar.gz",
  "archive_sha256": "7c50…",
  "content_sha256": "9f2c…",
  "version": "1.21.1",
  "data_version": 3955,
  "last_played": "2026-11-28T19:12:44Z",
  "last_modified": "2026-11-29T08:03:10Z",
  "files": {
    "level.dat": { "size": 94, "sha256": "2c44…" },
    "region/r.0.0.mca": { "size": 172032, "sha256": "e312…" }
  }
}
```

### Load-test evidence

A load test is evidence about one moment and one exact world state: those files loaded cleanly on that server. It is a gate during an operation (convert, trim, or paste, then check, then decide), not a statement about the world afterwards. The report is printed with `--json` and written to a file only when requested.

```json
{
  "format": 1,
  "kind": "world-load-test",
  "assistant_version": "0.1.0",
  "result": "passed",
  "world": {
    "record": "family-java-trimmed",
    "edition": "java",
    "version": "1.21.1",
    "data_version": 3955,
    "last_played": "2026-11-28T19:12:44Z",
    "last_modified": "2026-11-29T08:03:10Z",
    "content_sha256": "9f2c…"
  },
  "server": {
    "type": "vanilla",
    "minecraft_version": "1.21.1",
    "image": "itzg/minecraft-server:2026.11.1-java21",
    "image_digest": "sha256:…"
  },
  "checks": [
    { "id": "world-copied", "name": "world copied and verified", "result": "passed", "checked_at": "2026-11-30T20:40:03Z" },
    { "id": "server-ready", "name": "server ready", "result": "passed", "checked_at": "2026-11-30T20:40:41Z",
      "detail": "Done (3.214s)! For help, type \"help\"" },
    { "id": "world-loaded", "name": "existing world was loaded", "result": "passed", "checked_at": "2026-11-30T20:40:41Z",
      "detail": "level \"Family Survival\", seed unchanged" },
    { "id": "no-load-errors", "name": "no errors while loading", "result": "passed", "checked_at": "2026-11-30T20:40:42Z" }
  ],
  "messages": []
}
```

The fields work as follows:

- `result` is `passed` only if every check passed. Each check's `result` is `passed`, `failed`, or `skipped`. Checks after a failure are skipped and have no `checked_at`.
- `world.record` is present only when the tested world matches a recorded world.
- `version`, `data_version`, `last_played` and `last_modified` describe the world at that moment. `last_played` comes from `level.dat` and is updated by Minecraft whenever it saves. `last_modified` is the newest file modification time, so it also catches offline edits by other tools. Both are hints. `content_sha256` is the exact identity.
- A snapshot manifest records the same world fields as the load-test `world` section.
- `messages` lists what tools reported, in order. Each entry has `level` (`error` or `warning`; `info` and `debug` are reserved), `source` (`minecraft-server`, `chunker`, or `minecraft-assistant`), an optional `check` id it relates to, an optional `file` it is about, and the `text`, verbatim when it comes from a tool.

### Trim plan

`world trim plan` decides what to delete without deleting anything. It writes a folder holding `plan.json` and one MCA Selector selection file per dimension, which shows the planned deletion on MCA Selector's map. Trimming always keeps:

- protected areas, computed by the assistant from coordinates or painted selections;
- chunks players spent at least `min_inhabited_minutes` near;
- chunks MCA Selector couldn't evaluate.

The time rule is refused, with a message, for a world that has no time data.

```json
{
  "format": 1,
  "kind": "world-trim-plan",
  "assistant_version": "0.1.0",
  "created_at": "2026-11-30T23:10:00Z",
  "world": { "record": "family-java", "edition": "java", "version": "26.3", "data_version": 5023, "content_sha256": "9f2c…" },
  "rules": { "protected_regions": ["town", "rail-line"], "min_inhabited_minutes": 5 },
  "dimensions": [
    { "name": "minecraft:overworld", "chunks": 12840, "delete": 9310, "keep": 3120, "unevaluated": 410,
      "kept_by": { "protected": 1880, "inhabited": 1430 }, "selection": "minecraft_overworld.csv" }
  ],
  "tool": { "name": "mcaselector", "version": "2.9", "sha256": "8e35…", "runtime_image": "eclipse-temurin:21.0.13_9-jre" },
  "messages": []
}
```

- `delete` + `keep` + `unevaluated` = `chunks`. `kept_by` counts can overlap, because a chunk can be both protected and played in.
- A plan is tied to `world.content_sha256`. It can't be applied to a world that has changed since.

### Trim record

`world trim apply` checks the plan against the world, trims a verified copy, confirms every protected chunk survived, and load-tests the result. It requires a verified snapshot of the source and never trims in place. With `--id`, it records the trimmed world with `parent` set to the source's record. Separate plan and apply steps are the confirmation, so there is no deletion-percentage limit.

```json
{
  "format": 1,
  "kind": "world-trim",
  "assistant_version": "0.1.0",
  "result": "passed",
  "source": { "record": "family-java", "edition": "java", "version": "26.3", "data_version": 5023,
              "last_played": "…", "last_modified": "…", "content_sha256": "9f2c…", "snapshot_sha256": "7c50…" },
  "output": { "record": "family-java-trimmed", "edition": "java", "version": "26.3", "data_version": 5023, "content_sha256": "b81e…" },
  "plan": { "created_at": "2026-11-30T23:10:00Z", "sha256": "4d2a…" },
  "dimensions": [ { "name": "minecraft:overworld", "chunks_before": 12840, "deleted": 9310, "chunks_after": 3530 } ],
  "tool": { "name": "mcaselector", "version": "2.9", "sha256": "8e35…", "runtime_image": "…", "runtime_digest": "sha256:…" },
  "checks": [
    { "id": "source-snapshot", "name": "source snapshot verified" },
    { "id": "plan-current", "name": "plan matches the world as it is now" },
    { "id": "deleted", "name": "planned chunks deleted", "detail": "9,310 chunks" },
    { "id": "protected-intact", "name": "every protected chunk is still present" },
    { "id": "output-loads", "name": "trimmed world loads" }
  ],
  "messages": []
}
```

### Item checks

Minecraft deletes an item it doesn't know when it loads the chunk or player holding it. `world items check` finds such items anywhere in a Java world; `world convert` runs the same scan as its `items-known` check, which warns but never fails, since the world itself works.

- **Known items** are the item registry of the official server for the version, read from the server jar's data report ([ADR-0017](../decisions/ADR-0017-lean-on-tools-not-readers.md): nothing about items is maintained here). The jar is downloaded from Mojang's version manifest, checked against Mojang's SHA-1, and the report runs in the pinned server image. The result is cached per version.
- **An item stack** is any compound with a string `id` and a `count` (or `Count`): in block entities, entities, the host player in `level.dat`, `playerdata/`, and nested containers. Only the id is read.
- **In a conversion**, a load-test error `Tried to load invalid item: …` about an item the check reported is the same problem, so it becomes a warning. Any other load error still fails.

```json
// world items check --json
{
  "world": "/Users/you/worlds/family-java",
  "minecraft_version": "1.21.1",
  "item_registry": { "count": 1333, "server_sha1": "59353fb4…" },
  "unknown_items": [
    { "id": "minecraft:wall_torch", "stacks": 15, "count": 212, "fix": "minecraft:torch",
      "locations": [
        { "dimension": "minecraft:overworld", "x": 120, "y": 64, "z": -88, "holder": "minecraft:chest" },
        { "player": "level.dat" }
      ] }
  ]
}
```

- `item_registry`: how many items the version knows, and the SHA-1 of the server jar the list came from.
- `unknown_items[]`: one entry per unknown id, with how many stacks and items, the replacement `fix` (or `null`), and every place it was found.

`world items fix` replaces only items Bedrock stores under their block's name: `wall_torch`, `soul_wall_torch` and `redstone_wall_torch` become the matching torch, when the version knows it. It requires a verified snapshot, fixes a copy, scans the copy again, and load-tests it. Its record follows the trim record:

```json
{
  "format": 1, "kind": "world-items-fix", "assistant_version": "0.1.0", "result": "passed",
  "source": { "edition": "java", "version": "1.21.1", "data_version": 3955, "last_played": "…",
              "last_modified": "…", "content_sha256": "…", "snapshot_sha256": "…" },
  "output": { "edition": "java", "version": "1.21.1", "data_version": 3955, "content_sha256": "…" },
  "fixed": [ { "from": "minecraft:wall_torch", "to": "minecraft:torch", "stacks": 15 } ],
  "unfixed": [],
  "checks": [
    { "id": "source-snapshot", "name": "source snapshot verified" },
    { "id": "items-fixed", "name": "fixable items replaced", "detail": "15 stacks" },
    { "id": "output-items-known", "name": "no fixable unknown items remain" },
    { "id": "output-loads", "name": "fixed world loads" }
  ],
  "messages": []
}
```

### Chunk listing

`world chunks` shows what is stored in each chunk around a spot, for Java and Bedrock worlds, to explain holes and other oddities. It only reads. The terminal shows a map (north at the top) and details for the chunk asked about and up to 10 chunks stored with no blocks or unreadable.

```json
// world chunks --json
{
  "world": "/Users/you/worlds/family-bedrock",
  "edition": "bedrock",
  "dimension": "minecraft:overworld",
  "center": { "chunk_x": 28, "chunk_z": 98 },
  "radius": 8,
  "chunks": [
    { "x": 28, "z": 98, "state": "built",
      "records": { "Version": 1, "FinalizedState": 1, "SubChunkPrefix": 24, "BlockEntity": 1 },
      "finalized": "done",
      "block_entities": { "Chest": 2, "Sign": 1 },
      "entities": { "minecraft:cow": 2 } }
  ]
}
```

- `chunks[]`: every stored chunk in the square of `radius` chunks around the center. Chunks not stored are left out.
- `state`: `built`; `empty`, stored but with no blocks (for Bedrock, no `Version` record, so Bedrock hasn't built it); `generating`, a Java chunk whose status isn't yet full; or `unreadable`.
- Bedrock chunks have `records` (record types and how many) and `finalized`. Java chunks have `status` and `sections_with_blocks` instead, counting sections whose palette holds anything but air.
- `block_entities` and `entities`: counts by id. For Java, entities include riders, which Java stores inside their vehicle. For Bedrock, entities are the ones the chunk lists.

### Entity comparison

`world entities compare <source> <converted>` shows which entities survived a conversion, for Java and Bedrock worlds on either side. It only reads. `world convert` runs the same comparison on its own output, after empty chunks are removed, and stores it as `entity_changes` in the [conversion record](#conversion-record).

Bedrock and Java name some entities differently (`minecraft:villager_v2`, `minecraft:villager`), so entities are matched by dimension and position, not by id, and no table of names is kept. Each source entity is matched first to an entity of the same id within 2 blocks, then to an entity of any id within 0.5 blocks: converters keep a renamed entity where it was, and a wider gap pairs neighbours, such as a villager and the item frame beside it. Named mobs are matched first, then tamed ones. Riders count as entities of their own. Beyond ids, only positions, custom names, tamed state, leashes and riders are read: fields stable for years ([ADR-0017](../decisions/ADR-0017-lean-on-tools-not-readers.md)). Bedrock entities are the ones Bedrock loads, as in [Bedrock counts](#bedrock-counts). Java worlds saved before 1.17 are refused.

```json
// world entities compare --json, and entity_changes in the conversion record
{
  "kept": 1206,
  "changed_type": [{ "from": "minecraft:llama", "to": "minecraft:trader_llama", "count": 5 }],
  "leashes": { "kept": 30, "lost": 0 },
  "lost_named": [{ "name": "Biscuit", "type": "minecraft:wolf", "tamed": true, "unbuilt": false,
                   "dimension": "minecraft:overworld", "x": 120, "y": 64, "z": -40 }],
  "lost_tamed": [{ "type": "minecraft:cat", "unbuilt": true, "dimension": "minecraft:the_nether", "x": -40, "y": 70, "z": 212 }],
  "lost_unbuilt": { "minecraft:villager_v2": 3, "minecraft:drowned": 4 },
  "lost_acceptable": { "minecraft:arrow": 4, "minecraft:leash_knot": 2 },
  "lost_unexplained": { "minecraft:nautilus": 2, "minecraft:item": 1 },
  "added": { "minecraft:item_frame": 31, "minecraft:glow_item_frame": 6 }
}
```

- `kept`: source entities matched in the output.
- `changed_type`: matches whose id differs, counted per pair. Expected renames such as `villager_v2 → villager` are listed too, so nothing is hidden.
- `leashes`: among source mobs that were kept and leashed, how many are still leashed in the output and how many lost their leash. Java keeps a leash on the mob rather than in its knot, so a lost leash knot is an acceptable loss, but a mob without its leash is free to wander. A leash that breaks later, while the world runs, isn't seen.
- `lost_named`: every unmatched source entity with a custom name, wherever it was. Positions are block coordinates, rounded down, and `null` when the entity has none.
- `lost_tamed`: unmatched entities that are tamed but not named.
- `unbuilt`, on each named or tamed loss: whether it was in a chunk Bedrock hasn't built. Converters skip those chunks, so this explains the loss. Always `false` for a Java source.
- `lost_unbuilt`: other losses from chunks Bedrock hasn't built, which generate fresh mobs. Counted by type.
- `lost_acceptable`: other losses whose type is on the [acceptable-loss list](#acceptable-losses), counted by type.
- `lost_unexplained`: every other unnamed, untamed loss, counted by type.
- `added`: unmatched output entities, counted by type. Item frames appear here because Bedrock stores them as blocks.

The terminal report lists named mobs, then tamed ones, up to 10 each, with positions as `[x y z]`, the dimension added when it isn't the Overworld, and `(chunk not built)` after a loss from such a chunk; the other groups are counted by type, 10 types at most. The leash count is shown under `kept` when any kept mob was leashed. Losing a named or tamed mob, or a mob losing its leash, is a warning on `world convert`, and makes `world entities compare` exit 1.

#### Acceptable losses

`src/minecraft_assistant/data/acceptable-losses.yaml` lists entity types a conversion can lose without anyone missing them: projectiles and fireballs in flight, short-lived effects, leash knots (Java keeps the leash on the mob), and experience orbs. Named or tamed entities are never acceptable losses, whatever their type. Dropped items and thrown tridents are left off on purpose: they can be a player's.

```yaml
entities:
  minecraft:arrow: projectile
  minecraft:xp_orb: tiny value          # Bedrock name
  minecraft:experience_orb: tiny value  # Java name
  minecraft:leash_knot: stored on the mob
```

- `entities`: each id, under its Bedrock or Java name, and its group: `projectile`, `fireball`, `effect`, `stored on the mob`, or `tiny value`. The group is for reviewers; the report doesn't show it.

The list is short and may not be complete. That's safe: a type missing from it shows as unexplained, so it never hides a loss. It is added to when someone notices a harmless type turning up as unexplained, with no review schedule and no warning about its age. It is a short list of Minecraft ids kept under the directive's soft rule rather than ADR-0017's default, because it needs no regular upkeep.

### World simulation

`world simulate` runs a copy of a world on a disposable server with nobody playing, then shows what changed. The source is only read; the copy goes to `--output`, by default `<world folder>-simulated` in `scratch_dir`. The server runs the world's own version (for Bedrock, the full `lastOpenedWithVersion`, such as `1.20.51.01`); if that can't be started, it refuses and says `--allow-upgrade` runs the newest Bedrock server on the copy instead. Mob spawning is turned off, then chosen chunks are kept loaded for `--minutes` (default 3): force-loaded on Java, ticking areas on Bedrock. Then the server is stopped cleanly, so it saves.

- **Which chunks:** every chunk holding a named or tamed mob; on Bedrock, only those in chunks it hasn't built, which converters skip. `--at` adds more. More than `max_forced_chunks` (setting, default 256) is refused. Bedrock allows 10 ticking areas of at most 100 chunks, so nearby chunks are grouped into rectangles within one dimension, and chunks too spread out for that are refused.
- **What it's for:** on Bedrock, running the copy builds those chunks, and the mobs in them survive converting the copy. On either edition, it shows what the game removes on its own, such as a wandering trader's llamas, before a loss is blamed on a converter.
- **Matching:** entities are followed by their own ids (Bedrock `UniqueID`, Java `UUID`), so a mob that walks away is still found.

```json
// world simulate --json
{
  "format": 1,
  "kind": "world-simulation",
  "source": { "path": "/Users/you/worlds/family-bedrock", "edition": "bedrock", "version": "1.20.51" },
  "output": { "path": "/Users/you/scratch/minecraft-assistant/family-bedrock-simulated", "version": "1.20.51" },
  "server": { "image": "itzg/minecraft-bedrock-server:2026.11.1", "minecraft_version": "1.20.51.01", "minutes": 3 },
  "kept_loaded": [{ "dimension": "minecraft:the_nether", "x": -3, "z": 13 }],
  "watched": [{ "name": null, "type": "minecraft:cat", "tamed": true, "dimension": "minecraft:the_nether",
                "before": { "x": -40, "y": 70, "z": 212 }, "after": { "x": -37, "y": 70, "z": 209 } }],
  "chunks_built": 1,
  "gone": { "minecraft:trader_llama": 2 }
}
```

- `kept_loaded`: every chunk the server kept loaded.
- `watched`: each named or tamed mob in those chunks, with its block position before and after; `after` is `null` when it is gone, and names its `dimension` if the mob changed dimension.
- `chunks_built`: Bedrock only; how many kept chunks were unbuilt before and built after.
- `gone`: other entities in the kept chunks that disappeared, counted by type.
- `server.image` and `server.minecraft_version`: exactly what ran.

The report lists the watched mobs, up to 10, as `cat (tamed) [x y z] → [x y z]` or `→ gone`. Exit 0 when every watched mob is still there, 1 when one is gone.

### Bedrock counts

`world inspect` on a Bedrock world reads its database ([ADR-0020](../decisions/ADR-0020-bedrock-database-reader.md)) and fills the same `dimensions` and `entity_totals` as for Java. `region_files` is `null`, because Bedrock has none.

- **Chunks** are chunks Bedrock has built: those with a `Version` (or `LegacyVersion`) record. Records for chunks it hasn't built yet aren't counted.
- **Entities** are the ones Bedrock loads: those a chunk's `digp` record lists, plus entities stored inside chunks by worlds from before 1.18.30. Entity records no chunk lists are left over and never loaded; their number goes in `not_counted`. Players are not counted.

### Play time in inspection

`world inspect --play-time` reads every chunk, so it is opt-in. It adds the number of chunks with any recorded play time to each dimension: a `played in` column, and `"inhabited_chunks"` in `--json`.

### Workbench

`world workbench start` copies a world and opens the copy on a disposable
Fabric server with only Fabric API and WorldEdit. Both are pinned from
Modrinth for exactly the world's own version. The server listens on localhost
only, and the player is made operator. Every session shares one schematics
folder, which is how structures move between worlds. Sessions are tracked
only through container labels; the server's own files live in a Docker volume
removed at stop. Docker creates the folders above the schematics mount as
root, so as soon as the container starts, before Minecraft boots, the
server's user is given WorldEdit's config folder;
without that, every WorldEdit command fails. Once ready, `start` prints a short
WorldEdit cheatsheet from `src/minecraft_assistant/data/worldedit-cheatsheet.txt`,
which is plain text and meant to be edited.

Worlds with content from mods are refused. The check reads the enabled data
packs in `level.dat`, where content mods register themselves (`biomesoplenty`,
`mod:create`), and it does not use `WasModded`, because any non-vanilla
server, including the workbench, sets it.

```json
// workbench start --json
{
  "session": "old-world-3f2a",
  "world": "/Users/you/work/old-world",
  "address": "localhost:25571",
  "minecraft_version": "1.21.1",
  "op": "you",
  "schematics": "/Users/you/minecraft-worlds/structures",
  "server": { "image": "itzg/minecraft-server:2026.11.1-java21", "image_digest": "sha256:…" },
  "mods": [
    { "key": "fabric-api", "version": "0.116.18+1.21.1", "version_id": "…" },
    { "key": "worldedit", "version": "7.3.8", "version_id": "WTAFvuRx" }
  ]
}

// workbench stop --json
{ "session": "old-world-3f2a", "world": "/Users/you/work/old-world", "content_sha256": "…" }
```

### Structure scrubbing

`structure scrub <schematic> --output <dir>` writes a copy for sharing under the same file name, never overwriting, and only reads the original. It removes where the build was copied from (Sponge v3 `Metadata.WorldEdit.Origin`; in v1 and v2 the absolute `Offset`, which becomes zero while the paste handle in `WEOffsetX/Y/Z` is kept), and the `Date`, `Author` and `Name` metadata. The old MCEdit `.schematic` format is refused. The report names what was removed and never prints the values. The output was signed off by the owner (ADR-0016).

```json
// structure scrub --json
{
  "source": "/Users/you/minecraft-worlds/structures/gazebo-azalea.schem",
  "output": "/Users/you/minecraft-worlds-starter/structures/gazebo-azalea.schem",
  "format": "sponge-3",
  "removed": ["origin", "date"]
}
```

- `source`, `output`: the original and the scrubbed copy.
- `format`: `sponge-1`, `sponge-2`, or `sponge-3`.
- `removed`: which of `origin`, `date`, `author`, and `name` were present and removed; empty when the file was already scrubbed.

### Structure anchoring

`structure anchor <schematic> --output <dir> --ground <layers> [--corner <corner>] [--air-above <n>]` writes a copy whose anchor, where you stand to paste, is a corner of the build: `north-east` unless `--corner` names another. The anchor is what the format calls `Offset` and WorldEdit the clipboard's origin; `//copy` sets it wherever the player happens to stand. With `--ground` layers of ground at the bottom, the player stands on that corner's ground block and the build's ground replaces theirs (`Offset` y is minus the layers); with none, they stand at the corner and the build sits on the ground (`Offset` y is 0). North is -z, west is -x. `--air-above` adds that many layers of air on top (0 to 16), which a plain `//paste` uses to clear the space above the build, such as overhanging leaves; air is added to the palette if missing, and the anchor doesn't move, since it is measured from the bottom. Only Sponge v3 is anchored, because older versions store the anchor in two fields whose combination isn't certain. The report counts the bottom layer's non-air blocks and warns when `--ground 0` meets a full bottom layer. The output was signed off by the owner (ADR-0016).

```json
// structure anchor --json
{
  "source": "/Users/you/minecraft-worlds/structures/statue-frog.schem",
  "output": "/Users/you/anchored/statue-frog.schem",
  "format": "sponge-3",
  "corner": "north-west",
  "ground_layers": 1,
  "air_above": 1,
  "offset": { "before": [2, -2, -3], "after": [0, -1, 0] },
  "bottom_layer": { "filled": 25, "of": 25 }
}
```

- `offset`: the stored anchor, before and after. It is relative to the build, so it reveals nothing about the world.
- `air_above`: layers of air added on top; 0 when none.
- `bottom_layer`: how many blocks of the bottom layer aren't air, out of how many.

A structure copy has no record of its own. The edit is made by hand in game,
and `world test` and `world add --parent` cover checking and recording the
result.

### Conversion record

A conversion record is evidence about one conversion. `world convert` makes a verified snapshot of the source and converts a verified working copy with Chunker ([ADR-0015](../decisions/ADR-0015-chunker-converter.md)). Chunker never sees the source, because it opens Bedrock's world database for writing. It then inspects the output, and removes the empty chunks Chunker writes in the Overworld and Nether, which would otherwise show as holes to the void ([world conversion](../../knowledge/world-conversion.md#chunker-leaves-empty-chunks)). `output.content_sha256` is taken after the removal. It then runs the load test, whose result is the `output-loads` check. With `--id`, it records the output world with `parent` set to the source's record. The record is printed with `--json` and written to a file only when requested.

```json
{
  "format": 1,
  "kind": "world-conversion",
  "assistant_version": "0.1.0",
  "result": "passed",
  "source": {
    "record": "family-bedrock",
    "edition": "bedrock",
    "version": "1.21.50",
    "last_played": "2026-11-28T19:12:44Z",
    "last_modified": "2026-11-28T19:12:50Z",
    "content_sha256": "41ab…",
    "snapshot_sha256": "7c50…"
  },
  "output": {
    "record": "family-java",
    "edition": "java",
    "version": "1.21.1",
    "data_version": 3955,
    "content_sha256": "9f2c…",
    "entities": { "minecraft:item_frame": 12, "minecraft:painting": 4 }
  },
  "entity_changes": {
    "kept": 16, "changed_type": [], "leashes": { "kept": 0, "lost": 0 }, "lost_named": [], "lost_tamed": [],
    "lost_unbuilt": {}, "lost_acceptable": {},
    "lost_unexplained": { "minecraft:villager_v2": 41, "minecraft:cow": 12 },
    "added": { "minecraft:item_frame": 12 }
  },
  "tool": {
    "name": "chunker",
    "version": "1.21.0",
    "sha256": "63148e58…",
    "output_format": "JAVA_1_21_1",
    "runtime_image": "eclipse-temurin:21.0.13_9-jre",
    "runtime_digest": "sha256:…"
  },
  "checks": [
    { "id": "source-snapshot", "name": "source snapshot verified", "result": "passed", "checked_at": "…" },
    { "id": "converted", "name": "Chunker finished", "result": "passed", "checked_at": "…" },
    { "id": "output-inspected", "name": "output is a Java 1.21.1 world", "result": "passed", "checked_at": "…" },
    { "id": "empty-chunks-removed", "name": "empty chunks removed", "result": "passed", "checked_at": "…",
      "detail": "removed 12 empty chunks (Overworld 12, Nether 0)" },
    { "id": "items-known", "name": "every item is known to Java 1.21.1", "result": "passed", "checked_at": "…",
      "detail": "15 stacks of 1 unknown item: minecraft:wall_torch (fixable)" },
    { "id": "output-loads", "name": "converted world loads", "result": "passed", "checked_at": "…",
      "detail": "4 of 4 load checks passed on Minecraft 1.21.1" }
  ],
  "messages": [
    { "level": "warning", "source": "chunker", "check": "converted", "text": "3 block identifiers could not be mapped: …" }
  ]
}
```

- `source.entities` and `output.entities` count entities by type. Each is present only when counting is possible. A Bedrock source is read on the working copy before Chunker opens it, as in [Bedrock counts](#bedrock-counts); if its database can't be read, `source.entities` and `entity_changes` are absent and a warning says why. Ids are counted exactly, without mapping Bedrock names to Java ones (`minecraft:villager_v2` stays as it is).
- `entity_changes` is the [entity comparison](#entity-comparison) of the source with the output, after empty chunks are removed. The report prints it before the checks. A lost named or tamed mob adds a warning to the `converted` check.
- Chunker's known losses (mobs, structure data) are printed before converting. They aren't stored in each record.
- `snapshot_sha256` is the archive checksum of the verified snapshot to restore from.
- Timestamps are UTC, in ISO 8601, to the second.

What each check proves, and does not prove:

| Check | Proves | Does not prove |
|---|---|---|
| `world-copied` | The server ran on an exact, verified copy; the original was never opened | — |
| `server-ready` | The server started with this world and reached its ready line | That the server stays stable under play |
| `world-loaded` | The server loaded this world, not a newly generated one | — |
| `no-load-errors` | No errors were logged while loading the spawn area | Chunks away from spawn, entity behavior, farms, redstone, or gameplay |

## World Identity

A world should retain a stable identity while being:

- Moved between storage locations.
- Assigned to another server.
- Archived.
- Backed up.
- Converted.
- Upgraded.
- Copied.

Copies and conversions may receive new identifiers while preserving lineage to the source world.

Do not identify a world exclusively by its directory name.

## World Lineage

World lineage may eventually record:

- Original world.
- Source edition.
- Conversion operations.
- Historical Minecraft versions.
- Derived worlds.
- Trimming operations.
- Archived copies.
- Restoration events.
- Major upgrades.

Initially, simple parent-world references and operation records are sufficient.

Do not build a complex version-control system for Minecraft world files.

## Protected Regions

Protected regions identify locations that must be preserved during world operations.

They may include:

- Towns.
- Buildings.
- Farms.
- Redstone systems.
- Railways.
- Infrastructure.
- Important terrain.
- Special dimensions or locations.

Region definitions should include applicable dimensions and coordinate boundaries.

Protected regions must be independently checked before destructive operations.

Natural-language descriptions alone are insufficient for executing chunk deletion.

## World Conversion

Use established tools such as Chunker and je2be where compatible.

The workflow should:

1. Inspect the source world.
2. Verify edition and version support.
3. Establish recovery prerequisites.
4. Convert an approved working copy.
5. Inspect the converted world.
6. Verify important regions.
7. Test world loading.
8. Preserve conversion evidence.
9. Record known conversion limitations.

The assistant should not implement a new conversion engine.

## World Trimming

Use established tools such as MCA Selector and other compatible providers.

Trimming workflows should:

- Establish protected regions.
- Select a retention policy.
- Generate a proposed deletion manifest.
- Validate the proposed deletion.
- Verify a recoverable backup.
- Apply changes to an approved copy.
- Inspect the result.
- Verify important structures and world loading.
- Retain operation evidence.

Do not assume that uninhabited or low-activity chunks are necessarily unimportant.

## World Visualization

Future integrations may provide:

- World maps.
- Region previews.
- Protected-region overlays.
- Chunk activity visualization.
- World-size analysis.
- Structure previews.

Potential providers include BlueMap, Dynmap, compatible offline renderers, and existing world editors.

A dedicated mapping interface is not part of the MVP.

## World Management Boundary

World-management metadata and workflows may reside in the assistant and the worlds repository.

Actual world data must remain independently usable by Minecraft.

The assistant must not require converting world files into a proprietary storage format.

---

# Environment and Instance Inventory

## Inventory Purpose

Deployment Packs describe intended environments.

Inventory describes actual Minecraft environments.

The assistant should eventually answer questions such as:

- Which Minecraft servers exist?
- Which Deployment Pack releases are deployed?
- Which worlds are active?
- Which clients are configured?
- Which servers use a particular mod?
- Which servers need updates?
- Which worlds lack recoverable backups?

## Inventory Entities

| Entity | Responsibility |
|---|---|
| Server instance | Actual Minecraft server installation |
| Client instance | Actual Minecraft client installation |
| World | Persistent gameplay environment |
| Host reference | Location of an installation |
| Deployment release | Expected installed environment |
| Storage reference | Location of persistent assets |
| Recovery point | Available restoration reference |

Additional entities should be introduced when required.

Player accounts should not become an independent identity-management system.

## Initial Inventory Storage

Use YAML files within the worlds repository.

```text
inventory/
├── servers/
├── clients/
└── worlds/
```

A small installation may instead use a single inventory file.

Do not require a database server.

## Server Inventory Example

```yaml
schema_version: 1

id: family-survival-primary
type: server

deployment:
  pack: worlds:family-survival
  release: "1.0.0"

host:
  ref: minecraft-docker-host

world:
  ref: family-survival-2024

configuration:
  instance_ref: instances/family-survival.yaml
```

This record identifies the installation.

Avoid duplicating all information already present in the Deployment Instance.

Where an existing instance definition already serves as inventory, reuse it.

## Desired State vs. Observed State

Distinguish:

- Intended Deployment Pack release.
- Configured instance settings.
- Observed running server version.
- Observed installed software.
- Current health status.
- Last verified state.

Do not present a configured version as the observed running version without verification.

Dynamic observations should generally be generated or refreshed rather than manually maintained in inventory.

## Inventory Integration

The assistant may integrate with an existing infrastructure inventory.

If an organization already maintains host identities, deployment locations, or network information, reference that system.

Do not introduce a competing infrastructure inventory.

## Initial Inventory Scope

The initial implementation needs enough metadata to:

- Identify an explicitly managed installation.
- Reference its Deployment Pack release.
- Reference its world.
- Locate its configuration.
- Identify its deployment target.

Comprehensive automatic discovery, fleet management, and continuous reconciliation may follow later.

---

# Artifact and Storage Management

## Artifact Categories

The assistant may consume or generate multiple artifact types.

| Artifact | Storage Approach |
|---|---|
| Knowledge documents | Git |
| Curated metadata | Git |
| Deployment Pack definitions | Git |
| Managed modpacks | Git |
| Deployment Locks | Versioned configuration or release storage |
| Downloaded mods | Configurable artifact cache |
| Server binaries | Configurable artifact cache |
| Generated deployment releases | Release storage |
| World files | Persistent world storage |
| World backups | Backup storage |
| Screenshots and maps | Configurable generated output |
| Future structure files | Independent asset libraries |

## Initial Artifact Model

Use simple file references and checksums.

An artifact reference may include:

```yaml
artifact:
  path: releases/family-survival/1.0.0/server.lock.yaml

  sha256: "<artifact-checksum>"
```

Additional metadata may include:

- Source.
- Artifact type.
- File size.
- Creation time.
- Producing tool.
- Distribution restrictions.
- Applicable Minecraft version.

Do not require every local file to receive a globally unique artifact identifier.

## Storage Roots

Support configurable storage roots for:

- Worlds.
- Backups.
- Artifacts.
- Generated output.
- Temporary files.
- Cache.

The framework should not assume that all storage resides beneath the worlds repository.

Users may select:

- Local filesystems.
- NAS storage.
- Mounted datasets.
- Existing artifact repositories.
- Other approved storage implementations.

## Artifact Integrity

Preserve checksums where artifacts are:

- Downloaded.
- Published.
- Used in deployment locks.
- Transferred between environments.
- Required for reproducibility.
- Used as migration or recovery inputs.

Integrity verification does not establish that an artifact is safe.

Licensing, provenance, and trust remain separate concerns.

## Artifact Caching

An optional local cache may reduce repeated downloads.

The cache should be:

- Configurable.
- Disposable where upstream files remain available.
- Integrity-checked.
- Independent of authoritative configuration.
- Respectful of distribution restrictions.

Content-addressed caching and deduplication may be introduced when duplicate storage becomes material.

Do not initially build a general artifact repository.

## Retention and Garbage Collection

Distinguish between:

- Disposable caches.
- Reproducible generated artifacts.
- Approved immutable releases.
- Historical evidence.
- Irreplaceable persistent worlds.
- Required recovery points.

Automatic garbage collection must not apply to irreplaceable world data or required backups.

Deletion of managed persistent assets requires separate authorization.

---

# Structure and Asset Libraries

## Advanced Future Capability

The Structure and Asset Library is an advanced future feature.

It is explicitly outside the MVP.

The architecture should avoid decisions that unnecessarily prevent future support, but no comprehensive asset-management implementation is required now.

## Library Independence

Structure and asset libraries must remain independent of the Minecraft assistant repository.

The assistant may:

- Discover libraries.
- Inspect metadata.
- Search structures.
- Evaluate compatibility.
- Export assets.
- Import assets.
- Generate placement plans.
- Invoke compatible editing tools.

The assistant should not require personal Minecraft creations to be stored within its source repository.

## Potential Asset Types

Future libraries may contain:

- Buildings.
- Castles.
- Houses.
- Villages.
- Settlements.
- Farms.
- Redstone machines.
- Railways.
- Bridges.
- Infrastructure.
- Decorative objects.
- World templates.
- Adventure maps.
- Reusable terrain sections.

These assets may have different formats and operational requirements.

## Future Library Organization

Illustrative structure:

```text
minecraft-asset-library/
├── library.yaml
└── structures/
    ├── medieval-castle/
    │   ├── structure.yaml
    │   ├── previews/
    │   └── artifacts/
    │       └── castle.schem
    └── railway-station/
        ├── structure.yaml
        └── artifacts/
```

This layout is illustrative and should not be finalized during the MVP.

An individual user may maintain multiple libraries.

Libraries may be:

- Private.
- Family-owned.
- Community-owned.
- Publicly distributed.
- Independently versioned.

## Future Asset Metadata

Potential metadata includes:

- Stable asset identifier.
- Display name.
- Description.
- Asset type.
- Author.
- Source world.
- Minecraft edition.
- Applicable Minecraft version.
- Required mods.
- Structure dimensions.
- Placement anchor.
- Orientation.
- Terrain requirements.
- Available formats.
- Artifact checksums.
- Screenshots.
- License and redistribution permissions.
- Validation evidence.

## Existing Format Preference

Use established Minecraft structure formats wherever practical.

Potential formats include:

- Sponge schematic.
- Litematica.
- Java structure NBT.
- Bedrock structure files.
- Other supported world-editor formats.

Do not implement a proprietary structure format without demonstrated requirements.

## Future Library Operations

Potential future operations:

- Discover structures.
- Search by style or capability.
- Export buildings.
- Import structures.
- Convert structure formats.
- Generate previews.
- Validate required blocks and dependencies.
- Identify compatible destinations.
- Generate placement plans.
- Group assets into collections.
- Publish reusable structures.

## Initial Boundary

Until this capability is prioritized, the assistant may include a basic Agent Skill or guide explaining how to move a building between worlds using WorldEdit, Amulet, or native structure tools.

That does not require implementing:

- A structure catalog.
- Asset-library schemas.
- An asset repository.
- A dedicated structure search engine.
- Automated structure ingestion.
- Community asset distribution.
- AI-generated construction workflows.
- Advanced preview rendering.

Do not implement these capabilities as foundational dependencies.

---

# Tool and Provider Integration

## Purpose

The assistant must coordinate numerous established Minecraft tools.

A consistent integration approach can improve tool selection, execution, error reporting, and validation.

However, the project should avoid creating a comprehensive provider framework before simpler integrations are demonstrated.

## Initial Integration Approach

Prefer straightforward adapters around existing tools.

An adapter may provide:

- Tool availability checks.
- Version inspection.
- Supported operation checks.
- Argument construction.
- Execution.
- Output parsing.
- Error reporting.
- Validation.

Not every tool needs an adapter.

A skill may invoke a documented CLI directly when that is sufficiently reliable.

## Capability Model

Capabilities describe what the assistant can accomplish.

Tools implement those capabilities.

| Capability | Preferred Initial Tool |
|---|---|
| `minecraft.mods.discover` | Hybrid Mod Management |
| `minecraft.mods.resolve` | Hybrid Mod Management |
| `minecraft.modpack.manage` | packwiz |
| `minecraft.deployment.render` | Deployment Pack tooling |
| `minecraft.world.convert` | Chunker |
| `minecraft.world.trim` | MCA Selector |
| `minecraft.world.inspect` | Compatible world tools |
| `minecraft.structure.export` | WorldEdit |
| `minecraft.server.command` | RCON or approved interface |
| `minecraft.server.profile` | Spark |
| `minecraft.client.install` | Prism-compatible workflows |

These identifiers are illustrative.

A comprehensive capability taxonomy is not required before implementing useful operations.

## Provider Selection

Where multiple providers exist, selection should consider:

- Required functionality.
- Minecraft edition.
- Minecraft version.
- Operating system.
- Tool availability.
- Tool compatibility.
- Operational risk.
- Required permissions.
- Validation evidence.

Preferred providers should guide decisions rather than prevent alternatives.

## Tool Registry

A lightweight tool registry may identify:

- Tool name.
- Upstream source.
- Available capabilities.
- Supported platforms.
- Required runtime.
- Version.
- Installation guidance.
- Read and write behavior.
- Compatibility limitations.

Initially, this information may reside in existing documentation, catalog records, or provider declarations.

A separate registry service is unnecessary.

## Tool Installation

The assistant should detect missing dependencies and provide actionable installation guidance.

Automatically installing arbitrary tools should not be required.

Where automatic installation is supported, use explicit approval, verified sources, and documented versions.

## CLI and MCP

The shared CLI, `minecraft-assistant` ([ADR-0006](../decisions/ADR-0006-cli-name.md)), is the primary interface for deterministic functionality.

Optional MCP servers may expose selected operations later.

Do not wrap every external command in MCP merely for consistency.

MCP is most useful when structured interfaces, persistent connections, remote access, or integration with restricted execution environments provide meaningful benefits.

### CLI conventions

The CLI follows [clig.dev](https://clig.dev) and the LumaStack [command-line-interface bundle](https://github.com/LumaStack/luma-catalog-prototype/tree/main/catalog/bundles/command-line-interface). Where this project makes a choice that those sources leave open, the choice is recorded as a decision:

| Choice | Record |
|---|---|
| Exit codes | [ADR-0010](../decisions/ADR-0010-exit-codes.md) |
| Data on stdout, messages on stderr; `--json` | [ADR-0011](../decisions/ADR-0011-messages-on-stderr.md) |

Further choices are recorded the same way, for example top-level command grouping and state marks.

Additional rules:

- Command shape: `minecraft-assistant <group> <verb> [args]`.
- Every command is non-interactive.
- Destructive or overwriting operations refuse and name the flag that proceeds, instead of prompting.
- Help examples are real commands only.
- Say what was looked at, never more. A search or check reports what it found among what it looked at, and says what it didn't look at ("Modrinth only, and the 50 packs counted"). Not finding something never means it doesn't exist: write "in none of the packs counted", not "used by nobody".

---

# Testing and Compatibility Lab

## Purpose

The assistant should establish actual compatibility evidence rather than rely solely on upstream metadata.

A testing capability should support isolated Minecraft configurations and representative validation workflows.

## Initial Testing Scope

The initial implementation should support:

- Schema validation.
- Catalog reference validation.
- Compatibility metadata checks.
- Dependency inspection.
- Docker Compose validation.
- Disposable Minecraft server startup tests.
- Verification of required software loading.
- Structured validation reports.
- Agent Skill evaluations.

A comprehensive compatibility laboratory is not required initially.

## Future Compatibility Lab Capabilities

Potential later capabilities:

| Test | Purpose |
|---|---|
| Mod startup | Verify individual software loading |
| Mod combination | Detect runtime conflicts |
| Client connection | Verify multiplayer compatibility |
| Gameplay functionality | Verify intended features |
| Performance benchmark | Compare configurations |
| World conversion | Verify converted content |
| World upgrade | Evaluate migration behavior |
| Backup restoration | Verify recovery |
| Regression testing | Detect behavior changes |
| Multi-version testing | Evaluate several Minecraft versions |

## Isolated Test Environments

Tests must:

- Use disposable worlds or approved working copies.
- Avoid production storage.
- Use isolated container identities.
- Avoid conflicting production ports.
- Avoid exposing unnecessary credentials.
- Record exact software and runtime identities.
- Clean up temporary resources safely.

Test environments must not automatically gain access to production worlds.

## Validation Evidence

Validation evidence should identify:

- Tested Minecraft version.
- Loader or server implementation.
- Exact software selection.
- Container image identity.
- Configuration checksum.
- Relevant tool versions.
- Test environment.
- Completed checks.
- Failed checks.
- Untested behavior.
- Supporting logs or artifacts.

Successful startup does not establish that every gameplay feature works.

## Evidence Ownership

Generally reusable compatibility findings may contribute to the core knowledge base or curated catalog.

Private environment-specific results should remain in the worlds repository.

A successful test must not automatically promote a project or pack to a universal preferred recommendation.

---

# Backup and Recovery

## Backup Responsibilities

The assistant should coordinate existing backup systems rather than build a new backup engine.

Potential providers include:

- ZFS snapshots.
- Filesystem backup utilities.
- Existing backup infrastructure.
- Restic or equivalent tools.
- User-provided backup mechanisms.

The framework describes backup requirements and verifies available recovery evidence.

## Backup Scope

Important assets include:

| Asset | Protection Requirement |
|---|---|
| World data | Critical |
| Player data | Critical |
| Mod-specific persistent state | Critical |
| Server configuration | Critical |
| Instance configuration | Critical |
| Deployment locks | Preserve |
| Managed modpacks | Version control and backup |
| Personal knowledge | Version control and backup |
| Future structure libraries | Independent protection |
| Download caches | Usually optional |
| Reproducible generated output | Usually optional |

## Application Consistency

World backups must account for Minecraft's active writes.

Applicable strategies may include:

- Clean server shutdown.
- Documented save coordination.
- Consistent filesystem snapshots.
- Supported application-aware backup mechanisms.

The selected approach must be appropriate for the server runtime and storage provider.

A filesystem snapshot does not automatically establish application consistency.

## Recovery Points

A recovery-point reference may identify:

- Protected world.
- Associated deployment release.
- Backup provider.
- Backup identifier.
- Creation time.
- Consistency method.
- Verification status.
- Restoration requirements.

The assistant should reference existing backup artifacts rather than unnecessarily duplicate them.

## Recovery Verification

Backup creation and backup recoverability are distinct outcomes.

Where required, verify:

- Backup existence.
- Backup completeness.
- Artifact integrity.
- Access to restoration data.
- Compatibility with the required Minecraft runtime.
- Successful restoration into an isolated environment.

## Rollback

A Minecraft software rollback may require restoring world data.

The system must not assume that an older runtime can safely open a world modified by a newer runtime or incompatible mod configuration.

Retain the previous runtime identities and the appropriate recovery point.

## Initial Backup Scope

The initial implementation should provide:

- Backup requirements in deployment definitions.
- Recovery-point references.
- Explicit backup prerequisites for destructive operations.
- Documented integration with existing backup tools.
- Manual recovery guidance.

A comprehensive backup scheduler, retention engine, and restoration service are deferred.

---

# Server Operations and Lifecycle Management

## Operational Scope

Once a Minecraft environment has been deployed, it requires ongoing management.

Potential responsibilities include:

- Start, stop, and restart.
- Server status.
- Player administration.
- Whitelist management.
- Permission management.
- Resource monitoring.
- Performance profiling.
- Log inspection.
- Backup coordination.
- Maintenance planning.
- Software updates.
- World upgrades.
- Troubleshooting.
- Configuration drift detection.

## Existing Infrastructure Integration

The assistant should integrate with existing infrastructure and operational systems.

Examples:

- Docker Compose for lifecycle operations.
- Spark for Minecraft profiling.
- Existing monitoring platforms for metrics.
- Existing log collection platforms.
- Existing backup providers.
- Existing notification services.
- Existing infrastructure inventories.

Do not require a Minecraft-specific monitoring platform when suitable infrastructure already exists.

## Operational Hooks

Deployment Packs may declare operational requirements.

Instances select the providers that implement them.

Potential hooks include:

- Post-deployment monitoring registration.
- Pre-upgrade backup.
- Post-upgrade verification.
- DNS registration.
- Notification of maintenance.
- Inventory refresh.

Hooks must refer to registered operations rather than arbitrary executable commands embedded in untrusted content.

## Drift Detection

Future drift detection may compare:

- Expected deployment release.
- Actual server version.
- Actual loader version.
- Installed software.
- Managed configuration.
- Container identity.
- Required operational integrations.

Drift should be reported before automatic reconciliation is attempted.

Do not overwrite user-owned or runtime-owned configuration merely because it differs from generic defaults.

## Initial Operational Scope

Initially prioritize:

- Deployment artifact generation.
- Server readiness checks.
- Software loading verification.
- Basic diagnostic procedures.
- Upgrade planning.
- Manual operational integration guidance.

Continuous fleet monitoring, scheduled operations, and automated production reconciliation remain later capabilities.

---

# Agent Skills and Assistant Integration

## Responsibility

Agent Skills provide reusable procedures that connect the framework's knowledge, catalog, tools, and deployment capabilities.

The existing Agent Skills design defines the detailed implementation.

## Ownership Awareness

Skills should be able to distinguish:

- Assistant knowledge.
- Worlds-repository information.
- Current upstream metadata.
- Runtime observations.
- Generated artifacts.

An agent must identify the intended ownership destination before persisting information.

For example:

- A general finding about WorldEdit may belong in the core knowledge base.
- A family's protected world regions belong in its worlds repository.
- An exported castle belongs in an external asset library when that capability exists.

## Agent Write Behavior

The assistant should not automatically write all discovered information to the framework repository.

Default behavior should distinguish:

| Operation | Destination |
|---|---|
| General research | Response or proposed knowledge contribution |
| Personal preference | Worlds repository, when requested |
| New curated project | Candidate catalog record |
| Custom Deployment Pack | Worlds repository |
| Generic reusable reference pack | Proposed core contribution |
| Server inventory update | Worlds repository |
| World operation report | Worlds repository or configured output |
| Generated deployment artifacts | Configured output |
| Future extracted structure | Selected external asset library |

Changes to shared recommendations should remain independently reviewable.

## Skill Availability

Skills should consume currently implemented tools.

Do not present planned CLI commands or advanced future capabilities as available functionality.

The assistant should degrade gracefully when:

- A tool is unavailable.
- No worlds repository is available.
- A repository API is unavailable.
- Required credentials are missing.
- A particular runtime is unsupported.

## Avoid a Monolithic Assistant

The assistant should remain skill-driven.

A dedicated agent runtime is not required.

Claude Code, Codex, and other compatible environments should be able to consume the canonical skills and assistant interfaces.

Introduce specialized agents only when distinct permissions, isolation, independent verification, or sustained autonomous execution justify them.

---

# Security, Privacy, and Operational Boundaries

## Data Privacy

Personal Minecraft information may include:

- Player identifiers.
- Private server addresses.
- Authentication configuration.
- Household infrastructure information.
- World locations.
- Private server logs.
- Personal gameplay history.
- Screenshots.
- Private builds.

Such information should not automatically become part of shared knowledge, public releases, or external libraries.

## Secret Management

Credentials must remain outside committed assistant and worlds-repository files.

Configuration may contain references to externally supplied secrets.

Examples:

- CurseForge API credentials.
- RCON passwords.
- Infrastructure authentication.
- Container registry credentials.
- Backup-provider credentials.

Secrets must not appear in generated reports, public releases, or logs.

## Content Trust

Treat external content as untrusted until appropriately reviewed.

This includes:

- Mods.
- Modpacks.
- Deployment Packs.
- Agent Skills.
- MCP servers.
- World archives.
- Future structure files.
- Configuration templates.
- Repository metadata.
- Installation scripts.

Declarative content must not implicitly grant execution authority.

## Operational Authorization

Separate:

- Read-only research.
- Catalog editing.
- Worlds-repository editing.
- Artifact generation.
- Isolated testing.
- Server administration.
- Production deployment.
- Destructive world operations.
- Persistent state restoration.

A skill's instructions do not constitute authorization.

Critical restrictions must be enforced independently where applicable.

## Filesystem Boundaries

The assistant should restrict operations to approved locations.

Validate:

- Relative path resolution.
- Archive extraction paths.
- Symbolic-link behavior.
- Worlds-repository references.
- World source and destination paths.
- Generated artifact paths.

Do not allow untrusted pack definitions to introduce arbitrary host filesystem access.

## Protection of Persistent Data

Never treat the following as ordinary disposable build artifacts:

- Production Minecraft worlds.
- Player data.
- Required backups.
- Irreplaceable personal structures.
- Private asset collections.

Destructive operations require explicit authorization and appropriate recovery evidence.

---

# Cross-Cutting Verification and Observability

## Verification Principles

Every significant operation should identify:

- Intended result.
- Preconditions.
- Applicable constraints.
- Required checks.
- Actual outcome.
- Remaining uncertainties.

Prefer tool-generated evidence over unsupported natural-language assertions.

## Common Operation Records

Where useful, operation records may include:

- Operation identifier.
- Operation type.
- Target entity.
- Source inputs.
- Tool and version.
- Configuration checksum.
- Artifact references.
- Approval reference.
- Recovery-point reference.
- Result.
- Validation status.
- Warnings.

Initially, structured JSON or YAML reports are sufficient.

Do not require a centralized event-processing system.

## Observability Integration

Operational telemetry should integrate with existing systems.

The assistant may emit:

- Structured logs.
- Validation reports.
- Operation summaries.
- Metrics where applicable.
- Deployment status.
- Error information.

Do not build a separate observability platform.

---

# Consolidated Domain Model

## Primary Entities

| Entity | Meaning | Primary Owner |
|---|---|---|
| Project | Minecraft software or content project | Curated catalog |
| Collection | Curated grouping of projects | Catalog or worlds repository |
| Finding | Evidence-backed observation | Knowledge base |
| Recommendation | Contextual engineering judgment | Catalog or knowledge base |
| Managed Modpack | Reproducible software configuration | packwiz definition owner |
| Profile | Reusable configuration defaults | Assistant or worlds repository |
| Deployment Pack | Complete reusable environment | Pack source |
| Deployment Lock | Exact resolved environment | Deployment release |
| Deployment Release | Immutable deployment artifacts | Release owner |
| Deployment Instance | Specific installation | Worlds repository |
| Server | Running Minecraft environment | User environment |
| Client | Minecraft client installation | User environment |
| World | Persistent gameplay data | User |
| Protected Region | Important world coordinates | Worlds repository |
| Artifact | Referenced software or generated file | Applicable storage owner |
| Recovery Point | Restorable historical state | Backup provider and user |
| Skill | Reusable agent procedure | Assistant or external skill owner |
| Provider | Concrete capability implementation | Framework or external integration |
| Asset | Reusable Minecraft creation | Future external asset library |

## Entity Relationships

```text
Core Knowledge
      |
      v
Curated Projects ---- Collections
      |
      v
Managed Modpacks
      |
      v
Deployment Packs
      |
      v
Deployment Locks
      |
      v
Deployment Releases
      |
      v
Deployment Instances
      |
      +---- Server
      |
      +---- Compatible Clients
      |
      +---- World
              |
              +---- Protected Regions
              |
              +---- Recovery Points
              |
              +---- Future Extracted Structures
                          |
                          v
                    External Asset Library
```

These relationships describe common usage.

Not every world must be associated with a Deployment Pack.

Not every modpack requires a server.

Not every assistant operation requires a worlds repository.

## Data Ownership Summary

| Data | Authoritative Location |
|---|---|
| General Minecraft knowledge | Core knowledge base |
| Shared recommendations | Core catalog |
| Personal recommendations | Worlds repository |
| Current upstream metadata | Upstream repositories |
| Exact modpack content | Managed or upstream modpack |
| Generic deployment intent | Deployment Pack |
| Exact deployment selection | Deployment Lock |
| Validated deployment artifacts | Deployment Release |
| Actual environment configuration | Deployment Instance |
| Actual runtime state | Minecraft environment |
| World metadata | Worlds repository |
| World contents | World storage |
| Recovery data | Backup storage |
| Future structure artifacts | External asset library |
| Secrets | External secret management |

---

# Scope

Delivery scope, milestones, and classification are maintained only in [roadmap.md](../roadmap.md) ([ADR-0007](../decisions/ADR-0007-single-roadmap.md)). Sections titled "Initial …" elsewhere in this document describe the minimum shape of a capability once it is implemented; the roadmap decides when. The advanced future capabilities below are recorded here so that the architecture does not preclude them.

## Advanced Future Capabilities

The following are explicitly outside current implementation scope:

- Structure and Asset Library management.
- Shared Minecraft building repositories.
- Advanced asset discovery and classification.
- World-template libraries.
- Automated structure conversion pipelines.
- AI-assisted creative construction.
- Autonomous gameplay agents.
- Public Deployment Pack registries.
- Graphical management interfaces.
- Comprehensive client fleet management.
- Advanced multi-user collaboration.

These features should remain optional and independently maintainable.

Do not create extensive scaffolding for them.

## Anti-Scope

The implementation agent must not interpret the complete architectural vision as a requirement to implement every component.

In particular, do not initially create:

- Multiple microservices.
- A centralized database platform.
- A message bus.
- A custom agent framework.
- A general-purpose plugin marketplace.
- A comprehensive artifact service.
- A structure-library database.
- A custom world file format.
- A centralized infrastructure inventory.
- A generalized dependency-management platform.
- A complex remote library resolver.
- An elaborate configuration inheritance engine.

---

# Testing and Acceptance Criteria

## Architecture Acceptance Scenarios

### Scenario A — Assistant Without a Worlds Repository

The assistant can:

- Search the curated catalog.
- Retrieve upstream metadata.
- Answer general Minecraft questions.
- Discover and validate bundled reference definitions.

No private user data is required.

### Scenario B — Independent Worlds Repository

A user can:

- Create a worlds repository outside the assistant repository.
- Define servers, modpacks, configuration, and datapacks in it.
- Generate deployment and client artifacts from it.

Upgrading the assistant does not modify the worlds repository.

### Scenario C — Portable Deployment

A user can:

- Render a server definition to an output directory.
- Transfer the generated artifacts into another deployment repository.
- Supply environment-specific values.
- Deploy using standard Docker Compose tooling.

The Minecraft runtime does not require the assistant or an AI agent to remain active.

### Scenario D — Personal World Management

As an early extension, a user can:

- Reference an existing personal world.
- Inspect its metadata.
- Define protected regions.
- Generate a conversion or trimming plan.
- Execute authorized operations using approved tools.
- Retain validation and recovery evidence.

The world is never treated as disposable data.

### Scenario E — Future Libraries

Additional pack directories and future asset libraries can be referenced without restructuring the assistant or the worlds repository.

## Cross-Cutting Tests

Relevant tests should verify:

- Schema validity.
- Reference resolution.
- Source-aware discovery.
- Duplicate identifier handling.
- Worlds-repository isolation.
- Relative path handling.
- Configuration portability.
- Deterministic rendering.
- Artifact integrity.
- Secret redaction.
- Protection of persistent data.
- Graceful handling of unavailable optional tools.
- Correct reporting of untested functionality.

The MVP Definition of Done is maintained in [roadmap.md Definition of Done](../roadmap.md#definition-of-done).

---

# Implementation Agent Instructions

Instructions for implementation agents are maintained in [design/directive.md](directive.md). Open investigations are tracked in [roadmap.md Open Decisions and Investigations](../roadmap.md#open-decisions-and-investigations).

---

# Architectural Decisions Summary

## Consolidated Decisions

Decisions made since this architecture was drafted are recorded individually in [decisions/](../decisions/README.md). They take precedence over this table where the two overlap.

The architectural direction below remains in force:

| Responsibility | Architectural Decision |
|---|---|
| Repositories | Assistant + one worlds repository ([ADR-0002](../decisions/ADR-0002-two-repositories.md)) |
| Infrastructure | Unknown to the assistant; reached only through drivers ([ADR-0003](../decisions/ADR-0003-consumer-independence.md)) |
| Overall implementation | Modular Python package and CLI, not services ([ADR-0005](../decisions/ADR-0005-python-stack.md)) |
| Bundled Deployment Packs | Small set of reference definitions |
| Managed modpacks | packwiz |
| Knowledge base | Markdown |
| Curated catalogs | YAML per project |
| Agent instructions | Agent Skills |
| MCP | Optional extension |
| Client preference | Prism Launcher |
| Java server container | itzg/minecraft-server |
| Deployment artifacts | Docker Compose |
| Deployment reproducibility | Locks; immutable releases later |
| World ownership | Independent persistent assets |
| World management | Existing Minecraft utilities |
| Large binary storage | Configurable external storage |
| Artifact integrity | Checksums and provenance |
| Backup and recovery | Existing providers |
| Testing | Isolated validation environments |
| Structure and Asset Libraries | Independent advanced future capability |
| Configuration database | Not required |
| Agent runtime | Not required |
| Security | Independent enforcement |
| Architecture evolution | Driven by demonstrated requirements |

## Relationship Between Design Documents

```text
docs/
├── design/
│   ├── directive.md             how implementation agents work
│   ├── system-architecture.md   ownership, principles, cross-cutting rules (this document)
│   ├── mod-management.md        component behavior
│   ├── deployment-packs.md      component behavior
│   └── agentic-skills.md        component behavior
├── evals/                       dated tool findings and recommendations
├── decisions/                   individual decisions (authoritative when they overlap the above)
└── roadmap.md                   delivery scope, milestones, open investigations
```

Each document links to the others instead of repeating them ([ADR-0007](../decisions/ADR-0007-single-roadmap.md)).

## Final Architectural Recommendation

Build a portable Minecraft management framework with reusable knowledge, structured software management, Deployment Packs, Agent Skills, and integration with established tools.

Keep the framework independently maintainable.

Keep personal Minecraft information independently owned.

Allow the assistant to consume Deployment Packs and other content from the worlds repository without requiring that content to be bundled into the project.

Provide a small, useful collection of shared examples, in the starter worlds repository, rather than attempting to maintain every possible Minecraft environment.

Keep personal configuration and content in the user's worlds repository.

Keep worlds, backups, and large artifacts in appropriate external storage.

Introduce structure and asset management as an optional future capability through independently maintained libraries.

Prefer simple files, explicit references, established formats, and existing tools.

Add databases, remote registries, advanced provider frameworks, and additional services only when demonstrated requirements justify them.

The long-term architecture should remain extensible, but the initial implementation should remain small enough to understand, operate, and maintain easily.

---

# Design Limitations

## Limitations and Assumptions

This document is a proposed umbrella architecture. It has been reconciled with the two-repository model, but the following remain true:

- Worlds-repository schemas are proposed.
- Inventory examples are proposed.
- CLI commands shown in component designs are illustrative until implemented.
- Provider contracts require implementation validation.
- No runtime compatibility testing has been performed.
- Future structure-library formats are intentionally unspecified.
- The Deployment Pack term remains provisional.

The architecture intentionally favors simplicity over comprehensive upfront standardization.

The coding agent should reconcile this design with actual implementation requirements rather than mechanically create every directory, entity, abstraction, or future capability described here.
