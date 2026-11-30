# Minecraft Hybrid Mod Management — Architecture and Implementation Design

**Version:** 0.1  
**Category:** Minecraft / Knowledge Management / Agentic Engineering  
**Status:** Proposed — Ready for Implementation  

---

## 1. Executive Summary

The Minecraft Hybrid Mod Management system provides a reusable foundation for discovering, evaluating, cataloging, recommending, resolving, and managing Minecraft mods, modpacks, plugins, and related software.

The system combines:

- A curated local software catalog.
- A Markdown-based knowledge base.
- Live integration with external software repositories.
- Reusable Agent Skills.
- Structured software discovery and compatibility tooling.
- Reproducible modpack management.
- Version-controlled data and configuration.

The system will not attempt to maintain a comprehensive database of Minecraft mods.

Modrinth, CurseForge, and other upstream repositories already provide extensive software catalogs and distribution infrastructure. Replicating these databases would introduce unnecessary maintenance overhead and information synchronization problems.

Instead, the system will maintain knowledge about selected projects while dynamically retrieving current upstream information when required.

The resulting system provides an intelligence, curation, and management layer over the existing Minecraft software ecosystem.

It should support both human administrators and AI agents through shared tooling and reusable interfaces.

## 2. Background and Problem Statement

The Minecraft ecosystem contains a substantial and continuously changing collection of:

- Mods.
- Modpacks.
- Plugins.
- Datapacks.
- Resource packs.
- Shader packs.
- Mod loaders.
- Server implementations.
- Supporting libraries.

Selecting appropriate Minecraft software requires more than searching for popular projects.

An administrator or agent must consider:

- Desired functionality.
- Minecraft edition.
- Minecraft version.
- Mod loader.
- Server implementation.
- Client and server requirements.
- Dependencies.
- Incompatibilities.
- Project maturity.
- Maintenance activity.
- Licensing.
- Performance characteristics.
- Security considerations.
- Existing alternatives.

External repositories provide much of the underlying project information but do not necessarily provide the engineering recommendations, contextual knowledge, or validated combinations required for a particular environment.

A traditional knowledge base alone is also insufficient because rapidly changing release information becomes stale.

The proposed hybrid architecture addresses both problems by combining persistent curated knowledge with live repository discovery.

---

# Part I — Findings

## 3. Existing Technology Landscape

### 3.1. External Software Repositories

| Platform | Existing Responsibilities |
|---|---|
| Modrinth | Project discovery, release metadata, dependencies, modpacks, distribution |
| CurseForge | Project discovery, release metadata, dependencies, modpacks, distribution |
| GitHub | Upstream source code, documentation, releases |
| Hangar | Minecraft server plugin discovery and distribution |
| SpigotMC | Minecraft server plugin discovery and distribution |

Modrinth and CurseForge provide the broadest initial foundation for mod and modpack discovery.

Additional repositories may be necessary for software that is not distributed through these platforms.

### 3.2. Existing Management Tools

| Technology | Existing Responsibility |
|---|---|
| packwiz | Version-controlled modpack definitions and distribution |
| Prism Launcher | Minecraft client installation and instance management |
| Agent Skills | Reusable domain knowledge and procedures |
| MCP | Structured agent access to tools and resources |
| Git | Version-controlled data and configuration |
| JSON Schema | Structured configuration validation |

These tools already implement significant portions of the functionality required by the proposed system.

### 3.3. External Repository Metadata

External repositories generally maintain information such as:

- Project identity.
- Project descriptions.
- Project authors.
- Project categories.
- Available releases.
- Supported Minecraft versions.
- Supported mod loaders.
- Release dependencies.
- Declared incompatibilities.
- Download locations.
- Artifact hashes.
- Popularity metrics.
- Publication timestamps.
- License information.

Metadata availability and completeness vary by repository and project.

Missing metadata does not establish compatibility or incompatibility.

### 3.4. Information Not Adequately Captured by Repositories

External repositories do not necessarily capture:

- Which mod is preferred for a particular engineering requirement.
- Why one project is preferred over an alternative.
- Whether a project has been independently tested.
- Whether two otherwise compatible mods function correctly together.
- Whether a project meets an organization's security expectations.
- Whether a project is appropriate for a particular gameplay experience.
- Historical engineering decisions.
- Local compatibility findings.
- Recommended project combinations.
- Project-specific operational considerations.

This information benefits from persistent local curation.

## 4. Information Lifecycle Findings

Different types of Minecraft software information have different lifecycles.

| Information | Lifecycle |
|---|---|
| Project identity | Relatively stable |
| Project capabilities | Changes occasionally |
| Recommendation rationale | Changes following evaluation |
| Technical findings | Changes when new evidence is discovered |
| Latest project release | Changes frequently |
| Download counts | Changes continuously |
| Minecraft version compatibility | Changes with releases |
| Dependency metadata | Release-specific |
| Artifact hashes | Stable for an exact artifact |
| Tested mod combinations | Specific to a validated environment |

Persisting all of this information in a manually maintained local catalog would create unnecessary synchronization requirements.

## 5. Existing Capability Gaps

The reviewed technologies do not independently provide a unified solution for:

- Cross-repository project identity.
- Persistent contextual recommendations.
- Curated project collections.
- Evidence-backed software evaluations.
- Unified agent discovery workflows.
- Local and upstream metadata integration.
- Compatibility-aware recommendations.
- Controlled catalog contribution.
- Consistent integration with higher-level Minecraft environment design.

These gaps motivate the proposed hybrid architecture.

They do not establish that no other implementation exists.

---

# Part II — Design Objectives

## 6. Goals

### Knowledge Management

- Preserve accumulated Minecraft software knowledge.
- Document evaluations and technical findings.
- Record recommendations and their rationale.
- Maintain references to supporting evidence.
- Separate findings from recommendations.

### Software Discovery

- Discover software across external repositories.
- Search using desired capabilities.
- Filter by Minecraft version and loader.
- Identify compatible software releases.
- Discover dependencies and alternatives.

### Software Curation

- Maintain a curated catalog of useful projects.
- Organize projects using a consistent taxonomy.
- Maintain stable local identities.
- Preserve cross-repository project mappings.
- Capture evaluation and validation evidence.

### Software Management

- Support exact software release selection.
- Maintain reproducible modpack definitions.
- Support compatible client and server distributions.
- Identify potential updates.
- Preserve version and artifact provenance.

### Agentic Engineering

- Provide reusable Minecraft Agent Skills.
- Enable agents to discover and evaluate projects.
- Enable agents to recommend appropriate software.
- Enable agents to propose catalog improvements.
- Provide structured programmatic interfaces.
- Support integration with higher-level Minecraft tooling.

## 7. Non-Goals

The system will not initially:

- Mirror the entire Modrinth database.
- Mirror the entire CurseForge database.
- Store every available Minecraft mod.
- Become a public mod distribution platform.
- Implement a replacement for packwiz.
- Implement a Minecraft launcher.
- Implement a comprehensive dependency solver from scratch.
- Require a database server.
- Require a vector database.
- Require an MCP server.
- Automatically approve newly discovered projects.
- Automatically install or upgrade production software.
- Manage Docker containers.
- Generate Docker Compose deployments.
- Provision Minecraft infrastructure.
- Manage deployed Minecraft server instances.

The final five responsibilities belong to the separate Deployment Pack architecture.

---

# Part III — Recommended Architecture

## 8. Hybrid Architecture

The system will combine six complementary components.

| Component | Responsibility | Preferred Implementation |
|---|---|---|
| Knowledge base | Findings, evaluations, technical guidance | Markdown |
| Curated catalog | Selected projects and recommendations | YAML |
| Live discovery | Current upstream information | Repository APIs |
| Agent Skills | Reusable discovery and management procedures | Agent Skills standard |
| Shared tooling | Search, normalization, compatibility, validation | Shared library and CLI |
| Managed modpacks | Exact software configurations | packwiz |

### Logical Architecture

```text
External Repositories
Modrinth / CurseForge / Additional Providers
                     |
                     v
          Repository Integrations
                     |
                     v
           Shared Mod Management Library
                     |
          +----------+----------+
          |                     |
          v                     v
    Curated Catalog        CLI Interface
          |                     |
          +----------+----------+
                     |
                     v
        Minecraft Agentic Assistant
                     |
          +----------+----------+
          |                     |
          v                     v
     Knowledge Base        Agent Skills
                     |
                     v
        Recommendations and Selections
                     |
                     v
            Managed Modpacks
                packwiz
```

The knowledge base, catalog, and repository integrations provide complementary information.

No single component should become responsible for every aspect of Minecraft software management.

## 9. Architectural Principles

### 9.1. Reference Rather Than Replicate

External repositories remain authoritative for upstream project and release metadata.

The local system should store upstream identifiers and retrieve dynamic information as needed.

### 9.2. Curate Rather Than Mirror

The catalog should contain intentionally selected projects rather than every discoverable project.

### 9.3. Separate Knowledge from Configuration

Knowledge describes what is understood about a project.

Configuration describes what software has been selected for a particular environment.

### 9.4. Separate Findings from Recommendations

Findings describe observed or researched information.

Recommendations describe engineering judgments based on available evidence.

Changing a finding must not automatically modify an approved recommendation.

### 9.5. Separate Project Identity from Release Identity

A project represents a conceptual piece of software.

A release represents a particular published version of that software.

The local catalog primarily describes projects.

