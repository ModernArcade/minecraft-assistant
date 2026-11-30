# Minecraft Toolkit — Overall System Architecture, Ownership Model, and Implementation Roadmap

**Version:** 0.3  
**Category:** Minecraft / Agentic Engineering / Infrastructure / Knowledge Management
**Status:** Proposed Architecture  

---

# Part I — Vision and Scope

## 1. Executive Summary

The Minecraft Toolkit provides a reusable knowledge base, software management framework, operational toolset, and agentic assistant for managing Minecraft environments.

The project brings together existing Minecraft tools, curated knowledge, structured configuration, reusable procedures, and agentic capabilities into a cohesive system.

The toolkit should support:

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

The toolkit must distinguish between generally reusable functionality and information belonging to individual users, families, communities, and infrastructure environments.

The core project should contain portable capabilities, general knowledge, curated recommendations, and reusable examples.

Personal configurations, deployment instances, world inventories, operational records, and persistent Minecraft assets should be independently maintainable.

The architecture should enable this separation without introducing unnecessary repositories, services, frameworks, or abstraction layers.

## 2. Product Vision

The toolkit should eventually enable a user to make requests such as:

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

The toolkit should not require an AI agent to perform deterministic operations.

Agents provide expertise, reasoning, coordination, and assistance. Established tools and independently usable interfaces provide execution.

## 3. Architectural Priorities

The following priorities should guide implementation, in approximately this order:

1. Protect irreplaceable Minecraft data.
2. Maintain a simple and understandable architecture.
3. Reuse established Minecraft software.
4. Separate reusable functionality from personal data.
5. Support reproducible software configurations.
6. Maintain portable Agent Skills.
7. Preserve explicit data ownership.
8. Support external definitions and libraries.
9. Collect evidence rather than make unsupported compatibility claims.
10. Introduce complexity only when demonstrated requirements justify it.
11. Support streamlined upgrade paths

## 4. Non-Goals

The project will not initially attempt to:

- Become a comprehensive Minecraft mod repository.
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

# Part II — Existing Designs and Findings

## 5. Existing Design Coverage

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

## 6. Existing Technology Findings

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

## 7. Remaining Architectural Gaps

The preceding designs identify several areas requiring additional architectural decisions.

| Area | Remaining Gap |
|---|---|
| Overall architecture | Component ownership and integration boundaries |
| Workspace management | Separation of framework and user-owned information |
| External libraries | Discovery and consumption of independently maintained packs |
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

# Part III — Architectural Principles

## 8. Separation by Ownership and Lifecycle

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

## 9. Shared Framework, Independent User Data

The Minecraft Toolkit must not assume that the repository containing its implementation is also the repository containing a user's Minecraft environment.

The framework should be independently installable and updateable.

User data must remain independently maintainable.

Updating, reinstalling, or replacing the toolkit must not require moving or recreating personal Minecraft data.

## 10. Local-First Architecture

Prefer:

- Local files.
- Git-versioned definitions.
- Existing command-line tools.
- Configurable filesystem locations.
- Existing infrastructure providers.
- Human-readable configuration.
- Independently usable generated artifacts.

Avoid introducing centralized services unless a demonstrated requirement cannot be satisfied adequately through local tooling.

## 11. Reference Rather Than Replicate

External software repositories remain authoritative for current upstream information.

The toolkit should reference external software, packs, artifacts, worlds, and libraries rather than unnecessarily copy them.

## 12. Prefer Composition Over Deep Inheritance

Reusable profiles, explicit references, and configuration composition should be preferred over deep inheritance hierarchies.

External content should be consumed through well-defined formats and locations.

Avoid creating a complex extension framework simply to load files from another directory.

## 13. One Authoritative Source per Concern

Each piece of information should have a clear authoritative owner.

Examples:

- Upstream release metadata belongs to upstream repositories.
- Curated recommendations belong to the catalog.
- Managed modpack configuration belongs to packwiz.
- Deployment intent belongs to Deployment Packs.
- Actual deployment configuration belongs to instances.
- Actual world data belongs to world storage.
- Runtime observations belong to operational records.
- User preferences belong to the user workspace.

## 14. Optional Capabilities Remain Optional

The toolkit should remain useful when optional capabilities are unavailable.

Examples:

- Mod discovery should not require Docker.
- Deployment Pack authoring should not require an existing Minecraft server.
- World conversion should not require a structure library.
- Agent Skills should not require an MCP server.
- Research should not require a user workspace.
- Vanilla deployment should not require CurseForge credentials.

## 15. Independent Execution and Verification

Agent Skills guide behavior.

Tools perform operations.

Authorization systems constrain operations.

Verification establishes whether operations succeeded.

These responsibilities must remain distinguishable even when implemented within the same application.

## 16. Progressive Complexity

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
| Git-based workspace | Shared multi-user workspace |
| External filesystem references | Artifact storage providers |

Do not implement the later evolution until it solves an actual problem.

---

# Part IV — Overall System Architecture

## 17. Logical Architecture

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

