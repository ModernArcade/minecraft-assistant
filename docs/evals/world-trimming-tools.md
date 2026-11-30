# Minecraft World Trimming Tools — Tool Evaluation

**Category:** Gaming Infrastructure / Minecraft / World Management  
**Status:** Evaluation — dated snapshot, findings as of 2026-11-30 (not updated as implementation proceeds; see [ADR-0012](../decisions/ADR-0012-living-designs-dated-evals.md))  
**Delivery scope:** [roadmap.md](../roadmap.md) · **Decisions:** [decisions/](../decisions/README.md)

## 1. Overview

Minecraft worlds accumulate generated terrain as players explore, travel between locations, and pre-generate chunks. Over time, this can result in substantial amounts of world data that provide little or no value to players.

World trimming, also referred to as world pruning, involves selectively removing generated chunks while preserving important buildings, infrastructure, and developed areas.

Removed chunks can subsequently regenerate using the world's seed and the terrain generator of the Minecraft version being used.

### Objectives

- Reduce world storage consumption.
- Reduce backup sizes and replication overhead.
- Remove unnecessarily generated terrain.
- Allow unexplored areas to regenerate using newer Minecraft versions.
- Preserve player-created structures and infrastructure.
- Prepare worlds for migration between Minecraft editions.
- Establish repeatable world-maintenance workflows.
- Support automated, policy-driven chunk retention.

### Evaluation Criteria

This evaluation prioritizes:

- Free and open-source software.
- Local and offline execution.
- Linux and headless server compatibility.
- Command-line interfaces and automation.
- Java and Bedrock Edition compatibility.
- Flexible chunk-selection and retention policies.
- Preview and dry-run capabilities.
- Data integrity and operational safety.
- Project maturity and maintainability.
- Independence from subscriptions and commercial services.

## 2. Tool Comparison