Managed modpacks and resolution artifacts identify exact releases.

### 9.6. Compatibility Is Contextual

A project is not universally compatible or incompatible.

Compatibility depends on Minecraft version, mod loader, server platform, execution side, dependencies, and other selected software.

### 9.7. Prefer Existing Tools

Reuse packwiz, existing API libraries, and established repository integrations where appropriate.

Avoid duplicating mature functionality.

### 9.8. CLI First, MCP Optional

Core functionality must be accessible through a shared library and command-line interface.

An optional MCP interface may subsequently expose the same functionality.

### 9.9. Preserve Provenance

Research findings, normalized metadata, and resolved software selections must retain their sources.

### 9.10. Preserve Uncertainty

Missing, incomplete, or conflicting metadata must remain visible.

The system must not report successful compatibility validation when relevant information is unknown.

### 9.11. Progressive Complexity

Start with YAML files, a shared library, and a CLI.

Introduce additional infrastructure only when justified by demonstrated requirements.

---

# Part IV — Domain Model

## 10. Primary Entities

| Entity | Responsibility | Authoritative Format |
|---|---|---|
| Project | Represents a Minecraft software or content project | YAML |
| Collection | Groups projects by purpose or capability | YAML |
| Taxonomy | Defines recognized categories and capabilities | YAML |
| Finding | Records evidence-backed technical information | YAML or Markdown |
| Recommendation | Records a contextual engineering judgment | YAML or Markdown |
| Release | Represents an upstream software release | Upstream metadata |
| Artifact | Represents a particular downloadable file | Upstream metadata |
| Managed Modpack | Defines an exact maintained software configuration | packwiz TOML |
| Resolved Selection | Records selected software releases for a particular context | Generated YAML or JSON |
| Validation Evidence | Records the results of compatibility or runtime testing | YAML, JSON, or Markdown |

These entities should remain independently maintainable.

## 11. Project Types

Although the system is described as mod management, the catalog should support related Minecraft software types.

| Project Type | Examples |
|---|---|
| `mod` | Sodium, Lithium, Create |
| `modpack` | Fabulously Optimized, All the Mods |
| `plugin` | LuckPerms, WorldEdit |
| `datapack` | Vanilla Tweaks datapacks |
| `resource-pack` | Faithful |
| `shader-pack` | Complementary Shaders |
| `library` | Fabric API, Architectury API |
| `mod-loader` | Fabric, Forge, NeoForge |
| `server-implementation` | Paper, Purpur |
| `launcher` | Prism Launcher |
| `proxy` | Velocity, Geyser |
| `tool` | Chunker, MCA Selector |

The initial implementation should prioritize mods, modpacks, and plugins.

Additional types can be supported through the common project model without requiring a new schema for every category.

## 12. Project Identity

Each curated project must have a stable local identifier.

The local identifier must not depend exclusively on an external repository slug.

Example:

```yaml
id: sodium
name: Sodium
type: mod

sources:
  modrinth:
    project_id: AANobbMI
    slug: sodium

  github:
    repository: CaffeineMC/sodium
```

A single project may have multiple upstream distribution sources.

Projects must not be automatically merged solely because they have similar names.

Cross-repository identity mappings must be explicitly verified.

### Identity Requirements

- Local identifiers must be unique.
- External project identifiers must retain their provider namespace.
- A verified external identity should not map to multiple unrelated local projects.
- Renaming a project must not invalidate existing references.
- Project forks should normally receive independent identities.
- Successor relationships should be explicitly represented.

## 13. Projects vs. Releases vs. Artifacts

| Entity | Example |
|---|---|
| Project | Sodium |
| Release | A particular Sodium release supporting a specified Minecraft version |
| Artifact | The JAR file associated with that release |

A release may contain multiple artifacts.

Different artifacts may target different loaders, platforms, or execution environments.

The system must select compatible artifacts rather than assume that identifying a project release is always sufficient.

## 14. Collections vs. Modpacks

Collections and modpacks have different responsibilities.

| Characteristic | Collection | Managed Modpack |
|---|---|---|
| Purpose | Discovery and recommendations | Installation |
| Contains projects | Yes | Yes |
| May contain competing alternatives | Yes | Normally no |
| Requires compatible combinations | No | Yes |
| Pins exact software releases | No | Yes |
| Targets a specific Minecraft version | Optional | Yes |
| Targets a specific loader | Optional | Yes |
| Includes configuration files | Generally no | Yes |
| Authoritative format | YAML | packwiz TOML |

Collections help determine what software should be considered.

Managed modpacks define what software should actually be installed.

---

# Part V — Repository Organization

## 15. Proposed Repository Structure

The mod-management system should integrate into the broader Minecraft knowledge base using the following logical organization.

```text
minecraft/
├── README.md
│
├── knowledge/
│   ├── mods/
│   ├── modpacks/
│   ├── modding/
│   ├── compatibility/
│   └── evaluations/
│
├── data/
│   ├── mods/
│   │   ├── sodium.yaml
│   │   ├── lithium.yaml
│   │   └── iris.yaml
│   ├── modpacks/
│   │   └── fabulously-optimized.yaml
│   ├── plugins/
│   ├── datapacks/
│   ├── resource-packs/
│   ├── shaders/
│   ├── libraries/
│   ├── mod-loaders/
│   ├── server-implementations/
│   ├── tools/
│   ├── collections/
│   └── taxonomy.yaml
│
├── skills/
│   ├── minecraft-mod-discovery/
│   ├── minecraft-mod-evaluation/
│   ├── minecraft-mod-selection/
│   ├── minecraft-mod-compatibility/
│   ├── minecraft-catalog-management/
│   └── minecraft-modpack-management/
│
├── modpacks/
│   └── example-managed-pack/
│       ├── pack.toml
│       ├── index.toml
│       ├── mods/
│       └── config/
│
├── schemas/
│   ├── project.schema.json
│   ├── collection.schema.json
│   └── taxonomy.schema.json
│
├── src/
│   └── minecraft_toolkit/
│       ├── catalog/
│       ├── repositories/
│       ├── compatibility/
│       ├── resolution/
│       ├── modpacks/
│       └── cli/
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/
│
└── .gitignore
```

This structure is illustrative.

The implementation agent should review the existing repository before creating directories and should reuse established conventions where practical.

Empty directories and speculative abstractions should not be created unnecessarily.

## 16. Directory Responsibilities

| Directory | Responsibility |
|---|---|
| `knowledge/` | Human-readable findings, evaluations, comparisons, and guidance |
| `data/` | Curated structured metadata |
| `skills/` | Reusable agent instructions |
| `modpacks/` | Installable modpack definitions maintained by the system |
| `schemas/` | Structured data contracts |
| `src/` | Shared software implementation |
| `tests/` | Automated verification |

Three directories require particular distinction:

- `knowledge/modpacks/` contains written modpack evaluations.
- `data/modpacks/` contains catalog records describing third-party or managed modpacks.
- `modpacks/` contains actual maintained modpack definitions.

These directories must not become interchangeable.

## 17. Authoritative vs. Generated Data

### Authoritative Data

- Project YAML files.
- Collection YAML files.
- Taxonomy definitions.
- Knowledge documents.
- Agent Skills.
- Managed packwiz definitions.
- Approved validation evidence.

### Generated Data

- Search indexes.
- SQLite caches.
- JSONL catalog exports.
- Generated Markdown indexes.
- Temporary repository metadata.
- Search results.
- Compatibility reports.
- Resolved software selections.
- Exported modpack archives.

Generated data should be reproducible where practical.

Approved resolution artifacts and historical validation reports may be retained as immutable evidence.

---

# Part VI — Curated Catalog Design

## 18. Catalog Scope

The local catalog should contain projects that provide persistent value to the knowledge base.

Projects may be cataloged because they are:

- Preferred for a particular capability.
- Recommended for a particular use case.
- Widely adopted and technically relevant.
- Important supporting dependencies.
- Useful alternatives.
- Difficult to discover.
- Previously evaluated.
- Previously tested.
- Used in maintained modpacks.
- Historically important.
- Superseded or deprecated.
- Associated with known compatibility or security concerns.

Popularity alone should not determine inclusion.

The catalog should expand organically as projects are discovered, researched, or used.

## 19. Storage Format

Use YAML with one file per project.

### Rationale

Individual YAML files provide:

- Human-readable metadata.
- Small Git diffs.
- Independent project lifecycle.
- Straightforward agent editing.
- Reduced merge conflicts.
- Simple schema validation.
- Easy generation of derived representations.

### Storage Alternatives

| Format | Suitability |
|---|---|
| Markdown | Detailed research and evaluations |
| YAML per project | Preferred authoritative catalog |
| JSON per project | Acceptable machine-oriented alternative |
| Single large YAML file | Avoid as the catalog grows |
| JSONL | Useful generated bulk representation |
| SQLite | Useful generated query index |
| PostgreSQL | Unnecessary initially |
| Vector database | Optional future semantic search index |

The initial system should not require a database service.

## 20. Project Schema

The following example illustrates the intended project record.

### `data/mods/sodium.yaml`