- Workspace and library discovery
- Data ownership
- Artifact management
- Security and authorization
- Verification
- Observability
```

This diagram describes logical relationships.

It does not require separate applications, network services, or runtime processes.

## 18. Architectural Components

| Component | Responsibility | Initial Scope |
|---|---|---|
| Knowledge Base | General technical knowledge | Core |
| Curated Catalog | Selected projects and recommendations | Core |
| Hybrid Mod Management | Discovery, compatibility, resolution | Core |
| Deployment Pack Management | Complete environment definitions | Core |
| Agent Skills | Reusable agent procedures | Core |
| Workspace Management | User configuration and data locations | Core |
| Tool Integration | Access to established Minecraft tools | Core |
| Testing and Verification | Validate generated and running configurations | Core |
| World Management | Inspect and manage persistent worlds | Incremental |
| Environment Inventory | Track actual installations | Incremental |
| Artifact Management | Manage references, integrity, and storage | Incremental |
| Server Operations | Maintain running environments | Incremental |
| Backup and Recovery | Protect and restore persistent state | Incremental |
| Structure and Asset Library | Manage reusable Minecraft creations | Advanced future |
| Autonomous Gameplay | AI-controlled Minecraft players | Advanced future |

## 19. Relationship to Existing Agentic Engineering Architecture

The toolkit may be used within a broader Agentic Engineering System.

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

The Minecraft Toolkit supplies domain-specific knowledge, capabilities, workflows, and providers.

---

# Part V — Framework, Workspace, and Library Ownership

## 20. Ownership Model

The architecture introduces four primary ownership categories.

| Category | Responsibility |
|---|---|
| Core project | Shared software, knowledge, procedures, schemas, and reusable defaults |
| User workspace | User-specific definitions, preferences, inventory, and operational context |
| External libraries | Independently maintained reusable content |
| External storage | Large binaries, persistent world data, backups, caches, and generated artifacts |

These categories describe ownership and storage boundaries.

They do not require four separate software applications.

## 21. Core Project

The core project contains information and functionality that is generally applicable to Minecraft users.

Examples include:

- Framework source code.
- CLI implementation.
- Agent Skills.
- General Minecraft knowledge.
- Curated mod and modpack recommendations.
- Taxonomy definitions.
- Data schemas.
- Repository integrations.
- Container providers.
- Portable configuration profiles.
- Generally useful Deployment Packs.
- Reference deployments.
- Documentation.
- Tests.
- Synthetic test fixtures.

The core project should be usable by someone who has no relationship with the original development environment.

## 22. User Workspace

A user workspace contains information belonging to a particular user, household, organization, or Minecraft community.

Examples include:

- Personal Minecraft preferences.
- Custom mod recommendations.
- Custom collections.
- Custom managed modpacks.
- Custom Deployment Packs.
- Server inventory.
- Client inventory.
- World inventory.
- Protected world regions.
- Instance configuration.
- Infrastructure references.
- Operational records.
- Private validation findings.
- Personal knowledge and notes.

A workspace should remain valid independently of the particular installation location of the toolkit.

Multiple users may maintain separate workspaces.

A family may share one workspace when its Minecraft environments are managed collectively.

The initial implementation does not need a multi-user permission-management system.

## 23. External Libraries

An external library is an independently maintained collection of compatible reusable definitions or assets.

Examples include:

- A community Deployment Pack repository.
- A personal Deployment Pack collection.
- An organization's approved server profiles.
- A shared mod recommendation catalog.
- A future Minecraft structure library.
- A future world-template library.

A library may be:

- A directory.
- A Git checkout.
- A versioned release.
- A locally mounted network location.
- A downloaded archive.

The toolkit should consume compatible libraries without requiring them to become part of the core project.

External library support should begin with configurable local directory references.

## 24. External Storage

Large or operationally sensitive data should reside outside the framework source repository.

Examples include:

- Minecraft world files.
- Player data.
- World backups.
- Downloaded mod binaries.
- Server binaries.
- Generated modpacks.
- Generated deployment releases.
- Server logs.
- Screenshots.
- Rendered world maps.
- Future structure artifacts.

The toolkit may retain metadata and references to these assets without owning their storage implementation.

## 25. Ownership Decision Framework

When deciding where new information belongs, use the following questions.

| Question | Likely Destination |
|---|---|
| Is this reusable implementation code? | Core project |
| Is this generally applicable Minecraft knowledge? | Core project |
| Would most toolkit users benefit from this recommendation? | Core project |
| Is this a portable, generally useful example? | Core project |
| Does this describe a particular person's server or client? | User workspace |
| Does this describe a particular family's Minecraft world? | User workspace |
| Is this an independently reusable community collection? | External library |
| Is this large binary or persistent runtime data? | External storage |
| Is this a credential? | External secret management |
| Can this be regenerated safely? | Generated output or cache |
| Does this require long-term independent ownership? | User workspace or external library |

If ownership is unclear, prefer keeping the data outside the core project until it is demonstrated to be generally reusable.

## 26. Ownership Examples

| Information or Asset | Location |
|---|---|
| Evaluation of Prism Launcher | Core knowledge base |
| Preference for Prism Launcher | Core recommendation |
| Actual Prism instances on household computers | User workspace |
| General Fabric server profile | Core project |
| Specific family's Fabric modpack | User workspace |
| Generic vanilla survival Deployment Pack | Core project |
| Community-maintained technology pack collection | External library |
| Family survival Deployment Pack with custom gameplay settings | User workspace |
| Actual Docker host address | User workspace |
| Actual server world directory | User workspace reference |
| Minecraft world files | External storage |
| General instructions for chunk trimming | Core knowledge and skills |
| Protected regions in a family world | User workspace |
| Exported family castle | Future external asset library |
| CurseForge API key | External secret management |
| Downloaded mod JAR | Artifact cache or approved storage |
| Successful test of a generally useful pack | Core or shared release evidence |
| Production incident involving a private server | User workspace |

---

# Part VI — Repository and Workspace Organization

## 27. Recommended Core Repository

```text
minecraft-toolkit/
├── README.md
├── knowledge/
├── data/
│   ├── mods/
│   ├── modpacks/
│   ├── plugins/
│   ├── collections/
│   └── taxonomy.yaml
├── skills/
├── packs/
├── modpacks/
├── profiles/
├── schemas/
├── src/
├── tests/
└── examples/
```

This organization combines the existing designs without unnecessarily introducing new top-level directories.

The implementation agent should reconcile it with the actual repository.

Existing useful conventions should be preserved.

## 28. Recommended User Workspace

A workspace may initially contain only a single configuration file.

As the user's requirements grow, additional directories may be introduced.

```text
my-minecraft/
├── workspace.yaml
├── packs/
├── modpacks/
├── profiles/
├── catalog/
├── inventory/
│   ├── servers/
│   ├── clients/
│   └── worlds/
└── knowledge/
```

All directories are optional unless required by configured workflows.

A workspace must not require empty directory scaffolding for unused capabilities.

Actual runtime files and large binary assets may remain elsewhere.

## 29. Example Physical Organization

```text
projects/
└── minecraft-toolkit/
    ├── knowledge/
    ├── skills/
    ├── data/
    └── packs/

personal/
└── family-minecraft/
    ├── workspace.yaml
    ├── packs/
    ├── inventory/
    └── modpacks/

libraries/
└── community-minecraft-packs/

storage/
├── minecraft-worlds/
├── minecraft-backups/
├── minecraft-artifacts/
└── minecraft-cache/
```

This is an illustrative arrangement.

None of these directory names or physical locations should be hardcoded.

## 30. Avoid Unnecessary Repository Separation

The initial recommended setup is:

1. One Minecraft Toolkit repository.
2. One optional user workspace.
3. Existing external storage.

Additional repositories are optional.

For example, a user may initially keep custom packs, personal knowledge, and inventory in one private workspace repository.

There is no need to create independent repositories for:

- Server inventory.
- Client inventory.
- World inventory.
- Custom modpacks.
- Custom Deployment Packs.
- Personal recommendations.
- Operational configuration.

Separate repositories become useful when content requires independent sharing, ownership, permissions, or release management.

## 31. Workspace Portability

A workspace may be:

- A local directory.
- A private Git repository.
- Part of an existing infrastructure repository.
- A directory on shared storage.
- A portable configuration bundle.

Do not require users to adopt a specific filesystem layout.

Paths should be relative to their owning configuration or explicitly configured storage roots where practical.

---

# Part VII — Workspace Configuration and Discovery

## 32. Workspace Configuration

Introduce a lightweight workspace configuration file.

The file should identify relevant user-owned content and external sources.

Illustrative example:

```yaml
schema_version: 1

id: family-minecraft
name: Family Minecraft

sources:
  packs:
    - path: ./packs

    - path: ../community-minecraft-packs
      namespace: community

  modpacks:
    - path: ./modpacks

  catalogs:
    - path: ./catalog

  profiles:
    - path: ./profiles

storage:
  worlds: /storage/minecraft/worlds
  backups: /storage/minecraft/backups
  artifacts: /storage/minecraft/artifacts
  cache: /storage/minecraft/cache

preferences:
  client_launcher: prism-launcher
  server_container: itzg-java