| Tool | License / Cost | CLI / API | Java | Bedrock | Recommendation |
|---|---|---|---|---|---|
| [MCA Selector](https://github.com/Querz/mcaselector) | MIT / Free | CLI | Yes | No | Best overall Java trimmer |
| [Chunker](https://github.com/HiveGamesOSS/Chunker) | MIT / Free | CLI + JSON | Yes | Yes | Best conversion-integrated trimmer |
| [Chunky](https://github.com/pop4959/Chunky) | GPL-3.0 / Free | Server commands | Yes | No | Best server-side trimmer |
| [Amulet Core](https://github.com/Amulet-Team/Amulet-Core) | Open-source library / Free | Python API | Yes | Yes | Best custom development framework |
| [MCBE Prune Tool](https://github.com/foxynotail/MCBE-Prune-Tool) | GPL-3.0 / Free | Legacy versions only | No | Yes | Legacy Bedrock-specific option |
| [MCToolKit](https://github.com/TwoPlayz/MCToolKit) | LGPL-3.0 / Free | CLI | Yes | Yes | Promising all-in-one toolkit |
| [Minecraft World Trimmer](https://github.com/Quozul/minecraft_world_trimmer) | MIT / Free | CLI | Yes | No | Experimental storage optimization |
| [WorldBridge](https://github.com/zazazel456/WorldBridge) | Source-available / Free | CLI available | Yes | Yes | Emerging cross-edition alternative |
| [Universal Minecraft Tool](https://www.universalminecrafttool.com/) | Proprietary / Subscription | Not verified | Yes | Yes | Commercial fallback |

### Preferred Tools by Category

| Category | Preferred Tool |
|---|---|
| General Java Edition trimming | MCA Selector |
| Advanced chunk filtering | MCA Selector |
| Automated offline trimming | MCA Selector |
| Conversion-integrated pruning | Chunker |
| Cross-edition coordinate-based pruning | Chunker |
| Server-side world-border trimming | Chunky |
| Terrain pre-generation | Chunky |
| Custom programmatic trimming | Amulet Core |
| Experimental storage optimization | Minecraft World Trimmer |
| Experimental unified toolkit | MCToolKit |

## 3. Individual Tool Evaluations

### 3.1. MCA Selector

**Recommendation: Preferred default for Java Edition**

- **Repository:** https://github.com/Querz/mcaselector
- **Downloads:** https://github.com/Querz/mcaselector/releases
- **Documentation:** https://github.com/Querz/mcaselector/wiki
- **License:** MIT
- **Implementation:** Java
- **Platforms:** Linux, Windows, macOS
- **Interfaces:** GUI, CLI
- **Cost:** Free
- **Supported editions:** Java

#### Overview

MCA Selector is a specialized Minecraft Java Edition world-management tool for identifying, exporting, modifying, and removing chunks.

Its primary differentiator is its sophisticated filtering engine, which allows administrators to make chunk-retention decisions based on geographical boundaries and the actual contents and metadata of chunks.

MCA Selector operates directly on Minecraft world files without requiring a running Minecraft server.

#### Capabilities

- Visual world-map navigation.
- Manual chunk selection.
- Coordinate-based filtering.
- Player-activity filtering.
- Block palette filtering.
- Biome filtering.
- Structure filtering.
- Entity filtering.
- Chunk timestamp filtering.
- Minecraft data-version filtering.
- Custom filtering scripts.
- CSV-based chunk-selection manifests.
- Chunk deletion.
- Chunk import and export.
- Region-file defragmentation.
- NBT modification.
- World-map image generation.

#### Advantages

- Mature, specialized world-trimming tool.
- Permissive open-source license.
- Documented headless CLI.
- Extensive filtering capabilities.
- Supports complex Boolean filtering expressions.
- Can separate selection planning from deletion.
- Supports auditable deletion manifests.
- Supports independently trimming individual dimensions.
- Does not require Minecraft to be running.
- Broad Java Edition version compatibility.
- Suitable for integration into automated server-maintenance workflows.

#### Limitations

- Does not support Bedrock Edition.
- Requires a compatible Java runtime.
- Operates directly on world data during deletion.
- Incorrect filters can permanently remove valuable structures.
- Activity-based filtering may not accurately identify player-created structures.
- Converted Bedrock worlds may not contain reliable Java activity metadata.

#### Command-Line Usage

Download the universal JAR from the official GitHub releases page.

Inspect available options:

```bash
java -jar mcaselector.jar --help
```

##### Generate a Chunk-Deletion Manifest

The following example identifies chunks outside a 4,096 × 4,096 block square centered around the world origin.

```bash
java -jar mcaselector.jar \
  --mode select \
  --world ./world \
  --query 'xPos < -128 OR xPos > 127 OR zPos < -128 OR zPos > 127' \
  --output chunks-to-delete.csv
```

MCA Selector's `xPos` and `zPos` filters use chunk coordinates rather than block coordinates.

The selection operation does not delete the identified chunks.

##### Apply a Reviewed Deletion Manifest

```bash
java -jar mcaselector.jar \
  --mode delete \
  --world ./world \
  --selection chunks-to-delete.csv
```

##### Identify Minimally Inhabited Chunks

```bash
java -jar mcaselector.jar \
  --mode select \
  --world ./world \
  --query 'InhabitedTime < 6000' \
  --output low-activity-chunks.csv
```

At the normal Minecraft tick rate, 6,000 ticks corresponds to approximately five minutes.

Inhabited time is a heuristic for player activity, not proof that a chunk is unused or unmodified.

##### Defragment Region Files

```bash
java -jar mcaselector.jar \
  --mode defragment \
  --world ./world
```

Defragmentation can reclaim unused space remaining inside region files without intentionally removing additional chunks.

#### Assessment

MCA Selector offers the strongest combination of flexible filtering, operational maturity, automation support, and controlled deletion.

It should be the standard trimming tool for Java Edition worlds.

---

### 3.2. Chunker

**Recommendation: Preferred conversion-integrated pruning tool**

- **Repository:** https://github.com/HiveGamesOSS/Chunker
- **Downloads:** https://github.com/HiveGamesOSS/Chunker/releases
- **Website:** https://oss.chunker.app/
- **License:** MIT
- **Implementation:** Java
- **Platforms:** Linux, Windows, macOS
- **Interfaces:** GUI, CLI
- **Cost:** Free
- **Supported editions:** Java, Bedrock

#### Overview

Chunker is primarily a Minecraft world converter but also provides integrated pruning capabilities.

It allows administrators to define which geographical areas should be included or excluded during the conversion process.

Unlike MCA Selector, which modifies an existing world, Chunker produces an output world as part of its conversion workflow.

#### Capabilities

- Coordinate-based chunk pruning.
- Inclusion and exclusion regions.
- Dimension-specific pruning.
- Java and Bedrock world processing.
- Combined conversion and pruning.
- JSON-based configuration.
- Bedrock database compaction options.
- Graphical pruning configuration and preview.

#### Advantages

- Supports both Java and Bedrock Edition.
- Permissive open-source license.
- Documented command-line interface.
- Suitable for headless Linux environments.
- Configuration-driven operation.
- Can combine migration and trimming into one operation.
- Source world can remain untouched when writing to a separate destination.
- Useful for repeatable, version-controlled migration policies.

#### Limitations

- Pruning is primarily region-based rather than metadata-driven.
- Does not offer the same filtering flexibility as MCA Selector.
- Conversion introduces additional processing that may be unnecessary for simple trimming.
- A same-edition conversion should not be assumed to be a lossless pruning operation.
- Conversion limitations may affect entities, player data, or unsupported world metadata.
- JSON schemas may change between releases.

#### Command-Line Usage

```bash
java -Xmx8G -jar chunker-cli.jar \
  -i ./bedrock-world \
  -o ./java-world \
  -f JAVA_1_21_4 \
  --pruning pruning.json
```

The pruning configuration defines the retained or excluded regions for individual dimensions.

The target Minecraft version is illustrative and must be supported by the installed Chunker release.

The pruning schema is available at:

https://github.com/HiveGamesOSS/Chunker/blob/main/app/ui/public/schemas/pruning.schema.json

#### Assessment

Chunker is the preferred pruning tool when trimming is already part of a world-conversion workflow.

For existing Java worlds that do not require conversion, MCA Selector is generally the better choice.

For Bedrock-only trimming, the preservation implications of a Chunker round trip should be evaluated before adoption.

---

### 3.3. Chunky

**Recommendation: Preferred server-side trimming and terrain-management tool**

- **Repository:** https://github.com/pop4959/Chunky
- **Documentation:** https://github.com/pop4959/Chunky/wiki
- **License:** GPL-3.0
- **Implementation:** Java
- **Platforms:** Minecraft Java server platforms
- **Interfaces:** Minecraft server commands
- **Cost:** Free
- **Supported editions:** Java

#### Overview

Chunky is a Minecraft server plugin and mod primarily designed for terrain pre-generation.

It also supports trimming chunks based on geographical boundaries, making it particularly useful for maintaining worlds with enforced world borders.

Chunky should not be confused with Chunker, the cross-edition world converter.

#### Supported Server Platforms

Depending on the release:

- Paper.
- Spigot.
- Fabric.
- Forge.
- NeoForge.
- Sponge.

#### Capabilities

- Terrain pre-generation.
- Circular and rectangular region selection.
- Coordinate-based world trimming.
- Removal of chunks outside selected regions.
- Removal of chunks inside selected regions.
- Inhabited-time-based trimming constraints.
- World-border-related maintenance.
- Dimension-specific operations.

#### Advantages

- Established Minecraft server-management project.
- Open-source implementation.
- Runs directly within supported Minecraft servers.
- Can automate operations through the server console or RCON.
- Combines terrain generation and trimming.
- Useful for enforcing geographical storage boundaries.
- Does not require a separate world editor.

#### Limitations

- Requires a supported Minecraft server platform.
- Does not provide a standalone filesystem-level CLI.
- Does not support native Bedrock worlds.
- Less granular filtering than MCA Selector.
- Does not provide the same selection-manifest workflow.
- Server should be restarted after trimming to clear deleted chunks from memory.
- Map-rendering plugins may require a refresh.

#### Server Command Usage

Trim chunks outside a square with a 5,000-block radius centered around the origin:

```text
chunky trim world square 0 0 5000
```

The command operates on the named server world. Review and approve the confirmation according to the installed Chunky version.

After trimming, restart the server.

#### Assessment

Chunky is the preferred tool for maintaining a defined world boundary and pre-generating terrain on a running Java server.

It complements MCA Selector rather than replacing it.

Use Chunky for server-side geographical maintenance and MCA Selector for offline, metadata-driven operations.

---

### 3.4. Amulet Core

**Recommendation: Preferred framework for custom world-management tooling**

- **Repository:** https://github.com/Amulet-Team/Amulet-Core
- **Editor:** https://www.amuletmc.com/
- **Documentation:** https://amulet-core.readthedocs.io/
- **License:** Open-source core; review component-specific licensing
- **Implementation:** Python and supporting native libraries
- **Interfaces:** Python API, separate desktop editor
- **Cost:** Free core library; desktop licensing varies
- **Supported editions:** Java, Bedrock

#### Overview

Amulet Core is a Minecraft world-reading and world-writing library that abstracts differences between Minecraft save formats.

It provides the foundations needed to implement custom world-manipulation operations, including chunk deletion and selective world reconstruction.

Unlike MCA Selector, Amulet Core is primarily a development framework rather than a ready-made trimming application.

#### Capabilities

- Java and Bedrock world access.
- Dimension inspection.
- Chunk enumeration.
- Chunk reading and writing.
- Programmatic chunk deletion.
- Block and biome inspection.
- World format abstraction.
- Custom world-manipulation operations.
- Integration into Python applications.

#### Advantages

- Supports both major Minecraft editions.
- Enables custom retention policies.
- Can integrate with external metadata systems.
- Useful for creating reusable world-management libraries.
- Supports programmatic inspection before deletion.
- Enables specialized validation tools.
- Can be integrated into larger automation systems.

#### Limitations

- Requires custom software development.
- No equivalent out-of-the-box CLI to MCA Selector.
- APIs and compatibility may vary between releases.
- Native dependencies can complicate deployment.
- Custom deletion logic must correctly handle dimension and entity data.
- Desktop editor licensing differs from core-library licensing.

#### Installation Example

```bash
python3 -m venv .venv

source .venv/bin/activate

pip install amulet-core
```

Pin the library version and validate Python compatibility before implementing production workflows.

#### Potential Custom Use Cases

- Preserve chunks associated with a registry of player bases.
- Automatically protect player-created infrastructure.
- Generate world inventories.
- Apply different retention policies by dimension.
- Identify chunks containing designated blocks.
- Build a Bedrock-native trimming CLI.
- Integrate world management into a centralized server-management platform.

#### Assessment

Amulet Core is the preferred foundation when existing tools cannot express the required retention policy.

It is particularly interesting for developing cross-edition automation, but its flexibility comes with additional development and testing responsibilities.

---

### 3.5. FoxyNoTail MCBE Prune Tool

**Recommendation: Legacy Bedrock-specific trimming option**

- **Repository:** https://github.com/foxynotail/MCBE-Prune-Tool
- **Website:** https://foxynotail.com/tools/mcbe-prune-tool
- **License:** GPL-3.0
- **Implementation:** C++
- **Platforms:** Windows x64
- **Interfaces:** GUI; CLI in older releases
- **Cost:** Free
- **Supported editions:** Bedrock

#### Overview

MCBE Prune Tool is a Bedrock-specific utility that removes chunk data outside specified geographical boundaries.

It directly modifies the Bedrock world database rather than converting the world to another edition.

#### Capabilities

- Coordinate-based trimming.
- Dimension-specific retention boundaries.
- Removal of associated entity records.
- Removal of associated portal data.
- Optional database optimization.
- World backup functionality.
- Processing multiple dimensions.

#### Advantages

- Designed specifically for Bedrock Edition.
- Open-source software.
- Direct database pruning without cross-edition conversion.
- Accounts for certain separately stored entity and portal records.
- Relatively straightforward geographical retention model.

#### Limitations

- Windows-specific distribution.
- Version 3.0 removed command-line functionality.
- Earlier releases supported command-line execution.
- Upstream documentation identifies testing primarily against Bedrock 1.18.31–1.19.
- Modern Bedrock compatibility is not established by that documented test coverage.
- Limited filtering capabilities.
- Long-term maintenance status requires consideration.

#### Assessment

MCBE Prune Tool is useful for historical Bedrock worlds and provides an example of native Bedrock database pruning.

However, it should not be selected as the default for modern Linux-based automation due to platform constraints, discontinued CLI support, and uncertain compatibility with newer Bedrock versions.

---

### 3.6. MCToolKit

**Recommendation: Experimental unified world-management toolkit**

- **Repository:** https://github.com/TwoPlayz/MCToolKit
- **License:** LGPL-3.0-or-later
- **Implementation:** Rust
- **Platforms:** Windows, Linux, macOS
- **Interfaces:** GUI, CLI
- **Cost:** Free
- **Supported editions:** Java, Bedrock; additional legacy support varies by operation

#### Overview

MCToolKit combines Minecraft world conversion, pruning, NBT manipulation, and world inspection into a unified application.

Its Rust-based architecture includes dedicated components for Minecraft world formats and pruning operations.

#### Capabilities

- Rectangular chunk selection.
- Circular chunk selection.
- Polygon-based selection.
- Time-based filtering.
- Layered retention rules.
- Chunk inclusion and exclusion.
- Working-copy-based pruning.
- Backup support.
- Command-line world inspection.
- NBT inspection and editing.
- Integrated world conversion.

#### Advantages

- Open-source implementation.
- Native CLI.
- Supports both major Minecraft editions.
- Combines multiple world-management responsibilities.
- Flexible geographical selection.
- Separate world-output workflows.
- Potentially useful foundation for unified automation.

#### Limitations

- Early-stage project.
- Limited demonstrated production adoption.
- Upstream documentation acknowledges incomplete testing.
- Cross-platform operation requires independent validation.
- Bedrock-specific filtering and pruning behavior require testing.
- Long-term maintenance remains uncertain.

#### Command-Line Build

```bash
git clone https://github.com/TwoPlayz/MCToolKit.git

cd MCToolKit

cargo build --release -p mctk-cli
```

Inspect the pruning interface:

```bash
./target/release/mctk prune --help
```

Example from upstream documentation:

```bash
mctk prune java world pruned \
  --circle 0,0,500 \
  --time ">=1200"
```

Review the exact selection semantics before executing the command against valuable world data.

#### Assessment

MCToolKit is an interesting candidate for a future unified Minecraft world-management toolchain.

Its combination of cross-edition support, CLI operation, and flexible pruning makes it worth monitoring.

It should remain experimental until its reliability has been independently established.

---

### 3.7. Minecraft World Trimmer

**Recommendation: Experimental bulk storage optimization**

- **Repository:** https://github.com/Quozul/minecraft_world_trimmer
- **License:** MIT
- **Implementation:** Rust
- **Interfaces:** CLI
- **Cost:** Free
- **Supported editions:** Java

#### Overview

Minecraft World Trimmer is a specialized command-line utility designed to reduce the storage footprint of Minecraft Java Edition worlds.

Unlike tools primarily focused on geographical selection, Minecraft World Trimmer analyzes region files to identify unnecessary or incomplete chunk data and improve compression.

#### Capabilities

- Parallel region-file processing.
- Identification of unused chunks.
- Removal of incompletely generated chunks.
- Removal of certain invalid chunks and region files.
- Improved chunk compression.
- Automatic discovery of vanilla dimensions.
- Non-destructive analysis mode.
- In-place trimming mode.

#### Advantages

- Permissive open-source license.
- Lightweight command-line interface.
- Rust implementation.
- Parallel processing.
- Useful for very large pre-generated worlds.
- Provides a non-destructive check mode.
- Combines chunk removal and compression optimization.

#### Limitations

- Explicitly described by its developer as highly experimental.
- Documented testing is limited to vanilla Minecraft 1.20.6 and 1.21 worlds.
- Only certain chunk compression formats are supported.
- Unsupported compression methods may result in data loss.
- Write mode modifies region files in place.
- Modded and custom dimensions are not thoroughly tested.
- Does not provide MCA Selector's rich protected-region filtering.
- Invalid-data removal could discard recoverable world information.

#### Command-Line Installation

```bash
cargo install --git \
  https://github.com/Quozul/minecraft_world_trimmer.git
```

##### Analyze a World

```bash
minecraft_world_trimmer check ./world
```

##### Apply Trimming

```bash
minecraft_world_trimmer write ./world
```

Always run against an isolated working copy.

#### Published Storage Reduction Examples

The developer reports the following results:

| Test World | Before | After | Reduction |
|---|---:|---:|---:|
| Large survival server world | 134.1 GB | 27.2 GB | 79.7% |
| Newly pre-generated world | 235 MB | 2.4 MB | 98.9% |

Sizes are approximate decimal conversions of the published figures. Results are developer-reported and have not been independently reproduced.

Such reductions should not be expected for heavily developed worlds.

#### Assessment

Minecraft World Trimmer is potentially valuable for unusually large worlds containing substantial amounts of unused or pre-generated terrain.

Its limited documented compatibility and aggressive deletion behavior prevent it from being recommended as the standard production trimmer.

---

### 3.8. WorldBridge

**Recommendation: Emerging cross-edition world-management alternative**

- **Repository:** https://github.com/zazazel456/WorldBridge
- **License:** Source-available; review applicable terms
- **Interfaces:** GUI, CLI
- **Cost:** Free
- **Supported editions:** Java, Bedrock, additional historical editions

#### Overview

WorldBridge is primarily a cross-edition Minecraft world converter with additional world editing and trimming capabilities.

Its particular areas of interest include terrain boundary handling, historical Minecraft compatibility, and preservation of world data during conversion.

#### Capabilities

- World-map visualization.
- Geographical chunk selection.
- World trimming.
- In-place chunk editing.
- NBT editing.
- Cross-edition world conversion.
- Terrain blending for supported conversion workflows.
- Command-line operation.

#### Advantages

- Supports multiple Minecraft editions.
- Combines conversion and world editing.
- Free local execution.
- Interesting approach to terrain-boundary continuity.
- Potentially useful for historical world migrations.
- Provides an alternative to established conversion and trimming tools.

#### Limitations

- Emerging, alpha-stage software.
- Source-available licensing is not necessarily equivalent to open-source licensing.
- Exact trimming CLI capabilities should be verified for the selected release.
- Terrain blending is not guaranteed for every trimming or conversion workflow.
- Project-reported test results require independent verification.
- Long-term maintainability remains uncertain.

#### Assessment

WorldBridge warrants investigation for conversion workflows where terrain continuity and world-data preservation are particularly important.

It should not yet replace established tools for routine production trimming.

---

### 3.9. Universal Minecraft Tool

**Recommendation: Commercial fallback**

- **Website:** https://www.universalminecrafttool.com/
- **Pruner documentation:** https://www.universalminecrafttool.com/guides/pruner/how-to-prune-minecraft-world
- **License:** Proprietary
- **Interfaces:** Desktop application
- **Cost:** Subscription
- **Supported editions:** Java, Bedrock, Legacy Console

#### Overview

Universal Minecraft Tool is a commercial Minecraft world-management suite that includes a world converter, NBT editor, and dedicated pruning application.

It is designed to simplify world manipulation through a graphical interface.

#### Capabilities

- Visual world-map selection.
- Selective chunk removal.
- Java world pruning.
- Bedrock world pruning.
- Legacy console world pruning.
- Integrated world conversion.
- NBT editing.

#### Advantages

- Broad edition support.
- Integrated graphical workflow.
- Commercial product maintenance.
- Suitable for users who prioritize convenience.
- Potential fallback for unsupported world formats.

#### Limitations

- Proprietary implementation.
- Paid subscription required for pruning.
- No verified standalone automation CLI.
- Limited extensibility.
- External account and commercial service dependency.
- Less attractive for reproducible infrastructure.

#### Assessment

Universal Minecraft Tool is not recommended as the standard tool for automated or open-source infrastructure.

It may be worth considering for a one-time migration or trimming operation when free alternatives cannot process a particular world.

## 4. Chunk-Selection Capability Comparison

Not all trimming tools provide the same level of control.

| Capability | MCA Selector | Chunker | Chunky | Amulet Core | MCToolKit |
|---|---|---|---|---|---|
| Rectangular selection | Yes | Yes | Yes | Programmable | Yes |
| Circular selection | Yes | Not established | Yes | Programmable | Yes |
| Irregular region selection | Yes | Multiple regions | Shape-dependent | Programmable | Yes |
| Player-activity filtering | Yes | No | Yes | Programmable | Time-based |
| Block-content filtering | Yes | No | No | Programmable | Not verified |
| Biome filtering | Yes | No | No | Programmable | Not verified |
| Structure filtering | Yes | No | No | Programmable | Not verified |
| Timestamp filtering | Yes | No | No | Programmable | Time-based |
| Custom Boolean queries | Yes | No | Limited | Programmable | Layer-based |
| Exportable deletion manifest | Yes | Configuration-based | No | Programmable | Not verified |
| Graphical preview | Yes | Yes | External integrations | Via editor | Yes |
| Headless execution | Yes | Yes | Server required | Yes | Yes |
| Cross-edition support | No | Yes | No | Yes | Yes |

MCA Selector provides the most comprehensive established filtering capabilities for Java Edition.

Amulet Core offers greater theoretical flexibility but requires implementing and validating those capabilities independently.

## 5. World Storage Architecture

Understanding Minecraft's storage model is important when performing destructive operations.

### 5.1. Java Edition

Java Edition primarily uses Anvil region files.

| Storage Unit | Dimensions |
|---|---|
| Block | 1 × 1 × 1 |
| Chunk | 16 × 16 blocks horizontally |
| Region | 32 × 32 chunks |
| Region footprint | 512 × 512 blocks |
| Maximum chunks per region | 1,024 |

Modern Java worlds may contain separate directories for terrain, entities, and points of interest.

```text
world/
├── level.dat
├── region/
│   ├── r.0.0.mca
│   └── r.0.1.mca
├── entities/
├── poi/
├── playerdata/
├── advancements/
├── stats/
├── DIM-1/
│   ├── region/
│   ├── entities/
│   └── poi/
└── DIM1/
    ├── region/
    ├── entities/
    └── poi/
```

Server platforms may organize dimensions differently.

A world-trimming tool must account for associated entity and point-of-interest records rather than simply removing terrain data.

Deleting entire `.mca` files manually is generally discouraged because it removes up to 1,024 chunks at once and may leave associated data behind.

### 5.2. Bedrock Edition

Bedrock Edition primarily uses a Minecraft-specific LevelDB database.

```text
bedrock-world/
├── level.dat
├── level.dat_old
├── levelname.txt
├── db/
├── behavior_packs/
└── resource_packs/
```

Bedrock chunk data is stored within database records rather than independent Anvil region files.

Depending on the Minecraft version, the database may contain separately stored:

- Chunk terrain.
- Subchunks.
- Block entities.
- Entity actor records.
- Entity indexes.
- Biome information.
- Portal information.
- Pending tick information.
- Dimension-specific records.

Deleting arbitrary LevelDB files is not a valid trimming strategy.

A compatible Bedrock pruning tool must remove relevant records while maintaining database consistency.

Database compaction may also be necessary to reclaim physical disk space following logical deletion.

## 6. World-Trimming Strategies

### 6.1. Coordinate-Based Trimming

Retain chunks within explicitly defined geographical boundaries.

Example:

```text
Retain:
  X: -2048 through 2047
  Z: -2048 through 2047

Delete:
  Generated chunks outside those boundaries
```

#### Advantages

- Predictable results.
- Easy to reproduce.
- Easy to automate.
- Independent of potentially unreliable activity metadata.
- Suitable for converted Minecraft worlds.

#### Limitations

- Requires knowing where important structures exist.
- Can retain large amounts of unused terrain.
- Can accidentally remove distant player bases.

**Recommended use:** Initial world migration and bounded multiplayer servers.

### 6.2. Activity-Based Trimming

Identify chunks with minimal recorded player activity.

Example:

```text
InhabitedTime < 6000
```

#### Advantages

- Can identify explored but minimally inhabited terrain.
- Useful for long-running multiplayer worlds.
- Does not require a single geographical boundary.

#### Limitations

- Player activity does not necessarily indicate construction.
- Quickly constructed structures may have low activity values.
- Railways and tunnels may receive little recorded activity.
- Automated farms and remote infrastructure may be misclassified.
- Converted worlds may contain incomplete activity metadata.
- Time spent in a loaded chunk is not equivalent to direct player interaction.

**Recommended use:** Candidate identification, combined with protected-region rules.

### 6.3. Content-Based Trimming

Identify chunks using blocks, structures, entities, or other world contents.

Example indicators of possible development:

- Crafted storage containers.
- Furnaces.
- Redstone components.
- Rails.
- Beacons.
- Hoppers.
- Signs.
- Player-created block combinations.

#### Advantages

- May identify developed areas missed by activity-based filtering.
- Can protect specific types of infrastructure.
- Supports customized retention policies.

#### Limitations

- Naturally generated structures may contain the same blocks.
- Player construction may use exclusively naturally occurring materials.
- Block inspection can be computationally expensive.
- No block list can reliably identify every player modification.

**Recommended use:** Additional protection layer rather than an exclusive deletion criterion.

### 6.4. Timestamp-Based Trimming

Identify chunks that have not been updated within a specified period.

#### Advantages

- Useful for identifying potentially obsolete terrain.
- Can support long-running server-maintenance policies.
- Easy to incorporate into automated queries.

#### Limitations

- File and chunk timestamps do not necessarily represent player visits.
- Old structures may remain valuable.
- Server upgrades and background processing may alter timestamps.
- Conversion can invalidate historical timestamps.

**Recommended use:** Supplemental candidate-identification heuristic.

### 6.5. World-Border Trimming

Remove chunks outside an established server world boundary.

#### Advantages

- Predictable maximum geographical footprint.
- Suitable for recurring maintenance.
- Useful after excessive terrain pre-generation.
- Prevents unnecessary retention outside accessible areas when paired with an enforced border.

#### Limitations

- Important locations outside the border may be lost.
- Boundaries must be configured independently for each relevant dimension.
- Trimming does not itself prevent players from generating new terrain.

**Recommended tools:** Chunky or MCA Selector.

### 6.6. Dimension Reset

Remove all generated terrain in a selected dimension.

Typical use cases include:

- Resetting an undeveloped Nether.
- Resetting an explored but undeveloped End.
- Regenerating a dimension after a Minecraft upgrade.

A dimension reset must account for associated entity data, points of interest, player locations, portal relationships, and server-specific directory structures.

**Recommended use:** Dimensions with no important player-created infrastructure.

### 6.7. Hybrid Policy-Based Trimming

Combine explicit geographical protection with multiple indicators of unnecessary terrain.

Example policy:

```text
Delete a chunk only when:

  The chunk is outside every protected region
  AND
  The chunk has minimal recorded player activity
  AND
  The chunk contains no designated infrastructure indicators
  AND
  The chunk is outside protected infrastructure corridors
```

This approach combines deterministic safety boundaries with data-driven selection.

**Recommended use:** Mature, automated world-maintenance workflows.

## 7. Protected Regions and Retention Buffers

World-trimming policies should explicitly define locations that must never be removed.

### Protected Assets

- Player bases.
- Villages.
- Farms.
- Trading halls.
- Storage facilities.
- Spawn areas.
- Roads.
- Railways.
- Nether highways.
- Underground tunnels.
- Portal networks.
- Community buildings.
- Redstone installations.
- Custom landmarks.

### Recommended Buffer Sizes

| Protected Asset | Suggested Starting Buffer |
|---|---:|
| Small standalone building | 32–64 blocks |
| Individual player base | 128–256 blocks |
| Village or farm complex | 128–256 blocks |
| Major settlement | 256–512 blocks |
| Roads and railways | 32–64 blocks on each side |
| Underground infrastructure | 64–128 blocks |
| Spawn area | 256–512 blocks |

These are operational starting points, not Minecraft requirements.

Larger buffers may be necessary for complex infrastructure, farms, or terrain continuity.

### Protection Policy

Protected regions should take precedence over automatic deletion criteria.

A chunk that satisfies an activity-based or timestamp-based deletion rule must still be retained when it overlaps an explicitly protected area.

When converting block coordinates to chunk coordinates, use mathematical floor division rather than truncation toward zero. This is especially important for negative coordinates.

## 8. Terrain Regeneration and World Compatibility

Deleting chunks does not permanently prevent terrain from existing in those locations.

Minecraft regenerates missing chunks when they are subsequently required.

### Regeneration Considerations

- Regenerated terrain uses the current world-generation implementation.
- Java and Bedrock terrain generation is not identical.
- Minecraft version upgrades can change terrain generation.
- Structures may regenerate in different locations.
- Biome boundaries may change.
- Existing and regenerated terrain may form visible seams.
- Previously removed resources may become available again.

Minecraft's built-in terrain blending may reduce some transitions, but it does not guarantee seamless regeneration for every world or conversion.

### World Borders

Trimming should be paired with a world border when the objective is to permanently limit geographical growth.

For Java Edition, the built-in world border or an appropriate server-side solution can constrain access to regenerated terrain.

A 4,096-block square world has a border size of 4,096 blocks, not a radius of 4,096 blocks.

World-border settings and trimming boundaries should use the same coordinate center and clearly distinguish radius from diameter.

## 9. Storage Optimization Considerations

World trimming reduces the amount of retained terrain data, but physical storage savings depend on the underlying storage format and filesystem.

| Operation | Primary Effect |
|---|---|
| Chunk deletion | Removes unwanted world data |
| Region-file deletion | Removes entire unused region files |
| Region defragmentation | Reclaims unused space within Java region files |
| LevelDB compaction | Reclaims obsolete Bedrock database storage |
| Filesystem compression | Reduces physical storage consumption |
| World archival | Moves inactive worlds to lower-cost storage |
| Snapshot expiration | Releases blocks retained by historical snapshots |

### ZFS Considerations

When Minecraft worlds are stored on ZFS:

- Create snapshots before destructive operations.
- Stop the Minecraft server before taking application-consistent backups.
- Perform trimming against a separate dataset or working copy where practical.
- Measure logical and physical storage usage independently.
- Account for snapshots retaining blocks that were deleted from the active dataset.
- Do not expect immediate pool-level space savings while pre-trim snapshots remain.

ZFS snapshots provide convenient rollback but should not replace independent backups.

## 10. Recommended Operational Workflow

The preferred approach separates retention planning from destructive execution.

```text
Original Minecraft World
          |
          v
Stop Minecraft Server
          |
          v
Immutable Backup / Snapshot
          |
          v
Create Working Copy
          |
          v
Inventory World and Dimensions
          |
          v
Load Protected Regions
          |
          v
Evaluate Retention Policies
          |
          v
Generate Deletion Manifest
          |
          v
Review and Validate Manifest
          |
          v
Apply Chunk Deletion
          |
          v
Defragment / Compact Storage
          |
          v
Validate Trimmed World
          |
          v
Deploy Trimmed World
          |
          v
Retain Rollback Backup
```

For server-side tools such as Chunky, use a maintenance window, prevent player access during the operation, and restart the server after trimming.

### Operational Principles

1. Never trim the only existing copy of a world.
2. Stop the server before offline world manipulation.
3. Pin the trimming-tool version.
4. Treat protected regions as authoritative.
5. Prefer non-destructive selection and preview operations.
6. Generate a deletion manifest where supported.
7. Review unexpectedly large selections before execution.
8. Validate dimensions independently.
9. Maintain a recoverable backup.
10. Record the operation and its storage impact.
11. Restart and validate the intended Minecraft server before restoring player access.
12. Require explicit approval for significant destructive operations.

## 11. Automated Retention Policies

A mature world-management system should separate retention policies from the implementation of the trimming tool.

This allows policies to remain stable even when underlying tools change.

### Example Policy Definition

The following is a proposed tool-independent YAML configuration format.

It is an architectural example, not a configuration format natively supported by MCA Selector or Chunker.

```yaml
version: 1

world:
  name: survival
  edition: java

defaults:
  dry_run: true
  require_approval: true
  backup_required: true
  fail_on_unknown_dimension: true
  max_delete_percent: 40

dimensions:
  overworld:
    enabled: true

    protected_regions:
      - name: spawn
        shape: rectangle
        min_x: -512
        max_x: 512
        min_z: -512
        max_z: 512

      - name: main-base
        shape: rectangle
        min_x: 1000
        max_x: 1500
        min_z: 2000
        max_z: 2500
        buffer: 128

    retention:
      minimum_inhabited_ticks: 6000

      protect_blocks:
        - minecraft:beacon
        - minecraft:hopper
        - minecraft:rail

  nether:
    enabled: false

  end:
    enabled: false

execution:
  provider: mca-selector
  generate_manifest: true
  defragment: true
```

### Policy Requirements

A retention-policy engine should:

- Validate coordinate ranges.
- Normalize block and chunk coordinates.
- Support independent dimension policies.
- Merge overlapping protected regions.
- Apply protection buffers.
- Prevent protected chunks from entering deletion manifests.
- Report selected and retained chunk counts.
- Require approval when deletion exceeds a configured threshold.
- Bind deletion manifests to the analyzed world state.
- Reject stale manifests when world data has changed.
- Record tool and policy versions.

### Policy Precedence

| Priority | Rule | Behavior |
|---|---|---|
| 1 | Backup and safety requirements | Prevent execution if requirements fail |
| 2 | Explicit protected regions | Always retain |
| 3 | Protected infrastructure | Always retain |
| 4 | Dimension-specific exclusions | Skip disabled dimensions |
| 5 | Retention rules | Retain matching chunks |
| 6 | Deletion rules | Identify eligible chunks |
| 7 | Deletion thresholds | Require approval or abort |
| 8 | Execution | Apply validated manifest |

A chunk should only be removed when it is eligible for deletion and no higher-priority protection rule applies.

## 12. Automation Architecture

A provider-based architecture can support multiple trimming tools without binding the entire world-management workflow to a single implementation.

```text
World Management CLI
          |
          v
Retention Policy Engine
          |
          v
Provider Interface
          |
          +-- MCA Selector Provider
          |
          +-- Chunker Provider
          |
          +-- Chunky Provider
          |
          +-- Amulet Provider
          |
          +-- Additional Providers
```

### Provider Responsibilities

Each provider should advertise its supported capabilities.

| Capability | Description |
|---|---|
| Inspect | Enumerate world information and dimensions |
| Select | Evaluate chunk-selection criteria |
| Preview | Report potential changes without modifying the world |
| Export | Produce a deletion or retention manifest |
| Delete | Execute validated chunk removal |
| Compact | Reclaim unused world-storage space |
| Validate | Perform format-specific integrity checks |

Providers should not silently ignore unsupported policies.

For example, if a retention policy requires block-content filtering and the selected provider only supports geographical pruning, execution should fail rather than downgrade to a less restrictive policy.

### Execution Modes

| Mode | Behavior |
|---|---|
| Inspect | Read world metadata |
| Plan | Evaluate retention rules |
| Preview | Summarize expected changes |
| Apply | Execute approved deletion |
| Validate | Verify the resulting world |
| Rollback | Restore a pre-operation backup |

## 13. Repository Placement

An earlier draft proposed a separate `minecraft-world-tools/` repository here. It is superseded by the two-repository model ([ADR-0002](../decisions/ADR-0002-two-repositories.md)):

- **`minecraft-assistant`** holds provider implementations, automation scripts (inspect, plan, apply, compact, validate, rollback), validation logic, the world-trimming skill, default policies and knowledge. See [architecture §23](../design/system-architecture.md#23-implementation-structure).
- **The user's worlds repository** holds per-world configuration, retention policies, protected-region definitions, selection manifests and operation summaries. See [architecture §24](../design/system-architecture.md#24-worlds-repository-contract).

The classification below still applies; version-controlled data is split between the two repositories as described above.

### Version-Controlled Data

- Retention policies.
- Protected-region definitions.
- Provider implementations.
- Tool versions.
- Automation scripts.
- Validation logic.
- Selection manifests.
- Operation summaries.

### Externally Stored Data

- Minecraft world files.
- World backups.
- Filesystem snapshots.
- Large rendered world maps.
- Temporary working copies.
- Archived worlds.

## 14. Validation Checklist

### Pre-Trimming Validation

- [ ] Original world is backed up.
- [ ] Backup is recoverable.
- [ ] Minecraft server is stopped for offline processing.
- [ ] Source world edition and version are identified.
- [ ] Trimming-tool version is recorded.
- [ ] Tool supports the world format.
- [ ] Relevant dimensions are identified.
- [ ] Protected regions are defined.
- [ ] Coordinate units are verified.
- [ ] Protection buffers are applied.
- [ ] Deletion manifest is reviewed.
- [ ] No protected chunks appear in the deletion manifest.
- [ ] Deletion percentage is within approved limits.

### Post-Trimming Validation

- [ ] World loads successfully.
- [ ] Minecraft server starts successfully.
- [ ] Server logs contain no significant world-loading errors.
- [ ] Main bases remain intact.
- [ ] Protected villages remain intact.
- [ ] Farms remain intact.
- [ ] Roads and railways remain intact.
- [ ] Underground infrastructure remains intact.
- [ ] Nether portals function correctly.
- [ ] Player inventories remain intact.
- [ ] Protected entities remain intact.
- [ ] Player locations remain valid.
- [ ] Deleted chunks regenerate successfully.
- [ ] Terrain boundaries are acceptable.
- [ ] World-border configuration remains correct.
- [ ] Final storage consumption is recorded.

## 15. Operational Metrics

World-maintenance operations should generate measurable results.

| Metric | Purpose |
|---|---|
| Original chunk count | Establish baseline |
| Retained chunk count | Measure preserved terrain |
| Deleted chunk count | Measure trimming effectiveness |
| Protected chunk count | Verify protection coverage |
| Original logical size | Measure pre-operation data volume |
| Final logical size | Measure post-operation data volume |
| Original physical size | Measure filesystem consumption |
| Final physical size | Measure reclaimed storage |
| Storage reduction percentage | Quantify effectiveness |
| Backup size | Measure backup overhead |
| Operation duration | Track maintenance performance |
| Validation errors | Identify integrity problems |

### Storage Reduction Calculation

```text
Storage Reduction (%) =
  ((Original Size - Final Size) / Original Size) × 100
```

Example:

| Metric | Value |
|---|---:|
| Original world size | 100 GB |
| Trimmed world size | 25 GB |
| Storage reclaimed | 75 GB |
| Storage reduction | 75% |

Actual physical storage savings may differ because of compression, snapshots, and filesystem allocation behavior.

## 16. Recommended Technology Stack

| Responsibility | Preferred Tool |
|---|---|
| Filesystem backups | ZFS snapshots and independent backups |
| World conversion | Chunker CLI |
| Java world trimming | MCA Selector CLI |
| Conversion-integrated pruning | Chunker CLI |
| Server-side world-border trimming | Chunky |
| Java region defragmentation | MCA Selector |
| Custom cross-edition manipulation | Amulet Core |
| Experimental unified management | MCToolKit |
| Experimental storage optimization | Minecraft World Trimmer |
| Terrain pre-generation | Chunky |
| Retention-policy configuration | YAML or JSON |
| Automation | Bash or Python |
| Configuration management | Git |
| Remote server commands | RCON |
| World visualization | MCA Selector or existing map-rendering tools |
| Final validation | Target Minecraft server |

## 17. Final Recommendation

### Adopt

**MCA Selector**

Use as the default offline Java Edition trimming tool.

Its comprehensive filtering engine, CLI interface, selection manifests, and region defragmentation provide the best established foundation for safe, automated world maintenance.

**Chunker**

Use when converting worlds and applying coordinate-based pruning as part of the same operation.

**Chunky**

Use for server-side terrain generation, geographical trimming, and world-border management.

### Evaluate

**Amulet Core**

Evaluate as a framework for developing custom cross-edition world-management operations, particularly when native Bedrock automation or custom retention policies are required.

### Monitor

**MCToolKit**

Monitor as a potential unified replacement for multiple specialized tools.

**WorldBridge**

Monitor for improved cross-edition world manipulation and terrain-boundary handling.

**Minecraft World Trimmer**

Evaluate experimentally for exceptionally large worlds with substantial unused or pre-generated terrain.

### Legacy or Fallback

**MCBE Prune Tool**

Retain as a potential option for older Bedrock worlds, but do not adopt as the standard modern automation solution.

**Universal Minecraft Tool**

Consider as a commercial fallback when free tools cannot process required world formats.

### Recommended Default Workflow

For a Bedrock world being migrated to Java Edition:

```text
Bedrock World
      |
      v
Chunker CLI
      |
      v
Java World
      |
      v
MCA Selector CLI
      |
      v
Validated and Trimmed Java World
      |
      v
Minecraft Server
      |
      v
Chunky for Ongoing Border
Management and Pre-generation
```

This combination provides a strong foundation using established, locally executable, open-source software without requiring subscriptions.

## 18. References

### MCA Selector

- https://github.com/Querz/mcaselector
- https://github.com/Querz/mcaselector/releases
- https://github.com/Querz/mcaselector/wiki/CLI-Mode
- https://github.com/Querz/mcaselector/wiki/Chunk-Filter

### Chunker

- https://github.com/HiveGamesOSS/Chunker
- https://github.com/HiveGamesOSS/Chunker/releases
- https://github.com/HiveGamesOSS/Chunker/blob/main/app/ui/public/schemas/pruning.schema.json
- https://learn.microsoft.com/en-us/minecraft/creator/documents/chunkeradvancedmode

### Chunky

- https://github.com/pop4959/Chunky
- https://github.com/pop4959/Chunky/wiki/Commands
- https://github.com/pop4959/Chunky/wiki/Trimming-chunks

### Amulet Core

- https://github.com/Amulet-Team/Amulet-Core
- https://amulet-core.readthedocs.io/
- https://www.amuletmc.com/

### MCBE Prune Tool

- https://github.com/foxynotail/MCBE-Prune-Tool
- https://foxynotail.com/tools/mcbe-prune-tool

### MCToolKit

- https://github.com/TwoPlayz/MCToolKit

### Minecraft World Trimmer

- https://github.com/Quozul/minecraft_world_trimmer

### WorldBridge

- https://github.com/zazazel456/WorldBridge

### Universal Minecraft Tool

- https://www.universalminecrafttool.com/
- https://www.universalminecrafttool.com/guides/pruner/how-to-prune-minecraft-world

## 19. Evaluation Limitations

This evaluation is based on upstream source repositories, published documentation, licensing information, and documented functionality.

No independent world-trimming benchmarks or destructive operations against representative production worlds were performed.

The following require additional validation before production adoption:

- Exact Minecraft version compatibility.
- Bedrock entity and database integrity.
- Modded world compatibility.
- Custom dimension support.
- Performance on very large worlds.
- Physical storage reclamation.
- CLI compatibility across tool releases.
- Reliability of activity-based metadata after conversion.
- Experimental tool stability.

The proposed provider architecture, retention-policy schema, buffer sizes, and deletion thresholds are design recommendations rather than existing standardized Minecraft tooling interfaces.

The preference for MCA Selector is based on its maturity, documented filtering capabilities, open-source licensing, and operational suitability rather than independent performance benchmarks.