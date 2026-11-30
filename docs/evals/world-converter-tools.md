# Minecraft World Converters — Tool Evaluation

**Category:** Gaming Infrastructure / Minecraft / World Management  
**Status:** Evaluation — dated snapshot, findings as of 2026-11-30 (not updated as implementation proceeds; see [ADR-0012](../decisions/ADR-0012-living-designs-dated-evals.md))  
**Delivery scope:** [roadmap.md](../roadmap.md) · **Decisions:** [decisions/](../decisions/README.md)

## 1. Overview

Minecraft Java Edition and Bedrock Edition use different world storage formats, block representations, entity definitions, and game mechanics. Migrating worlds between editions requires specialized conversion tools that understand these differences.

This document evaluates Minecraft world converters with an emphasis on:

- Free and open-source software.
- Local and offline execution.
- Linux and headless server compatibility.
- Command-line interfaces and automation.
- Bidirectional Java and Bedrock conversion.
- World conversion fidelity.
- World pruning and manipulation capabilities.
- Project maturity and maintainability.
- Freedom from subscriptions and proprietary service dependencies.

The primary objective is to identify tooling suitable for both one-time world migrations and repeatable, automated Minecraft world-management workflows.

## 2. Tool Comparison

| Tool | License / Cost | CLI | Bedrock ↔ Java | Recommendation |
|---|---|---|---|---|
| [Chunker](https://github.com/HiveGamesOSS/Chunker) | MIT / Free | Yes | Yes | Best overall; preferred default |
| [je2be](https://github.com/kbinani/je2be-core) | GPL-3.0 core / Free | Library integration; standalone CLI not verified | Yes | Best established alternative to evaluate |
| [Amulet](https://www.amuletmc.com/) | Older OSS releases; newer paid releases | Python API | Yes | Custom tooling and world manipulation |
| [MCToolKit](https://github.com/TwoPlayz/MCToolKit) | LGPL-3.0 / Free | Yes | Yes | Promising but experimental |
| [WorldBridge](https://github.com/zazazel456/WorldBridge) | Source-available / Free | Yes | Yes | Promising alternative; alpha |
| [Universal Minecraft Tool](https://www.universalminecrafttool.com/) | Proprietary / Subscription | Not verified | Yes | Commercial fallback for conversion fidelity |

Recommendations prioritize open-source licensing, automation, operational independence, and maintainability rather than conversion fidelity alone.

## 3. Individual Tool Evaluations

### 3.1. Chunker

**Recommendation: Preferred default converter**

- **Repository:** https://github.com/HiveGamesOSS/Chunker
- **Downloads:** https://github.com/HiveGamesOSS/Chunker/releases
- **Website:** https://oss.chunker.app/
- **License:** MIT
- **Implementation:** Java
- **Platforms:** Linux, Windows, macOS
- **Interfaces:** Desktop application, CLI
- **Cost:** Free

#### Overview

Chunker is an open-source Minecraft world converter developed by Hive Games. It is documented by Microsoft in the Minecraft Creator documentation, although it remains a third-party project.

Chunker provides both a graphical desktop application and a standalone command-line application, making it suitable for individual migrations and automated server-management workflows.

#### Capabilities

- Bedrock-to-Java conversion.
- Java-to-Bedrock conversion.
- World version upgrades and downgrades.
- Conversion of multiple dimensions.
- Block and biome conversion.
- Block entity conversion.
- Container and item conversion.
- In-game map conversion.
- Configurable chunk pruning.
- Custom block and biome mappings.
- Custom dimension mappings.
- JSON-based conversion configuration.

#### Advantages

- Permissive open-source license.
- No subscription requirement.
- Local execution without uploading world data.
- Documented command-line interface.
- Cross-platform compatibility.
- Suitable for headless Linux environments.
- Configurable and reproducible conversions.
- Established upstream documentation.
- Integrated pruning capabilities.

#### Limitations

- Cross-edition conversion does not preserve entities or player inventories according to Microsoft's documented capabilities.
- Villagers, pets, animals, and other entities may need to be recreated.
- Redstone contraptions may require modification after conversion.
- Edition-specific gameplay mechanics cannot necessarily be translated.
- Bedrock add-ons and Java mods are not automatically portable.
- Regenerated terrain may produce seams at chunk boundaries.

#### Command-Line Usage

Chunker requires Java 17 or newer according to its upstream documentation.

Example Bedrock-to-Java conversion:

```bash
java -Xmx8G -jar chunker-cli.jar \
  -i ./bedrock-world \
  -o ./java-world \
  -f JAVA_1_21_4
```

Example conversion with pruning configuration:

```bash
java -Xmx8G -jar chunker-cli.jar \
  -i ./bedrock-world \
  -o ./java-world \
  -f JAVA_1_21_4 \
  --pruning pruning.json \
  --converterSettings conversion.json
```

Supported configuration parameters include:

| Parameter | Purpose |
|---|---|
| `--inputDirectory` | Source world |
| `--outputDirectory` | Destination world |
| `--outputFormat` | Target edition and version |
| `--pruning` | Chunk retention and removal rules |
| `--blockMappings` | Custom block mappings |
| `--biomeMappings` | Custom biome mappings |
| `--worldSettings` | World-level configuration |
| `--converterSettings` | Conversion behavior |
| `--dimensionRegistry` | Custom dimension definitions |
| `--dimensionMappings` | Dimension mappings |

The JAR filename and target Minecraft version are illustrative. Select the appropriate release and supported output format before execution.

#### Assessment

Chunker offers the strongest combination of operational simplicity, open-source licensing, automation support, and documented configuration.

It should be the default converter unless specific world-preservation requirements justify another tool.

---

### 3.2. je2be

**Recommendation: Primary alternative to Chunker**

- **Repository:** https://github.com/kbinani/je2be-core
- **Web application:** https://je2be.app/
- **License:** GPL-3.0 for the core library
- **Implementation:** C++
- **Interfaces:** Web application, desktop application, conversion library
- **Cost:** Free

#### Overview

je2be is a Minecraft world-conversion engine focused on interoperability between Minecraft editions.

Its conversion library is separated from its application frontends, allowing developers to potentially integrate the underlying conversion functionality into other applications.

#### Capabilities

- Java-to-Bedrock conversion.
- Bedrock-to-Java conversion.
- Legacy Xbox 360 world conversion.
- Legacy PlayStation 3 world conversion.
- Conversion of terrain and structures.
- Conversion of supported entities and associated data.
- Programmatic integration through its core library.

#### Advantages

- Free and open-source conversion engine.
- Native C++ implementation.
- Supports legacy console worlds.
- Potentially better preservation of certain entity types than Chunker.
- Useful for independently validating conversion results.
- No required commercial subscription.

#### Limitations

- A straightforward, officially documented standalone Linux CLI distribution was not verified.
- Automated integration may require compiling the library or creating a wrapper.
- GPL-3.0 obligations must be considered when distributing integrated software.
- Entity preservation is not guaranteed to be complete.
- Conversion configuration and automation workflows are less clearly documented than Chunker's.

#### Assessment

je2be should be evaluated when Chunker fails to preserve important world data, particularly entities.

For valuable survival worlds containing villagers, pets, and extensive animal farms, converting the same backup with both Chunker and je2be provides a useful basis for comparison.

---

### 3.3. Amulet

**Recommendation: World manipulation and custom tooling**

- **Website:** https://www.amuletmc.com/
- **Editor repository:** https://github.com/Amulet-Team/Amulet-Map-Editor
- **Core repository:** https://github.com/Amulet-Team/Amulet-Core
- **Implementation:** Python and native supporting libraries
- **Interfaces:** Desktop editor, programmatic API
- **Cost:** Depends on component and release

#### Overview

Amulet is a general-purpose Minecraft world editor and conversion framework.

Unlike dedicated converters, Amulet provides infrastructure for reading, modifying, translating, and writing Minecraft world data programmatically.

It is particularly relevant when building custom Minecraft world-management tools.

#### Capabilities

- Java and Bedrock world conversion.
- Block and chunk manipulation.
- World inspection.
- Region copying.
- Custom transformation operations.
- Programmatic access to world data.
- Selective world modification.
- World format abstraction.

#### Advantages

- Flexible programmatic architecture.
- Suitable for custom world-management applications.
- Supports both major Minecraft editions.
- Can be used for specialized world transformations.
- Useful for building custom validation and migration utilities.

#### Limitations

- More complex than a dedicated converter.
- Not primarily designed as a standalone headless conversion CLI.
- Older free releases may lack support for newer Minecraft versions.
- Newer desktop editor releases require a purchased license.
- Licensing differs between versions and individual components.
- Conversion fidelity requires independent validation.

#### Assessment

Amulet is most valuable as a development framework rather than the default world converter.

It should be considered when existing CLI tools cannot perform a required operation or when building custom Minecraft world-management software.

---

### 3.4. MCToolKit

**Recommendation: Experimental all-in-one toolkit**

- **Repository:** https://github.com/TwoPlayz/MCToolKit
- **License:** LGPL-3.0
- **Implementation:** Rust
- **Interfaces:** Desktop application, CLI
- **Cost:** Free

#### Overview

MCToolKit is an emerging Minecraft toolkit that combines world conversion, pruning, NBT editing, and world exploration into a single application.

Its architecture includes a dedicated Rust command-line component.

#### Capabilities

- Java-to-Bedrock conversion.
- Bedrock-to-Java conversion.
- Legacy console world conversion.
- Chunk pruning.
- Box, circle, and polygon-based region selection.
- NBT editing.
- Entity and item conversion.
- World visualization.
- Conversion reporting.

#### Advantages

- Open-source implementation.
- Native command-line interface.
- Combines multiple world-management responsibilities.
- Supports conversion and pruning in the same toolkit.
- Rust implementation may provide useful performance characteristics.
- Source code can be inspected and extended.

#### Limitations

- Early-stage project.
- Upstream documentation explicitly warns that converted sample worlds have not yet been validated by opening them in Minecraft.
- Linux and macOS support is less thoroughly tested than Windows.
- Entity properties and edition-specific item data may be incomplete.
- Long-term maintenance and stability remain uncertain.

#### Command-Line Build

```bash
git clone https://github.com/TwoPlayz/MCToolKit.git
cd MCToolKit

cargo build --release -p mctk-cli
```

Inspect the available commands:

```bash
cargo run --release -p mctk-cli -- --help
```

#### Assessment

MCToolKit is architecturally attractive because it combines conversion, pruning, editing, and inspection.

However, it should remain experimental until its conversion fidelity, platform compatibility, and operational reliability have been demonstrated.

---

### 3.5. WorldBridge

**Recommendation: Emerging converter worth monitoring**

- **Repository:** https://github.com/zazazel456/WorldBridge
- **License:** Source-available; review redistribution terms
- **Interfaces:** Graphical interface, CLI
- **Cost:** Free

#### Overview

WorldBridge is an emerging Minecraft world converter focused on broad version and edition compatibility, terrain continuity, and preservation of world data.

It also provides world editing and pruning functionality.

#### Capabilities

- Java-to-Bedrock conversion.
- Bedrock-to-Java conversion.
- Legacy console and Pocket Edition conversion.
- Conversion across historical Minecraft versions.
- Entity and player conversion.
- Villager trade and pet preservation for supported conversions.
- Terrain boundary blending.
- Chunk pruning.
- World composition.
- NBT editing.
- Command-line execution.

#### Advantages

- Free local execution.
- Broad historical edition support.
- Documented command-line interface.
- Explicit attention to terrain seams.
- Potentially valuable entity-preservation capabilities.
- Project-reported testing against real Minecraft servers and world data.
- Integrated world manipulation capabilities.

#### Limitations

- Alpha-stage software.
- Source-available licensing should not be assumed equivalent to a conventional open-source license.
- Project-reported benchmarks have not been independently validated for this evaluation.
- Some console conversion targets remain untested on actual consoles.
- Complex migrations still require manual inspection.

#### Command-Line Usage

```bash
git clone https://github.com/zazazel456/WorldBridge.git
cd WorldBridge

./run.sh convert ./bedrock-world ./java-world --to java
```

#### Assessment

WorldBridge is particularly interesting for migrations where entity preservation, historical Minecraft compatibility, and terrain continuity are important.

It warrants evaluation alongside Chunker and je2be but should not yet replace a mature default converter.

---

### 3.6. Universal Minecraft Tool

**Recommendation: Commercial fallback**

- **Website:** https://www.universalminecrafttool.com/
- **Converter:** https://www.universalminecrafttool.com/features/converter
- **Pricing:** https://www.universalminecrafttool.com/pricing
- **License:** Proprietary
- **Interfaces:** Desktop application
- **Cost:** Subscription

#### Overview

Universal Minecraft Tool is a commercial Minecraft world-management suite that combines conversion, pruning, and NBT editing.

Its primary differentiator is its advertised support for detailed conversion of entities, items, and associated world data.

#### Capabilities

- Java-to-Bedrock conversion.
- Bedrock-to-Java conversion.
- Legacy console conversion.
- Entity conversion.
- Item and inventory-related data conversion.
- Block entity conversion.
- Biome conversion.
- World pruning.
- NBT editing.

#### Advantages

- Commercially maintained product.
- Advertised comprehensive entity conversion.
- Integrated world-management capabilities.
- Suitable for users who prioritize convenience over automation.
- Potential fallback when free converters cannot preserve critical world data.

#### Limitations

- Closed-source software.
- Subscription required for conversion and pruning.
- Account dependency.
- No verified standalone automation CLI.
- Limited ability to inspect or extend implementation.
- Designed primarily for vanilla worlds.

#### Pricing

| Plan | Cost | Converter included |
|---|---|---|
| Free | $0 | No |
| Monthly | $15/month | Yes |
| Annual | $60/year | Yes |

Pricing reflects the November 2026 review and is subject to change.

#### Assessment

Universal Minecraft Tool should not be the default choice for an open-source or automation-oriented infrastructure environment.

It may nevertheless be worthwhile for a one-time migration of a valuable world when other converters fail to preserve critical data.

## 4. Conversion Fidelity

World conversion should not be treated as a simple file-format transformation.

Java and Bedrock differ in their internal representations and gameplay mechanics. A successful conversion may produce a technically valid world while still losing important gameplay information.

| World Component | Conversion Considerations |
|---|---|
| Terrain | Generally well supported |
| Buildings | Generally well supported |
| Blocks | Edition-specific blocks may require substitution |
| Block states | Orientation, waterlogging, and other properties require validation |
| Biomes | Mapping differences may exist |
| World seed | Can be retained, but terrain generation may differ |
| Containers | Verify inventories and item metadata |
| Enchantments | Edition-specific differences may exist |
| Villagers | Verify professions, trades, and persistence |
| Animals | Verify entity conversion and population |
| Pets | Verify ownership and taming information |
| Player inventories | Frequently unsupported or incomplete |
| Ender chests | Require explicit validation |
| Player progression | Achievements, statistics, and experience may not transfer |
| Redstone | Edition-specific behavior can break contraptions |
| Command blocks | Commands may require rewriting |
| Nether portals | Verify linking and coordinates |
| Generated structures | Structure metadata may be lost or altered |
| Mods and add-ons | Generally require separate migration |
| Terrain boundaries | Newly generated chunks may introduce visible seams |

No converter should be assumed to provide lossless conversion between editions.

## 5. Evaluation by Use Case

| Use Case | Preferred Tool |
|---|---|
| General Bedrock-to-Java migration | Chunker |
| General Java-to-Bedrock migration | Chunker |
| Automated Linux server migration | Chunker |
| Repeatable, configuration-driven conversion | Chunker |
| Conversion and pruning in a single operation | Chunker |
| Alternative entity-preservation evaluation | je2be |
| Custom world-management development | Amulet Core |
| Legacy console migration | je2be or WorldBridge |
| Historical Minecraft version conversion | WorldBridge |
| Terrain seam mitigation | Evaluate WorldBridge |
| Experimental all-in-one management | MCToolKit |
| Commercial high-fidelity migration | Universal Minecraft Tool |

## 6. Complementary World-Trimming Tools

World conversion and world trimming are separate responsibilities. Although some converters support both operations, dedicated trimming tools may provide more granular control.

| Tool | License / Cost | CLI / API | Java | Bedrock | Recommendation |
|---|---|---|---|---|---|
| [MCA Selector](https://github.com/Querz/mcaselector) | MIT / Free | CLI | Yes | No | Preferred Java trimmer |
| [Chunker](https://github.com/HiveGamesOSS/Chunker) | MIT / Free | CLI + JSON | Yes | Yes | Integrated conversion and pruning |
| [Amulet Core](https://github.com/Amulet-Team/Amulet-Core) | Component-dependent | Python API | Yes | Yes | Custom trimming logic |
| [MCToolKit](https://github.com/TwoPlayz/MCToolKit) | LGPL-3.0 / Free | CLI available | Yes | Yes | Experimental |
| [WorldBridge](https://github.com/zazazel456/WorldBridge) | Source-available / Free | CLI available | Yes | Yes | Experimental |
| [Universal Minecraft Tool](https://www.universalminecrafttool.com/) | Subscription | GUI | Yes | Yes | Commercial alternative |

### MCA Selector

MCA Selector is the preferred dedicated world-trimming tool for Java Edition.

Its capabilities include:

- Coordinate-based chunk selection.
- Player activity filtering.
- Block palette filtering.
- Biome filtering.
- Structure filtering.
- Chunk selection export.
- Chunk deletion.
- Region import and export.
- Region defragmentation.
- Command-line automation.

Its ability to export a selection before applying deletion makes it particularly suitable for controlled and auditable world-maintenance workflows.

Documentation:

- https://github.com/Querz/mcaselector/wiki/CLI-Mode
- https://github.com/Querz/mcaselector/wiki/Chunk-Filter

## 7. Recommended Migration Workflow

The preferred approach is to separate conversion, validation, and trimming into independently verifiable operations.

```text
Original Minecraft World
         |
         v
Immutable Backup
         |
         v
World Conversion
   Chunker CLI
         |
         v
Conversion Validation
         |
         v
Chunk Retention Planning
   MCA Selector CLI
         |
         v
Deletion Manifest Review
         |
         v
World Trimming
   MCA Selector CLI
         |
         v
Final World Validation
         |
         v
Production Minecraft Server
```

### Operational Principles

1. Stop the source Minecraft server before copying its world data.
2. Create an immutable backup or filesystem snapshot.
3. Record the source Minecraft edition and version.
4. Pin the converter version.
5. Convert into a separate working directory.
6. Validate the converted world before performing destructive operations.
7. Generate and review a chunk-deletion manifest.
8. Preserve important regions and sufficient surrounding terrain.
9. Apply trimming to a working copy.
10. Validate the resulting world using the intended Minecraft server version.
11. Deploy only after validation succeeds.
12. Retain the original world and migration configuration.

### Important Considerations

- Do not assume that Bedrock player-activity data is correctly translated into Java's `InhabitedTime` field.
- Avoid deleting chunks based exclusively on activity metrics until those metrics have been validated.
- Coordinate-based protected regions are generally safer for initial migrations.
- Preserve underground infrastructure as well as visible buildings.
- Validate each dimension independently.
- Store player inventories and Ender Chest contents in ordinary containers before conversion when using a converter that does not support player data.

## 8. Conversion Validation Checklist

### World Integrity

- [ ] World loads successfully.
- [ ] Target Minecraft version is correct.
- [ ] World seed is retained where applicable.
- [ ] Spawn location is correct.
- [ ] Overworld loads correctly.
- [ ] Nether loads correctly.
- [ ] End loads correctly.
- [ ] Server logs contain no significant chunk-loading errors.

### Structures and Infrastructure

- [ ] Main bases are intact.
- [ ] Buildings and decorative blocks are correct.
- [ ] Roads and railways are intact.
- [ ] Underground infrastructure is intact.
- [ ] Farms operate correctly.
- [ ] Redstone contraptions operate correctly.
- [ ] Nether portals function correctly.

### Entities and Player Data

- [ ] Villagers are present where expected.
- [ ] Villager professions and trades are correct.
- [ ] Animals are present where expected.
- [ ] Named pets are retained where supported.
- [ ] Containers retain their contents.
- [ ] Item enchantments and metadata are correct.
- [ ] Player inventories are restored or migrated.
- [ ] Ender Chest contents are restored or migrated.

### Trimming

- [ ] Protected regions remain intact.
- [ ] Important infrastructure has not been removed.
- [ ] Retention buffers are sufficient.
- [ ] Deleted chunks regenerate successfully.
- [ ] Terrain seams are acceptable.
- [ ] Final world size is recorded.

## 9. Automation and Repository Placement

An earlier draft proposed a separate `minecraft-world-tools/` repository here. It is superseded by the two-repository model ([ADR-0002](../decisions/ADR-0002-two-repositories.md)):

- **`minecraft-assistant`** holds conversion, trimming and validation scripts, the world-conversion skill, policies and knowledge. See [architecture §23](../design/system-architecture.md#23-implementation-structure).
- **The user's worlds repository** holds per-world conversion configuration, protected-region definitions and chunk-deletion manifests. See [architecture §24](../design/system-architecture.md#24-worlds-repository-contract).

Large Minecraft world files should reside outside Git in dedicated storage ([architecture §20](../design/system-architecture.md#20-ownership-model)).

For reproducibility, record:

- Source world identifier.
- Source Minecraft edition and version.
- Target Minecraft edition and version.
- Converter name and version.
- Trimmer name and version.
- Conversion configuration.
- Protected-region definitions.
- Chunk-deletion manifests.
- Backup or snapshot identifiers.
- Conversion and validation results.

## 10. Recommended Technology Stack

| Responsibility | Preferred Tool |
|---|---|
| World backups | ZFS snapshots or filesystem backups |
| World conversion | Chunker CLI |
| Alternative conversion | je2be |
| World trimming | MCA Selector CLI |
| Custom world manipulation | Amulet Core |
| Experimental conversion | WorldBridge, MCToolKit |
| Automation | Bash or Python |
| Configuration management | Git |
| World validation | Target Minecraft server and automated checks |
| Optional terrain pre-generation | Chunky server plugin |

Note that Chunky and Chunker are different projects. Chunky is primarily a terrain pre-generation tool, not a world converter.

## 11. Final Recommendation

Adopt **Chunker and MCA Selector** as the standard toolchain for Minecraft world migration and maintenance.

### Adopt

- **Chunker:** Default world converter.
- **MCA Selector:** Default Java Edition world trimmer.

### Evaluate

- **je2be:** Alternative when conversion fidelity or entity preservation is important.
- **Amulet Core:** Custom programmatic world operations.

### Monitor

- **WorldBridge:** Promising terrain blending and entity-preservation capabilities.
- **MCToolKit:** Promising unified world-management architecture.

### Commercial Fallback

- **Universal Minecraft Tool:** Consider for one-time, high-value migrations where free tools cannot preserve required world data.

The preferred solution should remain locally executable, configuration-driven, reproducible, and independent of commercial subscriptions.

## 12. References

### Chunker

- https://github.com/HiveGamesOSS/Chunker
- https://github.com/HiveGamesOSS/Chunker/releases
- https://learn.microsoft.com/en-us/minecraft/creator/documents/chunkeroverview

### je2be

- https://github.com/kbinani/je2be-core
- https://je2be.app/

### Amulet

- https://www.amuletmc.com/
- https://github.com/Amulet-Team/Amulet-Map-Editor
- https://github.com/Amulet-Team/Amulet-Core

### MCToolKit

- https://github.com/TwoPlayz/MCToolKit

### WorldBridge

- https://github.com/zazazel456/WorldBridge

### Universal Minecraft Tool

- https://www.universalminecrafttool.com/features/converter
- https://www.universalminecrafttool.com/pricing

### MCA Selector

- https://github.com/Querz/mcaselector
- https://github.com/Querz/mcaselector/wiki/CLI-Mode
- https://github.com/Querz/mcaselector/wiki/Chunk-Filter

## 13. Evaluation Limitations

This evaluation is based on upstream repositories, published documentation, licensing information, and documented capabilities rather than independent conversion benchmarks.

No converters were executed against a representative production world as part of this evaluation. Performance, conversion fidelity, entity preservation, and exact version compatibility should therefore be validated before production adoption.

The recommendation to prioritize Chunker is based on its licensing, maturity, documented CLI, and operational suitability rather than a claim that it produces the most faithful conversion in every scenario.