---
name: minecraft-world-management
description: Inspect, snapshot, record, load-test, and convert Minecraft worlds safely with the minecraft-assistant CLI. Use when someone wants to look inside a world, back one up, check that a world still loads, record a world in their worlds repository, or convert a Bedrock world to Java, including when they ask whether their villagers, pets, or builds will survive a conversion.
---

# Minecraft world management

Guide world operations with the `minecraft-assistant` CLI. The CLI does the
work and enforces the safety rules. Your job is the judgment around it:

- preparing the world;
- choosing versions;
- making sure the user understands what will be lost;
- reviewing results with them.

**Only use commands that exist.** Run `minecraft-assistant world --help`
first, and check a command's `--help` before using a flag. Never invent
commands or flags.

## Check knowledge for newer changes

Knowledge pages state when they were last checked and where their subject
announces changes. Before relying on version-specific details from a page,
open its **Upstream** links. If anything was released after the **Checked**
date, read what changed and tell the user how it affects these steps
([ADR-0019](../../docs/decisions/ADR-0019-dated-knowledge.md)).

## Safety rules you must follow

- **Never act on a live world.** Ask the user to stop the server, or close
  the game, before any snapshot, copy, test, or conversion.
- **Never open a world in an older Minecraft version than its own.** The CLI
  refuses; don't work around it.
- **Every operation works on copies.** The CLI never writes to a source
  world. Don't suggest editing world files by hand.
- **Put disposable work in the scratch folder:** test conversions,
  workbench copies made to try something, test schematics. `minecraft-assistant
  config show` gives it as `scratch_dir`. Don't ask where such work should go.