```

The example schema is proposed.

Absolute paths are permitted in private workspace configuration but not required in portable core definitions.

## 33. Workspace Requirements

The toolkit should:

- Operate without a workspace for general research and discovery.
- Accept an explicitly selected workspace.
- Discover a workspace through a documented convention.
- Validate workspace configuration.
- Resolve relative paths predictably.
- Identify configured content sources.
- Report unavailable sources.
- Avoid silently writing to the core project when a user workspace is intended.

Do not implement complex workspace inheritance initially.

## 34. Workspace Selection

Potential selection mechanisms include:

- Explicit CLI argument.
- Environment variable.
- Current-directory discovery.
- User-level default configuration.

Example:

```bash
mctoolkit --workspace ./family-minecraft pack list
```

```bash
mctoolkit --workspace ./family-minecraft inventory list
```

These commands are illustrative.

The implementation should reuse the existing toolkit CLI conventions.

## 35. Read and Write Behavior

The toolkit should clearly distinguish content it can read from content it is permitted to modify.

Default behavior:

| Source | Normal Write Behavior |
|---|---|
| Bundled core content | Read-only during ordinary user operation |
| Explicit core development checkout | Writable when intentionally selected |
| User workspace | Writable within authorized scope |
| External library | Read-only by default |
| Generated output | Writable |
| Cache | Writable |
| World storage | Restricted according to operation |
| Backup storage | Restricted according to provider |

Reading a source must not implicitly authorize modifying it.

## 36. Missing Sources

Optional unavailable sources should produce warnings.

Required unavailable sources should prevent dependent operations from succeeding.

For example:

- An unavailable community pack library should not prevent local mod research.
- An unavailable required software manifest should prevent resolving a dependent Deployment Pack.
- An unavailable world backup destination should prevent an operation that requires a verified recovery point.

---

# Part VIII — Deployment Pack Distribution and External Libraries

## 37. Deployment Packs as Portable Content

Deployment Packs should be defined as a portable content format rather than functionality tied exclusively to the toolkit's repository.

The framework owns:

- Deployment Pack schemas.
- Validation.
- Resolution.
- Profile composition.
- Container providers.
- Rendering.
- Release packaging.
- Testing interfaces.
- Agent procedures.

The framework does not need to own every Deployment Pack.

## 38. Bundled Deployment Packs

The core repository may provide a small collection of useful reference packs.

Potential examples:

- Vanilla Survival.
- Fabric Performance.
- Paper Survival.
- Creative Workshop.
- Managed Modpack Example.
- Paper Crossplay.

Bundled packs serve several purposes:

- Demonstrate correct usage.
- Provide useful starting configurations.
- Support automated tests.
- Establish interoperability.
- Provide reusable defaults.

Avoid maintaining hundreds of gameplay-specific packs within the core repository.

## 39. User-Owned Deployment Packs

Users may maintain private or custom Deployment Packs in their workspace.

Examples:

- Family Survival.
- Children's Creative Server.
- Private Technology Server.
- Historical World Migration Environment.
- Household Multiplayer Server.
- Experimental Mod Development Environment.

These packs may contain personal gameplay preferences.

However, actual host configuration, credentials, and persistent world paths should ordinarily remain in deployment instances.

This allows even a personal Deployment Pack to remain reasonably portable.

## 40. External Pack Libraries

An external pack library should use the same Deployment Pack schema as bundled and user-owned packs.

Illustrative structure:

```text
community-packs/
├── README.md
└── packs/
    ├── creative-building/
    │   └── pack.yaml
    ├── vanilla-plus/
    │   └── pack.yaml
    └── technology-survival/
        └── pack.yaml
```

Initially, an external pack library does not require a library manifest.

It may simply be a directory containing discoverable pack definitions.

Introduce additional metadata only when needed for versioning, distribution, dependency management, or automated discovery.

## 41. Pack Discovery

Pack discovery should search configured sources.

Potential sources:

- Bundled core packs.
- User workspace packs.
- External pack libraries.
- Explicitly supplied pack paths.

A discovered pack should retain its origin.

Example:

```text
core:vanilla-survival
core:fabric-performance
workspace:family-survival
community:creative-building
```

Namespaced identifiers provide a straightforward way to disambiguate packs.

The implementation may allow unqualified names when they resolve unambiguously.

Do not silently select one of several conflicting definitions.

## 42. Pack Source Identity

A pack's source should be recorded during resolution.

Relevant information may include:

- Source namespace.
- Source path.
- Pack identifier.
- Pack version.
- Content hash.
- Git revision where available.
- Published release identifier where available.

This allows a resolved deployment to remain reproducible even when a pack library subsequently changes.

## 43. External Pack Dependencies

External packs may reference:

- Profiles.
- Managed modpacks.
- Configuration files.
- Templates.
- Curated project identifiers.

References should resolve predictably.

Recommended initial behavior:

- Relative file references resolve against the owning content directory.
- Shared named resources resolve through documented configured sources.
- Ambiguous references produce errors.
- Missing required references prevent resolution.
- External references cannot access arbitrary filesystem locations.

Avoid implementing a general remote dependency manager.

## 44. External Pack Trust

External Deployment Packs must be treated as untrusted configuration until validated.

They must not automatically authorize:

- Arbitrary shell execution.
- Unrestricted container options.
- Host filesystem mounts.
- Credential access.
- Privileged containers.
- Production deployment.
- Destructive world operations.

External packs should remain declarative.

Executable lifecycle hooks must use independently registered and authorized providers.

## 45. Pack Distribution Roadmap

| Phase | Supported Distribution |
|---|---|
| MVP | Bundled packs and explicitly configured local directories |
| Early extension | External Git checkouts and versioned archives |
| Later extension | Library metadata and update discovery |
| Advanced future | Community distribution and remote registries |

Do not build a public Deployment Pack marketplace or centralized pack registry during the MVP.

## 46. Deployment Artifacts Remain Independent

Generated deployments should be usable without the toolkit remaining installed or running.

For example, a user should be able to:

1. Resolve a Deployment Pack.
2. Generate Docker Compose and supporting configuration.
3. Copy the generated deployment into an infrastructure repository.
4. Operate it using standard infrastructure tooling.

The Minecraft Toolkit is a management and engineering layer, not a mandatory Minecraft runtime dependency.

---

# Part IX — Knowledge Base Architecture

## 47. Knowledge Management Responsibilities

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

## 48. Findings vs. Recommendations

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

## 49. Knowledge Organization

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

## 50. Knowledge Metadata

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

## 51. Knowledge Discovery

Initial knowledge discovery should use:

- Meaningful filenames.
- Directory organization.
- Markdown headings.
- Cross-references.
- Repository text search.
- Agent Skill references.

A generated index may be introduced when useful.

Vector databases, embeddings, and dedicated retrieval services are not MVP requirements.

## 52. Shared vs. Personal Knowledge

General knowledge belongs in the core project.

Examples:

- How to convert Minecraft worlds.
- Differences between server implementations.
- How packwiz manages modpacks.
- How to configure crossplay.

Personal knowledge belongs in the workspace.

Examples:

- Why a particular family selected a modpack.
- A known issue involving a private server.
- The history of a particular world.
- The location of important structures.
- Private infrastructure troubleshooting notes.

Useful generalized findings may be contributed from a workspace back to the core project after review and removal of personal information.

---

# Part X — Hybrid Mod Management

## 53. Responsibility

Hybrid Mod Management remains the authoritative component for Minecraft software discovery, curation, evaluation, compatibility analysis, and release selection.

Its implementation is defined in the separate Hybrid Mod Management design.

## 54. Shared and Personal Catalogs

The core project provides a curated general-purpose catalog.

A user workspace may optionally provide:

- Additional project records.
- Personal recommendations.
- Custom collections.
- Private compatibility findings.

The framework should support querying both sources.

Do not require users to fork or modify the shared catalog to maintain personal preferences.

## 55. Catalog Composition

Initially, prefer explicit source-aware querying over complex merging.

For example:

- Core catalog recommendations remain identifiable as core recommendations.
- Personal recommendations remain identifiable as personal recommendations.
- Verified identities may be reconciled across sources.
- Conflicting facts remain visible.
- User preferences may affect selection without overwriting shared findings.

A personal recommendation may take precedence for that user's requested environment.

It must not silently become a universal recommendation.

## 56. Managed Modpacks

Managed modpacks may reside in:

- The core project for reusable examples.
- The user workspace for custom installations.
- External libraries for shared configurations.

Use packwiz as the preferred authoritative format.

The framework should consume modpacks by reference rather than assume they are stored beneath its own repository root.

---

# Part XI — Deployment Management

## 57. Responsibility

Deployment Management is responsible for translating a reusable Minecraft environment definition into deployable artifacts.

The separate Deployment Packs design remains authoritative for its detailed behavior.

The architecture defined here adds external source discovery and ownership separation.

## 58. Deployment Domain Model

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

## 59. Core Deployment Responsibilities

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

# Part XII — World Management

## 60. World Management Overview

Minecraft worlds are among the most valuable persistent assets managed by the toolkit.

A world may contain years of player-created content that cannot be reproduced simply by reinstalling Minecraft.

Worlds must therefore be treated as first-class entities independently of servers.

**A server hosts a world. A world is not a server.**

## 61. Initial World Management Scope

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

## 62. World Metadata

World metadata belongs to the user workspace.

Actual world files belong to configured storage.

Illustrative example:

```yaml
schema_version: 1

