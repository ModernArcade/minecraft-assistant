# Converting Bedrock worlds to Java

**Checked:** 2026-12-01, against Chunker 1.21.0 and je2be-core commit `8dfc4de` (2025-11-19)
**Upstream:** [Chunker releases](https://github.com/HiveGamesOSS/Chunker/releases) · [je2be-core](https://github.com/kbinani/je2be-core)

`minecraft-assistant world convert` uses Chunker
([ADR-0015](../docs/decisions/ADR-0015-chunker-converter.md)). The tool
comparison is in
[evals/bedrock-to-java-converters.md](../docs/evals/bedrock-to-java-converters.md).

## What Chunker keeps and loses

| Kept | Lost |
|---|---|
| Blocks, biomes, dimensions | All mobs: villagers and their trades, pets, named mobs |
| Chests and their contents, signs, banners, other block entities | Armor stands, minecarts, boats, items lying on the ground |
| Item frames and paintings | Structure data (villages, strongholds) |
| Maps, the host player's inventory | |

## Chunker leaves empty chunks

**What players see:** scattered 16×16 holes straight down to the void, mostly
around the edges of explored land. Reloading doesn't fill them. The game logs
no error, and a load test passes.

**Why:** a Bedrock world database holds records for chunks it hasn't built
yet. They carry things world generation placed ahead of time, such as
unrolled dungeon chests, spawners, trial chamber vaults and suspicious sand,
or an empty mob list. They have no blocks and no chunk `Version` record, so
Bedrock doesn't count them as chunks and builds them when a player comes
near. Chunker converts each one into a Java chunk with no sections, marked as
fully generated. Java trusts the mark and never generates anything there.
je2be skips these records, so its output has no holes.

**How common:** in three real Bedrock worlds converted on 2026-12-01, from under
1% to about 5% of Overworld chunks. They can also appear in the Nether.
None held anything a player made.

**What `world convert` does:** after inspecting the output, it removes
Overworld and Nether chunks that have an empty section list and no block
entities, then reports how many as the `empty-chunks-removed` check. Minecraft
then generates them from the seed. Since 1.18, Java and Bedrock generate the
same terrain and biomes from the same seed, so the new chunks line up with
their neighbours: in a test, regenerated chunks met the chunks beside them at
exactly the same height. Small features such as
trees and ores can differ. The End is left alone: its empty chunks are real
void, written the same way by both converters.

**How it was found:** mapping chunks around a hole in the Java output showed
chunks with no sections; listing the Bedrock records for the same positions
showed records with no blocks and no `Version`; and the same positions were
absent from je2be's output.

## Fewer End chunks after converting is normal

Bedrock builds End chunks that are pure void, and it doesn't store sections
that are only air, so those chunks have a `Version` record and no block data
at all. Chunker leaves them out. Java generates the same void there from the
seed, so nothing is lost. In a 1.19-era test world, the converted End had
about 20% fewer chunks than Bedrock's count. Every missing chunk had no
blocks, and the only entities listed in them were arrows and dragon
fireballs. When the End's chunk count drops after a conversion,
`world chunks` on the Bedrock world at a missing position shows whether the
chunk held anything: void chunks list only `Version`, `FinalizedState` and
`Checksums` records.

## Mobs in chunks Bedrock hasn't built

Bedrock can keep mobs in chunks it hasn't built yet: pets that followed a
player through a portal, or mobs at the edge of explored land. Both
converters skip those chunks, so the mobs are lost even though Bedrock would
load them. `world entities compare` marks such losses `(chunk not built)`.
`world simulate` on the Bedrock world fixes it before converting: it runs a
copy on a Bedrock server of the world's own version with those chunks kept
loaded, Bedrock builds them, and the mobs come with them. In a test, a tamed
cat in an unbuilt Nether chunk walked into the next chunk once it was built,
stayed tamed, and survived converting the simulated copy with je2be.

## Problems both converters share

**Torch items stored as `wall_torch`.** Older Bedrock worlds (seen in 1.19
and 1.20 worlds, not in a 1.26 world) can hold torch items under the block
name `wall_torch`. Both Chunker and je2be copy the name across. Java has no
such item, so it deletes the stack when the chunk or player loads, logging
`Tried to load invalid item: ... minecraft:wall_torch`. A load test only
sees the area around spawn, so elsewhere the stacks would vanish silently.
`world convert` now scans every item in the converted world against the
target version's item list and warns about each unknown item and where it
is (the `items-known` check). `world items fix` replaces `wall_torch` with
`torch` (and the soul and redstone versions likewise) in a copy, after a
snapshot. A world converted before these checks existed may hold the same
items; run `world items check` on any Java world to look.

**Spawn height.** Bedrock stores "no fixed spawn height" as 32767. je2be
copies that value; Chunker writes -1. Check where players spawn on first
join, and set it with `/setworldspawn` if needed.

## Converting by hand with je2be, when mobs matter

je2be converts villagers with their professions and trades, tamed pets with
their owners, named mobs, armor stands with their equipment, minecarts,
boats, and items on the ground. It is not part of the assistant: its upstream
is dormant, it writes only Java 1.21.10, it is GPL-3.0 licensed, and there is
no prebuilt command-line program.

**When to offer it.** Only when all of these hold:

- the world is from Bedrock 1.21 or earlier, so converting to Java 1.21.10
  doesn't drop newer content;
- keeping the mobs matters to the person, and Java 1.21.10 or newer is
  acceptable;
- the conversion is checked as described below before anyone relies on it.

Otherwise, use `minecraft-assistant world convert`.

### Tested results

Tested on 2026-11-30 with commit `8dfc4de`, on three real Bedrock worlds
(1.19, 1.20, and 1.26 eras), alongside Chunker conversions of the same
worlds:

- Each conversion took under two minutes and loaded on Java 1.21.10.
- Mobs survived with their details. In one test world, about 80% of
  villagers kept their trades (the rest were unemployed or nitwits), tamed
  pets kept an owner, named mobs kept their names, and armor stands kept
  their items.
  Whether a pet's owner maps to that player's Java account was not checked.
- Almost every mob survived, matched one by one with `world entities
  compare`: 98% to 99% of each world's entities. A mob riding a boat or
  minecart is stored inside the vehicle in Java, and survives there. What
  was lost:
  - mobs in chunks Bedrock hasn't built, which generate fresh mobs anyway;
  - projectiles and fireballs in flight, thrown tridents included, and leash
    knots, because Java keeps the leash on the mob;
  - mobs Java 1.21.10 doesn't have yet, such as the nautilus;
- **Llamas that came from a wandering trader become trader llamas.** Bedrock
  keeps them as ordinary llamas; je2be writes them as `trader_llama` and
  drops their tamed state. Those tied to fences can come loose. The
  comparison shows these as `llama → trader_llama`.
- **je2be can silently skip chunks.** In the 1.19-era test world it left out
  most of the End with no message. Java regenerates skipped areas, but
  anything built there is lost. If the dragon was killed, the regenerated
  exit portal is inactive until the dragon is respawned and killed again.
  Elsewhere, the only chunks je2be skipped were empty.
- Chunks from older Bedrock versions are written in the pre-1.18 format, and
  Java upgrades them on load.
- A world whose End was never visited gets an End folder without dragon-fight
  data. Java logs one `key missing: DragonFight` error, which fails the load
  test. It appears harmless.

### Build `b2j` once

`b2j` is je2be's Bedrock-to-Java command. Build it in Docker, pinned to a
commit. The image works wherever Docker runs Linux containers, including
macOS and Windows, but it is built for the machine's own processor, so build
it on each machine. Save this as `Dockerfile` in an empty folder:

```dockerfile
FROM ubuntu:24.04 AS build
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    build-essential cmake git ca-certificates python3 pkg-config zlib1g-dev && rm -rf /var/lib/apt/lists/*
ARG JE2BE_COMMIT=8dfc4de1ba5c7f72e804abea8663380c0dbd5680
WORKDIR /src
RUN git init je2be-core && cd je2be-core \
 && git remote add origin https://github.com/kbinani/je2be-core.git \
 && GIT_LFS_SKIP_SMUDGE=1 git fetch --depth 1 origin $JE2BE_COMMIT && git checkout FETCH_HEAD \
 && git submodule update --init --recursive --depth 1
WORKDIR /src/je2be-core
RUN cmake . -B build -DCMAKE_BUILD_TYPE=Release -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DCMAKE_CXX_STANDARD_LIBRARIES=-lz
RUN cmake --build build --target b2j --config Release --parallel 4

FROM ubuntu:24.04
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends zlib1g && rm -rf /var/lib/apt/lists/*
COPY --from=build /src/je2be-core/build/b2j /usr/local/bin/b2j
ENTRYPOINT ["b2j"]
```

Then build it:

```bash
docker build -t local/je2be-b2j:8dfc4de .
```

Expect about 5 minutes. The result is about 150 MB; the build stage it
discards is about 1.7 GB. Docker keeps the image, so later conversions don't
rebuild. Rebuild only when you change the pinned commit.

**Pitfalls:**

- **`undefined reference to 'compressBound'` when linking.** The bundled
  LevelDB needs zlib at the end of the link line. The recipe installs
  `zlib1g-dev` and passes `-DCMAKE_CXX_STANDARD_LIBRARIES=-lz`. Upstream's CI
  builds only the test program, so it doesn't hit this.
- **The configure step can hang.** It downloads its dependencies, including
  ICU, which is large. Normally it finishes in about 2.5 minutes. If the log
  stops changing for several minutes and the build uses no CPU, stop it and
  run it again; finished steps are cached.
- **Skip the large test files.** The repository keeps test data in Git LFS.
  `GIT_LFS_SKIP_SMUDGE=1` and a shallow fetch of one commit avoid downloading
  it.
- **Newer CMake refuses old dependency files** without
  `-DCMAKE_POLICY_VERSION_MINIMUM=3.5`, as upstream's own CI does.
- **Build only `b2j`.** The default build includes the test suite and the
  other converters.
- **`b2j` has no `--help`.** Running it without options prints a C++
  exception. Its options are `-i <input>`, `-o <output>`, and `-n <threads>`.

### Convert

The assistant's commands provide the safety net. Give `b2j` only a working
copy, mounted writable, because it opens the world's database:

1. Snapshot the source: `minecraft-assistant world snapshot <bedrock-world>`.
2. Copy it: `minecraft-assistant world copy <bedrock-world> --output <work>/source`.
3. Convert the copy into a new, empty folder:

   ```bash
   docker run --rm --network none --user "$(id -u):$(id -g)" -e HOME=/tmp \
     -v <work>/source:/in -v <java-world>:/out \
     local/je2be-b2j:8dfc4de -i /in -o /out
   ```

4. Load-test it: `minecraft-assistant world test <java-world> --accept-eula --minecraft 1.21.10`.
5. Record it: `minecraft-assistant world add <java-world> --id <id> --parent <bedrock-id>`.

### Check it before relying on it

je2be reports success even when it skips chunks, so compare it with a
Chunker conversion of the same world:

1. Convert the same world with `minecraft-assistant world convert`.
2. Run `minecraft-assistant world inspect` on both results, and compare the
   chunk count for each dimension. je2be may have slightly fewer chunks,
   which are normally empty edge chunks. A large gap in any dimension means
   je2be skipped real terrain there.
3. Compare the mobs: `minecraft-assistant world entities compare <bedrock-world> <java-world>`.
   It lists every named and tamed mob that was lost, and what changed type.
4. If a dimension is short and its contents matter, keep the Chunker
   conversion, or ask the person to walk the area in game before deciding.
