# Bedrock → Java Converters: Chunker vs je2be

**Status:** Evaluation — dated snapshot, findings as of 2026-11-30 (not updated as implementation proceeds; see [ADR-0012](../decisions/ADR-0012-living-designs-dated-evals.md))
**Delivery scope:** [roadmap.md](../roadmap.md) · **Decisions:** [decisions/](../decisions/README.md)

This is desk research only. Neither tool was downloaded, built, or run. Repository facts come from the projects' source code, releases, and issue trackers. The rest comes from documentation and community reports.

Every claim is tagged with where it comes from:

- **documented:** project documentation or release notes;
- **source:** read in the project's source code;
- **reported:** an issue or community report;
- **unknown:** not established.

It narrows the broader [world converter evaluation](world-converter-tools.md) to one question: which single converter should the assistant wrap for Bedrock → Java, given that entities matter? The candidates are:

- **Chunker** ([HiveGamesOSS/Chunker](https://github.com/HiveGamesOSS/Chunker)).
- **je2be**: [kbinani/je2be-core](https://github.com/kbinani/je2be-core) and its `b2j` program.

## Summary

| | Chunker | je2be (`b2j`) |
|---|---|---|
| License | MIT | GPL-3.0 (core, desktop); AGPL-3.0 (web) |
| Headless Linux CLI | Released jar plus native Linux builds on every release (documented) | `example/b2j.cpp` builds as a CMake target; no binaries; not built in CI (source) |
| Runtime | Java 17+ | Native C++20 binary |
| Mobs: villagers, pets, named mobs, armor stands, minecarts | **Not converted, by design** (documented; maintainers decline requests) | **Converted** (source) |
| Item frames | Converted (documented) | Converted (source) |
| Local player inventory | Docs say no, source suggests yes (conflict) | Yes, including ender chest and XP (source) |
| Other players' data | No multiplayer `playerdata` (source) | Not handled upstream (reported, indirect) |
| Containers, signs, banners | Converted (documented) | Converted (source) |
| Nether and End | Converted (documented) | Converted (source) |
| Java output versions | **Any from 1.8.8 to 1.21.11, and 26.1 to 26.4** (documented; 26.4 unreleased) | **1.21.10 only** (DataVersion 4556, hard-coded) (source) |
| Bedrock input versions | 1.12 to 1.26.70 (documented; 1.26.70 unreleased) | Up to about 1.21.10; 1.26.x unknown |
| Maintenance | Active: monthly releases, last commit 2026-11-19, funded team, triaged issues | Dormant: one maintainer, last commit 2025-11-19, issues disabled |

## Findings

### Entities

- **Chunker** does not convert mobs. The maintainers have closed the requests as out of scope ([#2191](https://github.com/HiveGamesOSS/Chunker/issues/2191)). Users have reported "total loss of all entities" ([#2626](https://github.com/HiveGamesOSS/Chunker/issues/2626), [#2393](https://github.com/HiveGamesOSS/Chunker/issues/2393), [#1157](https://github.com/HiveGamesOSS/Chunker/issues/1157)). Paintings and item frames are the exception. Documented and reported.
- **je2be** maps entities type by type (`src/bedrock-entity.cpp`). Per the source:
  - **Villagers** keep their trades, profession, type, experience and inventory. Wandering traders and zombie villagers are handled too.
  - **Wolves and cats** keep collar colour, sitting state and owner.
  - **Named mobs** keep their custom names.
  - **Other entities:** armor stands, minecarts (including chest, hopper and TNT minecarts), leashes, and parrots on shoulders are converted.

  No independent community test of villager or pet preservation was found. Unknown in practice.
- **Pet owners.** In je2be, only the local (host) player's pets map to that player's identity. Pets owned by any other player get a synthetic UUID. On a multiplayer Java server, such a pet would not belong to its owner's real account unless the UUIDs are remapped afterwards. Source.

### Version support

- **Chunker** writes any Java version from 1.8.8 upward, and keeps up with new releases within weeks. Its latest release (1.21.0, 2026-10-02) reads Bedrock 1.26.60. Documented.
- **je2be** writes only Java 1.21.10. Minecraft cannot open a world in an older version than the one that saved it. A 1.21.10 world therefore cannot be loaded by a 1.21.1 server, for example. A newer Java version would upgrade the world on first load. That upgrade is plausible but untested for converted worlds. Source; the version rule is general Minecraft behavior.
- je2be's support for Bedrock 1.26.x input is unknown. Blocks and items added to Bedrock in 2026 are likely to be unmapped.

### Headless operation

- **Chunker:** `java -jar chunker-cli-<version>.jar -i <world> -o <out> -f <FORMAT>`. Options take JSON files or inline JSON:
  - pruning (`-p`, regions in chunk coordinates per dimension);
  - converter settings (`-c`);
  - block, biome and dimension mappings.

  `-f ?` lists the format names. Documented.
- **je2be:** `b2j -i <bedrock_world> -o <java_out> [-n <threads>]`. It returns 0 on success. Building it needs:
  - CMake 3.16 or newer and a C++20 compiler;
  - network access at configure time, for pinned dependencies.

  It would need a multi-stage container build. Source.

### Maintenance and risk

- **Chunker** is actively maintained by a funded team, with responsive issue triage. Documented.
- **je2be** is effectively dormant: one maintainer, no commits for 12 months, and issues disabled. It is not archived. Documented.
- A fork, [ElvinStarry/je2be-core](https://github.com/ElvinStarry/je2be-core), is GPL-3.0 and was last pushed 2026-11-05. It reports:
  - Java 26.2 output;
  - villager trade fixes;
  - level overrides;
  - a player-UUID remapper and multiplayer player mapping.

  It is young and has few contributors. Reported (the fork's README).

### Licensing

- **Chunker** is MIT, which only requires keeping the notice.
- **je2be** is GPL-3.0. Running `b2j` as a separate process creates no obligations for the assistant's code. Redistributing a container image that contains `b2j` requires providing the corresponding source, including its fetched dependencies. The assistant would build the image locally rather than publish it.

### Other candidates

**WorldBridge** claims to preserve villager trades and tamed pets with Java 26.x output. It is alpha, runs on Linux only, has one maintainer, and uses the PolyForm Noncommercial license (source-available, not open source). Reported.

## Assessment

There is no tool that has every property:

- **Chunker** is current, maintained and flexible about versions, but it discards every mob.
- **je2be** is the only open-source tool whose code preserves villagers, pets, named mobs, armor stands and minecarts. Its upstream project is dormant, it writes only Java 1.21.10, and its support for current Bedrock input is unknown.

The choice therefore depends on two facts about the world being converted:

1. **Which Java version must load the converted world?**
   - If it is older than 1.21.10, je2be's output cannot be used.
   - If it is 1.21.10 or newer, je2be works, relying on Minecraft's own upgrade for newer versions.
2. **Do this world's mobs matter?** That means villagers with trades, named pets, and similar. If they do, Chunker loses them, and nothing can recover them afterwards.

## Questions Only a Hands-On Test Can Settle

1. Does `b2j` build at a pinned commit on current Linux toolchains?
2. Does `b2j` accept a current Bedrock world (1.26.x) without crashing, and how much does it fail to map?
3. Do converted villagers keep their trades, and pets stay tamed, after a 1.21.10 world is upgraded by a newer Java version?
4. Does Chunker's CLI carry the local player's inventory, as its source suggests?
5. What are the run time and peak memory on a world of 1–5 GB?
