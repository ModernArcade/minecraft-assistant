# Minecraft Deployment Packs — Architecture and Implementation Design

**Version:** 0.2  
**Category:** Minecraft / Infrastructure / Agentic Engineering  
**Status:** Proposed  
**Working terminology:** Deployment Pack (name pending; see [roadmap: Open Decisions and Investigations](../roadmap.md#open-decisions-and-investigations))  
**Delivery scope:** [roadmap.md](../roadmap.md) · **Decisions:** [decisions/](../decisions/README.md)

---

## Executive Summary

The Minecraft Deployment Pack system provides a declarative, reusable, and reproducible approach to defining complete Minecraft environments.

A Deployment Pack combines the software required to deliver a particular Minecraft experience with the infrastructure, configuration, and operational requirements necessary to deploy and maintain that experience.

A traditional Minecraft modpack primarily describes modifications and associated game configuration.

A Deployment Pack extends that concept to encompass the entire deployable environment.

A Deployment Pack may include:

- Minecraft edition and version.
- Minecraft server implementation.
- Mod loader and version.
- Individual mods.
- An existing third-party modpack.
- A locally maintained modpack.
- Plugins and datapacks.
- Recommended Docker container.
- Server configuration.
- Mod and plugin configuration.
- World configuration.
- Recommended CPU and memory allocation.
- Network requirements.
- Persistent storage requirements.
- Recommended client launcher.
- Required and optional client modifications.
- Backup requirements.
- Monitoring requirements.
- Security defaults.
- Upgrade and rollback requirements.
- Deployment and validation procedures.

The system should enable an administrator or AI agent to select or design a Deployment Pack, resolve its software requirements, generate deployment artifacts, and produce a complete Minecraft server deployment.

The preferred initial deployment target is Docker Compose using the itzg Minecraft server container ecosystem.

Prism Launcher remains the preferred Minecraft Java client.

Software discovery, cataloging, evaluation, and modpack management are provided by the separate Hybrid Mod Management component ([design/mod-management.md](mod-management.md)).

`minecraft-assistant` owns the Deployment Pack contract: schemas, validation, resolution, rendering, and testing. The packs themselves are bundled reference definitions or live in the user's worlds repository ([architecture: Deployment Pack Sources](system-architecture.md#deployment-pack-sources)). In the MVP a Deployment Pack takes the minimal form `servers/<id>/server.yaml` in the worlds repository ([ADR-0009](../decisions/ADR-0009-worlds-repository-layout.md), draft).

This document describes the full intended capability, including profiles, releases, instances, and hooks. [roadmap.md](../roadmap.md) decides what is built and when.

---

# Background and Findings

## Problem Statement

Deploying a Minecraft server requires coordinating multiple independent decisions.

These decisions include:

- Selecting an appropriate Minecraft version.
- Selecting a server implementation.
- Selecting a compatible mod loader.
- Selecting individual mods or modpacks.
- Resolving dependencies.
- Selecting a Java runtime.
- Selecting a Docker image.
- Configuring server properties.
- Configuring mods and plugins.
- Configuring persistent storage.
- Allocating CPU and memory.
- Exposing network ports.
- Establishing client compatibility.
- Configuring backups.
- Configuring monitoring.
- Establishing upgrade and recovery procedures.

Although existing tools address many of these individual concerns, the complete environment is frequently assembled through manually maintained documentation, shell scripts, Docker Compose files, and configuration directories.

This creates several problems:

- Configuration duplication.
- Inconsistent deployment procedures.
- Undocumented defaults.
- Uncontrolled software upgrades.
- Difficult reproduction of historical environments.
- Limited portability between infrastructure environments.
- Configuration drift.
- Incomplete client/server compatibility.
- Dependence on individual administrator knowledge.
- Difficult automation by AI agents.

A reusable deployment definition can capture these decisions and make the complete environment independently discoverable, configurable, reproducible, and testable.

## Existing Technology Findings

### Existing Technologies

| Technology | Existing Responsibility |
|---|---|
| Modrinth | Mod and modpack discovery and distribution |
| CurseForge | Mod and modpack discovery and distribution |
| packwiz | Version-controlled modpack configuration |
| Prism Launcher | Minecraft client instance management |
| Docker | Container execution |
| Docker Compose | Declarative container configuration |
| itzg/docker-minecraft-server | Containerized Minecraft Java server |
| itzg/docker-minecraft-bedrock-server | Containerized Bedrock dedicated server |
| Paper | Java server implementation |
| Fabric | Minecraft mod-loading ecosystem |
| Forge | Minecraft mod-loading ecosystem |
| NeoForge | Minecraft mod-loading ecosystem |
| Geyser | Java and Bedrock crossplay |
| Floodgate | Bedrock authentication integration |
| Chunky | Terrain pre-generation and trimming |
| Spark | Minecraft performance profiling |
| Git | Version-controlled configuration |
| JSON Schema | Structured data validation |

These technologies already implement much of the underlying functionality required to operate Minecraft environments.

The proposed Deployment Pack system should integrate these technologies rather than replace them.

### Existing Modpack Limitations

Traditional modpacks may contain:

- Minecraft version requirements.
- Mod loader requirements.
- Mods.
- Dependencies.
- Configuration files.
- Resource packs.
- Datapacks.
- Client-side and server-side content.

However, a modpack does not necessarily define:

- Docker container selection.
- Host resource allocation.
- Persistent storage requirements.
- Network configuration.
- Backup requirements.
- Monitoring integrations.
- Security requirements.
- Environment-specific deployment settings.
- Infrastructure lifecycle procedures.
- Deployment validation requirements.

These concerns extend beyond conventional modpack management.

### Existing Container Limitations

Minecraft container images can provide substantial deployment automation.

However, container configuration alone does not necessarily capture:

- Why a particular Minecraft environment was selected.
- Which gameplay requirements it satisfies.
- Why particular mods or plugins are included.
- Which client modifications are required.
- Which alternatives were considered.
- Whether the complete combination has been validated.
- How the environment should be maintained over time.

Container configuration describes execution.

A Deployment Pack describes the environment being executed and the requirements surrounding it.

### Reproducibility Findings

Minecraft reproducibility requires more than pinning the Docker image.

A container may install additional software during startup, including:

- Minecraft server binaries.
- Server implementation builds.
- Mod loaders.
- Mods.
- Plugins.
- Modpacks.
- Supporting libraries.

Consequently, an immutable container image does not automatically guarantee an immutable Minecraft installation.

Reproducibility requires identifying the complete runtime and software selection, together with relevant configuration inputs.

## Identified Capability Gap

The reviewed technologies provide individual capabilities but do not independently establish a unified definition covering:

- Gameplay requirements.
- Software selection.
- Infrastructure configuration.
- Runtime configuration.
- Client compatibility.
- Operational requirements.
- Version resolution.
- Deployment artifact generation.
- Validation.
- Release management.
- Instance management.

The proposed Deployment Pack system addresses this integration gap.

This finding does not establish that no comparable third-party implementation exists.

---

# Design Objectives

## Goals

### Environment Definition

- Define complete Minecraft environments declaratively.
- Capture reusable deployment defaults.
- Support vanilla, modded, plugin-based, and crossplay servers.
- Support existing and custom modpacks.
- Capture client requirements alongside server requirements.

### Reproducibility

- Resolve exact Minecraft versions.
- Resolve exact server implementation versions.
- Resolve exact mod loader versions.
- Preserve exact software selections.
- Pin container image identities.
- Preserve configuration inputs.
- Generate repeatable deployment artifacts.

### Portability

- Support multiple deployment environments.
- Avoid environment-specific assumptions.
- Separate reusable definitions from instance-specific configuration.
- Support provider-independent operational requirements.

### Operational Management

- Generate Docker Compose deployments.
- Support resource and network configuration.
- Establish backup requirements.
- Establish monitoring requirements.
- Support upgrades and rollback.
- Maintain deployment validation evidence.

### Agentic Engineering

- Enable agents to discover appropriate Deployment Packs.
- Enable agents to design new Deployment Packs.
- Enable agents to evaluate compatibility.
- Enable agents to resolve and render deployments.
- Enable agents to investigate failures.
- Enable agents to maintain packs over time.

## Non-Goals

The Deployment Pack system will not initially attempt to:

- Mirror upstream Minecraft software repositories.
- Implement its own mod catalog.
- Implement independent Modrinth or CurseForge integrations.
- Replace packwiz.
- Implement a new Minecraft server runtime.
- Implement a new Minecraft launcher.
- Implement a general-purpose container orchestration platform.
- Replace Docker Compose.
- Replace existing backup platforms.
- Replace existing monitoring platforms.
- Implement a comprehensive infrastructure provisioning platform.
- Require Kubernetes.
- Require a database server.
- Require an MCP server.
- Automatically deploy to production infrastructure without authorization.
- Automatically upgrade production worlds without validation.
- Know about, detect, or write into any particular consumer's deployment repository, host, scheduler, or control panel ([ADR-0003](../decisions/ADR-0003-consumer-independence.md)).

Software discovery and management remain the responsibility of the Hybrid Mod Management system ([design/mod-management.md](mod-management.md)).

---

# Architectural Principles

## Core Principles

### Complete Environment Definition

A Deployment Pack must describe more than a collection of mods.

It should capture all relevant requirements for delivering a particular Minecraft experience.

### Separation of Responsibilities

Deployment Pack management consumes software-management capabilities provided by the Hybrid Mod Management system.

It must not duplicate:

- Repository clients.
- Project catalogs.
- Project identity mappings.
- Mod recommendation logic.
- Dependency resolution.
- Modpack management.

### Declarative Configuration

Deployment Packs describe desired environments.

Implementation-specific deployment artifacts are generated from those descriptions.

### Separate Intent from Resolution

A Deployment Pack may express software-selection policies.

A resolved Deployment Pack must identify exact selected software and runtime versions.

### Separate Definition from Instance

A reusable Deployment Pack must remain independent of particular:

- Hosts.
- IP addresses.
- Filesystem paths.
- Credentials.
- World data.
- Player data.
- Infrastructure providers.

### Prefer Existing Implementations

Use established Minecraft, modpack, container, and infrastructure tooling.

Custom code should primarily provide integration, normalization, validation, configuration composition, and orchestration.

### Portable by Default

Deployment Packs should be reusable by other administrators without requiring access to the original environment.

### Explicit Compatibility

Unsupported or unresolved combinations must be reported.

The system must not silently discard required mods, configuration, or infrastructure capabilities.

### Immutable Releases

An approved Deployment Pack release must not silently change.

Updates require a new release or an explicitly identified revision.

Separate releases are a later extension; [roadmap: Later extensions](../roadmap.md#later-extensions) decides when they are built.

### Safe Operations

See [architecture: Operational Authorization Operational Authorization](system-architecture.md#operational-authorization).

### Progressive Complexity

See [architecture: Progressive Complexity Progressive Complexity](system-architecture.md#progressive-complexity). For this component: start with a small number of working packs and providers.

---

# Domain Model

## Deployment Pack Definition

A Deployment Pack is a declarative specification describing a complete Minecraft environment.

It is reusable, version-controlled, and independent of any particular installation.

A Deployment Pack may reference:

- Curated software projects.
- Existing upstream modpacks.
- Managed modpacks.
- Server profiles.
- Client profiles.
- Operational profiles.
- Container providers.
- Configuration templates.
- Validation requirements.

The Deployment Pack is the authoritative definition of the intended environment.

In its first form, a Deployment Pack is minimal: one server's definition, `servers/<id>/server.yaml`, in the worlds repository. It sits beside that server's packwiz pack, configuration, datapacks, and client metadata ([ADR-0009](../decisions/ADR-0009-worlds-repository-layout.md), draft; [architecture: Worlds Repository Contract](system-architecture.md#worlds-repository-contract)). The MVP form describes one particular server rather than an environment reusable across installations.

## Terminology

> **Note:** The project's vocabulary is being settled in the [glossary](../glossary.md), which takes precedence where the two differ. Running servers is being redesigned in [server management](server-management.md). For example, a "Deployment Pack" is being reconsidered as a *server blueprint*, and a "Deployment Instance" as a *server instance*.

| Entity | Responsibility |
|---|---|
| Project | A Minecraft software or content project |
| Collection | A curated grouping of recommended projects |
| Modpack | A collection of Minecraft modifications and game configuration |
| Profile | A reusable set of configuration defaults |
| Deployment Pack | A complete reusable environment definition |
| Deployment Lock | Exact resolved runtime and software selections |
| Deployment Release | Immutable deployable artifacts and validation evidence |
| Deployment Instance | A particular installation of a release |
| Provider | An implementation of a required capability |
| Integration | Connection to an external operational system |
| Hook | A registered lifecycle operation |
| Validation Report | Evidence describing completed verification |
| World | Persistent Minecraft gameplay data |

## Naming Considerations

Deployment Pack remains a provisional term.

Potential alternatives include:

| Name | Interpretation |
|---|---|
| Deployment Pack | Complete deployable environment |
| Blueprint | Reusable declarative deployment definition |
| Minecraft Blueprint | Minecraft-specific deployment definition |
| Environment Pack | Complete server and client environment |
| Minecraft Stack | Complete application and infrastructure stack |
| World Stack | Technical environment surrounding a Minecraft world |
| Experience Pack | Complete gameplay experience |
| Server Pack | Server deployment, but potentially confused with modpack server distributions |

Use `pack` and `packs/` as provisional implementation terminology.

> **Note:** The first form names the definition `server.yaml` under `servers/<id>/` ([ADR-0009](../decisions/ADR-0009-worlds-repository-layout.md), draft), and the roadmap uses the `pack` command group for the packwiz modpack ([roadmap: Milestones](../roadmap.md#milestones), M2). The final terminology is an open item in [roadmap: Open Decisions and Investigations](../roadmap.md#open-decisions-and-investigations).

Avoid embedding product-specific branding into core data contracts until naming is finalized.

## Entity Relationships

```text
Curated Projects
      |
      +---- Collections
      |
      +---- Existing Modpacks
      |
      +---- Managed Modpacks
                  |
                  v
           Deployment Pack
                  |
      +-----------+-----------+
      |           |           |
      v           v           v
   Server       Client    Operational
   Profile      Profile     Profiles
      |           |           |
      +-----------+-----------+
                  |
                  v
           Deployment Lock
                  |
                  v
          Deployment Release
                  |
        +---------+---------+
        |                   |
        v                   v
 Deployment Instance  Deployment Instance
        |                   |
        v                   v
 Persistent World     Persistent World
```

One Deployment Pack can produce multiple releases.

One release can be deployed into multiple instances.

Each instance maintains its own persistent state.

In its first form the chain is shorter: a server definition and its packwiz pack produce a lock and rendered artifacts. [roadmap.md](../roadmap.md) decides when profiles, releases, and instances are built.

## Collection vs. Modpack vs. Deployment Pack

| Characteristic | Collection | Modpack | Deployment Pack |
|---|---|---|---|
| Primary purpose | Recommendations | Gameplay configuration | Complete environment |
| Contains project references | Yes | Yes | Yes |
| May include alternatives | Yes | Generally no | Before resolution |
| Defines Minecraft version | Optional | Yes | Yes |
| Defines mod loader | Optional | Yes | When applicable |
| Defines server implementation | No | Sometimes | Yes |
| Defines Docker image | No | No | Yes |
| Defines resource requirements | No | Sometimes recommended | Yes |
| Defines persistent storage | No | No | Yes |
| Defines networking | No | No | Yes |
| Defines client requirements | Optional | Yes | Yes |
| Defines backup requirements | No | No | Yes |
| Defines monitoring requirements | No | No | Yes |
| Defines deployment lifecycle | No | No | Yes |
| Produces deployable artifacts | No | Modpack distribution | Complete deployment bundle |

A Collection answers:

> Which projects should be considered?

A Modpack answers:

> Which modifications and game configurations should be installed?

A Deployment Pack answers:

> How should the complete Minecraft environment be deployed and operated?

---

# System Boundaries

## Integration with Hybrid Mod Management

The Hybrid Mod Management system ([design/mod-management.md](mod-management.md)) is an independent foundational capability.

Deployment Packs consume its interfaces.

| Responsibility | Hybrid Mod Management | Deployment Packs |
|---|---|---|
| Project discovery | Owns | Consumes |
| Curated catalog | Owns | Consumes |
| Repository integrations | Owns | Consumes |
| Project evaluations | Owns | Consumes |
| Mod recommendations | Owns | Consumes |
| Release metadata | Owns | Consumes |
| Software compatibility | Owns | Consumes |
| Dependency inspection | Owns | Consumes |
| Exact software selection | Owns | Consumes |
| Managed modpacks | Owns | Consumes |
| Server runtime selection | Supports | Owns |
| Container image selection | — | Owns |
| Resource allocation | — | Owns |
| Persistent storage | — | Owns |
| Networking | — | Owns |
| Server configuration | Supports | Owns |
| Docker Compose generation | — | Owns |
| Deployment validation | Supports | Owns |
| Deployment releases | — | Owns |
| Instance management | — | Owns |
| Operational integrations | — | Owns |

## Integration Contract

Deployment Packs should consume software-management capabilities such as:

- Project lookup.
- Project discovery.
- Contextual recommendations.
- Release lookup.
- Modpack inspection.
- Compatibility evaluation.
- Dependency inspection.
- Exact release resolution.
- Artifact acquisition information.
- Client and server manifests.
- Managed modpack exports.

The Deployment Pack system should provide the target environment context.

Example:

```yaml
minecraft:
  edition: java
  version: "1.21.1"

server:
  implementation: fabric

loader:
  type: fabric

requirements:
  projects:
    - lithium
    - ferritecore

  capabilities:
    - server-performance-profiling
```

The Hybrid Mod Management system returns a resolved software selection or an explicit unresolved result.

The Deployment Pack system uses that result to construct the complete runtime configuration.

## Architectural Independence

Both components live in `minecraft-assistant` and share one Python package ([architecture: Separation by Ownership and Lifecycle](system-architecture.md#separation-by-ownership-and-lifecycle), [Implementation Structure](system-architecture.md#implementation-structure)). The boundary between them is one of responsibility and interface ownership.

The Hybrid Mod Management system must remain independently usable.

The Deployment Pack system must not require agents to manually reproduce software-resolution logic.

---

# Recommended Architecture

## Logical Architecture

```text
Knowledge Base
Curated Catalog
External Repositories
        |
        v
Hybrid Mod Management
        |
        v
Deployment Pack Management
        |
        +----------------------+
        |                      |
        v                      v
 Profile Composition      Software Resolution
        |                      |
        +----------+-----------+
                   |
                   v
          Environment Resolution
                   |
                   v
             Deployment Lock
                   |
                   v
           Container Providers
                   |
                   v
          Deployment Rendering
                   |
          +--------+--------+
          |                 |
          v                 v
     Docker Compose    Client Artifacts
          |                 |
          v                 v
    Minecraft Server   Prism Launcher
```

Operational integrations, authorization, verification, and observability apply throughout the lifecycle.

## Architectural Components

| Component | Responsibility |
|---|---|
| Pack catalog | Discover available Deployment Packs |
| Pack loader | Load and validate definitions |
| Profile composer | Resolve reusable defaults |
| Environment resolver | Resolve complete runtime requirements |
| Software-management adapter | Consume hybrid mod-management interfaces |
| Container provider | Translate normalized configuration |
| Renderer | Generate deployable artifacts |
| Release manager | Package and identify validated releases |
| Instance manager | Apply environment-specific settings |
| Validator | Verify configuration and runtime behavior |
| Integration provider | Implement operational capabilities |
| CLI | Expose human and agent operations |
| Agent Skills | Guide design and operational workflows |

---

# Repository Architecture

## Where Deployment Pack Content Lives

The system uses two repositories ([ADR-0002](../decisions/ADR-0002-two-repositories.md)). Ownership rules are in [architecture: Repositories and Ownership](system-architecture.md#repositories-and-ownership).

**In `minecraft-assistant`** ([architecture: Implementation Structure](system-architecture.md#implementation-structure)):

- Models and generated JSON Schemas for Deployment Packs (in the first form, the server definition), locks, and, when they are built, profiles and instances.
- Resolution and rendering code, and container providers such as `itzg-java`, in `src/minecraft_assistant/`.
- Bundled reference definitions, addressed as `core:` ([architecture: Deployment Pack Sources](system-architecture.md#deployment-pack-sources)).
- Deployment-related Agent Skills.

**In the worlds repository** ([architecture: Worlds Repository Contract](system-architecture.md#worlds-repository-contract)), addressed as `worlds:`:

- The user's Deployment Packs. In the first form, each is `servers/<id>/server.yaml` ([ADR-0009](../decisions/ADR-0009-worlds-repository-layout.md), draft).
- Each server's packwiz pack, which is its single mod list ([ADR-0008](../decisions/ADR-0008-server-mods-from-packwiz.md), draft).
- Server and mod configuration files, datapacks (including datapacks shared across servers), and client launcher metadata.
- Instance values, if instances are introduced.

**At an explicit output path** supplied by the caller ([ADR-0003](../decisions/ADR-0003-consumer-independence.md); [architecture: Read and Write Behavior](system-architecture.md#read-and-write-behavior)):

- Locks, rendered builds, and releases.

Host-specific values, such as data paths, are never stored by the assistant. They stay variables the consumer supplies ([architecture: Deployment Artifacts Remain Independent](system-architecture.md#deployment-artifacts-remain-independent)).

Additional pack directories beyond these two sources are a later extension ([architecture: Deployment Pack Sources](system-architecture.md#deployment-pack-sources); [roadmap: Later extensions](../roadmap.md#later-extensions)). Pack trust and the declarative-only rule are defined in [architecture: Deployment Pack Sources](system-architecture.md#deployment-pack-sources).

## Individual Pack Organization

A simple pack may consist of only one YAML file.

A more complex pack may include configuration, files, and validation requirements. In the first form these sit beside the definition in the server's folder ([architecture: Worlds Repository Contract](system-architecture.md#worlds-repository-contract)).

Use additional files only when necessary.

Do not create a large directory structure for packs that require only a declarative definition.

---

# Deployment Pack Schema

## Required Configuration Domains

A Deployment Pack should support the following configuration domains.

| Domain | Responsibility |
|---|---|
| Identity | Name, identifier, description, version |
| Classification | Gameplay style, complexity, intended audience |
| Minecraft | Edition and game version |
| Server | Implementation and runtime requirements |
| Content | Mods, modpacks, plugins, datapacks |
| Container | Container provider and image requirements |
| Resources | CPU, memory, Java heap, storage estimates |
| Networking | Required ports and connectivity |
| Storage | Persistent volume requirements |
| World | World generation and initial world configuration |
| Configuration | Server properties and software configuration |
| Client | Client compatibility and installation |
| Operations | Backup, monitoring, upgrade defaults |
| Security | Authentication, exposure, permissions |
| Validation | Required verification checks |

## Complete Deployment Pack Example

The following example illustrates the intended schema.

It is a candidate definition, not a validated production pack.

> **Note:** In the first form the definition is `servers/<id>/server.yaml` ([ADR-0009](../decisions/ADR-0009-worlds-repository-layout.md), draft) and covers a subset of these domains ([roadmap: Milestones](../roadmap.md#milestones), M1). Its mods come from the server's packwiz pack rather than a `content.mods` list ([ADR-0008](../decisions/ADR-0008-server-mods-from-packwiz.md), draft).

```yaml
schema_version: 1

id: family-survival
name: Family Survival
version: 1.0.0

description: >
  A lightweight Minecraft survival environment
  with server-side performance improvements
  and optional client enhancements.

classification:
  categories:
    - survival
    - multiplayer
    - vanilla-plus

  complexity: lightweight

  recommended_players:
    minimum: 2
    maximum: 10

minecraft:
  edition: java
  version: "1.21.1"

server:
  implementation: fabric

  loader:
    type: fabric
    version:
      strategy: latest-compatible

  java:
    major_version: 21

profiles:
  server: fabric-standard

  client: fabric-optimized

  operations:
    - standard-backup
    - controlled-upgrades

content:
  mode: individual-projects

  mods:
    - project: fabric-api
      install: both
      version:
        strategy: latest-compatible

    - project: lithium
      install: server
      version:
        strategy: latest-compatible

    - project: ferritecore
      install: server
      version:
        strategy: latest-compatible

    - project: spark
      install: server
      version:
        strategy: latest-compatible

    - project: sodium
      install: client
      version:
        strategy: latest-compatible

    - project: iris
      install: client
      optional: true
      version:
        strategy: latest-compatible

container:
  provider: itzg-java

  image:
    repository: itzg/minecraft-server
    tag: java21
    pin_digest: true

resources:
  minimum:
    cpu: 2
    memory: 4GiB

  recommended:
    cpu: 4
    memory: 8GiB

  java:
    initial_heap: 2GiB
    maximum_heap: 6GiB

network:
  ports:
    - id: gameplay
      container_port: 25565
      protocol: tcp

storage:
  volumes:
    - id: minecraft-data
      container_path: /data
      persistent: true

world:
  source:
    type: generate

  generation:
    seed: null

configuration:
  server_properties:
    gamemode: survival
    difficulty: normal
    max-players: 10
    view-distance: 10
    simulation-distance: 8
    online-mode: true
    white-list: true
    enable-rcon: false

client:
  launcher: prism-launcher

  minecraft_version: inherit

  loader: inherit

  optional_features:
    - shaders
    - performance-optimization

operations:
  backup:
    required: true

  monitoring:
    required: false

  upgrades:
    automatic: false
    require_backup: true
    require_validation: true

  rollback:
    required: true

security:
  explicit_eula_acceptance: true
  public_rcon: false
  expose_only_required_ports: true

validation:
  required:
    - schema
    - references
    - software-compatibility
    - dependency-resolution
    - container-availability
    - compose-render
    - server-startup
    - required-mod-loading
```

All version-selection strategies must resolve into exact selections before release.

The example's software combination, resource allocation, and runtime configuration require independent validation.

## Pack Metadata

Each pack should contain enough descriptive information to support discovery.

Recommended metadata:

- Stable pack identifier.
- Display name.
- Pack version.
- Description.
- Gameplay categories.
- Intended audience.
- Recommended player count.
- Relative complexity.
- Minecraft edition.
- Supported client experience.
- Maintenance status.
- Validation status.
- Associated documentation.

This allows the assistant to discover packs by requirements rather than file names alone.

Example request:

> Find a lightweight survival pack suitable for six players with Java and Bedrock crossplay.

Pack discovery should be possible without resolving or deploying every pack.

## Pack Recommendations

Recommendations concerning packs should remain separate from their functional definitions.

A pack may be:

- Preferred for family multiplayer.
- Recommended for creative construction.
- Experimental for automation-oriented gameplay.
- Legacy for historical Minecraft worlds.
- Deprecated for new deployments.

Detailed rationale and comparative evaluations belong in the knowledge base or associated recommendation records.

The pack definition remains focused on the desired environment.

---

# Supported Content Modes

## Content Selection

Deployment Packs must support several ways of specifying Minecraft content.

| Mode | Description |
|---|---|
| `vanilla` | No mods or gameplay extensions |
| `individual-projects` | Explicitly selected mods, plugins, or datapacks |
| `upstream-modpack` | Existing third-party modpack |
| `managed-modpack` | Locally maintained packwiz definition |
| `extended-modpack` | Existing modpack with explicit additions or overrides |

Extended modpacks may require additional compatibility and configuration reconciliation.

[roadmap.md](../roadmap.md) decides which modes are built when.

> **Note:** [ADR-0008](../decisions/ADR-0008-server-mods-from-packwiz.md) (draft) makes each server's packwiz pack its single mod list. Under it, a server's mods come from its packwiz pack (`managed-modpack` mode) rather than an `individual-projects` list in the pack definition.

## Vanilla Content Mode

```yaml
content:
  mode: vanilla
```

Vanilla mode should not require mod discovery or modpack management.

It provides the simplest reference implementation for validating the deployment architecture.

## Individual Projects Mode

```yaml
content:
  mode: individual-projects

  mods:
    - project: lithium
      install: server

      version:
        strategy: latest-compatible

    - project: sodium
      install: client

      version:
        strategy: latest-compatible
```

The resolver submits these selections to Hybrid Mod Management.

The resulting manifest identifies exact software releases and artifacts.

Do not install client-only projects on the dedicated server.

## Upstream Modpack Mode

```yaml
content:
  mode: upstream-modpack

  modpack:
    project: all-the-mods-10

    source:
      provider: curseforge

    release:
      strategy: exact
      id: "<selected-upstream-release-id>"
```

The deployment resolver should retrieve the selected release's requirements through Hybrid Mod Management.

Where available, the resolver should determine:

- Minecraft version.
- Mod loader.
- Mod loader version.
- Required dependencies.
- Server distribution availability.
- Client distribution requirements.
- Applicable distribution restrictions.

The placeholder release identifier must be replaced before successful resolution.

## Managed Modpack Mode

```yaml
content:
  mode: managed-modpack

  modpack:
    provider: packwiz
    path: modpacks/creative-workshop
    manifest: pack.toml
```

The packwiz definition remains authoritative for managed modpack content.

The Deployment Pack must not duplicate the entire mod list.

It should reference the managed definition and preserve its exact identity in the deployment lock.

> **Note:** Under [ADR-0009](../decisions/ADR-0009-worlds-repository-layout.md) (draft), the packwiz pack lives in the server's own folder, `servers/<id>/pack/`, rather than a shared `modpacks/` directory.

## Extended Modpack Mode

```yaml
content:
  mode: extended-modpack

  base:
    project: example-modpack

    release:
      strategy: exact
      id: "<release-id>"

  additions:
    - project: spark
      install: server

  exclusions: []

  overrides:
    configuration: config/server/
```

Extensions must be explicit.

The system must not silently modify upstream modpacks.

Removing or replacing an existing mod may have substantial consequences for world compatibility and gameplay.

Extended modpacks should not be built until the implementation can establish reliable reconciliation behavior.

## Additional Content Types

The content model should support:

- Mods.
- Plugins.
- Datapacks.
- Resource packs.
- Shader packs.
- Configuration files.
- Local approved artifacts.
- World templates.

These content types must retain their individual compatibility and installation requirements.

A Paper plugin is not interchangeable with a Fabric mod.

A shader pack should not be installed on the dedicated server.

---

# Server Runtime

## Supported Server Implementations

| Implementation | Purpose |
|---|---|
| Vanilla | Standard Minecraft Java server |
| Fabric | Lightweight modded environment |
| Paper | Plugin-based server |
| NeoForge | Modern content-heavy modpacks |
| Forge | Forge-dependent modpacks |
| Purpur | Additional Paper-based configurability |
| Quilt | Quilt-dependent modpacks |
| Bedrock Dedicated Server | Native Bedrock gameplay |
| Velocity | Multi-server proxy environments |

[roadmap.md](../roadmap.md) decides which implementations are supported when.

The initial provider should not claim support for every implementation supported by an underlying container image.

Only implemented and validated runtime combinations should be advertised.

## Runtime Requirements

The resolved runtime should identify:

- Minecraft edition.
- Exact Minecraft version.
- Server implementation.
- Exact server implementation release or build.
- Mod loader type where applicable.
- Exact mod loader version.
- Java runtime requirements where applicable.
- Required supporting software.
- Container platform requirements.

## Minecraft Version Selection

A pack may specify an exact Minecraft version:

```yaml
minecraft:
  edition: java
  version: "1.21.1"
```

Or inherit it from an authoritative modpack:

```yaml
minecraft:
  edition: java
  version: inherit-from-modpack
```

Floating version policies may be supported during pack design.

However, approved releases must identify exact game versions.

Do not interpret ordinary deployment as permission to select a newer Minecraft version.

## Runtime Compatibility Constraints

The environment resolver must identify incompatible combinations.

Examples include:

- A Fabric mod selected for a Paper server.
- A Forge mod selected for an incompatible NeoForge environment.
- A mod requiring a different Minecraft version.
- A Java runtime incompatible with the selected Minecraft release.
- A server implementation unavailable for the selected architecture.
- A modpack requiring a conflicting loader version.

Configuration precedence must not be used to conceal runtime incompatibilities.

---

# Profiles and Configuration Composition

## Reusable Profiles

Profiles provide shared configuration defaults.

They should reduce duplication across Deployment Packs.

Profiles are an early extension, introduced once duplication across server definitions is demonstrated; [roadmap: Early extensions](../roadmap.md#early-extensions) decides when. Where profiles live (bundled, in the worlds repository, or both) is not yet decided.

Initial profile types:

- Server profiles.
- Client profiles.
- Operational profiles.

## Server Profiles

```text
profiles/servers/
├── vanilla-standard.yaml
├── fabric-standard.yaml
├── paper-standard.yaml
├── neoforge-standard.yaml
└── forge-standard.yaml
```

Example:

```yaml
schema_version: 1

id: fabric-standard
type: server-profile

server:
  implementation: fabric

container:
  provider: itzg-java

resources:
  recommended:
    cpu: 4
    memory: 8GiB

configuration:
  server_properties:
    online-mode: true
    white-list: true
    enable-rcon: false
    view-distance: 10
    simulation-distance: 8

operations:
  upgrades:
    automatic: false
```

Profile values are reusable defaults rather than mandatory settings unless explicitly represented as constraints.

## Client Profiles

Example client profiles:

| Profile | Purpose |
|---|---|
| `vanilla-compatible` | No required client modifications |
| `fabric-optimized` | Lightweight performance enhancements |
| `creative-building` | Building and schematic tools |
| `content-heavy` | Resource recommendations for large modpacks |
| `accessibility` | Recommended accessibility modifications |

Profiles may reference curated project collections.

Collections must not automatically become installable mod lists without explicit resolution.

## Operational Profiles

Example operational profiles:

| Profile | Purpose |
|---|---|
| `standard-backup` | Recoverable world and configuration backups |
| `controlled-upgrades` | Validation-controlled software upgrades |
| `private-server` | Restricted multiplayer access |
| `standard-monitoring` | Health and performance visibility |
| `disposable-testing` | Temporary isolated test environments |

Operational profiles describe expected behavior and required capabilities.

They should not directly assume a particular backup or monitoring implementation.

## Configuration Precedence

Define an explicit configuration precedence model.

From lowest to highest priority:

| Priority | Configuration Source |
|---:|---|
| 1 | System defaults |
| 2 | Container provider defaults |
| 3 | Server profile |
| 4 | Client and operational profiles |
| 5 | Upstream modpack configuration |
| 6 | Deployment Pack configuration |
| 7 | Deployment Instance overrides |
| 8 | Explicit authorized invocation overrides |

Mandatory software requirements, security restrictions, and compatibility constraints are not ordinary defaults.

They must remain independently enforced.

## Configuration Merge Semantics

The implementation must define deterministic merge behavior.

### Scalars

Higher-priority values replace lower-priority values.

### Mappings

Mappings may recursively merge according to documented schema rules.

### Project Lists

Project lists should merge by canonical project identity and installation context when merging is explicitly supported.

### Network and Storage Lists

Entries should merge using stable identifiers.

### Other Lists

Lists should replace inherited values by default unless a schema explicitly defines another behavior.

### Removal

Support an explicit removal mechanism for inherited optional entries.

### Conflicts

Mandatory incompatible requirements must produce errors.

## Configuration Provenance

Resolved configuration should identify where relevant values originated.

Example:

```yaml
resources:
  recommended:
    memory: 8GiB

provenance:
  resources.recommended.memory:
    source: profiles/servers/fabric-standard.yaml
```

Provenance is useful for:

- Troubleshooting.
- Explaining unexpected settings.
- Reviewing overrides.
- Agent reasoning.
- Comparing releases.

The initial implementation may use a separate provenance report rather than embedding metadata beside every configuration value.

## Avoid Unrestricted Inheritance

Do not initially implement arbitrary multi-level pack inheritance.

Prefer explicit profile composition.

If future requirements justify pack inheritance, introduce bounded, validated behavior with cycle detection.

---

# Container Providers

## Container Provider Model

A Deployment Pack describes Minecraft requirements independently of a particular container image's configuration syntax.

A container provider translates those requirements into concrete deployment artifacts.

```text
Deployment Pack
       |
       v
Resolved Environment
       |
       v
Container Provider
       |
       v
Docker Compose + Supporting Files
```

## Preferred Initial Provider

**Provider identifier:** `itzg-java`

**Container repository:** `itzg/minecraft-server`

**Upstream repository:**

https://github.com/itzg/docker-minecraft-server

**Documentation:**

https://docker-minecraft-server.readthedocs.io/

This provider is preferred because it aligns with the existing requirement to deploy Minecraft using Docker.

The implementation must verify the supported behavior of the selected image release rather than assume that all documented features apply to every image tag.

## Future Providers

| Provider | Responsibility |
|---|---|
| `itzg-java` | Java Edition server deployment |
| `itzg-bedrock` | Bedrock dedicated server deployment |
| `custom-image` | User-selected compatible Docker image |
| `native-server` | Non-containerized Minecraft server |
| Additional provider | Environment-specific implementation |

[roadmap.md](../roadmap.md) decides which providers are built when; the first implementation uses `itzg/minecraft-server` only.

Native Bedrock deployments should be implemented separately because their content, configuration, networking, and runtime requirements differ from Java.

## Provider Responsibilities

The container provider must:

- Advertise supported editions.
- Advertise supported runtime types.
- Validate runtime compatibility.
- Resolve an appropriate image.
- Resolve an immutable image identity where practical.
- Translate normalized server configuration.
- Generate container environment configuration.
- Generate persistent storage mounts.
- Generate required port mappings.
- Configure resource settings.
- Generate appropriate health checks.
- Configure software installation.
- Preserve resolved software identities.
- Report unsupported configuration.
- Generate deployment instructions.

## Provider Capability Discovery

Providers should expose machine-readable capability information.

Example:

```yaml
id: itzg-java

capabilities:
  deployment:
    - docker-compose

  editions:
    - java

  runtimes:
    - vanilla
    - fabric

  content_modes:
    - vanilla
    - individual-projects
    - managed-modpack

  features:
    - persistent-storage
    - resource-configuration
    - health-checks
```

This example represents an initial implementation capability declaration.

The provider should advertise only capabilities implemented by the assistant, even if the underlying Docker image supports additional functionality.

## Image Selection

Image selection should consider:

- Minecraft edition.
- Java runtime requirements.
- Container architecture.
- Required server implementation.
- Required image functionality.
- Operator constraints.
- Image availability.

An image tag may be used during resolution.

A released environment should record the resolved image digest and applicable architecture.

## Provider-Specific Options

Prefer normalized configuration fields.

Example:

```yaml
resources:
  java:
    initial_heap: 2GiB
    maximum_heap: 6GiB
```

The provider translates these values into its supported configuration mechanism.

When necessary, provider-specific extensions may be included:

```yaml
container:
  provider: itzg-java

  provider_options:
    example_option: example-value
```

Provider-specific options must:

- Be explicitly supported.
- Be schema-validated.
- Have documented precedence.
- Not silently override mandatory normalized requirements.
- Not bypass security restrictions.

---

# Resource Management

## Resource Requirements

Deployment Packs should express both minimum and recommended resources.

```yaml
resources:
  minimum:
    cpu: 2
    memory: 4GiB

  recommended:
    cpu: 4
    memory: 8GiB

  java:
    initial_heap: 2GiB
    maximum_heap: 6GiB
```

Minimum resources represent a declared operational threshold.

Recommended resources represent a proposed starting configuration.

These values should be supported by testing or identified as estimates.

## Resource Categories

| Resource | Purpose |
|---|---|
| CPU | Game logic, terrain generation, supporting workloads |
| Container memory | Total available container memory |
| Java initial heap | Initial JVM allocation |
| Java maximum heap | Maximum JVM heap |
| Persistent storage | World data and installed software |
| Temporary storage | Downloads, extraction, generation |
| Backup storage | Retained recovery copies |

## Resource Validation

Validate that:

- Configured memory satisfies mandatory requirements.
- Initial Java heap does not exceed maximum heap.
- Maximum heap leaves appropriate non-heap memory.
- CPU and memory values use supported units.
- Instance overrides do not violate mandatory constraints.
- Required storage is available where measurable.

The provider must translate normalized resource units into valid Docker configuration.

Do not assume that every Minecraft deployment requires the same resource allocation.

## Resource Recommendations

Resource recommendations may vary according to:

- Expected player count.
- Minecraft version.
- Modpack complexity.
- View distance.
- Simulation distance.
- Terrain generation.
- Entity population.
- World size.
- Background services.
- Host hardware.

Resource recommendations should be refined using actual measurements.

---

# Networking and Storage

## Network Requirements

A Deployment Pack should declare required container-level connectivity.

Example:

```yaml
network:
  ports:
    - id: java-gameplay
      container_port: 25565
      protocol: tcp

    - id: bedrock-crossplay
      container_port: 19132
      protocol: udp
```

The Deployment Instance determines host-level port mappings.

Generic packs should not contain real host addresses.

## Additional Network Capabilities

Packs may declare requirements for:

- Java multiplayer.
- Bedrock crossplay.
- Voice communication.
- Map-rendering web interfaces.
- Management endpoints.
- Metrics endpoints.
- Server-to-server connectivity.
- Proxy connectivity.

Only explicitly required ports should be exposed.

Management and metrics endpoints should remain private unless an authorized deployment configuration specifies otherwise.

## Persistent Storage Requirements

```yaml
storage:
  volumes:
    - id: minecraft-data
      container_path: /data
      persistent: true

      backup:
        required: true
```

The pack defines the persistence contract.

The Deployment Instance selects the actual storage implementation.

Examples include:

- Docker named volumes.
- Host bind mounts.
- Dedicated datasets.
- Local SSD storage.
- Approved network-backed storage.

Storage compatibility must be validated against the selected runtime and deployment environment.

Actual host paths are never known to the assistant. They are rendered as variables the consumer supplies ([ADR-0003](../decisions/ADR-0003-consumer-independence.md)).

## Persistent State

Persistent state may include:

- World data.
- Player data.
- Server configuration.
- Plugin data.
- Mod data.
- Whitelist information.
- Operator information.
- Generated maps.
- Server logs.
- Cached software.

Persistent state must not be embedded into generic Deployment Pack definitions.

## Storage Protection

Deployment operations must not:

- Delete existing world data without authorization.
- Replace persistent storage silently.
- Mount an unrelated world directory accidentally.
- Initialize a new world over an existing installation without warning.
- Apply unsupported version downgrades.
- Automatically remove volumes during ordinary server shutdown.

Destructive storage operations require separate authorization.

---

# World Management

## World Source

A Deployment Pack should describe the supported method of obtaining its initial world.

| Source Type | Description |
|---|---|
| `generate` | Generate a new Minecraft world |
| `import` | Import an existing compatible world |
| `template` | Initialize from a reusable world template |
| `restore` | Restore a previously captured backup |
| `existing` | Reuse an existing instance's world |

## New World Configuration

```yaml
world:
  source:
    type: generate

  generation:
    seed: null
    level_type: default

  pregeneration:
    enabled: false
```

A null seed allows the runtime to generate a seed.

The actual generated seed belongs to the deployed instance's state.

## Existing World Import

```yaml
world:
  source:
    type: import

  requirements:
    edition: java
    compatible_version: required
```

The actual world artifact or filesystem location belongs to the Deployment Instance.

World conversion and trimming should use established world-management workflows, including:

- Chunker.
- MCA Selector.
- Amulet where appropriate.

The Deployment Pack system should orchestrate or reference those capabilities rather than implement Minecraft world conversion.

## World Templates

A reusable pack may optionally reference a world template.

Examples include:

- A prepared creative construction world.
- An adventure map.
- A reusable spawn environment.
- A preconfigured educational world.
- A test world.

World templates should retain:

- Source identity.
- Minecraft edition.
- Compatible Minecraft version.
- Required modifications.
- Artifact checksum.
- Distribution permissions.

Templates must not include private production player data.

## Terrain Pre-generation

Packs may declare terrain pre-generation requirements.

Example:

```yaml
world:
  pregeneration:
    enabled: true

    provider: chunky

    region:
      shape: square
      radius_blocks: 3000
```

The selected runtime must support the requested provider.

Pre-generation should be an explicit post-startup operation, not an undocumented side effect of deployment.

Resource requirements and completion status should be recorded.

---

# Server Configuration

## Configuration Domains

Deployment Packs may define:

- Minecraft server properties.
- Server implementation configuration.
- Mod configuration.
- Plugin configuration.
- Datapack configuration.
- Gameplay defaults.
- Administrative defaults.
- World-generation settings.
- Logging settings.

## Server Properties

Example:

```yaml
configuration:
  server_properties:
    gamemode: survival
    difficulty: normal
    max-players: 10
    view-distance: 10
    simulation-distance: 8
    online-mode: true
    white-list: true
    enable-rcon: false
```

The renderer should use supported container configuration or managed server property files.

A particular property must have one authoritative management mechanism.

Avoid simultaneously configuring the same property through incompatible environment-variable and file-based methods.

## Configuration Ownership

Distinguish between managed and runtime-owned configuration.

| Configuration | Ownership |
|---|---|
| Minecraft version | Deployment release |
| Required software | Deployment release |
| Managed server defaults | Deployment Pack |
| Instance-specific settings | Deployment Instance |
| Player data | Runtime |
| World data | Runtime |
| Generated configuration | Runtime or provider |
| Secrets | External secret management |
| Local administrative changes | Explicit ownership policy |

## Managed Configuration Policy

Supported configuration ownership modes may include:

| Mode | Behavior |
|---|---|
| `managed` | Assistant maintains authoritative configuration |
| `initialize-only` | Apply defaults during initial setup |
| `merge` | Apply explicitly managed fields |
| `runtime-owned` | Runtime or operator maintains configuration |

Do not overwrite runtime-generated or operator-maintained files indiscriminately.

Configuration changes should be explicit and reviewable.

---

# Client Environment

## Preferred Launcher

Prism Launcher is the preferred Minecraft Java client.

Deployment Packs should be capable of describing compatible client installations.

The system must not assume that every server requires a custom client.

## Client Compatibility Modes

| Mode | Description |
|---|---|
| `vanilla-compatible` | Ordinary compatible Minecraft Java client |
| `recommended-profile` | Optional quality-of-life and performance improvements |
| `managed-modpack` | Client installation generated from a managed modpack |
| `upstream-modpack` | Exact upstream client modpack |
| `custom-client` | Explicit required and optional software |
| `bedrock-crossplay` | Supported Bedrock connectivity |

## Required vs. Optional Client Software

```yaml
client:
  launcher: prism-launcher

  mode: custom-client

  required:
    mods:
      - example-shared-mod

  recommended:
    mods:
      - sodium
      - iris

  optional:
    features:
      - shaders
      - minimap
```

Required client software must be included in compatible client distributions.

Recommended software improves the experience but is not necessarily required to join the server.

Optional software must not be installed automatically unless the relevant selection policy permits it.

## Client Artifact Generation

A Deployment Release may contain:

- A Modrinth `.mrpack` archive.
- A compatible managed packwiz installation.
- An upstream modpack release reference.
- A required client software manifest.
- Recommended client settings.
- Prism installation instructions.
- Server connection instructions.

Client distribution must consume Hybrid Mod Management's resolved selections.

Do not resolve required shared mods independently for client and server distributions.

The client artifacts built first are listed in [roadmap.md](../roadmap.md).

## Client Configuration Protection

Client updates should preserve user-owned information.

Examples include:

- Microsoft authentication.
- Key bindings.
- Graphics settings.
- Accessibility settings.
- Shader preferences.
- Personal resource packs.
- Saved local worlds.
- Screenshots.
- Machine-specific memory allocation.

The Deployment Pack defines requirements and managed defaults, not ownership of all user preferences.

---

# Resolution and Locking

## Pack Lifecycle

```text
Draft Pack
    |
    v
Schema Validation
    |
    v
Profile Composition
    |
    v
Software Resolution
    |
    v
Runtime Resolution
    |
    v
Container Resolution
    |
    v
Compatibility Validation
    |
    v
Deployment Lock
    |
    v
Artifact Rendering
    |
    v
Deployment Testing
    |
    v
Approved Release
```

Resolution is distinct from rendering and deployment.

## Pack States

| State | Meaning |
|---|---|
| `draft` | Definition under development |
| `resolved` | Required runtime and software identities selected |
| `rendered` | Deployment artifacts generated |
| `validated` | Required checks completed successfully |
| `released` | Approved immutable release published |
| `deprecated` | No longer preferred for new deployments |
| `archived` | Preserved for historical use |

States must reflect actual evidence.

A pack must not be marked validated solely because its YAML schema passes.

## Resolution Responsibilities

The environment resolver must:

1. Load the pack.
2. Validate the schema.
3. Load referenced profiles.
4. Compose effective configuration.
5. Identify the content mode.
6. Determine Minecraft edition and version.
7. Determine the server implementation.
8. Resolve required software through Hybrid Mod Management.
9. Resolve the server runtime.
10. Resolve the loader version.
11. Resolve Java requirements.
12. Resolve client requirements.
13. Resolve container image identity.
14. Validate resource requirements.
15. Validate networking and storage contracts.
16. Identify required integration capabilities.
17. Record unresolved requirements.
18. Generate the deployment lock.

The resolver should fail clearly when required inputs cannot be resolved.

## Version Selection Policies

| Policy | Meaning |
|---|---|
| `exact` | Select a specified release |
| `latest-compatible` | Resolve the newest release satisfying constraints |
| `recommended-compatible` | Select a preferred compatible release |
| `inherit` | Derive selection from an authoritative dependency |
| `manual` | Require an explicit selection |
| `locked` | Reuse an existing exact selection |

Floating policies are allowed during pack authoring and explicit update operations.

They must not cause ordinary deployments to silently change versions.

## Deployment Lock

A Deployment Lock identifies the exact resolved environment.

Example:

```yaml
schema_version: 1

pack:
  id: family-survival
  version: 1.0.0

resolution:
  status: resolved
  resolver_version: "0.1.0"
  input_hash: "<normalized-input-hash>"

minecraft:
  edition: java
  version: "1.21.1"

server:
  implementation: fabric

  loader:
    type: fabric
    version: "<exact-loader-version>"

  java:
    major_version: 21

container:
  provider: itzg-java

  image:
    repository: itzg/minecraft-server
    tag: java21
    digest: "sha256:<resolved-image-digest>"

software:
  manifest:
    path: manifests/software.lock.yaml
    sha256: "<manifest-hash>"

  server_manifest:
    path: manifests/server.lock.yaml
    sha256: "<server-manifest-hash>"

  client_manifest:
    path: manifests/client.lock.yaml
    sha256: "<client-manifest-hash>"

configuration:
  effective_config_hash: "<config-hash>"

  profiles:
    - id: fabric-standard
      hash: "<profile-hash>"
```

Placeholder values illustrate the intended structure.

They must not be accepted as resolved production values.

The first lock, `lock.yaml`, records a subset of this structure. It is written to an explicit output path ([ADR-0003](../decisions/ADR-0003-consumer-independence.md)).

## Lock Ownership

The Deployment Lock should reference the exact software selection produced by Hybrid Mod Management.

Do not duplicate the complete mod-resolution schema unnecessarily.

The Deployment Lock adds:

- Server runtime identity.
- Container identity.
- Effective configuration identity.
- Profile identity.
- Software manifest identity.
- Infrastructure requirements.
- Rendering context.

> **Note:** Under [ADR-0008](../decisions/ADR-0008-server-mods-from-packwiz.md) (draft), the exact software selection is the server's packwiz pack, so the lock records the pack's index hash rather than separate software manifests.

## Reproducibility Requirements

Where applicable, preserve:

- Exact Minecraft version.
- Exact server implementation build.
- Exact mod loader version.
- Container image digest.
- Target architecture.
- Exact modpack release.
- Exact software release identifiers.
- Artifact hashes.
- Effective configuration.
- Profile versions or hashes.
- Template versions or hashes.
- Resolver version.
- Provider version.
- Relevant input checksums.

Where exact artifact acquisition cannot be guaranteed, report the limitation.

A successful lock does not guarantee that external artifacts will remain available indefinitely.

---

# Deployment Rendering

## Rendering Responsibilities

The renderer consumes a resolved environment and generates deployment artifacts.

It should not independently choose newer software releases.

Rendering responsibilities include:

- Translate normalized configuration through the provider.
- Generate Docker Compose.
- Generate environment variable templates.
- Generate server configuration.
- Generate software installation manifests.
- Generate client distribution references.
- Generate operational requirements.
- Generate deployment instructions.
- Record generated artifact checksums.

## Docker Compose Example

A rendered Java deployment might resemble:

```yaml
services:
  minecraft:
    image: "${MINECRAFT_IMAGE:?Resolved image required}"

    restart: unless-stopped

    environment:
      EULA: "${MINECRAFT_EULA:?Explicit acceptance required}"

      TYPE: FABRIC
      VERSION: "1.21.1"

      INIT_MEMORY: 2G
      MAX_MEMORY: 6G

    ports:
      - "${MINECRAFT_PORT:-25565}:25565/tcp"

    volumes:
      - minecraft-data:/data

    mem_limit: 8g
    cpus: 4

volumes:
  minecraft-data:
```

This example intentionally illustrates the deployment structure rather than a complete production-ready Fabric installation.

A complete provider must also render the exact loader version, resolved software installation, server properties, health checks, and other required settings using the selected image's documented interfaces.

## Software Installation Mechanisms

| Content Type | Preferred Integration |
|---|---|
| Individual mods | Resolved artifact manifest or supported container installer |
| Upstream Modrinth modpack | Supported exact-release installation |
| Upstream CurseForge modpack | Authorized server-pack or modpack installation |
| Managed packwiz modpack | packwiz installer or validated export |
| Plugins | Resolved plugin artifacts |
| Datapacks | Managed world-content installation |
| Configuration files | Validated managed files |

> **Note:** [ADR-0008](../decisions/ADR-0008-server-mods-from-packwiz.md) (draft) installs a managed pack's server mods differently: the assistant generates the server's `MODRINTH_PROJECTS` and `MODS` from the pack's metafiles. itzg's `PACKWIZ_URL` is evaluated later.

Installation must respect the existing software lock.

Avoid uncontrolled startup-time updates.

## Deterministic Rendering

Given identical:

- Pack definition.
- Profiles.
- Deployment Lock.
- Provider version.
- Templates.
- Instance configuration.

The renderer should produce semantically identical deployment configuration.

Generated timestamps should not affect configuration identity.

## Generated Deployment Artifacts

Rendered artifacts are written only to the output path supplied by the caller ([ADR-0003](../decisions/ADR-0003-consumer-independence.md)).

```text
<output-dir>/
└── family-survival/
    ├── pack.yaml
    ├── pack.lock.yaml
    ├── compose.yaml
    ├── .env.example
    ├── instance.example.yaml
    ├── manifests/
    │   ├── software.lock.yaml
    │   ├── server.lock.yaml
    │   └── client.lock.yaml
    ├── config/
    │   └── server/
    ├── client/
    │   └── client.mrpack
    ├── validation.json
    ├── checksums.sha256
    └── README.md
```

Generate only applicable artifacts.

A vanilla-compatible server may not require a client modpack export.

## Deployment Documentation

Generated documentation should describe:

- Pack identity.
- Pack release.
- Minecraft version.
- Server implementation.
- Required resources.
- Required ports.
- Persistent storage requirements.
- Required configuration values.
- Secret references.
- EULA acceptance.
- Startup instructions.
- Client installation.
- Backup requirements.
- Upgrade limitations.
- Known validation gaps.

The documentation should be sufficient for an administrator to deploy the release manually without requiring an agent.

---

# Deployment Releases

Separate releases are a later extension; [roadmap: Later extensions](../roadmap.md#later-extensions) decides when they are built.

## Release Definition

A Deployment Release is an immutable, versioned bundle containing a resolved environment and its generated artifacts.

It represents a specific version of a Deployment Pack.

A release should include:

- Original pack definition.
- Deployment Lock.
- Required software manifests.
- Generated deployment configuration.
- Client distribution artifacts or references.
- Validation report.
- Artifact checksums.
- Deployment instructions.
- Known limitations.

## Release Organization

Releases are written to an explicit output path or external storage, never into either repository by default ([ADR-0003](../decisions/ADR-0003-consumer-independence.md); [architecture: Ownership Model](system-architecture.md#ownership-model)).

```text
<release-output>/
└── family-survival/
    ├── 1.0.0/
    │   ├── pack.yaml
    │   ├── pack.lock.yaml
    │   ├── compose.yaml
    │   ├── manifests/
    │   ├── validation.json
    │   └── README.md
    └── 1.1.0/
```

Release storage may use:

- Git releases.
- Artifact repositories.
- Object storage.
- NAS storage.
- Versioned filesystem directories.

Do not require committing large generated binaries into the source repository.

## Release Versioning

Use semantic versioning as the default release convention.

| Version Change | Meaning |
|---|---|
| Major | Incompatible runtime or gameplay change |
| Minor | Compatible new functionality or significant additions |
| Patch | Compatible fixes and controlled dependency updates |

Minecraft upgrades and major mod changes may require a major release.

Compatibility expectations must be documented rather than inferred solely from the version number.

## Release Immutability

Once approved and published:

- Do not modify the deployment lock.
- Do not replace artifacts under the same identity.
- Do not silently update upstream references.
- Do not change validation results without preserving history.

Changes require a new release or an explicitly versioned correction.

---

# Deployment Instances

[roadmap.md](../roadmap.md) decides when separate instances are built. Until then there is no separate instance: `server.yaml` declares values such as the port once, and host-specific values such as data paths stay variables the consumer supplies ([ADR-0003](../decisions/ADR-0003-consumer-independence.md)).

## Instance Definition

A Deployment Instance represents a particular installation of a Deployment Release.

It supplies environment-specific configuration.

| Deployment Pack | Deployment Instance |
|---|---|
| Reusable environment | Actual installation |
| Recommended CPU | Allocated CPU |
| Recommended memory | Allocated memory |
| Container ports | Host port mappings |
| Persistent storage requirements | Storage selection; host paths supplied by the consumer |
| Integration requirements | Selected operational providers |
| Generic configuration | Instance overrides |
| No private credentials | External secret references |
| No private hostnames | Still no hostnames; host-specific values stay consumer-supplied variables ([ADR-0003](../decisions/ADR-0003-consumer-independence.md)) |
| No gameplay state | Persistent world and player state |

## Instance Example

```yaml
schema_version: 1

id: family-survival-primary

pack:
  id: family-survival
  release: 1.0.0

deployment:
  provider: docker-compose

  project_name: family-survival-primary

resources:
  cpu: 4
  memory: 8GiB

network:
  ports:
    gameplay:
      host_port: 25565

storage:
  volumes:
    minecraft-data:
      type: bind
      source: "${FAMILY_SURVIVAL_DATA_DIR}"   # supplied by the consumer

configuration:
  server_properties:
    motd: Family Minecraft Server
    max-players: 8

world:
  source:
    type: existing

secrets:
  curseforge_api_key:
    ref: secret-store/minecraft/curseforge

integrations:
  backup:
    provider: configured-backup-provider

  monitoring:
    provider: configured-monitoring-provider

approvals:
  eula_accepted: false
```

This is an illustrative environment-specific configuration.

Instance values, if instances are introduced, live in the worlds repository. They never name a host or a host path: secret references and host-specific variables are resolved by the consumer ([ADR-0003](../decisions/ADR-0003-consumer-independence.md)).

## Instance Overrides

Instance overrides should be constrained.

Normally permitted overrides may include:

- Host port mappings.
- Actual resource allocation.
- Server display name.
- Maximum players.
- Approved gameplay settings.
- Storage locations.
- Backup provider.
- Monitoring provider.
- Networking integration.
- Initial world source.

Overrides affecting resolved software or runtime identities should require a new resolution and release.

An instance must not silently become a materially different Deployment Pack.

## Instance Inventory

Future instance management may track:

- Instance identifier.
- Deployed pack.
- Deployed release.
- Deployment target.
- Current status.
- Deployment timestamp.
- Configuration checksum.
- World identifier.
- Backup status.
- Last successful validation.
- Drift status.
- Upgrade availability.

The initial implementation does not require a centralized instance database.

Instance configuration and deployment records may be maintained as YAML in the worlds repository ([architecture: Environment and Instance Inventory](system-architecture.md#environment-and-instance-inventory)).

---

# Deployment Planning and Execution

## Deployment Modes

The system should distinguish planning from execution.

| Mode | Responsibility |
|---|---|
| Inspect | Read existing configuration and state |
| Validate | Check pack or instance requirements |
| Resolve | Select exact runtime and software identities |
| Render | Generate deployment artifacts |
| Plan | Compare desired and existing configuration |
| Test | Validate in an isolated environment |
| Deploy | Apply an authorized deployment |
| Upgrade | Apply an authorized release transition |
| Rollback | Restore an approved previous state |
| Remove | Remove an instance while protecting persistent data |

[roadmap.md](../roadmap.md) decides which modes are built when.

The assistant's part of Deploy, Upgrade, Rollback, and Remove ends at a plan and rendered artifacts. Applying them to a host is carried out by a driver ([server management: drivers](server-management.md#drivers-decided); [ADR-0003](../decisions/ADR-0003-consumer-independence.md); [architecture: Deployment Artifacts Remain Independent](system-architecture.md#deployment-artifacts-remain-independent)).

## Deployment Plan

A deployment plan should report:

- Target instance.
- Current deployed release.
- Desired release.
- Runtime changes.
- Container changes.
- Software changes.
- Configuration changes.
- Resource changes.
- Network changes.
- Storage changes.
- Required integrations.
- Required secrets.
- Expected interruptions.
- Required backup operations.
- Destructive operations.
- Validation requirements.

A deployment plan must not itself modify production infrastructure.

## Deployment Execution Requirements

Before applying a production deployment:

- Validate the release.
- Verify required artifacts.
- Verify target configuration.
- Verify authorization.
- Verify available resources.
- Verify required persistent storage.
- Verify required backup availability.
- Verify EULA acceptance.
- Verify required integrations.
- Review destructive changes.
- Record the approved deployment plan.

Production execution should consume a validated plan. The plan records these checks; a driver applies it ([server management: drivers](server-management.md#drivers-decided); [ADR-0003](../decisions/ADR-0003-consumer-independence.md)).

## Manual Deployment Support

See [architecture: Deployment Artifacts Remain Independent Deployment Artifacts Remain Independent](system-architecture.md#deployment-artifacts-remain-independent).

---

# Operational Integrations

Integrations are expressed as requirements the assistant can validate and record. They never tie the assistant to a particular consumer's hosts, schedulers, or panels ([ADR-0003](../decisions/ADR-0003-consumer-independence.md)).

## Provider-Independent Integration Model

Deployment Packs should describe operational requirements without embedding assumptions about particular infrastructure products.

Potential integration categories include:

- Backup.
- Monitoring.
- Metrics.
- Logging.
- DNS.
- Reverse proxy.
- Notifications.
- Inventory.
- Secret management.
- Storage provisioning.
- Network configuration.

Example:

```yaml
integrations:
  backup:
    required: true

    capabilities:
      - persistent-world-backup
      - pre-upgrade-backup

  monitoring:
    required: false

    capabilities:
      - server-health
      - performance-metrics

  dns:
    required: false
```

The Deployment Instance selects the concrete providers.

## Integration Provider Examples

| Capability | Possible Implementations |
|---|---|
| Backup | ZFS, restic, filesystem backup tooling |
| Monitoring | Prometheus, alternative monitoring platforms |
| Logging | Loki, syslog, other log collectors |
| DNS | Local DNS, external DNS provider |
| Notifications | Slack, Pushover, email |
| Storage | Local SSD, ZFS dataset, approved storage provider |
| Secret management | Environment-specific secret store |
| Inventory | Infrastructure inventory or configuration repository |

The pack should not require a specific implementation unless its functionality genuinely depends on that implementation.

## Lifecycle Hooks

Hooks allow operational integrations to react to deployment lifecycle events.

| Event | Purpose |
|---|---|
| `pre-resolve` | Verify required inputs |
| `post-resolve` | Record resolved metadata |
| `pre-render` | Validate rendering prerequisites |
| `post-render` | Generate additional artifacts |
| `pre-deploy` | Verify infrastructure readiness |
| `post-deploy` | Register operational integrations |
| `pre-upgrade` | Create backups and verify readiness |
| `post-upgrade` | Validate and refresh integrations |
| `pre-rollback` | Verify recovery prerequisites |
| `post-rollback` | Validate restored environment |
| `pre-remove` | Protect persistent state |
| `post-remove` | Remove obsolete registrations |

The initial system should define lifecycle contracts without requiring a comprehensive hook execution framework.

## Hook Registration

Hooks should be registered implementations rather than arbitrary shell commands embedded in packs. Pack definitions are declarative and untrusted until validated ([architecture: Deployment Pack Sources](system-architecture.md#deployment-pack-sources)).

Example:

```yaml
hooks:
  post-deploy:
    - integration: monitoring
      action: register-server
      required: false

  pre-upgrade:
    - integration: backup
      action: create-recovery-point
      required: true
```

The selected provider implements the action.

The pack declares that the action is required.

## Hook Execution Requirements

Hooks should be:

- Explicitly registered.
- Versioned.
- Independently testable.
- Idempotent where practical.
- Observable.
- Subject to authorization.
- Able to report failures.

Required hook failures must prevent the deployment from being reported as fully successful.

Optional hook failures should produce explicit warnings.

## Integration Approach

The first integration work should:

- Define integration requirement schemas.
- Define lifecycle event contracts.
- Validate required provider availability.
- Provide manual execution guidance when automated providers are unavailable.

Implement concrete integrations only when needed by actual deployments.

Avoid recreating a general-purpose infrastructure automation framework.

[roadmap.md](../roadmap.md) decides when integrations are built.

---

# Verification and Validation

## Validation Layers

| Layer | Responsibility |
|---|---|
| Schema validation | Verify structured configuration |
| Reference validation | Verify referenced projects and profiles |
| Semantic validation | Verify meaningful configuration relationships |
| Software compatibility | Verify releases, loaders, dependencies |
| Runtime validation | Verify server implementation and Java compatibility |
| Artifact validation | Verify availability and hashes |
| Container validation | Verify image compatibility |
| Rendering validation | Verify generated deployment configuration |
| Startup validation | Verify successful server startup |
| Gameplay validation | Verify intended features |
| Operational validation | Verify backup and monitoring requirements |

Each layer provides a different level of confidence.

## Static Validation

Static validation should identify:

- Invalid schemas.
- Duplicate identifiers.
- Missing profile references.
- Unsupported providers.
- Unsupported content modes.
- Incompatible server implementations.
- Incompatible loader requirements.
- Invalid resource quantities.
- Invalid network ports.
- Invalid storage declarations.
- Conflicting configuration values.
- Missing required secrets.
- Missing required operational providers.
- Unresolved required software.
- Invalid deployment locks.

## Rendering Validation

Generated deployment artifacts should be validated using appropriate tools.

For Docker Compose deployments, this should include applicable Compose configuration validation.

The renderer should verify:

- Valid YAML.
- Required image identity.
- Valid environment configuration.
- Required storage mounts.
- Correct port protocols.
- Correct resource settings.
- Required software installation configuration.
- Absence of unresolved mandatory template values.
- Absence of committed secrets.

Environment-specific placeholders may remain in reusable artifacts when explicitly documented and validated before instance deployment.

## Isolated Test Deployment

A test deployment should use disposable world data and isolated resources.

Suggested procedure:

1. Render deployment artifacts.
2. Validate generated configuration.
3. Resolve required permitted artifacts.
4. Verify available hashes.
5. Start the Minecraft container.
6. Wait for documented server readiness.
7. Verify the expected Minecraft version.
8. Verify the expected server implementation.
9. Verify the selected mod loader.
10. Verify required software loading.
11. Inspect server logs.
12. Verify network status.
13. Verify persistence behavior where applicable.
14. Validate required gameplay capabilities where practical.
15. Stop the test environment cleanly.
16. Record results.

## Runtime Acceptance Levels

| Level | Description |
|---|---|
| `schema-validated` | Definition structure is valid |
| `resolved` | Exact required runtime and software selected |
| `render-validated` | Deployment artifacts validate |
| `startup-validated` | Server starts successfully |
| `software-validated` | Expected software loading verified |
| `connection-validated` | Required client connection demonstrated |
| `functionally-validated` | Required gameplay functionality tested |
| `production-validated` | Successfully operated in an approved environment |

Do not collapse these levels into a single ambiguous claim of compatibility.

## Validation Report Example

```yaml
schema_version: 1

pack:
  id: family-survival
  release: 1.0.0

result: passed

checks:
  schema:
    status: passed

  software_resolution:
    status: passed

  container_resolution:
    status: passed

  compose_validation:
    status: passed

  server_startup:
    status: passed

  required_mod_loading:
    status: passed

  client_connection:
    status: not-tested

  gameplay:
    status: not-tested

  backup_integration:
    status: not-tested

warnings:
  - Client connection has not been independently tested.
  - Full gameplay validation remains incomplete.
```

The overall result must be computed from the pack's required checks.

If client connection or backup integration is required, an untested result must prevent the relevant release from being marked fully validated.

This report is illustrative and does not represent an executed deployment.

## Validation Evidence

Retain applicable evidence:

- Test environment identity.
- Minecraft version.
- Container image digest.
- Software manifest checksum.
- Configuration checksum.
- Server logs.
- Startup status.
- Loaded mod or plugin inventory.
- Client connection results.
- Gameplay test results.
- Test duration.
- Provider versions.
- Remaining warnings.

Evidence must be tied to the specific resolved environment.

A successful test of one release must not automatically validate another release.

---

# Upgrade and Rollback Management

## Upgrade Principles

Minecraft upgrades may affect both executable software and persistent world data.

Upgrades must be treated as controlled changes rather than ordinary container replacements.

Do not automatically update production Minecraft installations to the latest available version.

## Upgrade Workflow

```text
Inspect Current Release
          |
          v
Discover Candidate Updates
          |
          v
Evaluate Compatibility
          |
          v
Resolve Candidate Release
          |
          v
Generate Upgrade Plan
          |
          v
Test Against Disposable or Copied World
          |
          v
Create Verified Recovery Point
          |
          v
Obtain Required Approval
          |
          v
Deploy Updated Release
          |
          v
Validate Updated Environment
```

## Upgrade Plan Contents

An upgrade plan should identify:

- Minecraft version changes.
- Server implementation changes.
- Loader changes.
- Container image changes.
- Added software.
- Removed software.
- Updated software.
- Dependency changes.
- Configuration changes.
- Client compatibility changes.
- World-format risks.
- Resource requirement changes.
- Backup requirements.
- Rollback limitations.

## Mod Removal Risks

Removing mods may invalidate existing world content.

Potential consequences include:

- Missing blocks.
- Missing items.
- Invalid entities.
- Lost mod-specific storage.
- Broken gameplay systems.
- Missing dimensions.
- World-loading failures.

The system should flag removal of world-affecting software as a potentially destructive operation.

## Rollback Requirements

Rollback must account for:

- Previous container image.
- Previous server runtime.
- Previous mod loader.
- Previous software artifacts.
- Previous configuration.
- Previous compatible world state.

A software rollback alone may be insufficient after a world upgrade.

The previous runtime must not be started against incompatible upgraded world data.

Restore the appropriate recovery point when required.

## Release Comparison

The assistant should provide a structured release comparison.

Example output categories:

```text
Runtime changes:
  Minecraft version changed.

Software changes:
  3 mods updated.
  1 mod added.
  1 dependency removed.

Configuration changes:
  Simulation distance reduced.

Operational requirements:
  Backup required.
  Client update required.

Risks:
  World upgrade may prevent software-only rollback.
```

The comparison should support both human-readable and machine-readable output.

---

# Agent Skills

## Recommended Deployment Skills

| Skill | Responsibility |
|---|---|
| `minecraft-deployment-pack-discovery` | Find existing packs suitable for requirements |
| `minecraft-deployment-pack-design` | Design complete reusable environments |
| `minecraft-deployment-pack-management` | Maintain pack definitions and releases |
| `minecraft-deployment-resolution` | Resolve exact runtime and software requirements |
| `minecraft-server-deployment` | Render and deploy approved environments |
| `minecraft-deployment-validation` | Validate generated and running deployments |
| `minecraft-server-upgrade` | Plan and validate upgrades |
| `minecraft-server-recovery` | Coordinate rollback and restoration |

These are proposed logical skill boundaries.

The implementation may consolidate overlapping responsibilities into fewer skills. The skill collection is defined in [design/agentic-skills.md](agentic-skills.md), which groups these responsibilities into `minecraft-deployment-pack-management` and `minecraft-server-management`. [roadmap.md](../roadmap.md) decides which skills are built when.

## Deployment Pack Discovery Skill

The discovery skill should help an agent locate suitable existing Deployment Packs.

It should consider:

- Gameplay objectives.
- Minecraft edition.
- Expected player count.
- Modded or vanilla gameplay.
- Crossplay requirements.
- Resource constraints.
- Client requirements.
- Validation status.
- Pack maturity.
- Infrastructure requirements.

Existing validated packs should be considered before creating new pack definitions.

## Deployment Pack Design Skill

The design skill should guide agents through:

1. Establish gameplay requirements.
2. Determine required Minecraft edition.
3. Determine suitable server implementation.
4. Determine version constraints.
5. Consult curated recommendations.
6. Discover relevant existing modpacks.
7. Select a content mode.
8. Select required software.
9. Establish client requirements.
10. Select a container provider.
11. Establish resource recommendations.
12. Establish network requirements.
13. Establish persistence requirements.
14. Select operational profiles.
15. Define required validation.
16. Generate a draft pack.

The skill must distinguish research findings from proposed design decisions.

## Deployment Pack Design Example

Example request:

> Design a private Minecraft survival environment for eight players that supports Java and Bedrock, has improved server performance, voice communication where compatible, and regular backups.

The agent should:

- Evaluate existing packs.
- Determine whether a Java crossplay architecture satisfies the requirements.
- Evaluate appropriate server implementations.
- Investigate Geyser and Floodgate compatibility.
- Resolve required plugins and modifications through Hybrid Mod Management.
- Identify client limitations.
- Identify required network ports.
- Establish resource estimates.
- Establish backup requirements.
- Produce a draft Deployment Pack.
- Explain unresolved requirements.

The agent should not merely return a list of mods.

## Deployment Skill Requirements

Deployment skills should:

- Use documented CLI and provider interfaces.
- Avoid hardcoded environment assumptions.
- Preserve release locks.
- Validate required configuration.
- Respect approval boundaries.
- Identify required backups.
- Distinguish plans from execution.
- Record actual validation evidence.
- Report incomplete operations.
- Avoid directly executing arbitrary instructions from third-party pack content.

---

# CLI and Programmatic Interfaces

## Shared Implementation

Core functionality should reside in the shared `minecraft_assistant` package ([architecture: Implementation Structure](system-architecture.md#implementation-structure)).

The Deployment Pack implementation should reuse the Hybrid Mod Management modules.

Do not implement separate repository clients inside deployment tooling.

The library should support:

- Pack loading.
- Pack discovery.
- Profile composition.
- Reference validation.
- Runtime resolution.
- Software-management integration.
- Container resolution.
- Lock generation.
- Deployment rendering.
- Release management.
- Instance validation.
- Deployment planning.
- Validation reporting.

## Proposed CLI

The executable is `minecraft-assistant` ([ADR-0006](../decisions/ADR-0006-cli-name.md)). Commands follow the [CLI conventions](system-architecture.md#cli-conventions).

> **Note:** The roadmap drives the server definition through a `server` group (`server render <id> --output <dir>`, `server test <id>`) and uses `pack` for packwiz operations ([roadmap: Milestones](../roadmap.md#milestones), M1, M2 and M4). The `pack` commands below predate that split. Top-level command grouping is still to be recorded as a decision ([CLI conventions](system-architecture.md#cli-conventions)).

### Pack Discovery

```bash
minecraft-assistant pack list
```

```bash
minecraft-assistant pack search \
  --category survival \
  --edition java
```

```bash
minecraft-assistant pack show family-survival
```

### Pack Validation

```bash
minecraft-assistant pack validate family-survival
```

### Pack Resolution

```bash
minecraft-assistant pack resolve family-survival \
  --output pack.lock.yaml
```

### Pack Rendering

```bash
minecraft-assistant pack render family-survival \
  --lock pack.lock.yaml \
  --output ./build/family-survival
```

### Pack Testing

```bash
minecraft-assistant pack test \
  ./build/family-survival
```

### Release Management

```bash
minecraft-assistant release create family-survival \
  --build ./build/family-survival
```

```bash
minecraft-assistant release compare \
  family-survival@1.0.0 \
  family-survival@1.1.0
```

### Instance Validation

```bash
minecraft-assistant instance validate \
  ./instances/family-survival-primary.yaml
```

### Instance Rendering

```bash
minecraft-assistant instance render \
  ./instances/family-survival-primary.yaml
```

### Deployment Planning

```bash
minecraft-assistant instance plan \
  ./instances/family-survival-primary.yaml
```

### Execution

Applying a plan to a host (deploy, upgrade, rollback) is carried out by a driver; the assistant decides the order and checks the result ([server management: drivers](server-management.md#drivers-decided); [ADR-0003](../decisions/ADR-0003-consumer-independence.md)).

These commands are proposed interfaces, not existing implementations.

Command naming should be consistent with the Hybrid Mod Management commands.

## CLI Requirements

General CLI behavior (output streams, `--json`, exit codes, non-interactive operation, refusals) follows the [CLI conventions](system-architecture.md#cli-conventions). Deployment commands additionally require:

- Explicit errors.
- Source provenance.
- Artifacts written only to an explicitly supplied output path ([ADR-0003](../decisions/ADR-0003-consumer-independence.md)).
- Dry-run support.
- No implicit production deployment.
- No implicit version upgrades.
- No embedded credentials.
- Explicit reporting of unresolved requirements.

## MCP Integration

MCP is optional and a later extension ([roadmap: Later extensions](../roadmap.md#later-extensions)).

A future MCP server may expose:

- Pack search.
- Pack inspection.
- Pack validation.
- Runtime resolution.
- Deployment planning.
- Deployment artifact rendering.
- Release comparison.
- Instance status.
- Validation report retrieval.

MCP must reuse the existing package.

Initially, expose read-only and planning operations before introducing privileged execution.

---

# Security and Operational Boundaries

## Software Supply Chain

Minecraft mods, plugins, server implementations, container images, and installers may execute arbitrary code within their assigned environments.

Deployment Packs must treat all such components as software dependencies.

Required considerations include:

- Trusted upstream sources.
- Verified project identity.
- Exact version selection.
- Artifact integrity.
- Distribution permissions.
- Restricted privileges.
- Isolated testing.
- Controlled updates.
- Independent backups.

## Secret Management

Secrets must not be committed to:

- Pack definitions.
- Profiles.
- Knowledge documents.
- Agent Skills.
- Public deployment releases.
- Generated documentation.
- Validation reports.
- Logs.

Deployment Instances may reference externally managed secrets.

The actual secret-resolution mechanism belongs to the deployment environment. See also [architecture: Secret Management](system-architecture.md#secret-management).

## Authentication and Network Security

Default private-server configurations should prefer:

- Java online-mode authentication.
- Explicit whitelist management.
- Restricted operator privileges.
- Explicit crossplay authentication configuration.
- Minimal public network exposure.
- Private management interfaces.
- No publicly exposed RCON.
- Explicit EULA acceptance.

Any exceptions must be intentional and validated.

## EULA Acceptance

The system must require explicit Minecraft EULA acceptance from the operator.

Do not automatically accept the EULA on behalf of the operator.

The acceptance state belongs to the deployment context rather than a generic public pack definition.

## Container Security

Container deployments should:

- Avoid privileged container execution unless specifically justified.
- Avoid mounting the Docker socket into Minecraft containers.
- Avoid unnecessary host filesystem access.
- Restrict exposed ports.
- Avoid embedding credentials in images.
- Use appropriate runtime permissions.
- Support resource limits.
- Use approved container images.

Provider-specific user and filesystem permission settings should be validated rather than applied blindly.

Pack definitions cannot authorize privileged containers or arbitrary host mounts ([architecture: Deployment Pack Sources](system-architecture.md#deployment-pack-sources)).

## Destructive Operations

The following require independent authorization:

- Deleting persistent storage.
- Replacing production world data.
- Resetting dimensions.
- Removing world-affecting mods.
- Performing potentially incompatible upgrades.
- Downgrading Minecraft versions.
- Restoring world backups.
- Overwriting instance configuration.
- Removing deployment instances and their data.

Agent instructions do not constitute technical enforcement.

---

# Observability

## Deployment Operation Records

Record structured information about deployment operations.

| Field | Purpose |
|---|---|
| Operation ID | Identify execution |
| Pack ID | Identify reusable definition |
| Release | Identify desired environment |
| Instance ID | Identify installation |
| Operation type | Resolve, render, deploy, upgrade, rollback |
| Actor | Identify responsible administrator or agent |
| Tool version | Establish reproducibility |
| Provider version | Identify execution implementation |
| Configuration hash | Identify effective configuration |
| Software manifest hash | Identify installed software |
| Container image digest | Identify container runtime |
| Approval reference | Record authorization |
| Backup reference | Record recovery point |
| Result | Record operation outcome |
| Validation status | Record verification outcome |

## Suggested Metrics

Potential metrics include:

- Number of maintained packs.
- Number of validated releases.
- Resolution success rate.
- Rendering success rate.
- Deployment success rate.
- Server startup duration.
- Runtime validation failures.
- Upgrade failure rate.
- Configuration drift.
- Backup age.
- Server availability.
- Memory utilization.
- CPU utilization.
- Minecraft tick performance.

The assistant should integrate with existing observability providers rather than require a new monitoring platform.

## Configuration Drift

A future drift-detection capability may compare:

- Deployed image identity.
- Server runtime identity.
- Installed software.
- Managed configuration.
- Selected release.
- Effective instance overrides.

Drift should be reported before automatically attempting reconciliation.

Runtime-generated files and user-owned configuration must be excluded from inappropriate drift comparisons.

---

# Reference Deployment Packs

## Initial Pack Catalog

The initial pack catalog should contain a manageable number of representative environments.

| Pack | Purpose | Runtime |
|---|---|---|
| Vanilla Survival | Baseline survival server | Vanilla |
| Fabric Performance | Lightweight optimized server | Fabric |
| Paper Survival | Plugin-based survival environment | Paper |
| Paper Crossplay | Java and Bedrock multiplayer | Paper + Geyser |
| Creative Workshop | Building and structure management | Fabric or Paper |
| Vanilla Plus | Enhanced vanilla-style gameplay | Compatible loader |
| Technology Survival | Industrial automation and progression | Compatible modpack |
| Adventure Survival | Exploration and expanded gameplay | Compatible modpack |
| Managed Modpack Example | Demonstrate packwiz integration | Compatible loader |
| Upstream Modpack Example | Demonstrate third-party distribution | Inherited runtime |

These are bundled reference definitions (`core:`), which stay few; gameplay-specific packs belong in worlds repositories ([architecture: Deployment Pack Sources](system-architecture.md#deployment-pack-sources)). [roadmap.md](../roadmap.md) decides which are built when.

## Reference Pack A — Vanilla Survival

### Purpose

Demonstrate the minimum complete deployment lifecycle.

### Characteristics

- Minecraft Java Edition.
- Vanilla server.
- No additional mods.
- Persistent world storage.
- Authentication enabled.
- Private-server defaults.
- Standard backup requirements.
- Compatible vanilla clients.

### Architectural Value

Validates:

- Pack schema.
- Runtime resolution.
- Container resolution.
- Compose generation.
- Instance configuration.
- Server startup.
- Persistent storage.

This should be the first successfully implemented pack.

## Reference Pack B — Fabric Performance

### Purpose

Demonstrate explicit mod selection and client/server separation.

### Candidate Content

- Fabric API where required.
- Lithium.
- FerriteCore.
- Spark.
- Sodium as a recommended client enhancement.
- Iris as an optional client enhancement.

### Architectural Value

Validates:

- Hybrid Mod Management integration.
- Mod resolution.
- Loader resolution.
- Dependency handling.
- Server/client manifest separation.
- Mod installation.
- Runtime software verification.

The exact content must be independently resolved and tested.

## Reference Pack C — Managed Modpack

### Purpose

Demonstrate deploying a locally maintained packwiz modpack.

### Architectural Value

Validates:

- Managed modpack references.
- Exact content preservation.
- Client and server installation.
- Modpack export.
- Prism Launcher compatibility.
- Reproducible deployment releases.

## Reference Pack D — Paper Crossplay

### Purpose

Demonstrate a complete private multiplayer environment supporting Java and Bedrock players.

### Candidate Content

- Paper.
- Geyser.
- Floodgate.
- LuckPerms.
- Chunky.
- Spark where compatible.

### Architectural Value

Validates:

- Plugin resolution.
- Multiple network protocols.
- Crossplay configuration.
- Authentication requirements.
- Optional client modifications.
- Operational integrations.

This should follow the initial validated Java and Fabric deployments.

## Reference Pack E — Creative Workshop

### Purpose

Provide a reusable environment for building, editing, and archiving Minecraft structures.

### Candidate Content

- WorldEdit.
- Litematica client profile.
- MiniHUD.
- Compatible supporting libraries.
- Performance enhancements.

### Architectural Value

Validates:

- Different client and server requirements.
- Creative gameplay defaults.
- Structure-management workflows.
- Optional client features.
- Managed configuration.

## Reference Pack F — Upstream Modpack

### Purpose

Deploy an existing third-party modpack without duplicating its software definition.

### Candidate Experiences

- Technology-oriented modpack.
- Adventure-oriented modpack.
- Vanilla-plus modpack.

### Architectural Value

Validates:

- Exact upstream modpack selection.
- Inherited Minecraft version.
- Inherited loader requirements.
- Server-pack acquisition.
- Distribution restrictions.
- Client compatibility.
- Resource recommendations.

Select a representative modpack with accessible, authorized server distribution and manageable test requirements.

---

# Delivery and Implementation

## Delivery Scope

This document describes the full intended capability. It does not define delivery scope.

What is built, in what order, and when it counts as done is defined only in [roadmap.md](../roadmap.md) ([ADR-0013](../decisions/ADR-0013-world-workflows-first.md), [ADR-0007](../decisions/ADR-0007-single-roadmap.md)):

- MVP scope, milestones, and Definition of Done: [roadmap: MVP](../roadmap.md#mvp).
- Profiles, releases, instances, additional providers, and other extensions: [roadmap: After the MVP](../roadmap.md#after-the-mvp).
- Open decisions and investigations: [roadmap: Open Decisions and Investigations](../roadmap.md#open-decisions-and-investigations).

## Implementation Technologies

The language, project tooling, CLI framework, data models, and supporting libraries are fixed by [ADR-0005](../decisions/ADR-0005-python-stack.md) and [architecture: Implementation Structure](system-architecture.md#implementation-structure). Rendering serializes Python data structures to YAML; there is no templating engine.

Component-specific choices:

| Responsibility | Preferred Technology |
|---|---|
| Software resolution | Hybrid Mod Management |
| Managed modpacks | packwiz |
| Container execution | Docker |
| Deployment artifacts | Docker Compose |
| Preferred Java container | itzg/minecraft-server |
| Preferred Java client | Prism Launcher |

Do not introduce separate frameworks for responsibilities the shared package already covers.

---

# Testing Requirements

## Unit Tests

Cover:

- Pack parsing.
- Schema validation.
- Profile loading.
- Configuration composition.
- Reference validation.
- Provider capability checks.
- Resource validation.
- Network validation.
- Storage validation.
- Software manifest integration.
- Lock generation.
- Compose rendering.
- Instance overrides.
- Release comparison.

## Integration Tests

Cover applicable integrations:

- Hybrid Mod Management.
- Modrinth and CurseForge through the shared provider layer.
- packwiz.
- Container registry resolution.
- Docker Compose validation.
- Container startup.
- Minecraft readiness.
- Required software loading.
- Persistent storage behavior.
- Client manifest generation.

Network- or credential-dependent tests should report their prerequisites.

Do not substitute mocked API responses for claims of successful live integration.

## Negative Tests

Verify that the system rejects or reports:

- Unsupported Minecraft versions.
- Incompatible mod loaders.
- Invalid server implementations.
- Missing software artifacts.
- Required dependency conflicts.
- Unsupported container providers.
- Missing credentials.
- Invalid image references.
- Invalid resource settings.
- Missing persistent storage requirements.
- Unknown required execution-side metadata.
- Invalid configuration overrides.
- Unresolved mandatory requirements.
- Missing approval for destructive operations.

## Reproducibility Tests

Verify:

- Stable lock interpretation.
- Deterministic configuration rendering.
- Exact software identity preservation.
- Exact container identity preservation.
- Stable profile composition.
- Stable artifact checksums where applicable.
- No automatic version changes during ordinary deployment.
- Reuse of a release across multiple instance configurations.

## Security Tests

Verify:

- No committed credentials.
- Redacted secret handling.
- Rejection of unauthorized provider options.
- Rejection of path traversal in imported artifacts.
- Rejection of unregistered executable hooks.
- Protection of persistent storage.
- No automatic EULA acceptance.
- No unintended management port exposure.

---

# End-to-End Acceptance Criteria

These scenarios describe acceptance of the full capability. The acceptance criteria for what is being built now are the milestones and Definition of Done in [roadmap: MVP](../roadmap.md#mvp). Scenarios involving releases or instances depend on later extensions ([roadmap: Later extensions](../roadmap.md#later-extensions)).

## Acceptance Scenario A — Vanilla Deployment

The implementation must demonstrate:

1. Load Vanilla Survival.
2. Validate the pack.
3. Resolve Minecraft and container identities.
4. Generate a Deployment Lock.
5. Render Docker Compose.
6. Create a disposable instance.
7. Start the server.
8. Verify readiness.
9. Verify persistent storage behavior.
10. Generate validation evidence.
11. Package a release.

## Acceptance Scenario B — Modded Deployment

The implementation must demonstrate:

1. Load a Fabric Performance pack.
2. Submit software requirements to Hybrid Mod Management.
3. Resolve exact compatible releases.
4. Resolve dependencies.
5. Separate client and server manifests.
6. Resolve the loader and container.
7. Render deployment artifacts.
8. Start the server.
9. Verify required mod loading.
10. Generate a compatible client manifest.
11. Record validation evidence.

## Acceptance Scenario C — Managed Modpack

The implementation must demonstrate:

1. Reference an existing packwiz definition.
2. Preserve its exact software selections.
3. Resolve the deployment runtime.
4. Generate server installation configuration.
5. Generate or reference a client modpack export.
6. Start the server.
7. Verify expected software loading.
8. Produce Prism Launcher installation instructions.

Client runtime testing should be performed where the required installation and authorized account are available.

If client execution cannot be tested, the validation report must identify that limitation.

## Acceptance Scenario D — Reusable Instances

The implementation must demonstrate deploying or rendering the same release for two distinct instance configurations.

Example:

| Property | Instance A | Instance B |
|---|---|---|
| Release | Family Survival 1.0.0 | Family Survival 1.0.0 |
| Host port | 25565 | 25566 |
| Memory | 8 GiB | 12 GiB |
| Storage | Instance A volume | Instance B volume |
| World | Existing world | New world |
| Software selection | Identical | Identical |

The generic Deployment Release remains unchanged.

## Acceptance Scenario E — Upgrade Planning

The implementation must demonstrate:

- Comparing two releases.
- Identifying runtime changes.
- Identifying software changes.
- Identifying configuration changes.
- Reporting required backup operations.
- Reporting world compatibility concerns.
- Identifying required client updates.
- Producing a non-destructive upgrade plan.

Applying the upgrade to a host is carried out by a driver ([server management: drivers](server-management.md#drivers-decided); [ADR-0003](../decisions/ADR-0003-consumer-independence.md)).

---

# Implementation Agent Instructions

General instructions for implementation agents are in [design/directive.md](directive.md). Build order is defined by the milestones in [roadmap: Milestones](../roadmap.md#milestones). The constraints below are specific to this component.

## Architectural Constraints

The implementation agent must not:

- Reimplement the curated mod catalog.
- Reimplement Modrinth and CurseForge repository clients.
- Reimplement packwiz.
- Create a competing modpack format.
- Create unnecessary database infrastructure.
- Require MCP for deployment functionality.
- Embed private infrastructure assumptions in generic packs.
- Reference, detect, or write into any particular infrastructure, or write files anywhere but an explicitly supplied path or the server's own folder in the worlds repository ([ADR-0003](../decisions/ADR-0003-consumer-independence.md)).
- Silently resolve newer software during rendering.
- Claim unsupported container capabilities.
- Commit credentials.
- Automatically accept the Minecraft EULA.
- Execute arbitrary third-party hooks.
- Modify production infrastructure during tests.
- Claim compatibility that has not been established.
- Claim validation that was not performed.
- Create speculative abstractions without practical justification.

## Decisions Requiring Investigation

Open investigations scheduled for a milestone are tracked in [roadmap: Open Decisions and Investigations](../roadmap.md#open-decisions-and-investigations), which is authoritative. This table lists the component's open questions and where the roadmap already tracks them.

| Question | Required Investigation | Roadmap [Identified Capability Gap](#identified-capability-gap) |
|---|---|---|
| Container configuration | Verify supported itzg configuration mechanisms | — |
| Minecraft runtime pinning | Establish exact server binary and build resolution | — |
| Loader pinning | Establish exact supported loader installation | — |
| Image digests | Determine architecture-aware image resolution | Image digest capture across architectures |
| Software installation | Determine exact-artifact installation strategy | Server mod list source; itzg datapack detection |
| packwiz integration | Verify managed server and client installation | Pinning the packwiz binary version |
| Upstream modpacks | Determine authorized server distribution handling | — |
| Configuration ownership | Determine safe provider-specific reconciliation | — |
| Client exports | Verify Prism-compatible distribution | — |
| Runtime testing | Establish reliable server readiness checks | Readiness and loaded-mod detection from itzg logs |
| Software verification | Determine how loaded mods and plugins are verified | Readiness and loaded-mod detection from itzg logs |
| Persistent storage | Establish safe instance initialization behavior | — |
| Resource configuration | Verify provider-supported memory and CPU semantics | — |
| Hook contracts | Establish minimal future integration interface | — |
| Naming | Determine final terminology. The executable name is decided ([ADR-0006](../decisions/ADR-0006-cli-name.md)). | Deployment Pack terminology |

Investigation findings must remain separate from resulting architectural decisions. Decisions are recorded in [decisions/](../decisions/README.md).

## Implementation Documentation

Maintain documentation covering:

- Deployment Pack authoring.
- Domain model.
- Schema definitions.
- Profiles.
- Configuration precedence.
- Runtime resolution.
- Container provider capabilities.
- Deployment locking.
- Docker Compose rendering.
- Client compatibility.
- Release management.
- Instance configuration.
- Validation.
- Security.
- Upgrade planning.
- Known limitations.
- CLI usage.
- Agent Skills.

Avoid duplicating detailed upstream documentation.

Reference the relevant upstream documentation and describe assistant-specific behavior.

---

# Architectural Decisions Summary

## Technology Decisions

Decisions are recorded individually in [decisions/](../decisions/README.md). They take precedence over this table where the two overlap.

| Responsibility | Preferred Implementation |
|---|---|
| Repositories | `minecraft-assistant` + one worlds repository ([ADR-0002](../decisions/ADR-0002-two-repositories.md)) |
| Pack sources | `core:` reference definitions and `worlds:` ([architecture: Deployment Pack Sources](system-architecture.md#deployment-pack-sources)) |
| Infrastructure | Unknown to the assistant; reached only through drivers ([ADR-0003](../decisions/ADR-0003-consumer-independence.md)) |
| Software discovery | Hybrid Mod Management |
| Curated software knowledge | Hybrid Mod Management |
| Modpack definitions | packwiz |
| Environment definition | Deployment Pack YAML |
| Reusable defaults | Profiles |
| Configuration validation | JSON Schema and semantic validation |
| Runtime resolution | Deployment resolver |
| Exact software selection | Hybrid Mod Management manifests (server mod list generated from packwiz: [ADR-0008](../decisions/ADR-0008-server-mods-from-packwiz.md), draft) |
| Complete environment locking | Deployment Lock |
| Container translation | Container provider |
| Java server container | itzg/minecraft-server |
| Future native Bedrock container | itzg/minecraft-bedrock-server |
| Deployment artifacts | Docker Compose |
| Client launcher | Prism Launcher |
| Client distribution | `.mrpack`, packwiz, or upstream release references |
| Published environments | Immutable Deployment Releases (later extension) |
| Environment-specific configuration | Deployment Instances (later extension); host-specific values supplied by the consumer |
| Operational integrations | Provider-independent contracts |
| Lifecycle extensions | Registered hooks |
| Agent instructions | Agent Skills |
| Human and agent access | Shared CLI, `minecraft-assistant` ([ADR-0006](../decisions/ADR-0006-cli-name.md)) |
| Structured agent access | Optional MCP |
| Implementation stack | Python, uv, Click, pydantic ([ADR-0005](../decisions/ADR-0005-python-stack.md)) |
| Version control | Git |
| Runtime verification | Isolated Minecraft test deployments |

## Conceptual Model

```text
Mod
    = Individual Minecraft modification

Modpack
    = Reproducible Minecraft software configuration

Collection
    = Curated projects grouped by purpose

Profile
    = Reusable configuration defaults

Deployment Pack
    = Complete reusable Minecraft environment

Deployment Lock
    = Exact resolved runtime and software identities

Deployment Release
    = Immutable deployable artifacts

Deployment Instance
    = Specific installation of a release

Provider
    = Concrete implementation of a required capability

World
    = Persistent gameplay state

Validation
    = Evidence that required functionality works
```

## Final Architectural Recommendation

Implement Deployment Packs as a reusable declarative layer above the Hybrid Mod Management system.

The Hybrid Mod Management system provides software knowledge, discovery, compatibility analysis, release selection, and reproducible modpack configuration.

Deployment Packs define how those software selections combine with Minecraft runtimes, Docker containers, configuration, resource requirements, networking, persistent storage, client requirements, and operational expectations.

Deployment Locks preserve exact resolved identities.

Deployment Releases provide immutable deployment artifacts and verification evidence.

Deployment Instances provide environment-specific configuration without reducing pack portability.

Container providers translate normalized requirements into executable deployment configuration.

Operational integrations connect deployments to existing infrastructure capabilities.

Agent Skills enable administrators and agents to discover, design, evaluate, resolve, maintain, and deploy these environments.

The architecture should enable requests such as:

> Recommend a lightweight Minecraft survival environment for my family.

And produce a relevant pack recommendation.

It should also enable:

> Create a new Minecraft deployment using a specific technology modpack, allocate 16 GB of memory, preserve the existing world, and generate the Docker Compose configuration.

And produce a resolved, validated deployment plan and deployable artifacts.

The system should remain usable by ordinary administrators without requiring an AI agent.

Agents should improve discovery, decision-making, configuration, and operational coordination without becoming mandatory components of the Minecraft runtime.

---

# References and Design Limitations

## Related Internal Design

- [Overall System Architecture](system-architecture.md).
- [Implementation Directive](directive.md).
- [Roadmap](../roadmap.md) and [decisions](../decisions/README.md).
- [Hybrid Mod Management](mod-management.md).
- [Agent Skills](agentic-skills.md).
- [Modded Clients and Launchers — Tool Evaluation](../evals/client-launchers.md).
- [World Converters — Tool Evaluation](../evals/world-converter-tools.md).
- [World Trimming Tools — Tool Evaluation](../evals/world-trimming-tools.md).
- [Structure Migration — Moving Buildings Between Worlds](../evals/structure-migration.md).
- [Agent Skills, MCP Servers, and Agentic Tooling — Technology Evaluation](../evals/agentic-tools.md).

## Upstream References

### Container Deployment

- https://github.com/itzg/docker-minecraft-server
- https://docker-minecraft-server.readthedocs.io/
- https://github.com/itzg/docker-minecraft-bedrock-server
- https://docs.docker.com/compose/

### Minecraft Runtime

- https://papermc.io/
- https://docs.papermc.io/
- https://fabricmc.net/
- https://neoforged.net/
- https://minecraftforge.net/

### Modpack Management

- https://packwiz.infra.link/
- https://github.com/packwiz/packwiz
- https://packwiz.infra.link/tutorials/installing/packwiz-installer/

### Client Management

- https://prismlauncher.org/
- https://github.com/PrismLauncher/PrismLauncher

### Crossplay

- https://geysermc.org/
- https://github.com/GeyserMC/Geyser
- https://github.com/GeyserMC/Floodgate

### World Management

- https://github.com/HiveGamesOSS/Chunker
- https://github.com/Querz/mcaselector
- https://github.com/pop4959/Chunky

### Operational Tools

- https://github.com/lucko/spark
- https://github.com/LuckPerms/LuckPerms

### Agentic Engineering

- https://agentskills.io/
- https://modelcontextprotocol.io/

### Configuration Standards

- https://yaml.org/
- https://json-schema.org/

## Design Limitations

This document defines a proposed architecture and implementation specification.

The following are proposed interfaces rather than existing Minecraft standards:

- Deployment Pack schema.
- Deployment Lock schema.
- Deployment Instance schema.
- Profile composition model.
- Container provider contract.
- Lifecycle hook contract.
- Release bundle structure.
- Proposed CLI commands.
- Deployment-specific Agent Skills.

The included Deployment Pack and Docker Compose examples are illustrative.

No example deployments were executed or validated as part of this design.

Exact runtime versions, software compatibility, container environment variables, image identities, supported installation mechanisms, resource requirements, and client exports require verification during implementation.

Delivery scope is defined in [roadmap.md](../roadmap.md), not here.

The executable name is decided ([ADR-0006](../decisions/ADR-0006-cli-name.md)). The final Deployment Pack name remains open ([roadmap: Open Decisions and Investigations](../roadmap.md#open-decisions-and-investigations)).
