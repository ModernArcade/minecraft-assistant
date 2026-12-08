# Glossary

The words maintainers use for Minecraft Assistant's concepts. Everyday words
people say are mapped onto these later. Use a term in a design, plan or
conversation only once it's in here.

**Agents must not edit this glossary** unless they have first (1) shown the proposed changes and (2) received explicit approval for them.

Status: **Agreed** = the owner confirmed it. **Draft** = proposed, awaiting
the owner's review. **Open** = still to decide. **Existing** = already used in
the project. Names marked *(name open)* may change.

## Servers

| Term | Status | Meaning |
|---|---|---|
| **Server blueprint** *(name open: spec, recipe, definition)* | Draft | The Minecraft truth for a server: what it is (Minecraft version, mod loader, mods with where each came from), its settings and config files, which world it plays, and what it expects and recommends (memory, ports). Never anything about hosts or deployment. Every change to a server starts here; server packages are made from it. |
| **Server package** *(name open: deployable)* | Draft | The Compose file (`compose.yaml`) Minecraft Assistant creates from a blueprint, with its config files. After creation the infrastructure tool owns it and may change anything in its own lane; Minecraft Assistant later changes only its own lane, in place. |
| **Server instance** | Draft | A server package deployed on a host. |
| **Host** | Draft | A machine that runs server instances: a family PC, a virtual machine, a rented machine in the cloud. |
| **Revision** | Agreed | A frozen record of one deploy to a server instance, named by its UTC time (such as `20261201T201004Z`): the blueprint and config it was made of, the exact versions, which driver, the world snapshot taken just before, the test run results, and which Minecraft Assistant version made it. Its status lives in the history, so a revision never changes. A rollback writes a new revision. Like a Helm revision. |
| **Current revision** | Agreed | The revision a server instance is running now: the latest one the history records as deployed. |
| **Pending change** | Agreed | The difference between a server blueprint and its server instance's current revision: what deploying would change. |
| **Drift** | Draft | Hand edits to the Assistant's lane of a server package (its Minecraft settings, mod list, config) since its current revision. Changes in the infrastructure tool's lane are never drift. Not the same as a pending change (you changed what you want). |
| **Lane** | Draft | Which parts of a server package each side may change. The Assistant's lane: Minecraft settings, the mod list, the config mount, its `x-minecraft-assistant` block, and the image only when the Java version must change. The infrastructure tool's lane: everything else (ports, networks, labels, memory, CPU, where the world lives). In the other's lane, the Assistant advises and never imposes. |
| **History** | Draft | One timeline per server (`history.jsonl`): every deploy, rollback, test run and adopted hand edit, in order. Only the tool writes it. It's where statuses live. |
| **Expects / recommends** | Draft | What a blueprint says the server counts on (`expects`: such as at least 3G of memory and port 25565) and suggests (`recommends`, optional). The infrastructure tool takes them into account but doesn't have to follow them. |
| **Release** | Agreed | Only ever a published version of software: a Minecraft release, a mod release, a Minecraft Assistant release. Never used for our own concepts. |

One blueprint, one server instance. A second lasting instance is a copy of
the blueprint. Kubernetes and Helm equivalents: blueprint ≈ chart and values;
package ≈ rendered manifests; server instance ≈ Helm release; revision ≈ Helm
revision.

Chain: a **blueprint** makes **packages**; a package deployed on a **host** is
a **server instance**.

Open: is a stopped server instance (overnight, by a scheduler) still a server
instance? Option: yes, a server instance exists from deploy to removal,
running or stopped.

## Worlds

| Term | Status | Meaning |
|---|---|---|
| **World** | Draft | The saved game data of one Minecraft world: terrain, builds, mobs, players. One folder on disk, loaded by a server instance or a single-player game. |
| **World snapshot** | Agreed | A point-in-time copy of a world kept **on the same machine or storage**: a ZFS snapshot, or a timestamped archive on the same disk (what `world snapshot` makes). Protects against mistakes (a bad upgrade, a broken mod, a bad trim), not against losing the machine. Quick enough to take before every risky step. Minecraft Assistant's job: it is the rollback point. Not Minecraft's own "snapshots", which are development versions: always say "world snapshot". |
| **World backup** | Agreed | A copy of a world kept **somewhere else**: replicated to another machine, or on another disk or in the cloud. Protects against losing the machine (a dead disk, fire, ransomware). Slower, so it runs on a schedule. The infrastructure tool's job. A snapshot stored elsewhere (such as `snapshots_dir` on another disk) is also a backup. |
| **World instance** | Open | One reading: one particular copy of a world, such as the real one and a test run's copy of it. To confirm, or drop. |
| **World profile** *(was "world record")* | Agreed, for now | The assistant's memory of a world: what it is (its edition), where its files are (relative to the storage root), where it came from (converted or trimmed from which world), and rules the game doesn't know (protected areas). One small file in the worlds repository (`worlds/<id>/world.yaml`); the world itself stays in storage. Renamed because "world record" reads as a speedrun record. The Minecraft version isn't stored; it's read from the world. The code and docs still say "world record" until a deliberate rename. |
| **Storage root** | Existing | The folder on a machine that holds world files; world profiles give locations relative to it. |
| **Working copy** | Existing | A copy of a world made into a new folder before an operation, and checked file by file against the original, which the operation then changes, so the original is only ever read. Unlike a world snapshot, which is kept to restore from and never changed, or a test run's copy, which exists only to try a change and is thrown away, a working copy becomes the result: the converted, trimmed or edited world. |
| **Protected area** | Existing | A part of a world, in a world profile, that trimming must never delete. Not "protected region": a region in Minecraft is a region file (32 × 32 chunks), which trimming also works with. The file still says `protected_regions` until a deliberate rename. |
| **Trim plan** | Existing | The chunks a trim would delete and keep, written to a plan folder to check before applying. |
| **Acceptable losses** | Existing | Entity types a conversion can lose without anyone missing them (arrows in flight, leash knots). May not be complete: new Minecraft versions can add types it doesn't list yet, and that's expected. Anything missing shows as unexplained. |