```yaml
schema_version: 1

id: sodium
name: Sodium
type: mod

description: >
  A Minecraft rendering optimization mod.

sources:
  modrinth:
    project_id: AANobbMI
    slug: sodium

  github:
    repository: CaffeineMC/sodium

classification:
  categories:
    - performance
    - rendering

  capabilities:
    - rendering-optimization

findings:
  capabilities:
    - description: Improves rendering performance.
      evidence:
        - source: upstream-documentation
          url: https://github.com/CaffeineMC/sodium

  limitations:
    - description: >
        Compatibility with other rendering modifications
        must be evaluated for the selected release.

recommendations:
  - capability: rendering-optimization
    status: preferred

    context:
      edition: java
      loader: fabric

    rationale: >
      Suitable baseline for lightweight
      performance-oriented Minecraft clients.

relationships:
  alternatives:
    - optifine

review:
  validation_status: documentation-reviewed
  last_reviewed: "2026-11-30"

references:
  - https://modrinth.com/mod/sodium
  - https://github.com/CaffeineMC/sodium
```

This is an illustrative schema and candidate record.

The implementation agent must verify upstream identifiers and supporting evidence before treating seed entries as reviewed recommendations.

## 21. Required and Optional Fields

### Required Fields

Every project record should include:

- Schema version.
- Stable identifier.
- Display name.
- Project type.
- Short description.
- At least one authoritative source or documented local source.

### Optional Fields

- Categories.
- Capabilities.
- Findings.
- Recommendations.
- Relationships.
- Review information.
- Additional references.
- Validation evidence.
- Lifecycle information.

Projects may initially enter the catalog with minimal metadata.

Do not require complete evaluations before allowing candidate records to exist.

## 22. Data Ownership

| Information | Authoritative Source |
|---|---|
| Local project identity | Curated catalog |
| External project identity | Upstream repository |
| Local classification | Curated catalog |
| Recommendation | Curated catalog |
| Recommendation rationale | Curated catalog or knowledge base |
| Research findings | Knowledge base or curated catalog |
| Available releases | Upstream repository |
| Latest release | Upstream repository |
| Download counts | Upstream repository |
| Supported Minecraft versions | Upstream release metadata |
| Supported loaders | Upstream release metadata |
| Required dependencies | Upstream release metadata |
| Declared incompatibilities | Upstream release metadata |
| Download locations | Upstream repository |
| Artifact hashes | Upstream metadata or verified artifact |
| Selected releases | Managed modpack or resolved selection |
| Tested compatibility | Local validation evidence |

### Catalog Rule

Store what the system knows about a project, rather than everything an upstream repository knows about it.

## 23. Recommendation Status

Use contextual recommendation statuses rather than generic numerical ratings.

| Status | Meaning |
|---|---|
| `preferred` | Default selection for a defined capability and context |
| `recommended` | Strong candidate for appropriate environments |
| `alternative` | Viable alternative to another selection |
| `candidate` | Identified but insufficiently evaluated |
| `experimental` | Promising but insufficiently mature |
| `legacy` | Relevant to historical configurations |
| `superseded` | Generally replaced by a more suitable project |
| `not-recommended` | Known concerns make adoption undesirable |
| `unreviewed` | Cataloged but not evaluated |

Recommendation status should be attached to a context where practical.

A project can be preferred in one environment and unsuitable in another.

Example:

```yaml
recommendations:
  - capability: rendering-optimization
    status: preferred

    context:
      edition: java
      loader: fabric

  - capability: rendering-optimization
    status: alternative

    context:
      edition: java
      loader: neoforge
```

These recommendations must not replace release-specific compatibility checks.

## 24. Validation Status

Maintain validation status independently of recommendation status.

| Status | Meaning |
|---|---|
| `unverified` | No validation performed |
| `documentation-reviewed` | Upstream documentation examined |
| `community-reviewed` | Relevant community evidence examined |
| `tested` | Tested in a representative environment |
| `production-validated` | Successfully operated in an approved environment |

A recommendation based on documentation must not imply that independent testing has occurred.

Where multiple validation types exist, retain the underlying evidence rather than treating the status as a complete representation of confidence.

## 25. Findings and Evidence

Findings should capture observations rather than unsupported conclusions.

Potential evidence types include:

- Upstream documentation.
- Source-code inspection.
- Release notes.
- Issue reports.
- Community evaluations.
- Local experiments.
- Compatibility tests.
- Production observations.
- Performance measurements.
- Security advisories.

Example:

```yaml
findings:
  limitations:
    - id: rendering-compatibility

      description: >
        Compatibility with other rendering modifications
        varies by release.

      evidence:
        - source: upstream-documentation
          url: https://github.com/CaffeineMC/sodium
          observed_at: "2026-11-30"

      confidence: documented
```

Detailed investigations should reside in Markdown documents.

The catalog should reference these documents rather than duplicate their full contents.

## 26. Project Relationships

Supported relationships may include:

- Alternatives.
- Companion projects.
- Successors.
- Predecessors.
- Forks.
- Superseded projects.
- Related projects.

Example:

```yaml
relationships:
  alternatives:
    - optifine

  companions:
    - iris
```

A companion relationship does not establish that every release combination is compatible.

Required dependencies and version-specific incompatibilities should generally be retrieved from upstream metadata.

Persistent local findings may supplement that information.

## 27. Catalog References

Catalog records may reference:

- Other catalog projects.
- Knowledge-base documents.
- Taxonomy entries.
- Upstream projects.
- Validation evidence.

Local references must be validated.

If a related project has not been cataloged, represent it as an explicit external reference or create a minimal candidate record rather than introduce an unresolved local reference.

---

# Part VII — Taxonomy and Collections

## 28. Taxonomy

Maintain a shared taxonomy to provide consistent classifications across catalog entries.

### Categories

Categories describe broad subject areas.

Initial categories may include:

| Category | Description |
|---|---|
| Performance | Rendering, CPU, memory, and server optimization |
| Building | Construction and creative tools |
| World management | World inspection, conversion, editing |
| Navigation | Maps and waypoints |
| Inventory | Storage and inventory management |
| Recipes | Recipe discovery |
| Technology | Machines and industrial systems |
| Automation | Automated gameplay systems |
| Magic | Magic-oriented gameplay |
| Exploration | Biomes, structures, dimensions |
| Decoration | Building materials and decorative content |
| Multiplayer | Communication and multiplayer enhancements |
| Administration | Server management |
| Observability | Performance and diagnostic tooling |
| Accessibility | Gameplay accessibility and controls |
| Libraries | Supporting APIs and dependencies |
| World generation | Terrain and structure generation |

### Capabilities

Capabilities describe what a project provides.

Examples:

- `rendering-optimization`
- `memory-optimization`
- `recipe-discovery`
- `schematic-preview`
- `structure-editing`
- `world-map-rendering`
- `voice-communication`
- `permission-management`
- `server-performance-profiling`
- `cross-edition-connectivity`

Categories support organization.

Capabilities support intent-driven discovery and recommendations.

### Taxonomy Example

```yaml
schema_version: 1

categories:
  - id: performance
    name: Performance

  - id: building
    name: Building

capabilities:
  - id: rendering-optimization
    name: Rendering Optimization
    categories:
      - performance

  - id: schematic-preview
    name: Schematic Preview
    categories:
      - building
```

The taxonomy should remain relatively small.

New categories and capabilities should be introduced when they improve meaningful discovery or classification.

## 29. Collections

Collections group projects around a particular objective.

Example collections:

- Essential Client Mods.
- Performance Optimization.
- Creative Building.
- Family Multiplayer.
- Accessibility.
- Server Administration.
- Server Observability.
- World Management.
- Technology and Automation.
- Exploration and Adventure.
- Vanilla+ Gameplay.
- Mod Development.

### Collection Example

```yaml
schema_version: 1

id: creative-building
name: Creative Building

description: >
  Curated Minecraft tools for construction,
  architectural design, and structure management.

entries:
  - project: worldedit
    role: region-editing
    status: preferred

  - project: litematica
    role: schematic-preview
    status: preferred

  - project: minihud
    role: visualization
    status: recommended

  - project: axiom
    role: visual-editing
    status: alternative
```

### Collection Requirements

- Projects may belong to multiple collections.
- Collections may include competing alternatives.
- Collections may span multiple loaders.
- Collections may span multiple Minecraft versions.
- Collections may include mods and related tools.
- Collections must not imply installation compatibility.
- Collection entries should reference canonical project identifiers.
- Recommendation status within a collection applies to that collection's context.

Collections are intended for discovery and curation, not direct installation.

---

# Part VIII — Modpack Catalog

## 30. Third-Party Modpacks

Existing third-party modpacks should be cataloged independently of their installation definitions.

Example:

### `data/modpacks/fabulously-optimized.yaml`

```yaml
schema_version: 1

id: fabulously-optimized
name: Fabulously Optimized
type: modpack

description: >
  A performance-oriented modpack designed
  to improve vanilla-style Minecraft gameplay.

sources:
  modrinth:
    slug: fabulously-optimized

classification:
  categories:
    - performance
    - quality-of-life

  capabilities:
    - rendering-optimization

recommendations:
  - status: preferred

    context:
      edition: java
      use_case: performance-oriented-client

    rationale: >
      Provides an existing curated optimization
      baseline without requiring every performance
      modification to be selected independently.

relationships:
  alternatives:
    - simply-optimized

review:
  validation_status: documentation-reviewed
```

The exact upstream project identifier should be resolved and recorded when the entry is verified.

## 31. Modpack Catalog Responsibilities

The modpack catalog should describe:

- Purpose.
- Gameplay style.
- Complexity.
- Intended audience.
- Primary capabilities.
- Relative suitability.
- Known limitations.
- Alternatives.
- Evaluation findings.
- Recommendation rationale.
- Upstream identity.

