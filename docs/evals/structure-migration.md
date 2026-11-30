# Minecraft Structure Migration — Moving Buildings Between Worlds

**Category:** Gaming Infrastructure / Minecraft / World Management  
**Status:** Evaluation — dated snapshot, findings as of 2026-11-30 (not updated as implementation proceeds; see [ADR-0012](../decisions/ADR-0012-living-designs-dated-evals.md))  
**Delivery scope:** [roadmap.md](../roadmap.md) · **Decisions:** [decisions/](../decisions/README.md)

## 1. Overview

Minecraft buildings and other player-created structures can be transferred between worlds without manually reconstructing them.

Structure migration involves extracting a defined three-dimensional region from a source world and importing that region into a destination world.

Unlike world conversion or chunk migration, structure migration allows individual creations to be preserved independently of their surrounding terrain.

### Objectives

- Move buildings between Minecraft worlds.
- Move buildings between Minecraft servers.
- Transfer structures between Bedrock and Java Edition.
- Preserve buildings independently of complete world backups.
- Reuse buildings across multiple worlds.
- Create a permanent library of player-created structures.
- Support automated structure extraction and placement.
- Minimize dependence on proprietary software and subscriptions.

## 2. Tool Comparison

| Tool | License / Cost | CLI / API | Java | Bedrock | Recommendation |
|---|---|---|---|---|---|
| [WorldEdit](https://github.com/EngineHub/WorldEdit) | GPL-3.0 / Free | In-game commands + Java API | Yes | No | Best overall for Java |
| [FastAsyncWorldEdit](https://github.com/IntellectualSites/FastAsyncWorldEdit) | GPL-3.0 / Free | In-game commands + Java API | Yes | No | Best for large Java server operations |
| [Amulet](https://www.amuletmc.com/) | Free legacy editor; paid newer editor | Python API | Yes | Yes | Best offline cross-edition option to evaluate |
| [Structure Blocks](https://minecraft.wiki/w/Structure_block) | Included with Minecraft | In-game commands and GUI | Yes | Yes | Best native option |
| [Litematica](https://github.com/maruohon/litematica) | LGPL-3.0 / Free | GUI and hotkeys | Yes | No | Best client-side structure library |
| [Amulet Core](https://github.com/Amulet-Team/Amulet-Core) | Open-source library / Free | Python API | Yes | Yes | Best custom automation framework |
| [Axiom](https://axiom.moulberry.com/) | Proprietary / Free personal use subject to terms | GUI | Yes | No | Advanced visual building and editing |
| [MCA Selector](https://github.com/Querz/mcaselector) | MIT / Free | CLI | Yes | No | Best for complete chunk migration |
| [Universal Minecraft Tool](https://www.universalminecrafttool.com/) | Proprietary / Paid features | GUI | Yes | Yes | Commercial world-management alternative |

Native support for both Minecraft editions does not necessarily mean that a tool supports direct cross-edition structure conversion.

For example, Java and Bedrock structure blocks use different, incompatible file formats.

## 3. Recommended Tools by Use Case

| Use Case | Preferred Tool |
|---|---|
| Moving a Java building between worlds | WorldEdit |
| Moving a Java building between servers | WorldEdit |
| Moving a Bedrock building between worlds | Structure Blocks |
| Moving a Bedrock building into Java | Amulet or Chunker + WorldEdit |
| Moving very large structures | FastAsyncWorldEdit |
| Moving an entire settlement with terrain | MCA Selector |
| Offline world editing | Amulet |
| Creating a reusable building library | WorldEdit + Sponge schematics |
| Previewing a building before placement | Litematica |
| Reconstructing a building in Survival mode | Litematica |
| Automated cross-edition migration | Amulet Core |
| Vanilla Minecraft without mods | Structure Blocks |
| Advanced visual placement and editing | Axiom |

## 4. Structure File Formats

Structure files provide a portable representation of a Minecraft building.

Rather than retaining an entire world to preserve a building, the building can be exported as an independent artifact.

| Format | Extension | Primary Ecosystem | Recommended Use |
|---|---|---|---|
| Sponge Schematic | `.schem` | WorldEdit | Preferred general-purpose Java format |
| Legacy MCEdit Schematic | `.schematic` | Older Minecraft editors | Historical structure compatibility |
| Litematica Schematic | `.litematic` | Litematica | Visual previews and building libraries |
| Java Structure | `.nbt` | Vanilla Java | Native Java structure migration |
| Bedrock Structure | `.mcstructure` | Vanilla Bedrock | Native Bedrock structure migration |
| Amulet Construction | `.construction` | Amulet | Amulet-based cross-world operations |
| Anvil Region | `.mca` | Java Edition | Complete chunk and terrain migration |

### 4.1. Sponge Schematic

The Sponge Schematic format is the preferred general-purpose format for Java Edition buildings.

It supports modern Minecraft block definitions and is widely used by WorldEdit and compatible applications.

Advantages include:

- Independent structure files.
- Modern block-state support.
- Block entity support.
- Support for entity data where captured by the exporting tool.
- Portable storage.
- Rotation and placement support through compatible editors.
- Broad third-party tooling compatibility.

The modern `.schem` format should generally be preferred over the older `.schematic` format.

### 4.2. Bedrock Structure

The `.mcstructure` format is Minecraft Bedrock Edition's native portable structure format.

It supports saving blocks and associated structure data for importing into another Bedrock world.

It is not directly interchangeable with Java Edition's native structure files or Sponge schematics.

### 4.3. Litematica

The `.litematic` format is particularly useful for storing buildings that will subsequently be previewed or reconstructed.

Litematica supports visual overlays, material lists, placement configuration, and creative-mode pasting.

### 4.4. Recommended Archival Format

| Source Edition | Preferred Archive | Optional Additional Format |
|---|---|---|
| Java | `.schem` | `.litematic`, `.nbt` |
| Bedrock | `.mcstructure` | Converted `.schem` |
| Cross-edition | Original native format | Converted destination format |

Always retain the original exported structure alongside converted copies.

No single format guarantees lossless preservation across every Minecraft edition and version.

## 5. WorldEdit

**Recommendation: Preferred default for Java Edition structure migration**

- Repository: https://github.com/EngineHub/WorldEdit
- Website: https://enginehub.org/worldedit
- Documentation: https://worldedit.enginehub.org/
- License: GPL-3.0
- Cost: Free
- Supported edition: Java
- Interfaces: In-game commands and Java API

### Overview

WorldEdit is an established Minecraft world-editing tool available for several Java Edition server and mod platforms.

Its clipboard functionality allows players to select a building, copy it, export it to a schematic file, and paste it into another world.

### Capabilities

- Three-dimensional region selection.
- Building extraction.
- Clipboard operations.
- Schematic export and import.
- Structure rotation.
- Structure mirroring.
- Air-block exclusion.
- Entity copying.
- Block entity copying.
- Undo and redo.
- Programmatic operations through its Java API.

### Advantages

- Mature open-source project.
- Widely supported schematic format.
- Suitable for single-player and multiplayer environments.
- Supports both small and large structures.
- Extensive command interface.
- Straightforward cross-server migration.
- No subscription requirement.

### Limitations

- Does not directly edit native Bedrock worlds.
- Requires a compatible Minecraft installation or server.
- Commands are Minecraft commands rather than standalone Linux shell commands.
- Large clipboard operations may consume significant memory.
- Entity copying must be explicitly enabled where needed.
- Edition-specific or modded blocks require compatible destination environments.

### Implementation Guide

#### Step 1 — Install WorldEdit

Install the appropriate WorldEdit version for the source and destination Minecraft environments.

Supported environments include compatible Bukkit-based servers, Fabric, and other supported mod platforms.

#### Step 2 — Select the Building

Obtain the WorldEdit selection wand:

```text
//wand
```

Select two diagonally opposite corners of a three-dimensional region containing the building.

The selection should include:

- Roof.
- Walls.
- Foundation.
- Basement.
- Interior decorations.
- Relevant underground infrastructure.
- Exterior elements that should be preserved.

The selection can also be defined using:

```text
//pos1
//pos2
```

These commands use the player's current position.

#### Step 3 — Copy the Building

Stand at a recognizable placement anchor, such as the front entrance or the corner of the foundation.

Copy the selected region:

```text
//copy
```

To include supported entities:

```text
//copy -e
```

WorldEdit records the relative position of the player when the clipboard is created. This position affects where the structure will subsequently be pasted.

#### Step 4 — Export the Building

```text
//schem save medieval-house
```

WorldEdit creates a schematic file in its configured schematic directory.

For a typical Paper server:

```text
plugins/WorldEdit/schematics/medieval-house.schem
```

The directory may differ for other installation types.

#### Step 5 — Transfer the Schematic

Copy the `.schem` file to the destination server's WorldEdit schematic directory.

Example using SSH:

```bash
scp medieval-house.schem \
  minecraft-server:/srv/minecraft/plugins/WorldEdit/schematics/
```

If both worlds are hosted on the same server, transferring the file may be unnecessary.

#### Step 6 — Load the Building

In the destination world:

```text
//schem load medieval-house
```

Stand at the desired placement anchor.

#### Step 7 — Rotate or Mirror the Building

If necessary:

```text
//rotate 90
```

Other rotations can be applied using the appropriate angle.

#### Step 8 — Paste the Building

```text
//paste
```

To avoid overwriting destination terrain with source air blocks:

```text
//paste -a
```

To include entities that were captured during copying:

```text
//paste -e
```

Both options can be combined:

```text
//paste -a -e
```

Ignoring air may preserve surrounding terrain, but it can also leave unwanted blocks inside the building.

#### Step 9 — Validate Placement

If the placement is incorrect:

```text
//undo
```

Adjust the location, rotation, or terrain and repeat the paste operation.

### Assessment

WorldEdit provides the most straightforward and established workflow for moving individual buildings between Java Edition worlds.

It should be the standard tool for exporting Java buildings into a reusable structure library.

## 6. FastAsyncWorldEdit

**Recommendation: Preferred for large-scale Java server operations**

- Repository: https://github.com/IntellectualSites/FastAsyncWorldEdit
- Website: https://intellectualsites.com/
- License: GPL-3.0
- Cost: Free
- Supported edition: Java
- Interfaces: In-game commands and Java API

### Overview

FastAsyncWorldEdit, commonly referred to as FAWE, is a performance-oriented WorldEdit implementation designed for large-scale editing operations.

It is particularly useful when migrating entire castles, settlements, cities, or other structures containing millions of blocks.

### Capabilities

- WorldEdit-compatible editing commands.
- Schematic export and import.
- Large-scale clipboard operations.
- Optimized block placement.
- Region manipulation.
- Rotation and mirroring.
- Configurable editing restrictions.

### Advantages

- Designed for large editing operations.
- Reduced performance impact compared with conventional editing in many workloads.
- Compatible with common schematic workflows.
- Suitable for larger multiplayer servers.
- Open-source implementation.

### Limitations

- Primarily intended for compatible server platforms.
- More complex operational configuration.
- Large operations can still consume substantial resources.
- Performance depends on server configuration and structure complexity.
- Version compatibility must be verified.

### Assessment

Use conventional WorldEdit for ordinary buildings.

Evaluate FastAsyncWorldEdit when structure size, server load, or editing throughput becomes a significant operational concern.

## 7. Minecraft Structure Blocks

**Recommendation: Preferred vanilla Bedrock migration method**

- Documentation: https://minecraft.wiki/w/Structure_block
- Bedrock documentation: https://learn.microsoft.com/en-us/minecraft/creator/documents/structures/introductiontostructureblocks
- Cost: Included with Minecraft
- Supported editions: Java and Bedrock
- Interfaces: In-game GUI and commands

### Overview

Structure blocks are native Minecraft blocks designed to save and load three-dimensional regions.

They provide structure migration functionality without requiring third-party world-editing software.

Java and Bedrock implement structure blocks differently and use different storage formats.

### Structure Size Limits

| Edition | Maximum Dimensions |
|---|---|
| Java | 48 × 48 × 48 blocks |
| Bedrock | 64 × 384 × 64 blocks |

Larger buildings must generally be divided into multiple structures when using native structure blocks.

### 7.1. Bedrock Edition Procedure

#### Step 1 — Obtain a Structure Block

Enable the necessary Creative mode and command permissions.

```text
/give @s structure_block
```

#### Step 2 — Position the Structure Block

Place the structure block near one corner of the building.

Open its configuration interface and select Save mode.

#### Step 3 — Define the Structure

Configure:

- Structure name.
- X, Y, and Z dimensions.
- X, Y, and Z offsets.
- Whether entities should be included.
- Whether blocks should be included.

Use the visible selection boundary to verify that the complete building is enclosed.

#### Step 4 — Save and Export

Save the structure and, where supported, export it as:

```text
medieval-house.mcstructure
```

Direct filesystem export from the native structure-block interface is primarily supported by the Windows Bedrock client.

Other platforms may require transferring the world to Windows, using an external editor, or packaging the structure into a behavior pack.

Do not use the 3D Export option for world migration. That option exports a visual model rather than a reusable Minecraft structure.

#### Step 5 — Import into the Destination World

Open the destination world.

Place another structure block and select Load mode.

Import the `.mcstructure` file where supported, or make it available through a behavior pack.

Configure:

- Target location.
- Rotation.
- Mirroring.
- Entity inclusion.
- Block inclusion.
- Structure integrity at 100%.

Load the structure into the destination world.

### 7.2. Java Edition Procedure

Obtain a structure block:

```text
/give @s minecraft:structure_block
```

Configure the selection and save the structure under a namespaced identifier:

```text
minecraft:medieval_house
```

Java saves exported structures as NBT files within the world's generated data.

On applicable versions, the path resembles:

```text
world/generated/minecraft/structures/medieval_house.nbt
```

Copy the file into the corresponding location in the destination world.

The exact directory convention can vary between Minecraft versions. Exporting a small test structure in the target world is a reliable way to identify the correct location.

Load the structure using a destination structure block, or on supported versions:

```text
/place template minecraft:medieval_house ~ ~ ~
```

### Advantages

- Built directly into Minecraft.
- No third-party plugins required.
- No additional software cost.
- Available in both editions.
- Supports rotation and mirroring.
- Supports optional entity inclusion.

### Limitations

- Restricted structure dimensions.
- Platform-dependent import and export support.
- Java and Bedrock formats are not interchangeable.
- Less flexible than dedicated world editors.
- Large buildings may require segmentation.
- Requires Creative mode or appropriate administrative permissions.

### Assessment

Structure blocks are the preferred solution for moving ordinary buildings between Bedrock worlds without installing third-party software.

For Java Edition, WorldEdit generally offers greater flexibility and easier handling of large buildings.

## 8. Amulet Editor

**Recommendation: Preferred offline cross-edition editor to evaluate**

- Website: https://www.amuletmc.com/
- Editor repository: https://github.com/Amulet-Team/Amulet-Map-Editor
- Core repository: https://github.com/Amulet-Team/Amulet-Core
- Cost: Free legacy editor; newer editor licensing varies
- Supported editions: Java and Bedrock
- Interfaces: Desktop application and underlying programmatic libraries

### Overview

Amulet is an external Minecraft world editor capable of reading Java and Bedrock world formats.

Unlike WorldEdit, Amulet operates directly on world save files outside the running Minecraft game.

Its world-editing functionality allows regions to be copied between worlds or exported into independent structure files.

### Supported Structure Formats

Depending on the editor release:

- `.construction`
- `.schematic`
- `.schem`
- `.mcstructure`

### Capabilities

- Offline world editing.
- Three-dimensional selection.
- Cross-world copying.
- Cross-edition block translation.
- Structure import and export.
- Structure placement.
- Rotation and transformation.
- Terrain modification.

### Migration Procedure

1. Stop Minecraft or the relevant server.
2. Back up the source and destination worlds.
3. Open the source world in Amulet.
4. Select the complete building.
5. Copy the selected region.
6. Either open the destination world or export the selection into a compatible structure file.
7. Import or paste the selection into the destination world.
8. Adjust coordinates and orientation.
9. Save the destination world.
10. Open the destination world in Minecraft and validate the result.

Supported editor releases can maintain multiple open worlds, allowing selections to be copied directly between them.

### Advantages

- Supports both major Minecraft editions.
- Does not require a running Minecraft server.
- Supports cross-world editing.
- Can translate supported blocks between editions.
- Useful for extracting buildings from old world backups.
- Supports multiple structure formats.

### Limitations

- Older free releases may not support newer Minecraft versions.
- Newer editor releases may require a purchased license.
- Cross-edition entity preservation is not guaranteed.
- Redstone and other edition-specific behavior may require repairs.
- Large worlds and complex selections can require significant resources.
- Exact format support varies between releases.

### Assessment

Amulet is a particularly attractive option when moving a single building from Bedrock into Java without converting an entire world.

However, the more established Chunker-to-WorldEdit workflow should remain available as a fallback when Amulet cannot correctly open or translate the source world.

## 9. Litematica

**Recommendation: Preferred client-side structure library and visual placement tool**

- Repository: https://github.com/maruohon/litematica
- Documentation: https://github.com/maruohon/litematica/wiki
- License: LGPL-3.0
- Cost: Free
- Supported edition: Java
- Interfaces: Client-side GUI and hotkeys

### Overview

Litematica is a Minecraft client-side mod designed for saving, previewing, verifying, and reconstructing structures.

It is commonly used by players who maintain libraries of buildings or want to reconstruct existing structures in Survival mode.

### Capabilities

- Structure area selection.
- Schematic creation.
- Schematic export and import.
- Visual holographic placement.
- Material lists.
- Block verification.
- Rotation and mirroring.
- Layer-by-layer building assistance.
- Automatic structure placement in authorized Creative environments.

### Migration Procedure

1. Install Litematica and its required dependencies.
2. Open the source world.
3. Create an area selection around the building.
4. Save the selected building as a `.litematic` file.
5. Open the destination world.
6. Load the saved schematic.
7. Configure its placement and orientation.
8. Enter Creative mode with the required permissions.
9. Select the Paste Schematic in World operation.
10. Execute the configured operation hotkey.

The resulting building is placed into the destination world.

In Survival mode, Litematica generally provides building assistance rather than unrestricted automatic placement.

### Advantages

- Excellent visual placement previews.
- Useful for maintaining a building collection.
- Material and block verification tools.
- Supports complex multi-region schematics.
- Open-source implementation.
- Well suited to building-oriented players.

### Limitations

- Java Edition only.
- Requires client-side mods.
- Automatic pasting requires Creative mode and appropriate server permissions.
- Not a standalone headless CLI.
- Large pastes on multiplayer servers may be constrained by command throughput.
- Not designed primarily for cross-edition conversion.

### Assessment

Litematica is an excellent complement to WorldEdit.

WorldEdit is generally preferable for automated extraction and direct server-side placement, while Litematica is particularly valuable for previewing and maintaining personal building collections.

## 10. Amulet Core

**Recommendation: Preferred framework for custom structure automation**

- Repository: https://github.com/Amulet-Team/Amulet-Core
- Documentation: https://amulet-core.readthedocs.io/
- Interfaces: Python API
- Cost: Free core library
- Supported editions: Java and Bedrock

### Overview

Amulet Core provides programmatic access to Minecraft world data.

It can serve as the foundation for custom tools that extract structures, translate block representations, and insert structures into destination worlds.

### Potential Automation Capabilities

- Extract a building using explicit coordinates.
- Save structures into an external artifact library.
- Generate structure metadata.
- Translate supported blocks between editions.
- Calculate structure dimensions.
- Inspect block inventories.
- Apply placement transformations.
- Insert structures into destination worlds.
- Verify selected regions after migration.

### Illustrative Automation Interface

An earlier draft illustrated a hypothetical `minecraft-structures export` / `import` CLI here. These are not existing Amulet Core commands. Any such commands would be `minecraft-assistant` subcommands ([ADR-0006](../decisions/ADR-0006-cli-name.md)), not a separate application. Structure and asset libraries are an advanced future capability ([roadmap §3.4](../roadmap.md#34-advanced-future)).

### Advantages

- Suitable for headless automation.
- Supports custom coordinate-driven workflows.
- Can integrate with centralized structure repositories.
- Allows implementation of validation and retention policies.
- Reduces dependence on graphical tools.

### Limitations

- Requires custom development.
- No equivalent ready-made CLI was established in this evaluation.
- Structure conversion and placement APIs vary by release.
- Entity preservation requires specific validation.
- Native dependencies may complicate installation.

### Assessment

Amulet Core is the strongest candidate to evaluate when building a dedicated, automated Minecraft structure-management application.

For occasional manual migrations, established graphical or in-game tools require considerably less implementation effort.

## 11. MCA Selector

**Recommendation: Use for complete chunk or settlement migration**

- Repository: https://github.com/Querz/mcaselector
- Documentation: https://github.com/Querz/mcaselector/wiki
- License: MIT
- Cost: Free
- Supported edition: Java
- Interfaces: GUI and CLI

### Overview

MCA Selector supports extracting and importing entire chunks between Java Edition worlds.

This is useful when the objective is not merely to preserve a single building, but to preserve its surrounding landscape, infrastructure, and underground features.

### Suitable Use Cases

- Entire settlements.
- Large underground bases.
- Cities.
- Mountain castles.
- Extensive farms.
- Terrain-integrated architecture.
- Large regions that should retain their original geography.

### Limitations

- Operates at chunk granularity.
- Imports surrounding terrain.
- Cannot precisely isolate individual buildings.
- Placement flexibility is more limited than schematic-based methods.
- Can overwrite substantial portions of the destination world.
- Java Edition only.

### Assessment

MCA Selector should not be the default for moving a single house.

Use it when preserving complete geographical regions is an explicit requirement.

## 12. Other Tools

### Axiom

Axiom is an advanced Java Edition building and editing mod offering modern graphical world-editing tools.

It is particularly useful when visual placement, creative building, and interactive transformation are priorities.

However, its proprietary licensing and primarily graphical workflow make it less attractive for automated, open-source infrastructure.

Website: https://axiom.moulberry.com/

### Universal Minecraft Tool

Universal Minecraft Tool is a commercial world-management suite supporting several Minecraft editions.

Its conversion and editing capabilities may assist with difficult migrations.

A dedicated, documented single-building export/import automation workflow was not established in this evaluation. It should not be purchased solely for that capability without verifying support first.

Website: https://www.universalminecrafttool.com/

## 13. Moving Buildings Between Editions

### 13.1. Java to Java

Preferred workflow:

```text
Source Java World
        |
        v
WorldEdit Export
        |
        v
Sponge Schematic (.schem)
        |
        v
WorldEdit Import
        |
        v
Destination Java World
```

This is the simplest established migration workflow for Java Edition.

### 13.2. Bedrock to Bedrock

Preferred workflow:

```text
Source Bedrock World
        |
        v
Structure Block Export
        |
        v
Bedrock Structure (.mcstructure)
        |
        v
Structure Block Import
        |
        v
Destination Bedrock World
```

Use Amulet if native structure blocks are too restrictive or platform export limitations prevent the transfer.

### 13.3. Bedrock to Java — Direct Migration

```text
Source Bedrock World
        |
        v
Amulet Region Selection
        |
        v
Cross-Edition Translation
        |
        v
Destination Java World
```

Alternatively, use an intermediate structure format supported by the selected Amulet release.

This approach avoids converting the entire source world.

### 13.4. Bedrock to Java — Conversion-Based Migration

```text
Source Bedrock World
        |
        v
Chunker CLI
        |
        v
Temporary Java World
        |
        v
WorldEdit Export
        |
        v
Sponge Schematic (.schem)
        |
        v
WorldEdit Import
        |
        v
Destination Java World
```

This workflow is particularly useful when:

- Multiple buildings must be extracted.
- The source world is already being migrated.
- Amulet cannot process the source version.
- Standardizing on Java schematic files is desirable.
- Existing WorldEdit tooling is available.

Chunker can optionally prune the source world during conversion, retaining only the areas containing the buildings to be extracted.

However, Chunker's documented cross-edition conversion limitations include entities and player inventories. These should not be expected to survive simply because the subsequent WorldEdit export supports entities.

## 14. Structure Preservation and Fidelity

Not all components of a building are guaranteed to survive migration.

| Component | Same-Edition Migration | Cross-Edition Migration |
|---|---|---|
| Walls, floors and roofs | Generally preserved | Generally preserved |
| Block orientation | Generally preserved | Requires validation |
| Stairs and slabs | Generally preserved | Requires validation |
| Chests and contents | Usually supported | Requires validation |
| Furnaces and contents | Usually supported | Requires validation |
| Signs | Usually supported | Formatting may differ |
| Banners | Usually supported | Pattern translation may vary |
| Redstone wiring | Generally preserved | Mechanics may differ |
| Command blocks | Block data may transfer | Commands may require rewriting |
| Armor stands | Optional entity support | Requires validation |
| Item frames | Format-dependent | Requires validation |
| Paintings | Optional entity support | Requires validation |
| Villagers | Optional entity support | Converter-dependent |
| Pets | Optional entity support | Ownership may be lost |
| Maps | May depend on external world data | Frequently requires additional work |
| Nether portals | Blocks may transfer | Portal linking requires validation |
| Scheduled block updates | Tool-dependent | Not guaranteed |
| Biomes | Optional or tool-dependent | Requires translation |
| Modded blocks | Requires compatible mods | Generally incompatible |

### External World Dependencies

Some building features reference data stored outside the selected region.

Examples include:

- Filled map identifiers.
- Scoreboards.
- Command storage.
- Player ownership.
- Village relationships.
- Mod-specific data.
- Entity UUID references.
- Nether portal destinations.
- External redstone connections.
- Data packs and behavior packs.

A structure file should therefore not be treated as a complete backup of every gameplay dependency associated with a building.

## 15. Structure Placement Considerations

### 15.1. Placement Anchor

Each exported structure should have a documented reference point.

Examples include:

- Front entrance.
- Southwest foundation corner.
- Center of the ground floor.
- Center of a courtyard.
- Lowest corner of the selection.

A consistent anchor simplifies placement and automation.

### 15.2. Elevation

The destination placement must account for:

- Ground elevation.
- Basement depth.
- Foundation height.
- Terrain slope.
- Water level.
- Destination world height restrictions.

### 15.3. Air Blocks

There are two common placement strategies.

| Strategy | Behavior |
|---|---|
| Include air | Replaces the entire selected destination volume |
| Ignore air | Places non-air structure blocks over existing terrain |

Including air is preferable when transferring rooms, basements, caves, and other enclosed empty spaces.

Ignoring air can be preferable when placing buildings into open terrain, but it may leave existing blocks inside rooms.

### 15.4. Terrain Integration

A building should generally be separated from surrounding terrain unless the terrain is integral to its design.

Buildings that may require terrain-inclusive exports include:

- Mountain castles.
- Underground bunkers.
- Cliffside houses.
- Treehouses.
- Bridges.
- Waterfront buildings.
- Cave settlements.

For these structures, preserve a larger selection or migrate complete chunks.

### 15.5. Rotation

Structure rotation must correctly transform orientation-sensitive blocks.

Examples include:

- Doors.
- Stairs.
- Furnaces.
- Pistons.
- Observers.
- Rails.
- Redstone components.
- Signs.
- Glazed terracotta.

Always inspect these components after applying a rotation.

## 16. Personal Minecraft Structure Library

Individual buildings can be treated as reusable, independently versioned assets.

### Placement

An earlier draft proposed a separate `minecraft-structures/` repository here. It is superseded by the two-repository model ([ADR-0002](../decisions/ADR-0002-two-repositories.md)):

- **`minecraft-assistant`** would hold export, import, conversion and validation scripts, the structure-migration skill, and general knowledge. See [architecture §23](../design/system-architecture.md#23-implementation-structure).
- **The user's worlds repository** would hold personal structure metadata and its link to source worlds. See [architecture §24](../design/system-architecture.md#24-worlds-repository-contract).
- **External storage** would hold large structure artifacts and previews ([architecture §20](../design/system-architecture.md#20-ownership-model)).

Structure and asset libraries are an advanced future capability ([architecture Part XIII](../design/system-architecture.md#part-xiii--structure-and-asset-libraries), [roadmap §3.4](../roadmap.md#34-advanced-future)). The metadata and storage findings below remain valid input for that work.

### Structure Metadata

Each building should have an associated metadata file describing its origin, compatibility, dimensions, and placement requirements.

Example:

```yaml
schema_version: 1

id: medieval-house
name: Medieval House
description: Two-story medieval survival house
category: residential
version: 1.0.0

source:
  edition: bedrock
  minecraft_version: "1.21.50"
  world: original-survival
  dimension: overworld

  selection:
    min: [100, 60, 200]
    max: [124, 77, 230]

dimensions:
  width: 25
  height: 18
  depth: 31

placement:
  anchor: front-entrance
  preferred_rotation: 0
  includes_foundation: true
  includes_basement: false
  includes_terrain: false

contents:
  entities: false
  container_contents: true
  redstone: false
  maps: false

artifacts:
  - file: medieval-house.mcstructure
    edition: bedrock
    role: original

  - file: medieval-house.schem
    edition: java
    role: converted

tags:
  - medieval
  - house
  - survival

validation:
  java: pending
  bedrock: verified
```

This is a proposed library metadata format rather than an existing Minecraft standard.

### Storage Recommendations

- Retain original structure exports.
- Store converted structures as separate artifacts.
- Record source and target Minecraft versions.
- Generate SHA-256 checksums.
- Maintain preview screenshots.
- Record conversion-tool versions.
- Version important building revisions.
- Preserve dependency information.
- Back up the entire structure collection.

Small structure files can be stored in Git where practical.

Large structures, previews, and generated artifacts may be better stored on NAS storage, object storage, or Git LFS.

## 17. Automation Architecture

A reusable structure-management system can separate structure policies from the underlying editing tools.

```text
Minecraft Structure Library
             |
             v
Structure Management CLI
             |
             v
Structure Provider Interface
             |
             +-- WorldEdit Provider
             |
             +-- Amulet Provider
             |
             +-- Vanilla Structure Provider
             |
             +-- Chunker Conversion Provider
             |
             +-- MCA Selector Provider
```

### Provider Capabilities

| Capability | Description |
|---|---|
| Inspect | Read world and region metadata |
| Select | Identify a three-dimensional source region |
| Export | Extract a region into a structure artifact |
| Import | Place a structure into a destination world |
| Convert | Translate between supported structure formats |
| Transform | Rotate or mirror a structure |
| Preview | Display or calculate expected placement |
| Validate | Verify structure contents and integrity |
| Inventory | Enumerate materials and block types |

Providers should advertise which Minecraft editions, versions, structure formats, and preservation capabilities they support.

Unsupported requirements should cause an explicit failure rather than silent data loss.

## 18. Command-Line Automation

### Existing Automation Interfaces

| Tool | Automation Interface |
|---|---|
| WorldEdit | In-game commands and Java API |
| FastAsyncWorldEdit | In-game commands and Java API |
| Chunker | Standalone CLI |
| MCA Selector | Standalone CLI |
| Amulet Core | Python API |
| Structure Blocks | Native game commands |
| Litematica | Primarily client-side operations |

It is important to distinguish a standalone shell CLI from Minecraft commands.

WorldEdit commands are suitable for interactive or programmatic server operations, but they generally depend on a Minecraft execution context and, for clipboard operations, an appropriate actor.

Sending clipboard commands through RCON is not necessarily sufficient because RCON does not inherently provide a player position or clipboard context.

For fully unattended structure extraction and placement, evaluate Amulet Core or a custom Java application built around suitable WorldEdit APIs.

### Proposed Automated Workflow

```text
Inspect Source World
          |
          v
Load Structure Definition
          |
          v
Validate Source Coordinates
          |
          v
Export Structure
          |
          v
Generate Metadata and Checksums
          |
          v
Store Structure Artifact
          |
          v
Optional Format Conversion
          |
          v
Validate Destination Compatibility
          |
          v
Preview Placement
          |
          v
Back Up Destination World
          |
          v
Import Structure
          |
          v
Validate Result
```

## 19. Validation Checklist

### Before Export

- [ ] Source world is backed up.
- [ ] Source Minecraft version is identified.
- [ ] Building boundaries are known.
- [ ] Roof and foundation are included.
- [ ] Basement is included where applicable.
- [ ] Underground infrastructure is included.
- [ ] Required entities are identified.
- [ ] Important external dependencies are recorded.
- [ ] Placement anchor is documented.

### After Export

- [ ] Structure file exists.
- [ ] Structure dimensions are correct.
- [ ] Structure file can be reopened.
- [ ] Expected blocks are present.
- [ ] Required container data is present.
- [ ] Structure metadata is recorded.
- [ ] File checksum is generated.
- [ ] Original export is retained.

### Before Import

- [ ] Destination world is backed up.
- [ ] Destination Minecraft version is compatible.
- [ ] Required mods or data packs are installed.
- [ ] Destination coordinates are correct.
- [ ] Placement elevation is correct.
- [ ] Rotation is correct.
- [ ] Air-block behavior is selected.
- [ ] Overlapping destination structures are protected.

### After Import

- [ ] Building is correctly positioned.
- [ ] Building orientation is correct.
- [ ] Roof and foundation are intact.
- [ ] Interior rooms are unobstructed.
- [ ] Doors and stairs operate correctly.
- [ ] Containers retain their contents.
- [ ] Required entities are present.
- [ ] Redstone operates correctly.
- [ ] Terrain transitions are acceptable.
- [ ] Destination world loads successfully.

## 20. Final Recommendation

### Adopt

**WorldEdit**

Use as the default Java Edition structure migration tool and Sponge schematic exporter.

**Minecraft Structure Blocks**

Use as the default native Bedrock Edition structure export and import mechanism.

**Sponge Schematic Format**

Use `.schem` as the preferred general-purpose Java structure archival format.

### Evaluate

**Amulet**

Evaluate for direct offline structure migration between Java and Bedrock.

**Amulet Core**

Evaluate for custom automated structure extraction, conversion, and placement.

**FastAsyncWorldEdit**

Evaluate for extremely large structures and server-side bulk editing.

### Complementary Tools

**Litematica**

Use for visual previews, building collections, material inventories, and reconstruction assistance.

**MCA Selector**

Use when complete terrain regions must accompany a building.

**Chunker**

Use when cross-edition world conversion is required before extracting a structure.

### Recommended Technology Stack

| Responsibility | Preferred Tool |
|---|---|
| Java building extraction | WorldEdit |
| Java building placement | WorldEdit |
| Bedrock building extraction | Structure Blocks |
| Bedrock building placement | Structure Blocks |
| Cross-edition world conversion | Chunker |
| Direct cross-edition structure editing | Amulet |
| Programmatic structure management | Amulet Core |
| Large-scale editing | FastAsyncWorldEdit |
| Structure visualization | Litematica |
| Complete region migration | MCA Selector |
| Structure archival | Sponge Schematic and native formats |
| Metadata management | YAML or JSON |
| Structure storage | NAS or object storage |
| Version management | Git |
| World protection | ZFS snapshots and independent backups |

For migrating buildings from an existing Bedrock survival world into a new Java world, the recommended established workflow is:

**Chunker → Temporary Java World → WorldEdit Export → Schematic Library → WorldEdit Import**

For an individual Bedrock building, direct extraction with Amulet may be more efficient if the installed release supports both world versions.

## 21. References

### WorldEdit

- https://github.com/EngineHub/WorldEdit
- https://worldedit.enginehub.org/en/latest/usage/clipboard/
- https://worldedit.enginehub.org/en/latest/commands/
- https://worldedit.enginehub.org/en/latest/api/examples/clipboard/

### FastAsyncWorldEdit

- https://github.com/IntellectualSites/FastAsyncWorldEdit

### Structure Blocks

- https://minecraft.wiki/w/Structure_block
- https://learn.microsoft.com/en-us/minecraft/creator/documents/structures/introductiontostructureblocks
- https://wiki.bedrock.dev/nbt/mcstructure.html

### Amulet

- https://www.amuletmc.com/
- https://github.com/Amulet-Team/Amulet-Map-Editor
- https://github.com/Amulet-Team/Amulet-Core
- https://amulet-core.readthedocs.io/

### Litematica

- https://github.com/maruohon/litematica
- https://github.com/maruohon/litematica/wiki/Basic-Operations
- https://github.com/maruohon/litematica/wiki/Schematic-Pasting

### Chunker

- https://github.com/HiveGamesOSS/Chunker

### MCA Selector

- https://github.com/Querz/mcaselector
- https://github.com/Querz/mcaselector/wiki

## 22. Evaluation Limitations

This evaluation is based on upstream repositories, published documentation, and documented tool capabilities.

No independent structure migration benchmarks or representative production-world migrations were performed.

Exact Minecraft version compatibility, entity preservation, modded block support, cross-edition translation fidelity, and automated API behavior require validation.

The proposed structure repository, metadata schema, provider architecture, and custom CLI are design recommendations rather than existing standardized Minecraft interfaces.

The recommendation prioritizes free software, open formats, portability, reproducibility, and long-term maintainability.