## Mods

| Term | Status | Meaning |
|---|---|---|
| **Mod** | Draft | Code that adds to or changes Minecraft (gameplay, visuals, mechanics, world generation), loaded by a mod loader. Usually published on a mod provider. |
| **Modpack** | Draft | A curated set of mods, with their config files and sometimes resource packs and quests, chosen to work together. |
| **Mod loader** | Draft | The software that loads mods into Minecraft: it patches the game as it starts and gives mods an API to work through. Fabric, NeoForge, Forge. Say "mod loader", not bare "loader". |
| **Mod runtime** | Draft | What actually runs a modded game: a Java version plus a mod loader build, at exact versions, on a server or a client. |
| **Lock** | Draft | What a revision pins beyond its contents: the exact image (by digest), and anything else resolved at deploy time. Mod versions and checksums are pinned in the pack, and the Minecraft version and mod loader in the blueprint, both frozen in the revision's contents. |
| **Mod provider** | Draft | A site that hosts mods and modpacks for download, each one a project with its own id and versions: Modrinth, CurseForge. Not "mod repository": here a repository is the worlds repository. |
| **Modpack manager** | Existing | A tool that keeps a modpack's definition reproducible and up to date: packwiz. |

## Players

| Term | Status | Meaning |
|---|---|---|
| **Launcher** | Draft | The program a player uses to install, organize and start Minecraft. It downloads the game and mod loader, keeps separate setups (client instances), sets memory, then starts the game and steps aside. Prism, the official launcher. |
| **Vanilla client** | Draft | Minecraft as Mojang ships it, at one version: the game a launcher downloads and runs, and that mods are added to. |
| **Custom client** | Draft (not supported) | A modified game with its own launcher and features built in, such as Lunar or Badlion. The project doesn't support these. |
| **Client instance** | Draft | One setup inside a launcher: a game version, a mod loader, mods and settings, in its own folder (Prism calls it an instance). Made from the blueprint in S3. Always "client instance", never bare "instance". |
| **Client pack** *(name open: update channel, client bundle)* | Open | What a client instance checks each time it starts, to keep its mods in step with the server; with packwiz, a `pack.toml` at a web address. |
| **servers.dat** | Existing | The game's file listing a player's multiplayer servers. |

## Running things

| Term | Status | Meaning |
|---|---|---|
| **Driver** | Draft | What carries out each step of a procedure (stop, start, back up, restore, deploy a package, send a console command, read logs) on one kind of setup. Minecraft Assistant decides what happens and in what order; the driver does it. First three: manual (a person does each step when asked), localhost (Docker on this computer), infrastructure tool X. |
| **Infrastructure tool** | Agreed | What a person already uses to run things: Docker Compose by hand, Ansible, a fleet manager, a control panel. It owns hosts, networking, storage, scheduling and backups. Also covers what was earlier called a "deployment tool". |
| **Test run** | Draft | Trying a change on a disposable copy of a world first: the copy runs the changed server package on a temporary server, the results are checked (it loads, the right mods loaded, nothing lost), and the copy is thrown away. The real world is untouched either way. Also called a rehearsal; not "staging", which means a lasting environment. |
| **Workbench** | Existing | A disposable WorldEdit server on a working copy, used to copy structures by hand. |

## Agents

| Term | Status | Meaning |
|---|---|---|
| **Agent** | Existing | The AI assistant a person talks to, such as Claude Code, which runs Minecraft Assistant's commands and follows its skills. |
| **Skill** | Existing | A folder of instructions (`SKILL.md`) teaching an agent one job, such as converting worlds or copying structures: when to ask, what to explain, which commands to run. |

## Builds and repositories

| Term | Status | Meaning |
|---|---|---|
| **Structure** | Draft | A build saved so it can be placed again, such as a gazebo or a statue: the build itself, whatever file holds it. |
| **Schematic** | Draft | The file a structure is saved in; here WorldEdit's `.schem` format (Sponge schematic). A structure is the build; a schematic is its file. |
| **Scrub** | Existing | Remove where and when a structure was saved (and any author or name) from a copy, before sharing it. |
| **Anchor** | Existing | Where you stand to paste a structure: the schematic's `Offset`, WorldEdit's clipboard origin. |
| **Worlds repository** | Draft | The folder, usually a git repository, that holds one person's Minecraft setup: world profiles (with their protected areas), structures, and later server blueprints and modpacks. It holds no world files; those stay in storage. It's separate from Minecraft Assistant, and can start from the starter template. |

## Rules

- **Never call a snapshot a backup.** After taking a snapshot, say what it
  protects against: "snapshot taken; it undoes this change, but it isn't a
  backup of your world".
- **Free-text descriptions never drive tooling logic.** They're for people
  and the agent, at most to help identify what someone means.