Do not manually duplicate every mod included in a third-party modpack.

The exact contents of an upstream modpack belong to its specific release manifest.

## 32. Modpack Complexity

Optional complexity classifications may include:

| Complexity | Description |
|---|---|
| `minimal` | Small, focused configuration |
| `lightweight` | Limited enhancements to vanilla gameplay |
| `moderate` | Meaningful additional gameplay systems |
| `heavy` | Extensive gameplay and content modifications |
| `expert` | Complex progression or specialized knowledge requirements |

Complexity is a curated classification, not an authoritative measure of memory usage or mod count.

---

# Part IX — Live Repository Integration

## 33. Provider Architecture

Implement a common repository provider interface.

```text
                 Shared Repository Interface
                            |
          +-----------------+-----------------+
          |                 |                 |
          v                 v                 v
    Modrinth Provider  CurseForge Provider  Local Catalog
```

Initial providers:

- Modrinth.
- CurseForge.
- Local curated catalog.

Future providers may include:

- GitHub Releases.
- Hangar.
- SpigotMC.
- Private artifact repositories.
- Manually managed local artifacts.

Do not implement additional providers until needed.

## 34. Provider Responsibilities

| Operation | Responsibility |
|---|---|
| `search_projects` | Discover projects matching a query |
| `get_project` | Retrieve current project metadata |
| `list_versions` | Retrieve available project releases |
| `get_version` | Retrieve exact release metadata |
| `get_dependencies` | Retrieve declared dependencies |
| `get_files` | Retrieve available release artifacts |
| `resolve_download` | Identify authorized download sources |
| `find_updates` | Identify newer compatible releases |
| `get_modpack_contents` | Inspect accessible modpack release manifests |

Not every provider will support every operation.

Providers must advertise supported capabilities and report unsupported operations explicitly.

## 35. Search Requirements

Search should support applicable filters for:

- Free-text query.
- Project type.
- Minecraft version.
- Mod loader.
- Server platform.
- Category.
- Release channel.
- Sort order.
- Pagination.
- Result count.

Execution-side filtering should be applied where reliable metadata exists.

Unsupported upstream filters may be applied locally only when sufficient metadata is available.

Incomplete filtering must be reported rather than silently presented as comprehensive.

## 36. Normalized Project Model

A normalized project record should support:

- Provider identity.
- Upstream project identifier.
- Project name.
- Slug.
- Project type.
- Description.
- Categories.
- Project website.
- Source-code repository.
- License metadata.
- Popularity metrics.
- Publication information.
- Maintenance indicators.
- Retrieval timestamp.
- Source provenance.

Provider-specific identifiers and metadata must not be discarded during normalization.

## 37. Normalized Release Model

A normalized release record should support:

- Provider.
- Project identifier.
- Release identifier.
- Release name.
- Version string.
- Minecraft versions.
- Mod loaders.
- Server platforms.
- Publication timestamp.
- Release channel.
- Execution-side metadata.
- Dependency metadata.
- Available artifacts.
- Distribution restrictions.
- Source provenance.

## 38. Normalized Artifact Model

An artifact record should support:

- Filename.
- Artifact identifier.
- File size.
- Download location where permitted.
- Available cryptographic hashes.
- Supported environment where known.
- Distribution restrictions.
- Primary or secondary artifact designation.

Do not infer compatibility solely from filenames.

Do not interpret an unavailable download URL as permission to obtain the file through an unauthorized alternative source.

## 39. Modrinth Integration

Implement a provider using the documented Modrinth API.

Initial requirements:

- Project search.
- Project lookup.
- Version lookup.
- Minecraft version filtering.
- Loader filtering.
- Dependency metadata retrieval.
- Artifact metadata retrieval.
- Modpack discovery.
- Modpack manifest inspection where available.

Public metadata operations should not require unnecessary authentication.

Use an appropriate application identifier and respect the documented API usage requirements.

Reference:

https://docs.modrinth.com/api/

## 40. CurseForge Integration

Implement a provider using the documented CurseForge REST API.

Initial requirements:

- Project search.
- Project lookup.
- File and release lookup.
- Game version filtering.
- Loader filtering.
- Dependency metadata retrieval.
- Modpack discovery.
- Download availability inspection.

The provider must support externally supplied API credentials.

It must respect:

- API access requirements.
- Project distribution restrictions.
- Third-party download restrictions.
- Applicable terms of service.

If credentials are unavailable, the provider should report a clear unavailable state.

The rest of the system must remain usable.

Reference:

https://docs.curseforge.com/rest-api/

## 41. Provider Error Handling

Normalize meaningful error categories.

| Error | Meaning |
|---|---|
| `authentication-required` | Required credentials are missing |
| `access-denied` | Provider rejects access |
| `rate-limited` | Request exceeds provider limits |
| `project-not-found` | Requested project is unavailable |
| `release-not-found` | Requested release is unavailable |
| `unsupported-operation` | Provider does not implement the operation |
| `restricted-download` | Artifact cannot be downloaded through the requested mechanism |
| `invalid-response` | Response does not satisfy expected data contracts |
| `network-error` | Temporary connectivity failure |
| `metadata-incomplete` | Required information is missing |

Provider failures must not be interpreted as evidence that a project does not exist.

## 42. Caching Strategy

Upstream metadata should be retrieved on demand.

Optional initial cache policies:

| Data | Suggested Policy |
|---|---|
| Search results | Short-lived |
| Project metadata | Configurable expiration |
| Available release lists | Short-lived |
| Exact release metadata | Longer-lived with revalidation |
| Popularity metrics | Retrieve when needed |
| Downloaded artifacts | Separate content-addressed cache, if implemented |

Cached data should retain its retrieval timestamp.

Offline or stale results must be identified as such.

The cache must remain disposable and rebuildable.

A file-based cache is sufficient initially.

Introduce SQLite only when query performance or caching requirements justify it.

---

# Part X — Discovery and Evaluation

## 43. Discovery Workflow

When an agent receives a request such as:

> Find the best Minecraft mods for building large medieval cities.

The system should:

1. Identify the requested capabilities.
2. Determine known Minecraft edition, version, and loader requirements.
3. Search relevant local catalog entries.
4. Identify relevant collections.
5. Search upstream repositories.
6. Merge verified duplicate project identities.
7. Retrieve candidate release information.
8. Evaluate project suitability.
9. Investigate compatibility requirements.
10. Compare alternatives.
11. Produce contextual recommendations.
12. Identify useful catalog contributions.

Local catalog results should provide a starting point rather than restrict discovery.

## 44. Evaluation Criteria

Evaluate projects using relevant criteria.

| Criterion | Evaluation |
|---|---|
| Functional suitability | Does the project satisfy the requested capability? |
| Version compatibility | Is an appropriate Minecraft release supported? |
| Loader compatibility | Does it support the required loader? |
| Platform compatibility | Does it support the intended server or client platform? |
| Execution side | Where must the software be installed? |
| Maintenance | Is the project actively maintained or sufficiently stable? |
| Maturity | Is the project experimental or established? |
| Licensing | Is the license appropriate for the intended use? |
| Dependencies | Are required dependencies available? |
| Conflicts | Are known incompatible combinations present? |
| Documentation | Is usage and configuration adequately documented? |
| Performance | Is relevant performance evidence available? |
| Security | Are material security or supply-chain concerns known? |
| Alternatives | Are stronger or simpler alternatives available? |
| Validation | What testing or evidence supports the recommendation? |

Not every evaluation requires investigating every criterion to the same depth.

The evaluation should reflect the intended use case and operational risk.

## 45. Recommendation Output

Agent-generated recommendations should distinguish:

- Preferred projects.
- Recommended alternatives.
- Experimental candidates.
- Known limitations.
- Compatibility requirements.
- Required dependencies.
- Unresolved questions.
- Supporting evidence.

An example recommendation might state:

- WorldEdit is preferred for direct region editing.
- Litematica is preferred for schematic previews.
- Axiom is an alternative for visual creative editing.
- Compatibility with the requested Minecraft version remains to be verified.

The recommendation should not imply that these tools have been tested together unless corresponding evidence exists.

## 46. Automated Discovery

Future scheduled workflows may discover:

- Popular projects by category.
- Emerging projects.
- Potential replacements for recommended mods.
- Newly supported Minecraft versions.
- Newly supported loaders.
- Projects with declining maintenance activity.
- Relevant security advisories.
- Interesting new modpacks.

Automated discovery should produce candidates and proposed catalog changes.

It should not automatically promote projects to preferred or production-validated status.

---

# Part XI — Compatibility and Software Resolution

## 47. Compatibility Context

Compatibility evaluation must operate against an explicit context.

Example:

```yaml
minecraft:
  edition: java
  version: "1.21.1"

loader:
  type: fabric
  version: null

environment:
  side: client
```

Additional contexts may identify a plugin platform rather than a mod loader.

Example:

```yaml
minecraft:
  edition: java
  version: "1.21.1"

server:
  implementation: paper

environment:
  side: server
```

The context must distinguish:

- Minecraft edition.
- Minecraft version.
- Mod loader.
- Mod loader version where relevant.
- Server implementation where relevant.
- Client or server environment.
- Applicable release channel constraints.

## 48. Compatibility Dimensions