id: family-survival-2024
name: Family Survival World

minecraft:
  edition: java
  version: "1.21.1"

origin:
  edition: bedrock

lifecycle:
  status: active

storage:
  path: family-survival-2024

protected_regions:
  - id: family-town
    dimension: overworld

    bounds:
      minimum: [-500, -500]
      maximum: [500, 500]

relationships:
  deployed_instance: family-survival-primary
```

The coordinate convention, dimension identifiers, and storage reference format must be explicitly defined during implementation.

## 63. World Identity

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

## 64. World Lineage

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

## 65. Protected Regions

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

## 66. World Conversion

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

The toolkit should not implement a new conversion engine.

## 67. World Trimming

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

## 68. World Visualization

Future integrations may provide:

- World maps.
- Region previews.
- Protected-region overlays.
- Chunk activity visualization.
- World-size analysis.
- Structure previews.

Potential providers include BlueMap, Dynmap, compatible offline renderers, and existing world editors.

A dedicated mapping interface is not part of the MVP.

## 69. World Management Boundary

World-management metadata and workflows may reside in the toolkit and workspace.

Actual world data must remain independently usable by Minecraft.

The toolkit must not require converting world files into a proprietary storage format.

---

# Part XIII — Environment and Instance Inventory

## 70. Inventory Purpose

Deployment Packs describe intended environments.

Inventory describes actual Minecraft environments.

The toolkit should eventually answer questions such as:

- Which Minecraft servers exist?
- Which Deployment Pack releases are deployed?
- Which worlds are active?
- Which clients are configured?
- Which servers use a particular mod?
- Which servers need updates?
- Which worlds lack recoverable backups?

## 71. Inventory Entities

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

## 72. Initial Inventory Storage

Use YAML files within the user workspace.

```text
inventory/
├── servers/
├── clients/
└── worlds/
```

A small installation may instead use a single inventory file.

Do not require a database server.

## 73. Server Inventory Example

```yaml
schema_version: 1

id: family-survival-primary
type: server

deployment:
  pack: workspace:family-survival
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

## 74. Desired State vs. Observed State

Distinguish:

- Intended Deployment Pack release.
- Configured instance settings.
- Observed running server version.
- Observed installed software.
- Current health status.
- Last verified state.

Do not present a configured version as the observed running version without verification.

Dynamic observations should generally be generated or refreshed rather than manually maintained in inventory.

## 75. Inventory Integration

The toolkit may integrate with an existing infrastructure inventory.

If an organization already maintains host identities, deployment locations, or network information, reference that system.

Do not introduce a competing infrastructure inventory.

## 76. Inventory MVP Scope

The MVP needs enough metadata to:

- Identify an explicitly managed installation.
- Reference its Deployment Pack release.
- Reference its world.
- Locate its configuration.
- Identify its deployment target.

Comprehensive automatic discovery, fleet management, and continuous reconciliation may follow later.

---

# Part XIV — Artifact and Storage Management

## 77. Artifact Categories

The toolkit may consume or generate multiple artifact types.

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

## 78. Initial Artifact Model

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

## 79. Storage Roots

Support configurable storage roots for:

- Worlds.
- Backups.
- Artifacts.
- Generated output.
- Temporary files.
- Cache.

The framework should not assume that all storage resides beneath the workspace directory.

Users may select:

- Local filesystems.
- NAS storage.
- Mounted datasets.
- Existing artifact repositories.
- Other approved storage implementations.

## 80. Artifact Integrity

Preserve checksums where artifacts are:

- Downloaded.
- Published.
- Used in deployment locks.
- Transferred between environments.
- Required for reproducibility.
- Used as migration or recovery inputs.

Integrity verification does not establish that an artifact is safe.

Licensing, provenance, and trust remain separate concerns.

## 81. Artifact Caching

An optional local cache may reduce repeated downloads.

The cache should be:

- Configurable.
- Disposable where upstream files remain available.
- Integrity-checked.
- Independent of authoritative configuration.
- Respectful of distribution restrictions.

Content-addressed caching and deduplication may be introduced when duplicate storage becomes material.

Do not initially build a general artifact repository.

## 82. Retention and Garbage Collection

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

# Part XV — Structure and Asset Libraries

## 83. Advanced Future Capability

The Structure and Asset Library is an advanced future feature.

It is explicitly outside the MVP.

The architecture should avoid decisions that unnecessarily prevent future support, but no comprehensive asset-management implementation is required now.

## 84. Library Independence

Structure and asset libraries must remain independent of the Minecraft assistant and toolkit repository.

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

## 85. Potential Asset Types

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

## 86. Future Library Organization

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

## 87. Future Asset Metadata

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

## 88. Existing Format Preference

Use established Minecraft structure formats wherever practical.

Potential formats include:

- Sponge schematic.
- Litematica.
- Java structure NBT.
- Bedrock structure files.
- Other supported world-editor formats.

Do not implement a proprietary structure format without demonstrated requirements.

## 89. Future Library Operations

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

## 90. MVP Boundary

The MVP may include a basic Agent Skill or guide explaining how to move a building between worlds using WorldEdit, Amulet, or native structure tools.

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

# Part XVI — Tool and Provider Integration

## 91. Purpose

The toolkit must coordinate numerous established Minecraft tools.

A consistent integration approach can improve tool selection, execution, error reporting, and validation.

However, the project should avoid creating a comprehensive provider framework before simpler integrations are demonstrated.

## 92. Initial Integration Approach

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

## 93. Capability Model

Capabilities describe what the toolkit can accomplish.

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

## 94. Provider Selection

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

## 95. Tool Registry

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

## 96. Tool Installation