- **Don't accept the Minecraft EULA for the user.** Servers need it
  (https://aka.ms/MinecraftEULA). Ask once. When the user accepts, add
  `minecraft_eula: accepted` to their settings file
  ([install guide: Save your settings](../../docs/install.md#save-your-settings)),
  so they aren't asked again. Use `--accept-eula` only when they'd rather
  accept for a single run.

## Commands

| Need | Command |
|---|---|
| What is this world? | `minecraft-assistant world inspect <path>` |
| Archive it with checksums | `minecraft-assistant world snapshot <path>` |
| Check an archive | `minecraft-assistant world verify <archive>` |
| Working copy | `minecraft-assistant world copy <path> --output <dir>` |
| Does it load? | `minecraft-assistant world test <path>` |
| Record it in the worlds repository | `minecraft-assistant world add <path> --id <id>` |
| Bedrock → Java | `minecraft-assistant world convert <path> --minecraft <version>` |
| Items Java would delete | `minecraft-assistant world items check <path>` |
| Replace the obvious ones, in a copy | `minecraft-assistant world items fix <path> --output <dir>` |
| What's stored around a spot (holes, odd chunks) | `minecraft-assistant world chunks <path> --at <x> <z>` |
| Settings, and where each comes from | `minecraft-assistant config show` |
| Run a copy with nobody playing: save stranded mobs, or see what the game removes | `minecraft-assistant world simulate <path>` |
| Which mobs survived a conversion | `minecraft-assistant world entities compare <source> <converted>` |

Add `--json` when you need to read results programmatically.

## Converting a Bedrock world to Java

1. **Inspect** the world. Confirm it is Bedrock and note its version.
2. **Explain what will be lost, before converting.** The converter, Chunker,
   does not convert:
   - mobs: villagers and their trades, pets, named mobs, armor stands,
     minecarts;
   - structure data: villages and strongholds.

   Only item frames and paintings survive. Block contents survive: chests and
   their items, signs, banners. `world inspect` counts the world's mobs by
   type: show the user the ones that matter, such as villagers and pets, and
   ask which they care about. `world convert` compares the mobs before and
   after, so the loss is visible.
3. **If mobs matter,** offer to convert with Chunker, then rebuild the
   important mobs by hand. Mention je2be only when the world is from
   Bedrock 1.21 or earlier and Java 1.21.10 or newer is acceptable, and
   follow [converting by hand with je2be](../../knowledge/world-conversion.md#converting-by-hand-with-je2be-when-mobs-matter),
   including its checks, and compare its mobs as in step 7.
4. **Save stranded mobs, if the user wants.** Named or tamed mobs in chunks
   Bedrock hasn't built are skipped by every converter.
   `minecraft-assistant world simulate <world>` runs a copy on a Bedrock
   server with nobody playing, which builds those chunks, and lists the
   mobs it watched. Ask first: it takes a few minutes. If it says there's
   nothing to keep loaded, no mobs are stranded. Otherwise convert the
   simulated copy it wrote, named mobs being the reason to bother.
5. **Prepare.**
   - Stop the Bedrock server.
   - Have players move inventory and ender-chest items into ordinary chests.
     Chests convert; player data may not.
   - Note the coordinates of important builds for the later review.
6. **Choose the Java version.** Use the version of the server the world will
   run on. A world can later be upgraded to a newer version, but never
   downgraded.
   - **The two editions number versions differently.** Bedrock 1.26.x is the
     same era as Java 26.x, and Java's numbering changed after 1.21.11. See
     [version numbers](../../knowledge/minecraft-versions.md).
   - Prefer the source's era. A modded server that needs an older version is
     a good reason to choose older; `world convert` then warns that newer
     blocks, items, and biomes will be replaced or dropped. Make sure the user
     understands that before continuing.
7. **Convert.** A verified snapshot of the original is taken first, into
   `snapshots_dir`; the converted world goes into `conversions_dir` unless
   you give `--output` (`config show` lists both). The first time, tell the
   user where snapshots go, and suggest pointing `snapshots_dir` at another
   disk or a backed-up folder: a snapshot on the world's own disk doesn't
   survive that disk failing. Use `--id` to record the result, linked to its
   source, when the source is recorded; recording needs `--output` inside the
   storage folder.
8. **Read the result.** All six checks must pass. A failed check means the
   world must not be used; show the user the messages.
   - `empty chunks removed` counts the holes Chunker left, which were removed
     so Minecraft generates them
     ([empty chunks](../../knowledge/world-conversion.md#chunker-leaves-empty-chunks)).
   - `every item is known to Java` passes with warnings when the world holds
     items Java would delete, listing where they are
     ([torch loss](../../knowledge/world-conversion.md#problems-both-converters-share)).
     When they are fixable, offer `world items fix` on the converted world.
     Strongly recommend the snapshot it requires, and let the user decide.
   - The entity comparison is printed before the checks. Read it with the
     user, most important first:
     1. **Named mobs lost:** each one, with where it was. These matter most.
     2. **Tamed mobs lost.** In either list, a loss marked `(chunk not built)`
        was in a chunk Bedrock hadn't built yet, which converters skip. Say
        so: that explains it.
     3. **Leashes:** a mob that lost its leash in the conversion is free to
        wander off. A lost leash knot on its own is fine.
     4. **Changed type:** expected renames (`villager_v2 → villager`,
        `boat → oak_boat`) are harmless. Anything else is worth explaining,
        such as `llama → trader_llama`
        ([je2be's results](../../knowledge/world-conversion.md#tested-results)).
     5. **Unnamed losses**, counted by type. Losses in chunks Bedrock hasn't
        built are harmless: those chunks generate fresh mobs. "Acceptable"
        losses are types nobody misses, such as arrows in flight. Look into
        the "unexplained" ones.
     6. **A note that the list of acceptable losses is older than the world**
        means new projectile types may show as unexplained. Check the
        Minecraft changelog for new projectiles or effects among them, and
        tell the user which are probably harmless. When working in this
        project, update the list; otherwise suggest opening an issue.

     A converted world from elsewhere, such as je2be's, is compared with
     `world entities compare <source> <converted>`.
   - **Before calling an unexplained loss a converter's bug, check whether
     the game would have removed it anyway:** a wandering trader's llamas,
     mobs the target Java version doesn't have, and anything else that
     despawns. Say which losses are which. When it matters, offer
     `world simulate <source> --at <x> <z>` on the Bedrock world, which shows
     what the game removes on its own there. Ask first: it takes a few
     minutes. Only one at a time.
9. **Review the result without playing, first.** Answer questions about the
   world from its files: `world entities compare`, `world items check` and
   `world chunks` cover mobs, items and holes. Ask the user to play only as a
   last resort, when those can't answer the question, and say what to look
   at. If they want to look anyway, help them
   [open a copy in Prism Launcher](../../knowledge/prism-launcher.md). If they
   report something wrong, follow
   [debugging what someone sees in game](../../knowledge/debugging-in-game.md).

## After any operation

Report what was checked and what wasn't, in plain words. A passed load test
means the world opened and the area around spawn loaded without errors.
Gameplay, mobs, and chunks far from spawn were not tested.