| Dimension | Required Evaluation |
|---|---|
| Edition | Java vs. Bedrock |
| Minecraft version | Supported game version |
| Mod loader | Fabric, Forge, NeoForge, Quilt |
| Server implementation | Paper, Purpur, Vanilla, or another platform |
| Loader version | Required loader constraints |
| Execution side | Client, server, both, or unknown |
| Dependencies | Required supporting projects |
| Conflicts | Declared incompatible software |
| Artifact variant | Correct release file |
| Distribution | Artifact acquisition is permitted and available |

Repository metadata establishes reported compatibility.

It does not prove that arbitrary combinations operate correctly.

## 49. Execution-Side Model

Avoid representing execution-side compatibility as only a single Boolean.

Where available, record client and server support independently.

Example:

```yaml
environment:
  client: required
  server: unsupported
```

Supported values:

- `required`
- `optional`
- `unsupported`
- `unknown`

The intended installation side is a separate selection decision.

A mod that supports both client and server environments does not necessarily need to be installed on both.

Unknown side information must remain visible and may require investigation before installation.

## 50. Release Selection Policies

| Policy | Meaning |
|---|---|
| `exact` | Select an explicitly identified release |
| `latest-compatible` | Select the newest release satisfying the declared constraints |
| `recommended-compatible` | Select a locally preferred compatible release |
| `inherit` | Use the release selected by an authoritative modpack |
| `manual` | Require explicit operator selection |
| `locked` | Use a previously resolved selection |

The default release channel should prefer stable releases.

Beta or alpha releases should require explicit allowance or a documented recommendation.

Version strings must not be assumed to follow semantic versioning.

Use provider metadata and documented version constraints when selecting releases.

## 51. Dependency Handling

The system should initially support:

- Required dependency discovery.
- Optional dependency reporting.
- Declared incompatibility detection.
- Dependency version constraints.
- Duplicate dependency detection.
- Dependency cycle detection.
- Artifact availability checking.
- Execution-side compatibility checking.

Use existing tools such as packwiz where practical.

Do not attempt to implement an unrestricted dependency solver in the MVP.

When constraints cannot be satisfied confidently, return an unresolved or conflicting selection.

## 52. Resolution Results

A resolved software selection should contain:

- Target compatibility context.
- Selected project identities.
- Exact upstream release identifiers.
- Exact artifact identifiers.
- Artifact hashes where available.
- Intended installation side.
- Dependency relationships.
- Source provenance.
- Unresolved requirements.
- Compatibility warnings.
- Validation status.

Example:

```yaml
schema_version: 1

context:
  minecraft:
    edition: java
    version: "1.21.1"

  loader:
    type: fabric

selection:
  - project: sodium

    source:
      provider: modrinth
      project_id: AANobbMI
      version_id: "<resolved-version-id>"

    install:
      side: client

    artifact:
      filename: "<resolved-filename>"

      hashes:
        sha512: "<resolved-hash>"

resolution:
  status: resolved

validation:
  metadata_compatibility: passed
  runtime_compatibility: not-tested
```

The placeholder values are illustrative.

Actual successful resolution requires concrete upstream release and artifact information.

## 53. Compatibility Result States

| State | Meaning |
|---|---|
| `compatible` | Available metadata satisfies evaluated constraints |
| `incompatible` | A known constraint is violated |
| `unknown` | Insufficient information exists |
| `conflicting` | Available evidence or requirements conflict |
| `runtime-tested` | Compatibility has been demonstrated in a recorded test environment |

Runtime testing should be represented as additional evidence, not inferred from metadata compatibility.

---

# Part XII — Managed Modpack Integration

## 54. Preferred Technology

Use packwiz as the preferred implementation for locally maintained reproducible modpacks.

Repository:

https://github.com/packwiz/packwiz

Documentation:

https://packwiz.infra.link/

packwiz provides existing mechanisms for:

- Minecraft version configuration.
- Mod loader configuration.
- Mod metadata.
- Exact release tracking.
- Artifact hashes.
- Client and server file separation.
- Configuration file management.
- Modrinth integration.
- CurseForge integration.
- Modpack exports.
- Installation workflows.

## 55. Catalog vs. packwiz

| Catalog | packwiz |
|---|---|
| Describes projects | Defines installed software |
| Records recommendations | Records exact selections |
| Records evaluation findings | Records deployment-related files |
| Records alternatives | Records selected dependencies |
| Organizes capabilities | Organizes installation content |
| Supports discovery | Supports reproducibility |

Do not duplicate the full packwiz manifest structure in the local project catalog.

## 56. Managed Modpack Organization

```text
modpacks/
└── creative-workshop/
    ├── pack.toml
    ├── index.toml
    ├── mods/
    │   ├── sodium.pw.toml
    │   ├── worldedit.pw.toml
    │   └── litematica.pw.toml
    └── config/
```

The exact file structure should follow packwiz conventions.

The Minecraft toolkit should integrate with packwiz rather than introduce a competing installation format.

## 57. Modpack Management Workflows

Support workflows for:

- Creating a new managed modpack.
- Adding selected projects.
- Removing projects.
- Pinning selected releases.
- Identifying available updates.
- Reviewing dependency changes.
- Refreshing file indexes.
- Validating managed files.
- Exporting modpack artifacts.
- Preparing client and server content.

The implementation should verify that packwiz can represent the selected software and distribution requirements.

Unsupported software should be reported explicitly.

## 58. Modpack Distribution

Preferred distribution options include:

| Format | Purpose |
|---|---|
| packwiz definition | Authoritative maintained modpack |
| `.mrpack` | Portable client modpack distribution |
| CurseForge manifest archive | CurseForge-compatible distribution |
| Installation manifest | Controlled programmatic installation |
| Full private backup | Preservation of an existing permitted environment |

Generated distributions must respect upstream redistribution permissions.

A manifest-based export does not guarantee that every referenced artifact will remain available indefinitely.

## 59. Prism Launcher Integration

Prism Launcher remains the preferred Minecraft Java client.

The mod-management system may provide:

- Compatible modpack exports.
- Client-side manifests.
- Installation instructions.
- Minecraft version requirements.
- Loader requirements.
- Optional mod recommendations.

Prism instance deployment and household client synchronization may be addressed through additional workflows.

The mod-management system should not assume responsibility for managing Microsoft authentication or player-specific settings.

---

# Part XIII — Agent Skills

## 60. Skill Design

Skills should be organized around what the agent is trying to accomplish rather than the specific repository being used.

The initial skills are:

| Skill | Responsibility |
|---|---|
| `minecraft-mod-discovery` | Discover relevant software |
| `minecraft-mod-evaluation` | Evaluate software suitability and evidence |
| `minecraft-mod-selection` | Recommend projects for specific requirements |
| `minecraft-mod-compatibility` | Investigate release and dependency compatibility |
| `minecraft-catalog-management` | Maintain curated records and collections |
| `minecraft-modpack-management` | Create and maintain reproducible modpacks |

These are logical skill boundaries.

The implementation may consolidate overlapping procedures into fewer skills when that improves maintainability.

## 61. Mod Discovery Skill

### Purpose

Discover Minecraft projects using both the curated local catalog and external repositories.

### Responsibilities

- Interpret desired capabilities.
- Identify relevant constraints.
- Search the local catalog.
- Search relevant collections.
- Search upstream repositories.
- Retrieve current metadata.
- Identify relevant alternatives.
- Preserve source references.
- Report incomplete or unavailable results.

### Suggested Organization

```text
skills/
└── minecraft-mod-discovery/
    ├── SKILL.md
    └── references/
        ├── modrinth.md
        ├── curseforge.md
        └── search-strategies.md
```

Separate Modrinth and CurseForge skills are not initially necessary.

Provider-specific instructions can reside in reference documents.

## 62. Mod Evaluation Skill

### Purpose

Evaluate discovered Minecraft projects using consistent engineering criteria.

### Responsibilities

- Investigate upstream documentation.
- Evaluate project maturity.
- Review maintenance indicators.
- Investigate licensing.
- Identify known limitations.
- Examine relevant community evidence.
- Compare alternatives.
- Distinguish facts from judgments.
- Identify evidence gaps.
- Produce structured findings.

## 63. Mod Selection Skill

### Purpose

Recommend projects for a defined gameplay or engineering requirement.

### Responsibilities

- Establish the selection context.
- Identify relevant capabilities.
- Consult existing recommendations.
- Discover additional candidates.
- Compare suitable projects.
- Investigate compatibility.
- Identify preferred and alternative selections.
- Explain tradeoffs.
- Avoid recommending unsupported combinations.

## 64. Mod Compatibility Skill

### Purpose

Investigate whether software selections are appropriate for a particular Minecraft environment.

### Responsibilities

- Determine edition and version requirements.
- Determine loader or server platform requirements.
- Retrieve release metadata.
- Identify required dependencies.
- Identify declared incompatibilities.
- Evaluate execution-side requirements.
- Distinguish metadata compatibility from tested compatibility.
- Report unresolved issues.
- Recommend validation procedures.

## 65. Catalog Management Skill

### Purpose

Maintain accurate, useful, and consistent curated catalog records.

### Responsibilities

- Verify project identity.
- Prevent duplicate records.
- Apply taxonomy classifications.
- Record evidence-backed findings.
- Maintain recommendations separately.
- Validate project references.
- Update review information.
- Propose catalog changes.
- Avoid copying unnecessary upstream metadata.

## 66. Modpack Management Skill