The toolkit should detect missing dependencies and provide actionable installation guidance.

Automatically installing arbitrary tools should not be required.

Where automatic installation is supported, use explicit approval, verified sources, and documented versions.

## 97. CLI and MCP

The shared CLI should remain the primary interface for deterministic framework functionality.

Optional MCP servers may expose selected operations later.

Do not wrap every external command in MCP merely for consistency.

MCP is most useful when structured interfaces, persistent connections, remote access, or integration with restricted execution environments provide meaningful benefits.

---

# Part XVII — Testing and Compatibility Lab

## 98. Purpose

The toolkit should establish actual compatibility evidence rather than rely solely on upstream metadata.

A testing capability should support isolated Minecraft configurations and representative validation workflows.

## 99. Initial Testing Scope

The MVP should support:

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

## 100. Future Compatibility Lab Capabilities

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

## 101. Isolated Test Environments

Tests must:

- Use disposable worlds or approved working copies.
- Avoid production storage.
- Use isolated container identities.
- Avoid conflicting production ports.
- Avoid exposing unnecessary credentials.
- Record exact software and runtime identities.
- Clean up temporary resources safely.

Test environments must not automatically gain access to production worlds.

## 102. Validation Evidence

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

## 103. Evidence Ownership

Generally reusable compatibility findings may contribute to the core knowledge base or curated catalog.

Private environment-specific results should remain in the workspace.

A successful test must not automatically promote a project or pack to a universal preferred recommendation.

---

# Part XVIII — Backup and Recovery

## 104. Backup Responsibilities

The toolkit should coordinate existing backup systems rather than build a new backup engine.

Potential providers include:

- ZFS snapshots.
- Filesystem backup utilities.
- Existing backup infrastructure.
- Restic or equivalent tools.
- User-provided backup mechanisms.

The framework describes backup requirements and verifies available recovery evidence.

## 105. Backup Scope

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

## 106. Application Consistency

World backups must account for Minecraft's active writes.

Applicable strategies may include:

- Clean server shutdown.
- Documented save coordination.
- Consistent filesystem snapshots.
- Supported application-aware backup mechanisms.

The selected approach must be appropriate for the server runtime and storage provider.

A filesystem snapshot does not automatically establish application consistency.

## 107. Recovery Points

A recovery-point reference may identify:

- Protected world.
- Associated deployment release.
- Backup provider.
- Backup identifier.
- Creation time.
- Consistency method.
- Verification status.
- Restoration requirements.

The toolkit should reference existing backup artifacts rather than unnecessarily duplicate them.

## 108. Recovery Verification

Backup creation and backup recoverability are distinct outcomes.

Where required, verify:

- Backup existence.
- Backup completeness.
- Artifact integrity.
- Access to restoration data.
- Compatibility with the required Minecraft runtime.
- Successful restoration into an isolated environment.

## 109. Rollback

A Minecraft software rollback may require restoring world data.

The system must not assume that an older runtime can safely open a world modified by a newer runtime or incompatible mod configuration.

Retain the previous runtime identities and the appropriate recovery point.

## 110. MVP Backup Scope

The initial implementation should provide:

- Backup requirements in deployment definitions.
- Recovery-point references.
- Explicit backup prerequisites for destructive operations.
- Documented integration with existing backup tools.
- Manual recovery guidance.

A comprehensive backup scheduler, retention engine, and restoration service are deferred.

---

# Part XIX — Server Operations and Lifecycle Management

## 111. Operational Scope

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

## 112. Existing Infrastructure Integration

The toolkit should integrate with existing infrastructure and operational systems.

Examples:

- Docker Compose for lifecycle operations.
- Spark for Minecraft profiling.
- Existing monitoring platforms for metrics.
- Existing log collection platforms.
- Existing backup providers.
- Existing notification services.
- Existing infrastructure inventories.

Do not require a Minecraft-specific monitoring platform when suitable infrastructure already exists.

## 113. Operational Hooks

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

## 114. Drift Detection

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

## 115. MVP Operational Scope

Initially prioritize:

- Deployment artifact generation.
- Server readiness checks.
- Software loading verification.
- Basic diagnostic procedures.
- Upgrade planning.
- Manual operational integration guidance.

Continuous fleet monitoring, scheduled operations, and automated production reconciliation remain later capabilities.

---

# Part XX — Agent Skills and Assistant Integration

## 116. Responsibility

Agent Skills provide reusable procedures that connect the framework's knowledge, catalog, tools, and deployment capabilities.

The existing Agent Skills design defines the detailed implementation.

## 117. Workspace Awareness

Skills should be able to distinguish:

- Core project knowledge.
- User workspace information.
- External libraries.
- Current upstream metadata.
- Runtime observations.
- Generated artifacts.

An agent must identify the intended ownership destination before persisting information.

For example:

- A general finding about WorldEdit may belong in the core knowledge base.
- A family's protected world regions belong in its workspace.
- An exported castle belongs in an external asset library when that capability exists.

## 118. Agent Write Behavior

The assistant should not automatically write all discovered information to the framework repository.

Default behavior should distinguish:

| Operation | Destination |
|---|---|
| General research | Response or proposed knowledge contribution |
| Personal preference | Workspace, when requested |
| New curated project | Candidate catalog record |
| Custom Deployment Pack | Workspace |
| Generic reusable reference pack | Proposed core contribution |
| Server inventory update | Workspace |
| World operation report | Workspace or configured output |
| Generated deployment artifacts | Configured output |
| Future extracted structure | Selected external asset library |

Changes to shared recommendations should remain independently reviewable.

## 119. Skill Availability

Skills should consume currently implemented tools.

Do not present planned CLI commands or advanced future capabilities as available functionality.

The assistant should degrade gracefully when:

- A tool is unavailable.
- A workspace is not configured.
- An external library is missing.
- A repository API is unavailable.
- Required credentials are missing.
- A particular runtime is unsupported.

## 120. Avoid a Monolithic Assistant

The assistant should remain skill-driven.

A dedicated agent runtime is not required.

Claude Code, Codex, and other compatible environments should be able to consume the canonical skills and toolkit interfaces.

Introduce specialized agents only when distinct permissions, isolation, independent verification, or sustained autonomous execution justify them.

---

# Part XXI — Security, Privacy, and Operational Boundaries

## 121. Data Privacy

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

## 122. Secret Management

Credentials must remain outside committed framework and workspace files.

Configuration may contain references to externally supplied secrets.

Examples:

- CurseForge API credentials.
- RCON passwords.
- Infrastructure authentication.
- Container registry credentials.
- Backup-provider credentials.

Secrets must not appear in generated reports, public releases, or logs.

## 123. Content Trust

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

## 124. Operational Authorization

Separate:

- Read-only research.
- Catalog editing.
- Workspace editing.
- Artifact generation.
- Isolated testing.
- Server administration.
- Production deployment.
- Destructive world operations.
- Persistent state restoration.

A skill's instructions do not constitute authorization.

Critical restrictions must be enforced independently where applicable.

## 125. Filesystem Boundaries

The toolkit should restrict operations to approved locations.

Validate:

- Relative path resolution.
- Archive extraction paths.
- Symbolic-link behavior.
- External library references.
- World source and destination paths.
- Generated artifact paths.

Do not allow untrusted pack definitions to introduce arbitrary host filesystem access.

## 126. Protection of Persistent Data

