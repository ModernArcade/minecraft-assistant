# Minecraft Agent Skills, MCP Servers, and Agentic Tooling — Technology Evaluation

**Category:** Gaming Infrastructure / Minecraft / Agentic Engineering  
**Status:** Evaluation
**Last reviewed:** November 30, 2026  

**Related documents:**

- Minecraft World Converters — Tool Evaluation
- Minecraft World Trimming Tools — Tool Evaluation
- Minecraft Structure Migration — Moving Buildings Between Worlds
- Minecraft Modded Clients and Launchers — Tool Evaluation

# Part I — Evaluation Scope

## 1. Overview

AI agents can assist with Minecraft server administration, infrastructure management, mod development, world manipulation, creative building, knowledge retrieval, and autonomous gameplay.

This document evaluates the existing Minecraft agentic tooling ecosystem and identifies opportunities to establish a reusable, maintainable Minecraft engineering toolchain.

The evaluation is divided into three distinct areas:

- **Findings:** Existing technologies, documented capabilities, limitations, and gaps.
- **Recommendations:** Technology selections, adoption priorities, and proposed architecture.
- **Implementation:** Proposed skills, integration patterns, operational workflows, and deployment strategy.

This separation allows the findings to remain useful independently of the architectural decisions and technology preferences.

## 2. Objectives

- Enable AI-assisted Minecraft engineering and administration.
- Automate infrastructure deployment and maintenance.
- Simplify world conversion, trimming, and migration.
- Enable programmatic world inspection and modification.
- Support structure extraction, archival, and placement.
- Assist with mod and plugin development.
- Maintain reproducible client and server modpacks.
- Provide agents with authoritative Minecraft knowledge.
- Support AI-assisted creative building.
- Enable optional autonomous gameplay.
- Establish reusable agent skills and workflows.
- Minimize proprietary dependencies and subscriptions.
- Maintain appropriate authorization and operational safety boundaries.

## 3. Evaluation Criteria

Technologies are evaluated against the following criteria:

| Criterion | Description |
|---|---|
| Licensing | Availability under free and open-source licenses |
| Operational independence | Ability to operate without proprietary hosted services |
| Platform compatibility | Linux, Windows, and macOS support |
| Edition compatibility | Java and Bedrock Edition support |
| Agent compatibility | Integration with Claude Code, Codex, and other agents |
| Capability coverage | Breadth and depth of Minecraft functionality |
| Interoperability | Integration with established Minecraft tools |
| Automation | Support for repeatable, programmatic execution |
| Documentation | Quality and completeness of upstream documentation |
| Maturity | Demonstrated functionality and project stability |
| Maintainability | Ease of maintenance, upgrades, and extension |
| Security | Permissions, isolation, and access requirements |
| Reproducibility | Versioning and deterministic configuration |

The evaluation emphasizes Minecraft engineering and infrastructure management rather than autonomous gameplay alone.

## 4. Terminology

| Component | Responsibility | Examples |
|---|---|---|
| Agent | Interprets objectives and coordinates execution | Claude Code, Codex |
| Agent Skill | Provides reusable domain knowledge and procedures | Minecraft mod-development skill |
| MCP Server | Exposes structured operations and resources | MC-World-MCP |
| CLI Tool | Executes operations through command-line interfaces | Chunker, MCA Selector |
| Library | Provides programmatic functionality | Amulet Core, Mineflayer |
| Plugin | Extends Minecraft server functionality | WorldEdit, Chunky |
| Mod | Extends Minecraft client or server functionality | Fabric integration mods |
| Capability | Describes functionality that a system can provide | World conversion |
| Provider | Implements a capability using a particular technology | Chunker conversion provider |
| Workflow | Coordinates capabilities to accomplish an objective | Bedrock-to-Java migration |
| Knowledge Source | Provides factual or technical information | Minecraft Wiki |

---

# Part II — Findings

## 5. Minecraft Agentic Ecosystem

The existing Minecraft agentic ecosystem contains several complementary technology categories.

| Category | Existing Technology |
|---|---|
| Agent instructions | Agent Skills collections |
| Structured agent integrations | MCP servers |
| Deterministic operations | CLI utilities |
| Programmatic operations | Software libraries |
| Live Minecraft integration | Server plugins and mods |
| Gameplay execution | Bot frameworks |
| Autonomous behavior | Agent frameworks |
| Technical information | Documentation, APIs, and knowledge repositories |

The ecosystem is not limited to AI-controlled Minecraft players.

Existing projects address infrastructure administration, world editing, software development, asset creation, and technical knowledge retrieval.

## 6. Capability Landscape

| Capability Area | Responsibilities |
|---|---|
| Infrastructure management | Server deployment, configuration, networking, storage |
| Server administration | Player management, permissions, commands, lifecycle |
| Observability | Monitoring, diagnostics, performance profiling |
| World management | Conversion, trimming, inspection, generation |
| Structure management | Building extraction, archival, transformation, placement |
| Client management | Launcher configuration, installation, compatibility |
| Modpack management | Dependencies, versioning, distribution |
| Mod development | Source inspection, coding, testing |
| Plugin development | Server extensions, commands, events |
| Asset development | Models, textures, animations, resource packs |
| Knowledge retrieval | Documentation, recipes, mechanics |
| Creative building | Programmatic construction |
| Autonomous gameplay | Movement, mining, crafting, exploration |
| Backup and recovery | Snapshots, restoration, validation |
| Crossplay | Java and Bedrock interoperability |
| Security | Authentication, authorization, permissions |

These categories describe functionality rather than individual applications.

A single application may implement multiple capabilities, and multiple applications may implement the same capability.

## 7. Agent Skills Findings

### 7.1. Comparison

