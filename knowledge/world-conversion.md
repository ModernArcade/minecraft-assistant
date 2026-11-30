# Converting Bedrock worlds to Java

**Checked:** 2026-11-30, against Chunker 1.21.0 and je2be-core (last commit 2025-11-19)
**Upstream:** [Chunker releases](https://github.com/HiveGamesOSS/Chunker/releases) · [je2be-core](https://github.com/kbinani/je2be-core)

`minecraft-assistant world convert` uses Chunker
([ADR-0015](../docs/decisions/ADR-0015-chunker-converter.md)). The tool
comparison is in
[evals/bedrock-to-java-converters.md](../docs/evals/bedrock-to-java-converters.md).

## What Chunker keeps and loses

| Kept | Lost |
|---|---|
| Blocks, biomes, dimensions | All mobs: villagers and their trades, pets, named mobs |
| Chests and their contents, signs, banners, other block entities | Armor stands, minecarts, boats |
| Item frames and paintings | Structure data (villages, strongholds) |
| Maps | Possibly player inventories (Chunker's documentation and source disagree) |

## Converting by hand with je2be, when mobs matter

je2be's source code converts villagers with their trades, pets with their
owners and collars, named mobs, armor stands, and minecarts. It is not part
of the assistant. Its upstream project is dormant, it writes only Java
1.21.10, and its handling of current Bedrock versions is unknown. Use it
only for a world whose mobs are worth the extra effort.

> **Untested.** These steps come from je2be's source and documentation. They
> have not been run as part of this project.

The assistant's commands still provide the safety net around a manual
conversion:

1. Snapshot the source: `minecraft-assistant world snapshot <bedrock-world> --output <dir>`.
2. Copy it, and give je2be only the copy:
   `minecraft-assistant world copy <bedrock-world> --output <work>/source`.
3. Build `b2j` from [kbinani/je2be-core](https://github.com/kbinani/je2be-core),
   pinned to a specific commit. It is a CMake target that needs a C++20
   compiler and network access while configuring. Then convert:
   `b2j -i <work>/source -o <java-world>`.
4. Inspect the result: `minecraft-assistant world inspect <java-world>`. The
   entity counts show which mobs arrived.
5. Load-test it: `minecraft-assistant world test <java-world> --accept-eula --minecraft 1.21.10`.
   Use 1.21.10 or newer, because je2be writes 1.21.10.
6. Record it: `minecraft-assistant world add <java-world> --id <id> --parent <bedrock-id>`.

Other players' pets may get a placeholder owner. Only the host player's pets
are mapped to a real account.