Never treat the following as ordinary disposable build artifacts:

- Production Minecraft worlds.
- Player data.
- Required backups.
- Irreplaceable personal structures.
- Private asset collections.

Destructive operations require explicit authorization and appropriate recovery evidence.

---

# Part XXII — Cross-Cutting Verification and Observability

## 127. Verification Principles

Every significant operation should identify:

- Intended result.
- Preconditions.
- Applicable constraints.
- Required checks.
- Actual outcome.
- Remaining uncertainties.

Prefer tool-generated evidence over unsupported natural-language assertions.

## 128. Common Operation Records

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

## 129. Observability Integration

Operational telemetry should integrate with existing systems.

The toolkit may emit:

- Structured logs.
- Validation reports.
- Operation summaries.
- Metrics where applicable.
- Deployment status.
- Error information.

Do not build a separate observability platform.

---

# Part XXIII — Consolidated Domain Model

## 130. Primary Entities

| Entity | Meaning | Primary Owner |
|---|---|---|
| Project | Minecraft software or content project | Curated catalog |
| Collection | Curated grouping of projects | Catalog or workspace |
| Finding | Evidence-backed observation | Knowledge base |
| Recommendation | Contextual engineering judgment | Catalog or knowledge base |
| Managed Modpack | Reproducible software configuration | packwiz definition owner |
| Profile | Reusable configuration defaults | Core, workspace, or library |
| Deployment Pack | Complete reusable environment | Pack source |
| Deployment Lock | Exact resolved environment | Deployment release |
| Deployment Release | Immutable deployment artifacts | Release owner |
| Deployment Instance | Specific installation | User workspace |
| Server | Running Minecraft environment | User environment |
| Client | Minecraft client installation | User environment |
| World | Persistent gameplay data | User |
| Protected Region | Important world coordinates | User workspace |
| Artifact | Referenced software or generated file | Applicable storage owner |
| Recovery Point | Restorable historical state | Backup provider and user |
| Skill | Reusable agent procedure | Core project or external skill owner |
| Provider | Concrete capability implementation | Framework or external integration |
| Asset | Reusable Minecraft creation | Future external asset library |

## 131. Entity Relationships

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

Not every toolkit operation requires a workspace.

## 132. Data Ownership Summary

| Data | Authoritative Location |
|---|---|
| General Minecraft knowledge | Core knowledge base |
| Shared recommendations | Core catalog |
| Personal recommendations | User workspace |
| Current upstream metadata | Upstream repositories |
| Exact modpack content | Managed or upstream modpack |
| Generic deployment intent | Deployment Pack |
| Exact deployment selection | Deployment Lock |
| Validated deployment artifacts | Deployment Release |
| Actual environment configuration | Deployment Instance |
| Actual runtime state | Minecraft environment |
| World metadata | User workspace |
| World contents | World storage |
| Recovery data | Backup storage |
| Future structure artifacts | External asset library |
| Secrets | External secret management |

---

# Part XXIV — MVP and Future Scope

## 133. Scope Classification

Use four implementation classifications:

| Classification | Meaning |
|---|---|
| MVP | Required to establish a useful foundational toolkit |
| Early extension | Important capability to introduce after the core works |
| Later extension | Valuable but not required for foundational operation |
| Advanced future | Substantial independent capability outside current implementation scope |

## 134. MVP Capabilities

The MVP should prioritize the three existing detailed designs and the minimal ownership model needed to support them.

| Capability | MVP Requirement |
|---|---|
| General Minecraft knowledge base | Required |
| Curated YAML catalog | Required |
| Shared taxonomy | Required |
| Modrinth integration | Required |
| CurseForge integration | Required when credentials are available |
| Compatibility metadata inspection | Required |
| Exact software selection | Required |
| packwiz integration | Required |
| Foundational Agent Skills | Required |
| Deployment Pack schema | Required |
| Bundled reference packs | Required |
| External pack directory support | Required |
| Optional user workspace | Required |
| Configurable storage locations | Required |
| Basic profiles | Required |
| Deployment resolution and locking | Required |
| Docker Compose generation | Required |
| Preferred Java container provider | Required |
| Prism-compatible client guidance | Required |
| Isolated server smoke tests | Required |
| Basic release and instance definitions | Required |
| Artifact references and checksums | Required where applicable |
| Security and backup prerequisites | Required |

Detailed acceptance requirements remain in the corresponding component designs.

## 135. Early Extensions

| Capability | Scope |
|---|---|
| World inspection | Metadata and format discovery |
| World conversion | Established converter integration |
| World trimming | Protected-region and deletion-plan workflows |
| World inventory | Structured user-owned records |
| Environment inventory | Servers, clients, and world relationships |
| Backup coordination | Recovery-point contracts |
| Server troubleshooting | Logs and compatibility analysis |
| Server administration | Approved lifecycle and command operations |
| Expanded deployment providers | Paper and additional modpack support |
| Client management | Repeatable Prism installation workflows |

Some early extensions may be implemented alongside the MVP when needed by a specific use case.

## 136. Later Extensions

- Automated update proposals.
- Production deployment orchestration.
- Automated operational hooks.
- Drift detection.
- Advanced world inspection.
- World lineage tracking.
- World visualization.
- Comprehensive backup-provider integration.
- Automated restoration testing.
- Extended compatibility testing.
- Performance benchmarking.
- Additional external repositories.
- Native Bedrock deployment support.
- Remote pack-library distribution.
- Optional MCP interfaces.
- Generated catalog indexes.

## 137. Advanced Future Capabilities

The following are explicitly outside the MVP:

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

## 138. MVP Anti-Scope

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

# Part XXV — Implementation Roadmap

## 139. Phase 0 — Architecture Reconciliation

### Objectives

- Inspect the existing repository.
- Review the three detailed component designs.
- Identify existing functionality.
- Reconcile conflicting terminology and directory conventions.
- Establish the minimal ownership and workspace model.
- Identify gaps between proposed and implemented interfaces.

### Deliverables

- Updated overall architecture.
- Agreed repository conventions.
- Implementation task breakdown.
- Recorded architectural decisions.
- Documented deferred capabilities.

### Acceptance Criteria

- Component responsibilities are clear.
- Shared and personal data ownership is defined.
- The implementation agent has identified reusable existing code.
- No unnecessary project restructuring is required.

## 140. Phase 1 — Repository and Workspace Foundations

### Deliverables

- Canonical framework organization.
- Optional workspace configuration.
- Configurable storage roots.
- Source-aware content discovery.
- Basic path validation.
- External local library references.
- Workspace examples.

### Acceptance Criteria

- The framework works without a user workspace.
- A user can configure an external workspace.
- A user can load content from an external directory.
- Core content is not accidentally modified during normal operations.
- Private data is not required in the core repository.

## 141. Phase 2 — Hybrid Mod Management

Implement the existing Hybrid Mod Management design.

### Deliverables

- Curated catalog.
- Taxonomy.
- Collections.
- Repository integrations.
- Compatibility model.
- Release and artifact resolution.
- packwiz integration.
- Relevant tests.

### Acceptance Criteria

- Mods and modpacks can be discovered.
- Local and upstream metadata remain distinguishable.
- Exact releases can be resolved.
- Personal catalog content can be distinguished from shared recommendations.
- Managed modpacks remain portable.

## 142. Phase 3 — Foundational Agent Skills