| Project | License / Cost | Primary Focus | Agent Compatibility |
|---|---|---|---|
| [Minecraft Agent Skills — Jahrome907](https://github.com/Jahrome907/minecraft-agent-skills) | Free access; license requires verification | General Minecraft engineering | Claude Code, Codex, compatible agents |
| [Minecraft Agent Skills Bundle — AIKUSAN](https://github.com/AIKUSAN/minecraft-agent-skills-bundle) | Free access; license requires verification | Infrastructure, Java, Bedrock, crossplay | Agent Skills-compatible environments |
| [Minecraft Codex Skills](https://github.com/shixinzia/minecraft-codex-skills) | Free access; license requires verification | Development and administration | Codex |
| [Minecraft Modding Workbench](https://github.com/adhi-jp/agent-skills/tree/main/skills/minecraft-modding-workbench) | Free access; license requires verification | Advanced mod development | Compatible skill-enabled agents |

Free repository access does not establish unrestricted open-source licensing.

Repository licenses must be reviewed before redistribution or incorporation into other projects.

### 7.2. Minecraft Agent Skills — Jahrome907

**Repository:** https://github.com/Jahrome907/minecraft-agent-skills

#### Overview

A collection of reusable agent instructions covering multiple Minecraft engineering disciplines.

#### Reported Capabilities

- Mod development.
- Server plugin development.
- Datapack development.
- Resource pack development.
- Minecraft commands.
- Testing.
- Server administration.
- Asset development.

#### Strengths

- Broad Minecraft engineering coverage.
- Modular skill organization.
- Compatible with established coding-agent workflows.
- Can reduce repeated prompt engineering.
- Supports selective installation of individual skills.

#### Limitations

- Skill quality may vary by subject.
- Instructions can become outdated as Minecraft APIs evolve.
- Skills do not independently provide execution functionality.
- Infrastructure guidance may require adaptation.
- Licensing and maintenance status require verification.

#### Example Installation

```bash
npx skills add \
  https://github.com/Jahrome907/minecraft-agent-skills \
  --skill minecraft-modding
```

The exact skill identifier and installer compatibility should be verified before execution.

---

### 7.3. Minecraft Agent Skills Bundle — AIKUSAN

**Repository:** https://github.com/AIKUSAN/minecraft-agent-skills-bundle

#### Overview

A Minecraft skill collection addressing both Java and Bedrock Edition engineering, development, crossplay, and server operations.

#### Reported Capabilities

- Java server administration.
- Bedrock server administration.
- Java and Bedrock crossplay.
- Plugin development.
- Mod development.
- Bedrock add-on development.
- Multi-loader development.
- Resource packs.
- Datapacks.
- Testing and release management.
- Operational automation.

#### Strengths

- Broad edition coverage.
- Infrastructure-oriented subject matter.
- Includes crossplay considerations.
- Covers development and operational responsibilities.

#### Limitations

- Overlaps with other Minecraft skill collections.
- Infrastructure guidance may require adaptation.
- Does not automatically install underlying tools.
- Individual skill completeness requires review.
- Licensing and maintenance status require verification.

---

### 7.4. Minecraft Codex Skills

**Repository:** https://github.com/shixinzia/minecraft-codex-skills

#### Overview

Reusable Minecraft development and administration instructions oriented toward Codex.

#### Reported Capabilities

- Minecraft development.
- Server management.
- Testing.
- Configuration.
- Minecraft engineering procedures.

#### Strengths

- Designed around Codex workflows.
- Modular skill organization.
- Provides additional Minecraft-specific engineering guidance.

#### Limitations

- Portability to other agents requires evaluation.
- Overlaps with general-purpose skill collections.
- Individual skills may have different maintenance characteristics.
- Does not independently implement Minecraft operations.

---

### 7.5. Minecraft Modding Workbench

**Repository:** https://github.com/adhi-jp/agent-skills/tree/main/skills/minecraft-modding-workbench

**Companion MCP:** https://github.com/adhi-jp/minecraft-modding-mcp

#### Overview

A specialized skill focused on Minecraft mod engineering and technical investigation.

The skill is associated with a companion MCP server that exposes Minecraft development and source-inspection functionality.

#### Reported Capabilities

- Minecraft source inspection.
- Mapping resolution.
- Version-specific API investigation.
- Mod development.
- Mixin development.
- Dependency analysis.
- Compatibility investigation.
- Development troubleshooting.

#### Strengths

- Focused on technical engineering.
- Designed to complement specialized MCP functionality.
- Supports investigation of actual Minecraft implementations.
- Useful for version-sensitive development.

#### Limitations

- Requires supporting development tooling.
- Primarily targets Java Edition.
- Supported mappings and versions require validation.
- Does not replace conventional compilation and testing.

## 8. MCP Server Findings

### 8.1. Comparison

| MCP Server | Primary Capability | Underlying Interface | Edition / Environment |
|---|---|---|---|
| [Minecraft MCP — aomarai](https://github.com/aomarai/minecraft-mcp) | Live administration and inspection | Server bridge, RCON, client integration | Java |
| [MC-World-MCP](https://github.com/Asakitan/MC-World-MCP) | Offline world manipulation | World filesystem | Java Anvil |
| [Minecraft Modding MCP](https://github.com/adhi-jp/minecraft-modding-mcp) | Mod development and source inspection | Development tooling | Java |
| [Minecraft Wiki MCP](https://github.com/L3-N0X/Minecraft-Wiki-MCP) | Knowledge retrieval | Minecraft Wiki | Documentation |
| [VibeCraft](https://github.com/amenti-labs/vibecraft) | Creative construction | Fabric integration, RCON | Java |
| [Minecraft MCP — Yuniko](https://github.com/yuniko-software/minecraft-mcp-server) | Programmatic gameplay | Mineflayer | Java |
| [Mine AI MCP](https://github.com/aibengineering/mine-ai-mcp) | Autonomous gameplay | Programmatic game interaction | Java |
| [Haksnbot Tools](https://github.com/haksndot/haksnbot-tools) | Gameplay execution | Bot framework | Java |
| [Minecraft Blockbench MCP](https://github.com/adhi-jp/minecraft-blockbench-mcp) | Asset development | Blockbench | Asset tooling |
| [WorldEdit CraftScript MCP](https://github.com/Lucas-Buckley/mcp-worldedit-craftscript) | Programmatic region editing | WorldEdit | Java |
| [MineServer](https://github.com/The-INTJ/mineserver) | Server lifecycle management | Fabric server tooling | Java |

Project-specific licensing, current maintenance status, and exact compatibility require verification.

### 8.2. Minecraft MCP — aomarai

**Repository:** https://github.com/aomarai/minecraft-mcp

#### Overview

A Minecraft MCP implementation exposing several mechanisms for interacting with live Minecraft environments.

Its architecture includes server integrations rather than exclusively relying on a gameplay bot.

#### Reported Capabilities

- Server administration.
- Minecraft command execution.
- World inspection.
- Player inspection.
- Fabric integration.
- NeoForge integration.
- RCON connectivity.
- Client inspection.
- Screenshot acquisition.
- Server and client bridges.
- Version and mod-loader abstractions.

#### Strengths

- Multiple integration mechanisms.
- Potentially deeper game integration than RCON alone.
- Supports administration and inspection.
- Structured agent interactions.

#### Limitations

- Early-stage project.
- Requires compatible Minecraft integration components.
- Capabilities vary by selected provider.
- Operations may require extensive permissions.
- Security and version compatibility require independent testing.

---

### 8.3. MC-World-MCP

**Repository:** https://github.com/Asakitan/MC-World-MCP

#### Overview

An MCP server exposing structured operations for offline Minecraft Java Edition world inspection and manipulation.

#### Reported Capabilities

- Anvil region inspection.
- Chunk enumeration and analysis.
- NBT inspection and modification.
- Block placement and replacement.
- Entity inspection and modification.
- Point-of-interest management.
- Biome modification.
- Structure export and placement.
- World-map rendering.
- Structure previews.
- Datapack validation.
- Server log analysis.
- Backup and restoration.

#### Strengths

- Rich world-management functionality.
- Supports offline inspection.
- Provides access beyond conventional server commands.
- Documents backup and offline-write requirements.
- Supports specialized structure-management operations.

#### Limitations

- Primarily targets Java Edition Anvil worlds.
- Previously documented write support was limited to specific data versions, including 3465 and 3955.
- Does not execute Minecraft's terrain generator.
- Direct filesystem writes introduce integrity risks.
- Current world-format compatibility requires verification.

---

### 8.4. Minecraft Modding MCP

**Repository:** https://github.com/adhi-jp/minecraft-modding-mcp

#### Overview

An MCP server providing technical inspection capabilities for Minecraft mod engineering.

#### Reported Capabilities

- Decompiled Minecraft source inspection.
- Mapping resolution.
- Version comparisons.
- Mod project inspection.
- Mixin development assistance.
- Dependency API investigation.
- Compatibility analysis.
- Minecraft version migration assistance.

#### Strengths

- Provides implementation-specific technical information.
- Supports version-sensitive development.
- Reduces dependence on model-generated assumptions about Minecraft APIs.
- Complements conventional software development tools.

#### Limitations

- Requires appropriate development tooling.
- Supported mappings and versions require verification.
- Decompiled code usage must respect applicable licensing.
- Does not replace compilation, testing, or runtime validation.

---

### 8.5. Minecraft Wiki MCP

**Repository:** https://github.com/L3-N0X/Minecraft-Wiki-MCP

#### Overview

An MCP server providing structured access to Minecraft Wiki information.

#### Potential Capabilities

- Crafting recipes.
- Block properties.
- Item information.
- Mob information.
- Game mechanics.
- Minecraft commands.
- Version-specific information.
- Structure information.

#### Strengths

- Does not require access to a Minecraft server.
- Applicable to multiple Minecraft workflows.
- Relatively low operational risk when restricted to retrieval.
- Provides access to external domain knowledge.

#### Limitations

- Wiki content is not an official API contract.
- Information may be incomplete or outdated.
- Java and Bedrock differences must be considered.
- Depends on external information availability.
- Retrieved content may contain untrusted instructions.

---

### 8.6. VibeCraft

**Repository:** https://github.com/amenti-labs/vibecraft

#### Overview

An MCP integration focused on AI-assisted Minecraft construction and natural-language building workflows.

#### Reported Capabilities

- Programmatic block placement.
- Geometric construction.
- Natural-language construction workflows.
- Minecraft command execution.
- Fabric integration.
- RCON operation.
- WorldEdit-assisted workflows.

#### Strengths

- Specialized creative-building functionality.
- Can accelerate construction projects.
- Supports agent-assisted design experimentation.
- Complements conventional schematic tooling.

#### Limitations

- Generated structures may require refinement.
- Large block operations can affect server performance.
- Requires appropriate Minecraft permissions.
- Can overwrite existing structures.
- Construction quality has not been independently benchmarked.

---

### 8.7. Minecraft MCP — Yuniko

**Repository:** https://github.com/yuniko-software/minecraft-mcp-server

**Reported license:** Apache-2.0

**Underlying technology:** Mineflayer

#### Overview

A gameplay-oriented MCP that enables an AI agent to participate in Minecraft through a programmatically controlled player.

#### Reported Capabilities

- Server connection.
- Movement.
- Navigation.
- Mining.
- Block placement.
- Inventory inspection.
- Item selection.
- Entity discovery.
- Smelting.
- Chat interaction.
- Game-state inspection.

#### Strengths

- Built on the established Mineflayer ecosystem.
- Supports player-like interactions.
- Does not inherently require administrator permissions.
- Provides structured observations and actions.
- Can operate alongside human players.

#### Limitations

- Minecraft protocol compatibility varies by release.
- Bot navigation and action execution can fail.
- Requires appropriate authentication and server access.
- Complex gameplay may require additional planning capabilities.
- Server anti-cheat systems may restrict bot behavior.
- Does not provide comprehensive infrastructure administration.

---

### 8.8. Mine AI MCP

**Repository:** https://github.com/aibengineering/mine-ai-mcp

#### Overview

An MCP project focused on advanced and sustained autonomous Minecraft gameplay.

#### Potential Capabilities

- Resource gathering.
- Crafting.
- Exploration.
- Navigation.
- Survival gameplay.
- Inventory management.
- Multi-step task execution.
- Long-running agent experiments.

#### Strengths

- Focuses on advanced gameplay execution.
- Relevant to planning and action-reliability research.
- Project-published gameplay artifacts provide material for evaluation.

#### Limitations

- Autonomous performance requires independent testing.
- Published demonstrations do not establish universal reliability.
- Long-running gameplay may consume substantial model resources.
- Agent failures can modify or damage the game environment.

---

### 8.9. Haksnbot Ecosystem

**Organization:** https://github.com/haksndot

#### Components

| Component | Responsibility |
|---|---|
| [haksnbot-tools](https://github.com/haksndot/haksnbot-tools) | Minecraft interaction and bot execution |
| [haksnbot-mind](https://github.com/haksndot/haksnbot-mind) | Autonomous agent behavior |
| [haksnbot-admin](https://github.com/haksndot/haksnbot-admin) | Administration |
| [haksnbot-memory](https://github.com/haksndot/haksnbot-memory) | Persistent agent memory |

#### Overview

A modular ecosystem addressing several responsibilities associated with persistent autonomous Minecraft agents.

#### Strengths

- Separates execution, reasoning, administration, and memory.
- Relevant to persistent agent-system architecture.
- Provides a platform for autonomous gameplay experimentation.

#### Limitations

- Multiple components increase operational complexity.
- Cross-component compatibility requires evaluation.
- Security boundaries require review.
- Production suitability has not been established.

---

### 8.10. Minecraft Blockbench MCP

**Repository:** https://github.com/adhi-jp/minecraft-blockbench-mcp

**Dependency:** Blockbench

#### Overview

An MCP integration connecting AI agents with Minecraft model, texture, and animation development tooling.

#### Reported Capabilities

- Block model development.
- Item model development.
- Entity model development.
- Texture assignment.
- Model modification.
- GeckoLib-related development.
- Animation creation.
- Viewport screenshots.
- Visual inspection.

#### Strengths

- Exposes specialized asset-development operations.
- Complements mod and resource pack development.
- Supports visual inspection.
- Can reduce repetitive modeling work.

#### Limitations

- Requires Blockbench and compatible integration components.
- May require a graphical execution environment.
- Generated assets require artistic and technical review.
- Export compatibility depends on the target runtime.

---

### 8.11. WorldEdit CraftScript MCP

**Repository:** https://github.com/Lucas-Buckley/mcp-worldedit-craftscript

#### Overview

An agent integration centered around WorldEdit CraftScripts and programmatic editing.

#### Potential Capabilities

- Region modification.
- Geometric construction.
- Structure transformation.
- Reusable building scripts.
- Terrain preparation.

#### Strengths

- Leverages established WorldEdit functionality.
- Supports deterministic construction approaches.
- Complements schematic-based workflows.

#### Limitations

- Requires compatible WorldEdit and scripting environments.
- Exact MCP operation coverage requires verification.
- Script execution may require substantial privileges.
- Minecraft and WorldEdit version compatibility must be validated.

---

### 8.12. MineServer

**Repository:** https://github.com/The-INTJ/mineserver

#### Overview

An additional candidate for agent-assisted Minecraft server lifecycle management.

#### Potential Capabilities

- Server startup and shutdown.
- Server configuration.
- Fabric server management.
- Server inspection.
- Operational automation.

#### Strengths

- Focuses on infrastructure operations rather than gameplay.
- May expose server lifecycle capabilities through structured interfaces.

#### Limitations

- Exact capability coverage requires verification.
- Project maturity has not been independently established.
- Overlaps with Docker and established server-management tooling.
- Operational security requires review.

## 9. Supporting Tools and Libraries

The Minecraft ecosystem contains numerous mature utilities that can already be used by agents without dedicated MCP integrations.

| Tool | Type | Existing Functionality |
|---|---|---|
| [Chunker](https://github.com/HiveGamesOSS/Chunker) | CLI | World conversion and pruning |
| [je2be](https://github.com/kbinani/je2be-core) | Library / Application | Cross-edition world conversion |
| [MCA Selector](https://github.com/Querz/mcaselector) | CLI | Java chunk inspection, selection, and deletion |
| [Amulet Core](https://github.com/Amulet-Team/Amulet-Core) | Library | Cross-edition world manipulation |
| [WorldEdit](https://github.com/EngineHub/WorldEdit) | Plugin / Mod | Structure and region manipulation |
| [Prism Launcher](https://github.com/PrismLauncher/PrismLauncher) | Launcher | Minecraft client management |
| [packwiz](https://github.com/packwiz/packwiz) | CLI | Reproducible modpack management |
| [Chunky](https://github.com/pop4959/Chunky) | Plugin / Mod | Terrain generation and trimming |
| [Docker Minecraft Server](https://github.com/itzg/docker-minecraft-server) | Container | Minecraft server deployment |
| [Spark](https://github.com/lucko/spark) | Plugin / Mod | Performance profiling |
| [Geyser](https://github.com/GeyserMC/Geyser) | Proxy / Plugin | Java and Bedrock crossplay |
| [Floodgate](https://github.com/GeyserMC/Floodgate) | Authentication integration | Bedrock player authentication |
| [Mineflayer](https://github.com/PrismarineJS/mineflayer) | Library | Programmatic gameplay |
| [minecraft-data](https://github.com/PrismarineJS/minecraft-data) | Data library | Machine-readable Minecraft data |
| [prismarine-nbt](https://github.com/PrismarineJS/prismarine-nbt) | Library | NBT parsing and manipulation |
| [Misode](https://github.com/misode/misode.github.io) | Web application / Tools | Datapack and world-generation utilities |
| [LuckPerms](https://github.com/LuckPerms/LuckPerms) | Plugin / Mod | Permission management |
| RCON | Protocol | Remote server commands |
| Git | CLI | Configuration and source versioning |
| ZFS | Filesystem / CLI | Snapshots, replication, recovery |

## 10. Architectural Findings

### 10.1. Skills and MCP Servers Serve Different Responsibilities

| Concern | Agent Skill | MCP Server |
|---|---|---|
| Domain knowledge | Primary responsibility | May expose resources |
| Procedures | Primary responsibility | Supporting capability |
| Best practices | Primary responsibility | Not inherent |
| Tool discovery | Can guide selection | Exposes structured tools |
| Direct execution | Through available tools | Supported |
| Persistent connections | Not inherent | Possible |
| Structured operation interfaces | Not inherent | Supported |
| Authorization enforcement | Not inherently enforced | Implementation-dependent |

Skills provide instructions and knowledge.

MCP servers provide structured access to functionality.

Neither inherently guarantees appropriate authorization or safe execution.

### 10.2. MCP Is Not Required for Every Tool

Agents with shell access can already invoke tools such as Chunker, MCA Selector, packwiz, Docker, Git, and ZFS.

MCP introduces an additional interface that can provide:

- Structured operation discovery.
- Standardized inputs and outputs.
- Persistent connections.
- Remote service access.
- Stateful interaction.
- Integration with programmatic APIs.

An MCP wrapper does not automatically improve the underlying functionality of an existing CLI.

### 10.3. Gameplay and Administration Are Different Capabilities

Gameplay bots typically interact with Minecraft through player-like actions.

Administration tools interact through server commands, plugins, configuration files, or direct world access.

| Gameplay Interface | Administration Interface |
|---|---|
| Movement | Server lifecycle |
| Mining | Configuration |
| Crafting | Player permissions |
| Inventory | World inspection |
| Exploration | World modification |
| Player-like construction | Infrastructure maintenance |

The permissions and operational risks differ substantially.

### 10.4. Java Edition Has Broader Observed Tooling Coverage

The identified MCP ecosystem is predominantly focused on Java Edition.

Java-oriented integrations benefit from established ecosystems such as:

- Fabric.
- NeoForge.
- Paper.
- WorldEdit.
- Mineflayer.
- Anvil world-format libraries.

Bedrock functionality is available through selected world converters, editors, skills, and crossplay tools.

Equivalent native Bedrock MCP coverage was not established during this evaluation.

### 10.5. Existing Tools Cover Many Deterministic Operations

Several important Minecraft engineering operations already have specialized implementations.

| Operation | Existing Implementation |
|---|---|
| World conversion | Chunker, je2be |
| World trimming | MCA Selector |
| Structure manipulation | WorldEdit |
| Modpack management | packwiz |
| Client management | Prism Launcher |
| Terrain generation | Chunky |
| Server deployment | Docker Minecraft Server |
| Performance profiling | Spark |

An agentic implementation does not need to recreate these underlying engines.

### 10.6. Project Maturity Varies

Established Minecraft utilities generally have more extensive operational history than the newly identified Minecraft MCP projects.

Several MCP servers expose substantial documented functionality but remain early-stage projects.

Documentation and demonstrations do not establish production reliability.

## 11. Identified Gaps

The evaluation did not establish comprehensive, mature coverage for several Minecraft engineering capabilities.

| Capability | Observed Gap |
|---|---|
| World conversion | No dedicated MCP established as a mature replacement for existing converters |
| World trimming | Limited integrated retention-policy and approval workflows |
| Native Bedrock administration | Less comprehensive MCP coverage than Java |
| Cross-edition structure management | No established universal agent-oriented workflow |
| Backup and recovery | Limited integrated backup validation and recovery coordination |
| Modpack lifecycle | Existing CLI functionality, but limited comprehensive agent workflows |
| Client fleet management | No established Minecraft-specific agent management layer |
| Compatibility validation | Fragmented across repositories, documentation, and tools |
| Operational observability | Limited integrated agent-operation auditing |
| Authorization | Inconsistent or unverified fine-grained enforcement |
| Cross-provider orchestration | No established common Minecraft capability abstraction identified |
| Automated verification | Limited evidence of independent end-to-end verification |

These are gaps identified within the evaluated projects, not proof that no other implementation exists.

## 12. Security Findings

Minecraft agentic tooling introduces several distinct risk categories.

| Risk | Description |
|---|---|
| World corruption | Incorrect direct modifications can damage world files |
| Destructive operations | Chunk deletion and region replacement can remove player creations |
| Excessive privileges | Server administration tools may expose unrestricted commands |
| Filesystem exposure | Offline editors may access sensitive host directories |
| Credential exposure | Authentication tokens and RCON credentials may be accessible |
| Supply-chain compromise | Third-party skills, MCPs, mods, and dependencies execute or influence operations |
| Prompt injection | Minecraft chat, signs, books, logs, and retrieved documentation may contain malicious instructions |
| Resource consumption | Large edits and long-running agents can consume substantial resources |
| Compatibility failures | Unsupported Minecraft versions can produce invalid results |

Natural-language instructions in skills do not constitute independent technical enforcement.

Direct world modifications, server commands, and privileged operations require separate authorization and validation mechanisms.

## 13. Findings Summary

The evaluated ecosystem demonstrates:

- Multiple reusable Minecraft skill collections.
- Specialized MCP servers for administration, development, world management, creative building, and gameplay.
- Established deterministic tools for many important Minecraft engineering operations.
- Broader observed Java Edition coverage than Bedrock Edition coverage.
- Significant overlap among existing skills and MCP implementations.
- Varying project maturity and unverified production reliability.
- Limited integrated support for complete infrastructure and world-management workflows.
- A distinction between providing agent guidance and enforcing operational restrictions.

The evaluation did not include independent installations, security audits, performance benchmarks, or representative production-world testing.

---

# Part III — Recommendations

## 14. Recommended Technical Direction

Adopt a hybrid Minecraft agentic toolchain combining:

- Reusable Agent Skills.
- Established CLI utilities.
- Specialized MCP servers.
- Conventional development libraries.
- Version-controlled knowledge and configuration.
- Independent access enforcement.
- Deterministic verification.

Use existing Minecraft software as the execution foundation rather than recreating mature functionality within agent-specific implementations.

## 15. Agent Skill Recommendations

| Project | Disposition | Rationale |
|---|---|---|
| Minecraft Agent Skills — Jahrome907 | Evaluate and selectively adopt | Broad general-purpose Minecraft engineering coverage |
| Minecraft Agent Skills Bundle — AIKUSAN | Evaluate and selectively adopt | Infrastructure, Bedrock, and crossplay coverage |
| Minecraft Codex Skills | Evaluate when needed | Codex-oriented procedures |
| Minecraft Modding Workbench | Evaluate for mod development | Specialized engineering guidance and companion MCP |
| Custom Minecraft engineering skills | Develop | Addresses operational and world-management gaps |

### Selection Strategy

Review individual skills from Jahrome907 and AIKUSAN rather than installing both collections wholesale.

Select skills according to quality, portability, maintenance, technical accuracy, and compatibility with the preferred Minecraft toolchain.

Where multiple skills address the same capability, consolidate the strongest guidance rather than maintaining unnecessary duplicates.

## 16. MCP Server Recommendations

| MCP Server | Disposition | Preferred Responsibility |
|---|---|---|
| Minecraft MCP — aomarai | Priority evaluation | Live Minecraft administration |
| MC-World-MCP | Priority evaluation | Offline world inspection and modification |
| Minecraft Wiki MCP | Priority evaluation | Minecraft knowledge retrieval |
| Minecraft Modding MCP | Evaluate when needed | Mod development and compatibility |
| VibeCraft | Evaluate | Creative building |
| Minecraft Blockbench MCP | Evaluate when needed | Asset development |
| Minecraft MCP — Yuniko | Evaluate | Programmatic gameplay |
| WorldEdit CraftScript MCP | Monitor / Evaluate | Specialized construction |
| Mine AI MCP | Monitor | Advanced autonomous gameplay |
| Haksnbot | Monitor | Persistent agent architecture |
| MineServer | Monitor | Alternative server administration |

No MCP server should be considered an approved production dependency solely on the basis of documented capabilities.

## 17. Supporting Tool Recommendations

| Responsibility | Preferred Tool | Alternative |
|---|---|---|
| World conversion | Chunker | je2be |
| World trimming | MCA Selector | Chunker, Chunky |
| World inspection | MCA Selector, compatible world editors | MC-World-MCP |
| Programmatic world manipulation | Evaluate Amulet Core | MC-World-MCP |
| Structure management | WorldEdit | Amulet, Structure Blocks |
| Client management | Prism Launcher | ATLauncher |
| Modpack management | packwiz | Launcher-specific tools |
| Server deployment | Docker Minecraft Server | Native server deployment |
| Terrain generation | Chunky | Server-specific alternatives |
| Server commands | RCON | Minecraft MCP bridge |
| Performance profiling | Spark | Server diagnostics |
| Crossplay | Geyser and Floodgate | Environment-specific alternatives |
| Permissions | LuckPerms | Server permission mechanisms |
| Knowledge retrieval | Minecraft Wiki and upstream documentation | Wiki MCP |
| Mod development | Gradle and conventional development tools | Minecraft Modding MCP |
| Asset development | Blockbench | Blockbench MCP |
| Gameplay automation | Mineflayer | Yuniko MCP |
| Configuration management | Git | Equivalent version-control systems |
| Backup and recovery | ZFS and independent backups | Filesystem backup tools |

MCP integrations should complement established providers where they introduce useful functionality.

## 18. Recommended Custom Skills

Develop reusable skills for engineering capabilities not adequately addressed by existing collections.

| Proposed Skill | Responsibility | Supporting Tools |
|---|---|---|
| `minecraft-server-management` | Deploy, configure, maintain servers | Docker, RCON |
| `minecraft-server-observability` | Inspect performance and health | Spark, Prometheus, Grafana |
| `minecraft-world-conversion` | Convert worlds between editions | Chunker, je2be |
| `minecraft-world-trimming` | Safely prune unwanted chunks | MCA Selector, Chunker, Chunky |
| `minecraft-world-inspection` | Inspect world data and metadata | Amulet, MC-World-MCP |
| `minecraft-world-generation` | Pre-generate terrain and maintain boundaries | Chunky |
| `minecraft-world-backup` | Back up, restore, validate worlds | ZFS, backup utilities |
| `minecraft-structure-management` | Extract, archive, transform, place structures | WorldEdit, Amulet |
| `minecraft-client-management` | Manage Minecraft client installations | Prism Launcher |
| `minecraft-modpack-management` | Maintain reproducible modpacks | packwiz |
| `minecraft-compatibility` | Validate version and dependency compatibility | Repository APIs, metadata |
| `minecraft-crossplay` | Configure Java and Bedrock interoperability | Geyser, Floodgate |
| `minecraft-upgrade` | Plan and validate upgrades | Backup and compatibility tools |
| `minecraft-security` | Manage permissions and operational boundaries | LuckPerms, infrastructure policy |
| `minecraft-creative-building` | Design and construct reusable structures | WorldEdit, VibeCraft |
| `minecraft-agent-testing` | Validate agent-driven operations | Disposable worlds, test servers |

These skill names describe proposed implementations rather than existing standardized skills.

### Skill Design Principles

Each skill should:

- Address a clearly defined responsibility.
- Provide reusable operational procedures.
- Identify required information and prerequisites.
- Reference authoritative documentation.
- Identify available capabilities and tools.
- Describe common failure modes.
- Define verification requirements.
- Identify applicable operational restrictions.
- Avoid environment-specific assumptions.
- Avoid embedding credentials or secrets.
- Remain portable across supported agents.

Skills should describe how to perform Minecraft engineering work without assuming a specific network, server inventory, filesystem layout, or storage provider.

## 19. Recommended Architecture

```text
AI Agent
Claude Code / Codex / Custom Agent
                |
                v
Minecraft Agent Skills
                |
                v
Workflow and Capability Selection
                |
       +--------+--------+
       |                 |
       v                 v
MCP Servers          Direct CLI Tools
       |                 |
       +--------+--------+
                |
                v
Minecraft Capability Providers
                |
                v
Minecraft Infrastructure

Servers / Worlds / Structures / Clients
Modpacks / Assets / Backups / Knowledge
```

Independent policy, access enforcement, verification, and observability apply throughout the architecture.

### Responsibility Separation

| Component | Responsibility |
|---|---|
| Agent | Interpret objectives and coordinate actions |
| Skill | Provide domain knowledge and procedures |
| Workflow | Coordinate multiple capabilities |
| Capability registry | Describe available functionality |
| Tool registry | Identify concrete implementations |
| MCP server | Expose structured operations and resources |
| CLI tool | Execute specialized operations |
| Provider | Implement a capability |
| Infrastructure | Host services and persistent data |
| Policy | Define operational expectations |
| Access enforcement | Prevent unauthorized operations |
| Verification | Establish whether results satisfy requirements |
| Observability | Record activity, performance, and evidence |

These are logical responsibilities rather than independently deployable microservices.

### MCP Adoption Principle

Introduce an MCP integration when it provides meaningful value through structured operations, persistent connections, remote execution, programmatic APIs, or reusable service access.

Avoid wrapping an established CLI simply because MCP is available.

## 20. Integration with the Agentic Engineering System

Minecraft can be implemented as a domain-specific extension of a broader Agentic Engineering System (AES).

| AES Plane | Minecraft Application |
|---|---|
| Interaction | Receive requests and communicate results |
| Work Management | Track migrations, development, upgrades, maintenance |
| Control | Coordinate agents, sequencing, retries, recovery |
| Execution | Invoke Minecraft tools, MCPs, libraries, commands |
| Verification | Validate world integrity, compatibility, outcomes |
| Delivery | Publish modpacks, deploy servers, release structures |
| Knowledge | Maintain documentation, inventories, compatibility data |
| Policy | Define backup, maintenance, and operational requirements |
| Access & Enforcement | Restrict world writes, credentials, privileged commands |
| Infrastructure | Provision servers, storage, networks, environments |
| Observability | Collect logs, metrics, traces, execution evidence |

The Minecraft implementation supplies domain-specific capabilities, skills, tools, and workflows without redefining the general AES planes.

## 21. Recommended Security Controls

| Operation | Recommended Controls |
|---|---|
| Read-only inspection | Scoped read access |
| Configuration modification | Approved workspace and change tracking |
| Server lifecycle operations | Authorized maintenance workflow |
| Structure placement | Approved world and region boundaries |
| World modification | Backup and scoped writable access |
| Chunk deletion | Backup, validated manifest, explicit approval |
| Dimension reset | Explicit authorization and rollback capability |
| Privileged server commands | Restricted identity and operation allowlist |
| Credential access | Independent secret-management controls |
| Experimental gameplay | Ordinary player permissions and isolated worlds |

### General Controls

- Separate gameplay and administrative identities.
- Restrict RCON and privileged MCP endpoints to private management environments.
- Use read-only world access by default.
- Restrict filesystem writes to approved locations.
- Require backups before destructive operations.
- Perform offline writes only against stopped servers or isolated copies.
- Validate Minecraft version compatibility.
- Enforce protected-region restrictions.
- Pin third-party skill and MCP versions.
- Review dependencies and installation scripts.
- Record operations and validation outcomes.
- Test experimental tools against disposable worlds.

### Guidance vs. Enforcement

Skills should describe operational requirements, but critical restrictions must be enforced independently.

Enforcement mechanisms include:

- Filesystem permissions.
- Read-only mounts.
- Restricted execution identities.
- Network access controls.
- Operation allowlists.
- Independent validation.
- Approval gates.
- Execution isolation.

## 22. Adoption Priorities

| Priority | Technology | Type | Disposition |
|---:|---|---|---|
| 1 | Established Minecraft CLI tooling | Tools | Adopt |
| 2 | AIKUSAN and Jahrome907 collections | Skills | Selectively adopt after review |
| 3 | Custom world-management skills | Skills | Develop |
| 4 | Prism Launcher and packwiz | Client / CLI | Adopt |
| 5 | Minecraft Wiki MCP | MCP | Evaluate |
| 6 | Minecraft MCP — aomarai | MCP | Evaluate |
| 7 | MC-World-MCP | MCP | Evaluate |
| 8 | Minecraft Modding Workbench | Skill | Evaluate when needed |
| 9 | Minecraft Modding MCP | MCP | Evaluate when needed |
| 10 | VibeCraft | MCP | Evaluate |
| 11 | Blockbench MCP | MCP | Evaluate when needed |
| 12 | Yuniko Minecraft MCP | MCP | Evaluate |
| 13 | Mine AI MCP | MCP | Monitor |
| 14 | Haksnbot | Agent ecosystem | Monitor |

Priorities reflect the infrastructure and Minecraft engineering objectives rather than overall popularity or autonomous gameplay performance.

---

# Part IV — Proposed Implementation

## 23. Capability and Tool Registries

Maintain separate descriptions of system capabilities and concrete tool implementations.

### Capability Registry

| Capability | Preferred Provider | Alternative Provider |
|---|---|---|
| World conversion | Chunker | je2be |
| World trimming | MCA Selector | Chunker, Chunky |
| World inspection | Compatible offline world tooling | MC-World-MCP |
| World modification | Amulet Core | MC-World-MCP, WorldEdit |
| Structure export | WorldEdit | Amulet |
| Structure import | WorldEdit | Native structure commands |
| Structure preview | Litematica | World-editor visualization |
| Server lifecycle | Docker | Native management tools |
| Server commands | RCON | Minecraft MCP bridge |
| Modpack management | packwiz | Launcher-specific tools |
| Client execution | Prism Launcher | ATLauncher |
| Knowledge retrieval | Minecraft Wiki and documentation | Wiki MCP |
| Mod source inspection | Minecraft Modding MCP | Local development tools |
| Asset development | Blockbench | Blockbench MCP |
| Creative construction | WorldEdit | VibeCraft |
| Gameplay execution | Mineflayer | Yuniko MCP |
| Backup and recovery | ZFS and backup utilities | Filesystem archives |

Capabilities remain independent of the tools that implement them.

### Tool Registry Example

```yaml
schema_version: 1

id: mca-selector
name: MCA Selector
type: cli

repository:
  url: https://github.com/Querz/mcaselector
  license: MIT

capabilities:
  - minecraft.world.inspect
  - minecraft.world.select-chunks
  - minecraft.world.delete-chunks
  - minecraft.world.export-chunks
  - minecraft.world.import-chunks
  - minecraft.world.defragment

compatibility:
  editions:
    - java

  platforms:
    - linux
    - windows
    - macos

execution:
  runtime: java
  mode: offline

operations:
  inspect:
    access: read-only

  select:
    access: read-only

  delete:
    access: destructive
    backup_required: true
    approval_required: true

  defragment:
    access: write
    backup_required: true

lifecycle:
  status: approved
  version: managed-externally
```

The registry schema is illustrative.

## 24. Skill Implementation Example

### Directory Structure

```text
minecraft-world-trimming/
├── SKILL.md
├── references/
│   ├── tools.md
│   └── world-formats.md
├── examples/
│   └── retention-policy.md
└── scripts/
    └── validate-manifest.py
```

Additional files should exist only when they provide meaningful reusable functionality.

### Example SKILL.md

```markdown
---
name: minecraft-world-trimming
description: >
  Plan, preview, validate, and execute safe
  Minecraft world-trimming operations.
---

# Minecraft World Trimming

## Purpose

Remove unnecessary generated chunks while
preserving important structures and infrastructure.

## Preferred Tools

- MCA Selector for Java Edition.
- Chunker for conversion-integrated pruning.
- Chunky for server-side geographical trimming.

## Required Information

- Minecraft edition and version.
- World location and dimension.
- Protected regions.
- Backup availability.
- Retention policy.

## Procedure

1. Inspect the source world.
2. Verify tool compatibility.
3. Identify protected regions.
4. Verify backup availability.
5. Generate a deletion manifest.
6. Validate the manifest.
7. Obtain required approval.
8. Apply trimming to an approved world copy.
9. Compact or defragment storage.
10. Validate the resulting world.
11. Record the outcome.

## Restrictions

- Never modify the only recoverable world copy.
- Never delete protected chunks.
- Never assume activity metadata survived conversion.
- Never perform offline writes on a running server.
- Never ignore unsupported retention requirements.

## Completion Criteria

- Protected regions remain intact.
- World loads successfully.
- Executed deletions match the approved manifest.
- Storage impact is recorded.
- Rollback remains available.
```

## 25. MCP Deployment Strategy

| MCP Category | Deployment Environment | Access |
|---|---|---|
| Knowledge retrieval | Local process or shared service | Read-only external retrieval |
| Mod development | Developer workstation or build environment | Project source and tooling |
| Asset development | Blockbench workstation | Approved asset directories |
| Live administration | Private management environment | Restricted server commands |
| Offline inspection | Storage-adjacent environment | Read-only world access |
| Offline modification | Isolated working environment | Approved writable world copy |
| Creative construction | Dedicated creative server | Scoped construction permissions |
| Autonomous gameplay | Bot execution environment | Ordinary player permissions |

Use local process-based MCP servers for occasional operations.

Consider persistent services only where ongoing connections, shared access, or service-level availability justify them.

## 26. Proposed Workflows

### 26.1. Bedrock-to-Java World Migration

```text
Inspect Bedrock World
         |
         v
Validate Compatibility
         |
         v
Create Recoverable Backup
         |
         v
Chunker Conversion
         |
         v
Inspect Converted Java World
         |
         v
MCA Selector Trimming Plan
         |
         v
Validate Protected Regions
         |
         v
Apply Approved Trimming
         |
         v
Test Java Server
         |
         v
Deploy Validated World
```

**Skills:** World conversion, world trimming, backup, compatibility.

**Tools:** Chunker, MCA Selector, backup utilities, Minecraft test server.

### 26.2. Structure Migration

```text
Identify Source Building
         |
         v
Select Complete Structure
         |
         v
Export Schematic
         |
         v
Record Metadata and Checksums
         |
         v
Validate Destination Compatibility
         |
         v
Preview Placement
         |
         v
Import Structure
         |
         v
Validate Result
```

**Skills:** Structure management, world inspection, compatibility.

**Tools:** WorldEdit, Amulet, Litematica, Chunker where required.

### 26.3. Reproducible Modpack Management

```text
Define Minecraft Version
         |
         v
Select Mod Loader
         |
         v
Resolve Required Mods
         |
         v
Update packwiz Definition
         |
         v
Validate Compatibility
         |
         v
Launch Test Instance
         |
         v
Test Server Connection
         |
         v
Publish Modpack Release
         |
         v
Distribute to Prism Clients
```

**Skills:** Modpack management, client management, compatibility.

**Tools:** packwiz, Git, Prism Launcher, Modrinth, CurseForge.

### 26.4. AI-Assisted Creative Building

```text
Define Building Requirements
         |
         v
Generate Construction Plan
         |
         v
Select Creative Test World
         |
         v
Build Using Approved Tools
         |
         v
Inspect and Refine
         |
         v
Export WorldEdit Schematic
         |
         v
Archive Reusable Structure
         |
         v
Import into Destination World
```

**Skills:** Creative building, structure management.

**Tools:** VibeCraft, WorldEdit, Litematica.

### 26.5. Minecraft Mod Development

```text
Define Mod Requirements
         |
         v
Inspect Minecraft APIs
         |
         v
Resolve Versions and Mappings
         |
         v
Implement Modification
         |
         v
Compile and Test
         |
         v
Launch Test Client and Server
         |
         v
Validate Gameplay
         |
         v
Publish Versioned Release
```

**Skills:** Minecraft Modding Workbench, mod development, compatibility.

**Tools:** Minecraft Modding MCP, Gradle, Git, Prism Launcher, Blockbench where required.

## 27. Observability and Auditing

Agent-driven operations should generate structured execution evidence.

| Field | Purpose |
|---|---|
| Operation ID | Uniquely identify execution |
| Task ID | Associate execution with managed work |
| Agent identity | Identify responsible agent |
| Tool and version | Establish implementation and reproducibility |
| Skill | Identify applicable guidance |
| World identifier | Identify affected world |
| Server identifier | Identify affected server |
| Minecraft version | Establish compatibility |
| Operation classification | Identify risk |
| Input parameters | Document requested changes |
| Approval reference | Record authorization |
| Backup identifier | Establish recovery point |
| Execution duration | Track performance |
| Result | Record success or failure |
| Validation outcome | Record verification |
| Artifacts | Identify generated manifests, reports, schematics |

### Suggested Metrics

- Operations executed.
- Successful and failed operations.
- Unauthorized operations rejected.
- Operations requiring approval.
- World conversion duration.
- Chunks inspected and deleted.
- Structures exported and imported.
- World storage reclaimed.
- Modpack releases generated.
- Agent execution cost.
- Validation failure rate.

Operational records should exclude credentials, account tokens, and other sensitive authentication material.

## 28. Proposed Repository Organization

```text
minecraft-agent-toolkit/
├── README.md
├── skills/
│   ├── minecraft-server-management/
│   ├── minecraft-world-conversion/
│   ├── minecraft-world-trimming/
│   ├── minecraft-world-inspection/
│   ├── minecraft-world-backup/
│   ├── minecraft-structure-management/
│   ├── minecraft-client-management/
│   ├── minecraft-modpack-management/
│   └── minecraft-compatibility/
├── registry/
│   ├── capabilities.yaml
│   ├── mcp-servers.yaml
│   ├── cli-tools.yaml
│   └── knowledge-sources.yaml
├── workflows/
│   ├── migrate-world.md
│   ├── trim-world.md
│   ├── migrate-structure.md
│   ├── deploy-server.md
│   └── publish-modpack.md
├── policies/
├── scripts/
└── tests/
```

### Organization Principles

- Skills contain reusable domain instructions.
- Registries describe capabilities and available implementations.
- Workflows coordinate capabilities.
- Policies define operational expectations.
- Scripts provide narrowly scoped executable utilities.
- Tests validate functionality and safety.
- Infrastructure-specific configuration remains outside generic skills.

The initial implementation should remain small.

Introduce additional provider directories and abstractions only when they address demonstrated requirements.

## 29. Phased Implementation

| Phase | Focus | Expected Outcome |
|---|---|---|
| 1 | Foundational tooling | Deterministic Minecraft operations |
| 2 | Skills and knowledge | Reusable Minecraft engineering guidance |
| 3 | Structured administration | Controlled live and offline agent operations |
| 4 | Development and creative workflows | Agent-assisted engineering and construction |
| 5 | Autonomous gameplay | Controlled programmatic players |

### Phase 1 — Foundational Tooling

Establish:

- Prism Launcher.
- packwiz.
- Docker Minecraft Server.
- Chunker.
- MCA Selector.
- WorldEdit.
- Chunky.
- Backup and recovery tooling.

### Phase 2 — Skills and Knowledge

- Review existing Minecraft skill collections.
- Select high-quality individual skills.
- Develop missing world-management skills.
- Document preferred tools.
- Establish authoritative knowledge sources.
- Evaluate Minecraft Wiki MCP.

### Phase 3 — Structured Administration

- Evaluate aomarai Minecraft MCP.
- Evaluate MC-World-MCP.
- Establish scoped execution identities.
- Enable read-only inspection.
- Introduce approval-controlled writes.
- Record execution and validation evidence.

### Phase 4 — Development and Creative Workflows

- Evaluate Minecraft Modding Workbench.
- Evaluate Minecraft Modding MCP.
- Evaluate Blockbench MCP.
- Evaluate VibeCraft.
- Establish a reusable structure library.

### Phase 5 — Autonomous Gameplay

- Evaluate Yuniko Minecraft MCP.
- Evaluate Mine AI MCP.
- Evaluate Mineflayer.
- Investigate Haksnbot.

Keep autonomous gameplay environments separate from privileged infrastructure administration.

## 30. Final Architectural Decision

The preferred Minecraft agentic architecture combines:

```text
Reusable Agent Skills
         +
Established CLI Tools
         +
Specialized MCP Servers
         +
Versioned Knowledge and Configuration
         +
Independent Access Enforcement
         +
Deterministic Verification
```

### Adopt

- Chunker.
- MCA Selector.
- WorldEdit.
- Prism Launcher.
- packwiz.
- Docker Minecraft Server.
- Chunky.
- Established backup and recovery tooling.

### Selectively Adopt After Review

- Minecraft Agent Skills — Jahrome907.
- Minecraft Agent Skills Bundle — AIKUSAN.
- Minecraft Modding Workbench.

### Develop

- Specialized Minecraft engineering and world-management skills.
- Reusable operational workflows.
- Capability and tool registries where justified.
- Independent verification and safety controls.

### Evaluate

- aomarai Minecraft MCP.
- MC-World-MCP.
- Minecraft Wiki MCP.
- Minecraft Modding MCP.
- VibeCraft.
- Blockbench MCP.
- Yuniko Minecraft MCP.

### Monitor

- Mine AI MCP.
- Haksnbot.
- WorldEdit CraftScript MCP.
- MineServer.
- Emerging Minecraft-specific agent tooling.

The architectural foundation is the established Minecraft toolchain, not any particular agent, skill collection, or MCP implementation.

Skills explain how to perform operations. Tools implement operations. Workflows coordinate operations. Independent enforcement constrains operations. Verification establishes whether operations succeeded.

---

# Part V — References and Evaluation Limitations

## 31. References

### Agent Skills

- https://agentskills.io/
- https://github.com/Jahrome907/minecraft-agent-skills
- https://github.com/AIKUSAN/minecraft-agent-skills-bundle
- https://github.com/shixinzia/minecraft-codex-skills
- https://github.com/adhi-jp/agent-skills

### Model Context Protocol

- https://modelcontextprotocol.io/

### Minecraft MCP Servers

- https://github.com/aomarai/minecraft-mcp
- https://github.com/Asakitan/MC-World-MCP
- https://github.com/adhi-jp/minecraft-modding-mcp
- https://github.com/L3-N0X/Minecraft-Wiki-MCP
- https://github.com/amenti-labs/vibecraft
- https://github.com/yuniko-software/minecraft-mcp-server
- https://github.com/aibengineering/mine-ai-mcp
- https://github.com/adhi-jp/minecraft-blockbench-mcp
- https://github.com/Lucas-Buckley/mcp-worldedit-craftscript
- https://github.com/The-INTJ/mineserver

### Haksnbot

- https://github.com/haksndot/haksnbot-tools
- https://github.com/haksndot/haksnbot-mind
- https://github.com/haksndot/haksnbot-admin
- https://github.com/haksndot/haksnbot-memory

### World Management

- https://github.com/HiveGamesOSS/Chunker
- https://github.com/kbinani/je2be-core
- https://github.com/Querz/mcaselector
- https://github.com/Amulet-Team/Amulet-Core
- https://github.com/EngineHub/WorldEdit
- https://github.com/pop4959/Chunky

### Infrastructure and Client Management

- https://github.com/itzg/docker-minecraft-server
- https://github.com/PrismLauncher/PrismLauncher
- https://github.com/packwiz/packwiz
- https://github.com/lucko/spark
- https://github.com/GeyserMC/Geyser
- https://github.com/GeyserMC/Floodgate
- https://github.com/LuckPerms/LuckPerms

### Programmatic Minecraft Libraries

- https://github.com/PrismarineJS/mineflayer
- https://github.com/PrismarineJS/minecraft-data
- https://github.com/PrismarineJS/prismarine-nbt

### Minecraft Knowledge

- https://minecraft.wiki/
- https://learn.microsoft.com/en-us/minecraft/creator/
- https://docs.fabricmc.net/
- https://docs.neoforged.net/
- https://docs.minecraftforge.net/
- https://modrinth.com/
- https://www.curseforge.com/minecraft

## 32. Evaluation Limitations

### Findings Limitations

- Projects have not been independently installed or benchmarked.
- Documented capabilities have not been independently demonstrated.
- No comprehensive security audits were performed.
- Repository availability, licensing, maintenance activity, and current compatibility require verification.
- The identified projects do not constitute an exhaustive inventory of all Minecraft agentic tooling.
- Identified capability gaps reflect the evaluated projects rather than definitive ecosystem-wide absence.

### Recommendation Limitations

- Technology preferences prioritize infrastructure management, engineering, reproducibility, open-source tooling, and operational safety.
- Recommendations do not represent independent performance rankings.
- MCP recommendations identify evaluation candidates rather than approved production dependencies.
- Technology adoption remains contingent on successful compatibility and security validation.

### Implementation Limitations

- Custom skills are proposed implementations.
- Registry schemas are illustrative.
- The proposed architecture is not an existing standardized Minecraft integration framework.
- Implementation phases are suggested sequencing rather than committed delivery milestones.
- Repository structures and operational controls should be adapted to actual requirements.

The findings can be maintained independently as the Minecraft tooling ecosystem evolves. Recommendations and implementation decisions can be revised separately when requirements, project maturity, or technology preferences change.