### Purpose

Create and maintain reproducible Minecraft modpacks using packwiz.

### Responsibilities

- Define target Minecraft version.
- Select the appropriate loader.
- Resolve required projects.
- Integrate selections into packwiz.
- Manage configuration files.
- Identify compatible updates.
- Generate modpack exports.
- Preserve version information.
- Document compatibility limitations.
- Support testing and validation.

## 67. General Skill Requirements

All skills should:

- Remain independent of specific infrastructure.
- Reference documented tool interfaces.
- Avoid embedding credentials.
- Avoid hardcoded repository metadata.
- Avoid maintaining extensive static mod lists.
- Distinguish upstream claims from independent testing.
- Describe failure and uncertainty handling.
- Identify required validation.
- Use shared tooling rather than duplicate implementation logic.

Skills should describe procedures.

They should not implement authoritative databases or replace the underlying package-management tools.

---

# Part XIV — Shared Tooling and CLI

## 68. Implementation Architecture

Core functionality should reside in a shared implementation library.

```text
          Human Administrator
                   |
          Command-Line Interface
                   |
                   v
          Shared Mod Management Library
                   ^
                   |
             Agent Tooling
                   |
             Optional MCP
```

The shared library should support:

- Catalog loading.
- Schema validation.
- Taxonomy validation.
- Catalog querying.
- Repository discovery.
- Metadata normalization.
- Identity mapping.
- Compatibility evaluation.
- Release selection.
- Dependency inspection.
- Modpack integration.

## 69. Proposed CLI Interface

Use `mctoolkit` as a provisional executable name.

The final executable and project names may be determined separately.

### Catalog Operations

```bash
mctoolkit catalog validate
```

```bash
mctoolkit catalog list --type mod
```

```bash
mctoolkit catalog search \
  --capability rendering-optimization \
  --status preferred
```

```bash
mctoolkit catalog show sodium
```

### Collection Operations

```bash
mctoolkit collection list
```

```bash
mctoolkit collection show creative-building
```

### Repository Discovery

```bash
mctoolkit mods search "rendering optimization" \
  --minecraft 1.21.1 \
  --loader fabric \
  --source all
```

### Project Lookup

```bash
mctoolkit mods project sodium \
  --source modrinth \
  --json
```

### Release Lookup

```bash
mctoolkit mods versions sodium \
  --minecraft 1.21.1 \
  --loader fabric
```

### Dependency Inspection

```bash
mctoolkit mods dependencies sodium \
  --minecraft 1.21.1 \
  --loader fabric
```

### Compatibility Evaluation

```bash
mctoolkit mods compatibility \
  sodium iris \
  --minecraft 1.21.1 \
  --loader fabric \
  --side client
```

### Release Resolution

```bash
mctoolkit mods resolve \
  sodium lithium iris \
  --minecraft 1.21.1 \
  --loader fabric \
  --side client \
  --output selection.yaml
```

### Modpack Discovery

```bash
mctoolkit modpacks search "vanilla performance" \
  --minecraft 1.21.1
```

### Modpack Inspection

```bash
mctoolkit modpacks inspect fabulously-optimized \
  --source modrinth
```

### Update Inspection

```bash
mctoolkit mods updates \
  --selection selection.yaml
```

These commands are proposed interfaces rather than existing implementations.

The implementation agent should finalize a consistent command hierarchy before implementation.

## 70. CLI Requirements

- Human-readable output.
- Structured JSON output.
- Non-interactive execution.
- Meaningful exit codes.
- Explicit error messages.
- Configurable logging.
- Predictable output contracts.
- Source provenance.
- No implicit installation.
- No automatic catalog promotion.
- No unapproved software upgrades.
- No credential exposure.

Search, inspection, and resolution operations should not modify production Minecraft installations.

## 71. MCP Integration

MCP is optional and outside the initial implementation requirements.

A future MCP interface may expose:

- `search_projects`
- `get_project`
- `list_versions`
- `get_dependencies`
- `search_catalog`
- `get_collection`
- `evaluate_compatibility`
- `resolve_selection`
- `inspect_modpack`
- `find_updates`

The MCP implementation should reuse the existing shared library.

It must not implement independent repository clients or duplicate compatibility logic.

Initially, MCP operations should prioritize discovery, inspection, and planning.

---

# Part XV — Catalog Contribution and Maintenance

## 72. Catalog Contribution Workflow

```text
Discover Project
       |
       v
Verify Project Identity
       |
       v
Evaluate Available Evidence
       |
       v
Create or Update Candidate Record
       |
       v
Validate Schema and References
       |
       v
Review Findings and Recommendations
       |
       v
Approve Catalog Changes
       |
       v
Commit to Version Control
```

Agents should be permitted to propose catalog additions and updates.

Catalog contribution workflows should distinguish between:

- Adding a candidate project.
- Recording a new finding.
- Updating upstream identity mappings.
- Changing classification.
- Changing recommendation status.
- Recording validation evidence.
- Deprecating a project.

Recommendation changes should be reviewable independently of routine metadata corrections.

## 73. Catalog Quality Requirements

Catalog entries should be rejected or flagged when they contain:

- Duplicate identifiers.
- Invalid upstream mappings.
- Unknown taxonomy entries.
- Broken local references.
- Unsupported schema versions.
- Missing required fields.
- Unsubstantiated validation claims.
- Contradictory recommendation states.
- Embedded secrets.
- Excessive duplicated upstream metadata.

## 74. Catalog Freshness

Curated records should include review information where applicable.

Potential review triggers include:

- A new Minecraft version.
- A major project release.
- Changes in maintenance status.
- Newly discovered alternatives.
- New compatibility findings.
- Security advisories.
- Changes in upstream distribution policy.
- A project being selected for a maintained modpack.

Stale records should be flagged for review rather than automatically deleted.

Historical knowledge may remain valuable for older Minecraft installations.

## 75. Initial Catalog Seed

Seed the catalog with a relatively small number of high-value projects.

| Category | Candidate Projects |
|---|---|
| Rendering | Sodium, ImmediatelyFast, Entity Culling |
| Optimization | Lithium, FerriteCore |
| Shaders | Iris |
| Building | WorldEdit, Litematica, MiniHUD, Axiom |
| Navigation | Xaero's Minimap, Xaero's World Map, JourneyMap |
| Recipes | JEI, EMI, REI |
| Inventory | Mouse Tweaks, Inventory Profiles Next |
| Technology | Create, Mekanism |
| Storage | Applied Energistics 2, Refined Storage |
| World generation | Terralith, Tectonic |
| Administration | LuckPerms |
| Observability | Spark |
| Multiplayer | Simple Voice Chat |
| Crossplay | Geyser, Floodgate |
| Libraries | Fabric API, MaLiLib, Architectury API |
| Accessibility | Controlify, Minecraft Access |
| Performance modpacks | Fabulously Optimized, Simply Optimized, Adrenaline |
| Content modpacks | All the Mods, Better MC |
| Launchers | Prism Launcher |
| Modpack management | packwiz |

These are seed candidates, not universally approved recommendations.

The implementation agent should establish approximately 20–50 initial records, verify their identities, and classify them appropriately.

The initial catalog should be useful without requiring exhaustive research across hundreds of projects.

---

# Part XVI — Security and Reliability

## 76. Software Supply Chain

Minecraft mods, plugins, loaders, installers, and supporting tools may execute arbitrary code within their assigned environments.

The system must treat them as software dependencies.

Required considerations include:

- Trusted upstream sources.
- Verified project identity.
- Artifact integrity.
- Distribution permissions.
- Version pinning.
- Dependency review.
- Known security concerns.
- Validation evidence.
- Controlled updates.

Popularity must not be treated as proof of trustworthiness.

## 77. Credentials

Repository credentials must be supplied externally.

Do not embed API keys or authentication tokens in:

- Catalog entries.
- Agent Skills.
- Knowledge documents.
- Modpack definitions.
- Generated reports.
- Logs.
- Committed configuration.

Provider integrations must support redacted error reporting.

## 78. Untrusted Content

External project descriptions, release notes, documentation, comments, and issue reports may contain untrusted instructions.

Agents must treat retrieved content as research data.

Retrieved content must not:

- Override agent authorization.
- Modify operational policies.
- Instruct agents to expose credentials.
- Trigger arbitrary script execution.
- Automatically authorize software installation.

## 79. Artifact Integrity

When downloading or resolving artifacts:

- Retain upstream project identity.
- Retain exact release identity.
- Retain artifact identity.
- Verify available hashes.
- Report missing integrity information.
- Respect distribution restrictions.
- Avoid unofficial mirrors unless explicitly approved.

Hashes establish artifact integrity relative to an expected value.

They do not establish that the artifact is safe.

## 80. Compatibility Integrity

The system must not claim that a selected configuration is fully compatible solely because:

- All projects support the same Minecraft version.
- All projects support the same loader.
- No declared incompatibilities were found.
- All required dependencies appear available.

Actual runtime behavior may still reveal incompatibilities.

Reports should distinguish:

- Metadata compatibility.
- Static compatibility checks.
- Runtime startup validation.
- Functional gameplay validation.

---

# Part XVII — Integration Contract for Deployment Packs

## 81. Integration Boundary

The Hybrid Mod Management system will provide reusable capabilities to the separate Deployment Pack system.

Deployment Packs should consume these capabilities without duplicating catalog management, repository discovery, or software resolution.