Implement the existing Agent Skills design incrementally.

### Deliverables

- Research skill.
- Catalog management skill.
- Mod management skill.
- Modpack management skill.
- Workspace-aware procedures.
- Structural validation.
- Representative behavioral evaluations.

### Acceptance Criteria

- Agents use actual implemented tooling.
- Agents distinguish findings from recommendations.
- Agents distinguish shared from personal data.
- Skills remain portable across supported runtimes.

## 143. Phase 4 — Deployment Packs

Implement the existing Deployment Pack design with external pack support.

### Deliverables

- Pack schemas.
- Bundled reference packs.
- User-owned packs.
- External pack-directory discovery.
- Profiles.
- Resolution and locking.
- Container provider.
- Docker Compose rendering.
- Client requirements.
- Release and instance configuration.

### Acceptance Criteria

- Bundled and external packs use the same contracts.
- A user can create a pack outside the framework repository.
- Software resolution is delegated to Hybrid Mod Management.
- Generated deployments are independently usable.
- Locked software identities are preserved.

## 144. Phase 5 — Verification and MVP Completion

### Deliverables

- Isolated server tests.
- Software-loading verification.
- Generated artifact checksums.
- Validation reports.
- Reference deployments.
- Deployment-related skills.
- Documentation.
- End-to-end regression tests.

### Acceptance Criteria

- Vanilla reference deployment succeeds.
- Fabric reference deployment succeeds.
- Managed modpack integration is demonstrated.
- An external Deployment Pack can be resolved and rendered.
- Generated artifacts validate.
- User-owned data remains separate.
- Untested functionality is explicitly identified.

## 145. Phase 6 — World Management and Inventory

### Deliverables

- Basic world metadata.
- World inspection workflows.
- World conversion workflows.
- Trimming and protected-region workflows.
- Minimal server and client inventory.
- Recovery-point references.
- World-management skills.

### Acceptance Criteria

- Worlds can be inspected independently of Deployment Packs.
- Personal world metadata remains in the workspace.
- Actual world files remain in external storage.
- Destructive operations require applicable safeguards.
- World data remains compatible with established Minecraft tools.

## 146. Phase 7 — Operations and Recovery

### Deliverables

- Server administration procedures.
- Diagnostic workflows.
- Backup-provider integrations where needed.
- Upgrade planning.
- Recovery procedures.
- Operational integration hooks.
- Basic drift reporting.

### Acceptance Criteria

- Existing infrastructure providers are reused.
- Production operations are independently authorized.
- Upgrade and rollback limitations are visible.
- Recoverable world state is protected.

## 147. Phase 8 — Advanced Capabilities

Potential future work:

- Expanded compatibility lab.
- Additional content providers.
- Advanced world management.
- External Structure and Asset Libraries.
- Community pack distribution.
- Specialized development skills.
- AI-assisted building.
- Autonomous gameplay.
- Optional MCP integrations.

Select future work according to demonstrated requirements.

No commitment to implement every advanced capability is implied.

---

# Part XXVI — Additional Knowledge and Research Roadmap

## 148. Technology Evaluations

The following evaluations would strengthen the knowledge base.

| Topic | Priority |
|---|---|
| Minecraft server implementations | High |
| Minecraft mod loaders | High |
| Minecraft Docker containers | High |
| Java and Bedrock crossplay | High |
| Minecraft backup and recovery tools | High |
| Minecraft performance monitoring and profiling | High |
| Minecraft world inspection tools | High |
| Minecraft world mapping tools | Medium |
| Terrain generation and pre-generation | Medium |
| Minecraft schematic formats | Medium |
| Minecraft client synchronization | Medium |
| Minecraft permissions and administration | Medium |
| Minecraft server management panels | Medium |
| Minecraft proxies and multi-server networking | Medium |
| Resource packs and shaders | Medium |
| Datapacks | Medium |
| World repair and recovery | Medium |
| Mod and plugin development tooling | Medium |
| Minecraft authentication | Medium |
| AI-assisted construction | Future |
| Autonomous gameplay tooling | Future |

These evaluations are knowledge-base deliverables.

They do not necessarily require corresponding framework implementations.

## 149. Additional Detailed Designs

Create additional component designs only when implementation requires greater specificity.

| Design | Suggested Timing |
|---|---|
| World Management | Before substantial world-management implementation |
| Environment Inventory | When multiple environments require coordination |
| Backup and Recovery | Before automated destructive production workflows |
| Testing and Compatibility Lab | When basic smoke testing becomes insufficient |
| Tool Integration | When existing adapters demonstrate recurring integration problems |
| Artifact Management | When artifact volume or complexity justifies it |
| Server Operations | Before comprehensive production orchestration |
| Structure and Asset Libraries | When advanced asset management becomes an active priority |

This overall architecture establishes enough direction to begin implementation without writing every future design first.

---

# Part XXVII — Testing and Acceptance Criteria

## 150. Architecture Acceptance Scenarios

### Scenario A — Framework Without a Workspace

The toolkit can:

- Search the core catalog.
- Retrieve upstream metadata.
- Answer general Minecraft questions.
- Discover bundled Deployment Packs.
- Validate bundled definitions.

No private user data is required.

### Scenario B — Independent User Workspace

A user can:

- Create a workspace outside the framework repository.
- Define personal preferences.
- Author custom Deployment Packs.
- Maintain personal modpacks.
- Reference world storage.
- Generate deployment artifacts.

Updating the framework does not overwrite user-owned data.

### Scenario C — External Deployment Pack Library

A user can:

- Configure an external pack directory.
- Discover packs from that directory.
- Inspect their source identities.
- Resolve a selected pack.
- Generate deployment artifacts.
- Report invalid or ambiguous references.

The external pack does not need to be copied into the core repository.

### Scenario D — Portable Deployment

A user can:

- Resolve a Deployment Pack.
- Generate a deployment release.
- Transfer generated artifacts to another infrastructure repository.
- Supply environment-specific configuration.
- Deploy using standard Docker Compose tooling.

The Minecraft runtime does not require the toolkit or an AI agent to remain active.

### Scenario E — Personal World Management

During the early extension phase, a user can:

- Reference an existing personal world.
- Inspect its metadata.
- Define protected regions.
- Generate a conversion or trimming plan.
- Execute authorized operations using approved tools.
- Retain validation and recovery evidence.

The world is never treated as disposable framework data.

### Scenario F — Future Asset Library Compatibility

The architecture allows a future independently maintained asset library to be referenced without restructuring the core project or user workspace.

No asset-management implementation is required to satisfy the current MVP.

## 151. Cross-Cutting Tests

Relevant tests should verify:

- Schema validity.
- Reference resolution.
- Source-aware discovery.
- Duplicate identifier handling.
- Workspace isolation.
- Relative path handling.
- External library loading.
- Configuration portability.
- Deterministic rendering.
- Artifact integrity.
- Secret redaction.
- Protection of persistent data.
- Graceful handling of unavailable optional tools.
- Correct reporting of untested functionality.

## 152. MVP Definition of Done

The overall MVP is complete when:

- The core framework provides useful Minecraft knowledge and software management.
- Curated catalogs can be maintained and queried.
- External repository integrations function.
- Exact compatible software selections can be recorded.
- Managed modpack workflows are demonstrated.
- Foundational Agent Skills function.
- Deployment Packs can be authored, resolved, and validated.
- Docker Compose deployments can be generated.
- Representative reference deployments pass required tests.
- Deployment Packs can be loaded from external directories.
- A user workspace can exist independently of the framework.
- Framework updates do not overwrite private user configuration.
- Generated deployment artifacts remain independently usable.
- Critical operational boundaries are established.
- Known limitations are documented.
- Advanced future features remain optional.

---

# Part XXVIII — Implementation Agent Instructions

## 153. Required Initial Investigation

Before implementation, the coding agent should:

1. Inspect the existing repository.
2. Review existing architecture, code, documentation, and skills.
3. Review the three detailed component designs.
4. Identify already implemented functionality.
5. Identify existing conventions that should be preserved.
6. Determine which proposed interfaces conflict with existing code.
7. Identify third-party libraries that can be reused.
8. Record findings separately from recommendations.
9. Propose the smallest useful implementation plan.
10. Implement working vertical slices.

Do not assume that every proposed directory or component is missing.

## 154. Implementation Constraints

The coding agent must:

- Prefer simple implementations.
- Reuse existing functionality.
- Preserve explicit ownership boundaries.
- Keep reusable content portable.
- Keep private information outside shared content.
- Support external pack directories.
- Maintain a lightweight workspace configuration.
- Avoid unnecessary abstractions.
- Use established Minecraft tools.
- Preserve exact software identities.
- Record actual validation evidence.
- Identify unsupported functionality honestly.
- Protect persistent world data.

## 155. Avoid Architecture Overengineering

Before introducing a new abstraction, consider:

- Is there more than one actual implementation?
- Does the abstraction remove meaningful duplication?
- Does it solve a portability problem?
- Does it provide a necessary security boundary?
- Does it support a current requirement?
- Can a documented convention solve the problem instead?

If the answer does not justify the abstraction, use a simpler implementation.

Examples:

| Requirement | Preferred Initial Solution |
|---|---|
| Load external Deployment Packs | Configured directory paths |
| Track a few servers | YAML inventory |
| Search curated mods | Parse catalog files |
| Store world locations | Workspace references |
| Reuse configuration | Explicit profiles |
| Invoke an external CLI | Small adapter or documented command |
| Save validation evidence | JSON report |
| Cache upstream metadata | Local cache files |
| Distribute reference packs | Git repository |
| Support agents | Agent Skills |

## 156. Decisions Requiring Further Investigation

| Question | Initial Direction |
|---|---|
| Workspace configuration | Minimal YAML file |
| External content discovery | Explicit configurable directories |
| Identifier collisions | Source namespaces or explicit disambiguation |
| Catalog composition | Preserve source identity |
| Profile composition | Existing Deployment Pack contract |
| Remote library support | Defer |
| World inventory granularity | Minimal records |
| Artifact caching | Configurable local storage |
| Provider interfaces | Introduce incrementally |
| Existing infrastructure integration | Reuse where available |
| Skill distribution | Follow existing Agent Skills design |
| Structure library format | Defer until implementation |
| Deployment Pack terminology | Keep provisional |
| Toolkit executable name | Keep provisional |

The implementation agent may refine these decisions when actual repository constraints justify an alternative.

Material departures from the design should be documented.

## 157. Documentation Requirements

Maintain concise documentation covering:

- Overall architecture.
- Installation.
- Workspace configuration.
- Content ownership.
- External libraries.
- Curated catalogs.
- Hybrid Mod Management.
- Deployment Packs.
- Agent Skills.
- Storage configuration.
- Testing.
- Security.
- Known limitations.
- Implementation roadmap.

Avoid duplicating detailed information already present in the three component designs.

---

# Part XXIX — Architectural Decisions Summary

## 158. Consolidated Decisions

| Responsibility | Architectural Decision |
|---|---|
| Overall implementation | Modular toolkit, not microservices |
| Core repository | Shared implementation and reusable content |
| Personal information | Independent user workspace |
| External Deployment Packs | Supported through configurable sources |
| Bundled Deployment Packs | Small curated reference collection |
| Managed modpacks | packwiz |
| Knowledge base | Markdown |
| Curated catalogs | YAML per project |
| Agent instructions | Agent Skills |
| Programmatic access | Shared library and CLI |
| MCP | Optional extension |
| Client preference | Prism Launcher |
| Java server container | itzg Minecraft Server |
| Deployment artifacts | Docker Compose |
| Deployment reproducibility | Locks and immutable releases |
| Environment inventory | Lightweight user-owned configuration |
| World ownership | Independent persistent assets |
| World management | Existing Minecraft utilities |
| Large binary storage | Configurable external storage |
| Artifact integrity | Checksums and provenance |
| Backup and recovery | Existing providers |
| Testing | Isolated validation environments |
| Structure and Asset Libraries | Independent advanced future capability |
| Configuration database | Not required initially |
| External library registry | Not required initially |
| Agent runtime | Not required |
| Production automation | Incremental extension |
| Security | Independent enforcement |
| Architecture evolution | Driven by demonstrated requirements |

## 159. Relationship Between Design Documents

The overall architecture defines shared responsibilities, ownership boundaries, and implementation priorities.

The detailed component designs define implementation behavior.

```text
Overall System Architecture
            |
            +-- Hybrid Mod Management Design
            |
            +-- Deployment Packs Design
            |
            +-- Agent Skills Design
            |
            +-- Future Component Designs
```

The external workspace and library decisions in this document should be incorporated into the existing component designs during implementation.

Where those documents assume that all content resides within the core repository, that assumption should be relaxed.

The underlying data contracts and responsibilities should be preserved where possible.

## 160. Final Architectural Recommendation

Build a portable Minecraft management framework with reusable knowledge, structured software management, Deployment Packs, Agent Skills, and integration with established tools.

Keep the framework independently maintainable.

Keep personal Minecraft information independently owned.

Allow the framework to discover and consume external Deployment Packs and other reusable content without requiring that content to be bundled into the project.

Provide a small, useful collection of shared examples rather than attempting to maintain every possible Minecraft environment.

Use a lightweight workspace to describe personal configuration and content locations.

Keep worlds, backups, and large artifacts in appropriate external storage.

Introduce structure and asset management as an optional future capability through independently maintained libraries.

Prefer simple files, explicit references, established formats, and existing tools.

Add databases, remote registries, advanced provider frameworks, and additional services only when demonstrated requirements justify them.

The long-term architecture should remain extensible, but the initial implementation should remain small enough to understand, operate, and maintain easily.

---

# Part XXX — Design Limitations

## 161. Limitations and Assumptions

This document is a proposed umbrella architecture based on the preceding Minecraft knowledge-base and toolkit design discussions.

The actual implementation repository has not been inspected as part of this document.

Consequently:

- Some proposed capabilities may already exist.
- Existing repository conventions may differ from the illustrated structures.
- Workspace schemas are illustrative.
- External library conventions are provisional.
- Inventory examples are proposed.
- CLI commands are illustrative.
- Provider contracts require implementation validation.
- No new runtime compatibility testing was performed.
- Future structure-library formats are intentionally unspecified.
- The final Deployment Pack and toolkit names remain open.

The architecture intentionally favors simplicity over comprehensive upfront standardization.

The coding agent should reconcile this design with actual implementation requirements rather than mechanically create every directory, entity, abstraction, or future capability described here.