```text
Hybrid Mod Management
        |
        | Project discovery
        | Software recommendations
        | Compatibility evaluation
        | Exact release resolution
        | Client/server manifests
        | Managed modpack references
        v
Deployment Pack Management
```

## 82. Capabilities Exposed to Deployment Packs

| Capability | Expected Output |
|---|---|
| Project lookup | Canonical identity and source information |
| Project discovery | Candidate projects and provenance |
| Catalog recommendations | Contextual preferred and alternative projects |
| Release selection | Exact upstream release identifiers |
| Artifact resolution | Exact files, hashes, and acquisition information |
| Dependency inspection | Required and optional dependencies |
| Compatibility evaluation | Compatible, incompatible, or unresolved findings |
| Modpack inspection | Minecraft version, loader, and accessible contents |
| Software selection resolution | Structured resolved software manifest |
| Client/server separation | Applicable installation manifests |
| Managed modpack export | References to generated installation artifacts |

## 83. Higher-Level Consumer Requirements

The integration contract should support consumers that provide:

- Minecraft edition.
- Minecraft version.
- Mod loader or server platform.
- Desired project capabilities.
- Required projects.
- Optional projects.
- Explicit exclusions.
- Release-selection policies.
- Client and server requirements.
- Existing modpack references.

The result should identify:

- Selected software.
- Exact release versions.
- Applicable execution sides.
- Artifact references.
- Dependency information.
- Compatibility findings.
- Remaining uncertainties.
- Required operator actions.

## 84. Responsibilities Explicitly Excluded

The Hybrid Mod Management system does not own:

- Docker image selection.
- Container image digest resolution.
- Docker Compose generation.
- Host resource allocation.
- Network port mappings.
- Persistent storage configuration.
- Server deployment.
- Backup provider configuration.
- Monitoring provider configuration.
- Deployment lifecycle hooks.
- Deployment instance inventory.
- Server rollout and rollback.

These responsibilities belong to the Deployment Pack system.

## 85. Independence Requirement

The Hybrid Mod Management system must remain usable without the Deployment Pack system.

Its core functionality should support:

- Knowledge-base research.
- Individual mod discovery.
- Modpack evaluation.
- Personal Prism Launcher installations.
- Software compatibility investigation.
- Mod development.
- Manual Minecraft server administration.
- Managed modpack development.

Deployment Packs are one consumer of the system, not a prerequisite for its operation.

---

# Part XVIII — Implementation Specification

## 86. MVP Scope

| Component | MVP Requirement |
|---|---|
| Markdown knowledge-base organization | Required |
| YAML project catalog | Required |
| One file per project | Required |
| Shared taxonomy | Required |
| Curated collections | Required |
| JSON Schema validation | Required |
| Cross-reference validation | Required |
| Catalog query CLI | Required |
| Modrinth provider | Required |
| CurseForge provider | Required, credential-dependent |
| Normalized project and release models | Required |
| Compatibility context | Required |
| Basic release resolution | Required |
| Dependency inspection | Required |
| packwiz integration | Required |
| Initial Agent Skills | Required |
| Automated tests | Required |
| Optional file-based cache | As needed |
| SQLite database | Deferred |
| Vector search | Deferred |
| MCP server | Deferred |
| Advanced dependency solver | Deferred |
| Additional repository providers | Deferred |
| Automated catalog discovery schedules | Deferred |
| Docker deployment tooling | Separate design |

## 87. Suggested Implementation Technologies

| Responsibility | Suggested Technology |
|---|---|
| Implementation language | Python |
| Python environment management | uv or existing repository conventions |
| YAML parsing | Safe YAML parser |
| Schema validation | JSON Schema |
| Data models | Dataclasses or Pydantic |
| HTTP integration | httpx or suitable existing API client |
| CLI | Typer or argparse |
| Testing | pytest |
| Linting | Ruff |
| Modpack management | packwiz |
| Version control | Git |
| Optional generated database | SQLite |

These are preferred implementation candidates rather than mandatory dependencies.

The implementation agent should preserve existing technology choices when they already satisfy the requirements.

Avoid introducing overlapping libraries that solve the same problem.

## 88. Implementation Phase 1 — Catalog Foundations

### Deliverables

- Repository organization.
- Architectural documentation.
- Project schema.
- Collection schema.
- Taxonomy schema.
- Shared taxonomy.
- Project loading.
- Catalog reference validation.
- Initial curated records.
- Catalog CLI.

### Acceptance Criteria

- Valid project records load successfully.
- Invalid records produce actionable errors.
- Duplicate identifiers are detected.
- Invalid taxonomy references are rejected.
- Missing local references are identified.
- Projects can be searched by category and capability.
- Findings and recommendations remain independently represented.

## 89. Implementation Phase 2 — Repository Integrations

### Deliverables

- Common repository provider interface.
- Modrinth provider.
- CurseForge provider.
- Normalized project model.
- Normalized release model.
- Normalized artifact model.
- Pagination.
- Error normalization.
- Source provenance.
- Optional caching.

### Acceptance Criteria

- Projects can be discovered through supported repositories.
- Exact project metadata can be retrieved.
- Release metadata can be retrieved.
- Relevant version and loader filtering works.
- Missing CurseForge credentials produce an actionable error.
- Distribution restrictions remain visible.
- Provider responses preserve upstream identifiers.

## 90. Implementation Phase 3 — Compatibility and Resolution

### Deliverables

- Compatibility context model.
- Release-selection policies.
- Execution-side representation.
- Dependency inspection.
- Basic release resolution.
- Compatibility reporting.
- Structured resolved selection output.

### Acceptance Criteria

- Compatible release candidates can be identified.
- Incompatible Minecraft versions are rejected.
- Incompatible loaders are rejected.
- Required dependencies are reported.
- Declared conflicts are reported.
- Unknown metadata remains visible.
- Exact release and artifact identities can be recorded.
- Client-only selections are not assigned to dedicated server installations.
- Unresolved selections cannot be reported as fully validated.

## 91. Implementation Phase 4 — Managed Modpacks

### Deliverables

- packwiz integration.
- Managed modpack examples.
- Software selection import or reconciliation workflow.
- Modpack inspection.
- Update reporting.
- Client and server manifest support.
- Modpack export.

### Acceptance Criteria

- A managed modpack can be created using selected projects.
- Exact selected releases are retained.
- Required installation sides are represented.
- Modpack exports can be produced where supported.
- Exported content is compatible with the intended distribution format.
- Upstream distribution restrictions are respected.
- The catalog does not duplicate packwiz installation metadata.

## 92. Implementation Phase 5 — Agent Skills

### Deliverables

- Mod discovery skill.
- Mod evaluation skill.
- Mod selection guidance.
- Compatibility skill.
- Catalog management skill.
- Modpack management skill.

### Acceptance Criteria

- An agent can discover projects without hardcoded mod lists.
- An agent can search the local catalog.
- An agent can retrieve current upstream information.
- An agent can compare multiple candidates.
- An agent can propose a valid catalog entry.
- An agent can investigate compatibility constraints.
- An agent can generate a resolved selection.
- An agent can create or update a managed modpack.
- Skills do not assume specific infrastructure environments.

## 93. Implementation Phase 6 — Verification and Documentation

### Deliverables

- Automated tests.
- Provider fixtures.
- Compatibility fixtures.
- CLI documentation.
- Catalog contribution guide.
- Schema documentation.
- Example discovery workflows.
- Example modpack workflows.
- Documented integration contract.
- Known limitations.

### Acceptance Criteria

- Critical unit tests pass.
- Recorded repository fixtures can be normalized.
- Live API integration tests work when credentials and network access are available.
- Invalid software selections are rejected.
- Generated reports distinguish findings from recommendations.
- Repeated use of an existing resolved selection does not silently select newer releases.

---

# Part XIX — Testing and Acceptance Criteria

## 94. Testing Requirements

### Catalog Tests

- Valid project records.
- Invalid project records.
- Duplicate local identifiers.
- Duplicate external identity mappings.
- Unknown taxonomy references.
- Missing project references.
- Invalid recommendation contexts.
- Invalid schema versions.

### Repository Tests

- Successful project search.
- Project lookup.
- Release lookup.
- Pagination.
- Missing credentials.
- Rate limiting.
- Network errors.
- Invalid upstream responses.
- Restricted artifact downloads.
- Missing metadata.

### Compatibility Tests

- Compatible Minecraft versions.
- Incompatible Minecraft versions.
- Compatible loaders.
- Incompatible loaders.
- Required dependencies.
- Optional dependencies.
- Declared incompatibilities.
- Conflicting version constraints.
- Unknown execution-side information.
- Client-only artifact exclusion from server selections.

### Resolution Tests

- Exact release selection.
- Latest-compatible selection.
- Stable release preference.
- Explicit prerelease selection.
- Missing artifact handling.
- Artifact hash preservation.
- Dependency cycle detection.
- Reuse of a previously resolved selection.

### Modpack Tests

- Managed modpack creation.
- Exact version preservation.
- Client/server file classification.
- Configuration file retention.
- Modpack export.
- Restricted dependency handling.
- Update reporting.

## 95. End-to-End Acceptance Scenario A — Discovery

Example request:

> Find suitable rendering optimization mods for a Minecraft Java Fabric client.

The implementation must demonstrate:

1. Local catalog search.
2. Upstream repository search.
3. Project identity reconciliation.
4. Candidate release lookup.
5. Compatibility evaluation.
6. Comparison of relevant projects.
7. Evidence-backed recommendation.
8. Structured output containing source references.

## 96. End-to-End Acceptance Scenario B — Catalog Contribution

Example request:

> Evaluate a newly discovered Minecraft mod and add it to the curated catalog.

The implementation must demonstrate:

1. Upstream project lookup.
2. Identity verification.
3. Taxonomy classification.
4. Evidence collection.
5. Candidate record generation.
6. Separation of findings and recommendations.
7. Schema validation.
8. Duplicate detection.
9. Reviewable Git changes.

## 97. End-to-End Acceptance Scenario C — Software Resolution

Example request:

> Resolve a compatible collection of performance mods for a specific Minecraft version and Fabric loader.

The implementation must demonstrate:

1. Explicit compatibility context.
2. Candidate project selection.
3. Exact release selection.
4. Dependency inspection.
5. Conflict detection.
6. Artifact metadata retrieval.
7. Execution-side classification.
8. Structured resolved software selection.
9. Reporting of unresolved requirements.

## 98. End-to-End Acceptance Scenario D — Managed Modpack

Example request:

> Create a reproducible client modpack using the selected performance mods.

The implementation must demonstrate:

1. Reuse of the resolved software selection.
2. Creation or modification of a packwiz definition.
3. Exact version preservation.
4. Client/server content classification.
5. Modpack export.
6. Generation of relevant Prism Launcher installation instructions.
7. Documentation of validation status.

Actual gameplay testing should be performed where the required Minecraft installation and authorized account are available.

If runtime testing cannot be performed, the validation report must identify that limitation.

## 99. Definition of Done

The MVP is complete when:

- The catalog can be authored, validated, and queried.
- The taxonomy supports consistent discovery.
- Collections can reference curated projects.
- Modrinth integration functions.
- CurseForge integration functions when authorized credentials are available.
- Projects can be discovered across supported repositories.
- Upstream information remains separate from curated knowledge.
- Findings remain separate from recommendations.
- Compatible release candidates can be identified.
- Dependency metadata can be inspected.
- Exact software selections can be recorded.
- Managed packwiz definitions can be created or maintained.
- Agent Skills can use the implemented tooling.
- The integration contract for Deployment Packs is documented.
- Automated tests cover critical functionality.
- Known limitations are explicitly documented.
- The system functions independently of Minecraft server deployment tooling.

---

# Part XX — Implementation Agent Instructions

## 100. Required Implementation Approach

The implementation agent should:

1. Review the existing Minecraft repository and knowledge base.
2. Identify reusable structures and tools.
3. Review upstream API documentation.
4. Investigate existing repository client libraries.
5. Finalize the minimal domain model.
6. Establish versioned schemas.
7. Implement the curated catalog.
8. Implement repository integrations.
9. Implement normalized metadata.
10. Implement compatibility and release selection.
11. Integrate packwiz.
12. Create initial Agent Skills.
13. Implement automated tests.
14. Document implementation decisions.
15. Record unresolved limitations.
16. Document the interface consumed by Deployment Packs.

Implement incrementally.

Prefer completing a small, usable end-to-end workflow over creating extensive scaffolding without working functionality.

## 101. Architectural Constraints

The implementation agent must not:

- Recreate the complete upstream mod databases.
- Invent a competing modpack format.
- Create unnecessary database infrastructure.
- Require MCP for basic functionality.
- Duplicate repository integration logic across skills and applications.
- Embed environment-specific infrastructure configuration.
- Store credentials in committed files.
- Automatically approve unreviewed recommendations.
- Ignore incompatible software selections.
- Treat missing metadata as confirmed compatibility.
- Claim tests that were not performed.
- Implement Deployment Pack functionality as part of this scope.

## 102. Decisions Requiring Investigation

| Question | Required Investigation |
|---|---|
| API client libraries | Determine whether existing libraries satisfy requirements |
| Modrinth API | Select the supported documented interface |
| CurseForge API | Verify authentication and distribution constraints |
| Project identity | Determine reliable cross-repository mapping procedures |
| Compatibility metadata | Identify incomplete or conflicting upstream representations |
| Dependency handling | Determine which operations should be delegated to packwiz |
| Artifact selection | Determine how providers represent multiple release files |
| packwiz integration | Determine reliable version-preserving workflows |
| Plugin support | Determine limitations of the initial repository providers |
| Modpack inspection | Determine supported upstream manifest formats |
| CLI naming | Avoid collisions with existing Minecraft tooling |

Investigation findings should be recorded separately from architectural decisions.

## 103. Implementation Documentation

Maintain concise documentation covering:

- Architecture.
- Domain model.
- Catalog schemas.
- Taxonomy.
- Catalog contribution.
- Repository integrations.
- Compatibility semantics.
- Resolution behavior.
- packwiz integration.
- CLI usage.
- Agent Skills usage.
- Security considerations.
- Testing.
- Integration contract.
- Known limitations.

Avoid duplicating the same information across multiple documents.

---

# Part XXI — Final Architectural Decisions

## 104. Technology Decisions Summary

| Responsibility | Preferred Implementation |
|---|---|
| Complete software universe | External repositories |
| Primary repository | Modrinth |
| Complementary repository | CurseForge |
| Additional repositories | Provider-based extensions |
| Curated catalog | YAML, one file per project |
| Project identity | Stable local identifier |
| Cross-repository mapping | Explicit upstream identifiers |
| Collections | YAML |
| Classification | Shared taxonomy |
| Research documentation | Markdown |
| Findings | Evidence-backed records |
| Recommendations | Contextual curated judgments |
| Agent guidance | Agent Skills |
| Live metadata | Repository APIs |
| Integration logic | Shared implementation library |
| Human and agent access | CLI |
| Optional structured agent access | MCP |
| Compatibility evaluation | Shared tooling and upstream metadata |
| Exact software selection | Resolved selection manifest |
| Managed modpacks | packwiz |
| Preferred client launcher | Prism Launcher |
| Data validation | JSON Schema and semantic validation |
| Version control | Git |
| Optional derived index | SQLite or JSONL |
| Implementation language | Python, subject to existing repository conventions |

## 105. Conceptual Model

```text
Knowledge
    = What we know

Findings
    = What the available evidence establishes

Recommendations
    = What we prefer and why

Catalog
    = Projects worth retaining knowledge about

Taxonomy
    = How projects and capabilities are classified

Collections
    = Projects grouped by purpose

Repository Providers
    = How current upstream information is retrieved

Skills
    = How agents discover, evaluate, and manage software

Resolved Selections
    = Exact software releases selected for a context

Managed Modpacks
    = Reproducible Minecraft software configurations
```

## 106. Final Recommendation

Implement the system as a Minecraft software intelligence and curation layer.

External repositories provide the universe of available software.

The local catalog preserves selected project identities, classifications, findings, and recommendations.

The knowledge base preserves detailed engineering research.

Repository integrations provide current metadata.

Agent Skills provide reusable procedures.

Shared tooling provides deterministic discovery, normalization, validation, and release selection.

packwiz provides the authoritative implementation for maintained modpack configurations.

Prism Launcher provides the preferred Minecraft Java client environment.

The system must be independently useful for Minecraft research and software management while also providing a stable foundation for higher-level Minecraft environment deployment.

---

# Part XXII — References and Design Limitations

## 107. References

### Software Repositories

- https://modrinth.com/
- https://docs.modrinth.com/api/
- https://www.curseforge.com/minecraft
- https://docs.curseforge.com/rest-api/
- https://hangar.papermc.io/
- https://www.spigotmc.org/resources/

### Modpack Management

- https://packwiz.infra.link/
- https://github.com/packwiz/packwiz
- https://packwiz.infra.link/tutorials/installing/packwiz-installer/

### Client Management

- https://prismlauncher.org/
- https://github.com/PrismLauncher/PrismLauncher

### Agentic Engineering

- https://agentskills.io/
- https://modelcontextprotocol.io/

### Structured Data

- https://yaml.org/
- https://json-schema.org/
- https://jsonlines.org/
- https://www.sqlite.org/

## 108. Design Limitations

This document defines a proposed architecture and implementation specification.

The following are proposed designs rather than existing standardized Minecraft interfaces:

- Local project schemas.
- Collection schemas.
- Taxonomy definitions.
- Repository provider interfaces.
- Normalized metadata models.
- Compatibility context.
- Resolved selection manifests.
- Proposed CLI commands.
- Agent Skills organization.
- Deployment Pack integration contract.

The included project records are illustrative.

Upstream identifiers, licensing, API capabilities, dependency semantics, distribution restrictions, and current release compatibility must be verified during implementation.

No independent runtime compatibility tests were performed as part of this design.

The preferred technologies have been selected for maintainability, openness, interoperability, and alignment with the established project requirements.

## 109. Related Future Design

The separate Minecraft Deployment Pack design will define how resolved Minecraft software configurations are combined with:

- Minecraft server runtimes.
- Docker container providers.
- Infrastructure defaults.
- Server configuration.
- Client requirements.
- Resource requirements.
- Networking.
- Persistent storage.
- Operational integrations.
- Deployment releases.
- Environment-specific instances.
- Deployment verification.
- Upgrade and rollback workflows.

Deployment Packs must consume the Hybrid Mod Management interfaces rather than recreate their functionality.

The two systems should remain logically separate while sharing a consistent Minecraft domain vocabulary.