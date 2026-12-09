# Minecraft Assistant — Roadmap

**Status:** Active. This is the only roadmap and backlog for the project.
**Last updated:** 2026-11-30

This document says **what gets built, in what order, and when it counts as done**.
It does not repeat the design:

- Ownership, principles, and architectural decisions: [design/system-architecture.md](design/system-architecture.md).
- Component behavior: [design/mod-management.md](design/mod-management.md), [design/deployment-packs.md](design/deployment-packs.md), and [design/agentic-skills.md](design/agentic-skills.md).
- Tool findings: the `evals/` documents.
- Implementation rules for coding agents: [design/directive.md](design/directive.md).
- Decisions: [decisions/](decisions/README.md).

The design documents describe the full intended capability. They do not define delivery scope.
Where a component design lists features beyond the scope given here, this roadmap decides what is built now.

---

## Scope Classification

| Classification | Meaning |
|---|---|
| MVP | Required to establish a useful foundation |
| Early extension | Introduced once the MVP works |
| Later extension | Valuable but not foundational |
| Advanced future | A substantial independent capability; no scaffolding now |

---

## MVP

The MVP delivers Java world workflows first ([ADR-0013](decisions/ADR-0013-world-workflows-first.md)).

### Goal

A user can safely:

1. **Convert** a Bedrock world to a Java world.
2. **Trim** a Java world down to the areas worth keeping.
3. **Copy structures** from one Java world to another Java world.

Each operation:

- runs on working copies, never on the only copy of a world and never on a live world;
- produces a result that has been checked by loading it on a disposable server;
- records evidence: tool versions, checksums, what was checked, and what wasn't.

Agent Skills guide the judgment calls: preparing a world, choosing what to protect, and walking through WorldEdit in game. Commands perform every operation that must be repeatable ([design/directive.md Skills and Deterministic Tools](design/directive.md#skills-and-deterministic-tools)).

### In scope

- World records in the worlds repository: identity, edition, version, location, lineage, and protected regions.
- World inspection, checksummed snapshots, and working copies.
- A disposable vanilla Java server (`itzg/minecraft-server`) for load tests, and a disposable WorldEdit workbench server.
- Bedrock → Java conversion with Chunker ([ADR-0015](decisions/ADR-0015-chunker-converter.md)). A documented procedure covers manual conversions with other tools, such as je2be when mobs matter.
- Java trimming with MCA Selector, driven by coordinate-based protected regions.
- Java → Java structure copying with WorldEdit schematics.
- External Java tools run in pinned containers ([ADR-0014](decisions/ADR-0014-java-tools-in-docker.md)).
- Skills: `minecraft-world-management` (inspection, conversion, trimming) and `minecraft-structure-management` (structure copy).

### Out of scope for the MVP

- Server definitions for real deployments, packwiz, client artifacts, the catalog, and migrating hand-maintained servers ([Next: server management](#next-server-management)).
- Bedrock-native trimming. Any structure copying that involves Bedrock.
- Pasting into a live world or a running production server.
- Activity-based trimming rules such as `InhabitedTime` ([Early extensions](#early-extensions)).
- Amulet-based offline editing.
- Structure libraries.
- Automated backup orchestration.

### Definition of Done

- [ ] A real Bedrock world has been converted to Java. The converted world loads on a disposable server, and the conversion evidence records what was lost.
- [ ] A real Java world has been trimmed. Every protected chunk is present afterwards, and the trimmed world loads.
- [ ] A structure has been copied between two real Java worlds on working copies. The modified destination loads.
- [ ] No command writes to a source world. Every destructive step runs on a copy made after a verified snapshot.
- [ ] Each workflow has a skill that uses only implemented commands.
- [ ] The assistant runs with no worlds repository for inspection and research. World records are written only when a worlds repository is supplied.
- [ ] The CLI follows the [CLI conventions](design/system-architecture.md#cli-conventions).
- [ ] Known limitations and untested behavior are documented.

### Milestones

Each milestone is a working vertical slice. Verification levels use the terms in [design/directive.md Testing and Verification](design/directive.md#testing-and-verification).

#### M0 — Foundations

| | |
|---|---|
| Status | **Done** (2026-11-30). Exception: the Docker-missing refusal wording lands with the first command that needs Docker (M2). The runner already detects a missing Docker installation. |
| Deliverables | `uv` project using the [implementation stack](design/system-architecture.md#implementation-structure). CLI skeleton covering help layout, the exit-code table, stdout/stderr discipline, and `--json`. Worlds-repository contract and discovery ([architecture: Worlds Repository Contract](design/system-architecture.md#worlds-repository-contract)). `minecraft-assistant worlds check`. Container runner for pinned tools, with only explicit mounts ([ADR-0014](decisions/ADR-0014-java-tools-in-docker.md)). Path-safety checks: no writes outside explicit outputs, and no symlink escapes. A documentation link check runs in the test suite, so broken links and anchors fail it. |
| Acceptance | `--help` matches the conventions. `worlds check` validates a fixture repository and refuses an invalid one, naming the command that resolves it. A missing Docker installation produces a refusal with install guidance. |
| Verification | Unit tests. Schema validation. Tests of CLI output shape. |
| Depends on | — |

#### M1 — World records and safety

| | |
|---|---|
| Status | **Done** (2026-11-30). `world inspect` (Java: version, dimensions, chunks, and entities by type; Bedrock: edition, version, and size), `world snapshot` and `world verify`, `world copy`, `world add` with `world.yaml`, and protected-region chunk math. Protected regions are part of the record schema; commands to add them arrive in M4. |
| Deliverables | `world inspect <path>`: edition, version, dimensions, region and chunk counts, entity counts, and size, for Java and Bedrock. `world.yaml` model: id, edition, version, location, parent world, and protected regions. `world add` records a world in the worlds repository. `world snapshot`: archive plus a SHA-256 manifest, then verification. `world copy` makes a working copy. Protected-region coordinate math (block → chunk → region, correct for negative coordinates, with buffers). |
| Acceptance | Inspection never writes to the source, which a test checks against a read-only fixture. Snapshot verification detects a modified file. Chunk math matches fixtures for negative coordinates and region boundaries. |
| Verification | Unit tests with small fixture worlds for both editions. |
| Depends on | M0 |

#### M2 — Disposable test server

| | |
|---|---|
| Status | **Done** (2026-11-30). `world test` runs a pinned `itzg/minecraft-server` image (`2026.11.1`, Java chosen per Minecraft version) on a verified copy, with no published ports, and records the signed-off evidence. Verified live: a real 1.21.1 world passed all four checks and no containers were left behind. Departure: no server definition model yet. The disposable server is configured in code, so no unapproved data structure was needed ([ADR-0016](decisions/ADR-0016-owner-signs-off-data-structures.md)); the definition model arrives when M5 or S1 needs it. |
| Deliverables | Minimal server definition model and a bundled `core:vanilla` reference definition. `world test <path> --minecraft <version>` copies the world into a temporary volume, starts a disposable server on a non-conflicting port, waits for readiness, scans the log for world-load errors, stops the server, and writes a JSON evidence report. |
| Acceptance | A valid world passes. A corrupted fixture fails. The original world is untouched. The evidence states that gameplay was not tested. |
| Verification | Runtime startup tests. These do not establish gameplay correctness. |
| Depends on | M1 |

#### M3 — Bedrock → Java conversion

| | |
|---|---|
| Status | **Done** (2026-11-30). `world convert` with pinned Chunker 1.21.0 (checksum-verified, cached) in a pinned Java container. It requires a snapshot matching the world as it is now, converts a working copy, then inspects and load-tests the output. Records the output with `--id`, linked to its source. Skill `minecraft-world-management` and a manual-conversion knowledge page are included. Verified live: a real Bedrock 1.26.66 world converted to Java 1.21.1 and passed every check, and the source was unchanged. Finding: Chunker opens Bedrock databases for writing, so it is never given the source. |
| Deliverables | `world convert <source> --to java --minecraft <version> --output <dir>` with Chunker, run in a pinned container ([ADR-0015](decisions/ADR-0015-chunker-converter.md)). Evidence covers tool version, input checksum, and entity counts before and after (from `world inspect`). A converted world is recorded with its parent link. The `minecraft-world-management` skill covers preparation: warning that all mobs are lost, noting mobs to recreate, and moving player inventories into chests. It also covers conversion and review. A knowledge page and a skill section describe a manual conversion with another tool (such as je2be), wrapped in `world snapshot`, `world inspect`, `world add --parent`, and `world test`. |
| Acceptance | Conversion refuses to run without a verified snapshot of the source. The converted world passes `world test`. Evidence reports entity counts per dimension before and after, so any loss is visible. |
| Verification | Live integration test on a fixture world. Runtime startup test. A manual in-game check of important builds, with evidence recorded. |
| Depends on | M2 |

#### M4 — Java trimming

Two supported modes: a guided desktop workflow you run yourself, and a command-line trim if research shows it can be done reliably.

| | |
|---|---|
| Status | **Done** (2026-11-30). `world protect` (corners or painted selections), `world trim plan` and `world trim apply` with pinned MCA Selector 2.9, and `world inspect --play-time`. The trimming skill covers command-line and desktop modes, and the knowledge page includes the desktop walkthrough. Verified live: a real world was planned, trimmed by real MCA Selector, and load-tested, and the source was unchanged. The desktop steps are documented from the wiki and not run here. Found during the trial: MCA Selector's block filter is broken on 26.x (block rules parked), and some 26.x chunks can't be evaluated (they are kept). |
| Deliverables | **M4a research:** a dated MCA Selector evaluation covering the release, the desktop workflow, headless capabilities and reliability, and whether it runs in a container. **M4b knowledge:** `knowledge/world-trimming.md`, covering how trimming works (regeneration, seams), keep rules, and a desktop walkthrough. **M4c skill:** `minecraft-world-trimming` guides the desktop app, with `world snapshot`, `world copy`, `world test`, and `world add --parent` around the manual steps. **M4d command line:** a trim mode, only if M4a shows it is reliable. |
| Keep rules | Protected regions, painted on MCA Selector's map or given as coordinates, always apply. Time spent nearby defaults to keeping chunks with 5 minutes or more; `0` turns it off. It is refused for worlds with no time data. Defaults live in the settings file's `trim` section, which is signed off with the trim formats ([ADR-0018](decisions/ADR-0018-settings-precedence.md)). Rules based on blocks are parked; see [later extensions](#later-extensions). |
| Acceptance | The desktop workflow is documented end to end and works on a working copy. If the command-line mode is built, a plan touching a protected chunk is refused, and so is a plan made for a different world state. The trimmed copy passes `world test`. |
| Verification | Live trial of the desktop workflow on a generated world. If the command-line mode is built: unit tests on chunk math, a live trim, and a startup test. |
| Depends on | M2 |

#### M5 — Java → Java structure copy

| | |
|---|---|
| Status | **Done** (2026-11-30). `world workbench start`, `stop` and `status`, with Fabric API and WorldEdit pinned from Modrinth per world version. Modded worlds are refused, detected by their data packs. Settings `minecraft_player` and `schematics_dir`, defaulting to `structures/` in the worlds repository. The skill `minecraft-structure-management` and a knowledge page are included. Verified live: WorldEdit loads, schematics are shared, the original is unchanged, nothing is left behind, and the edited copy loads. Not verified: an actual in-game copy and paste with a player. |
| Deliverables | A bundled `core:worldedit-workbench` definition: Fabric, Fabric API, and WorldEdit, all server-side, so vanilla clients can join. The Minecraft version matches the world, and WorldEdit's build is resolved for that version. `workbench start <world> --op <player>` runs it on a working copy with a schematics directory shared between sessions. `workbench stop` returns the modified copy and its evidence. The `minecraft-structure-management` skill guides the in-game procedure: `//pos1`, `//pos2`, `//copy`, `//schem save` on the source, then `//schem load`, `//paste`, check, and `//undo` if needed on the destination. It also covers when to use `-a` and `-e`. |
| Acceptance | The workbench refuses to open a world with a newer Minecraft version than the world's own, since opening a world upgrades it irreversibly. The modified destination copy passes `world test`. The source world is untouched. |
| Verification | Runtime startup test of the workbench. A manual functional test copying one building, with evidence recorded. |
| Depends on | M2 |

---

## After the MVP

### Next: server management

Each server is defined once in the worlds repository, as a server blueprint, and everything needed to run and join it comes from that blueprint. The design is in [server management](design/server-management.md).

| # | Milestone | Summary |
|---|---|---|
| S0 | Prototype | Settles how the server gets its mods from the pack: a generated mod list, or the server image installing the pack itself. |
| S1 | Blueprint → Compose, with revisions | A server blueprint makes the server package (`compose.yaml` and config); each deploy freezes a revision and appends to the history. The localhost driver, handing any step it can't do to the person. |
| S2 | One mod list | The mod list is a packwiz pack beside the blueprint; the server's list and the client files are generated from it ([ADR-0008](decisions/ADR-0008-server-mods-from-packwiz.md), draft). Side-policy enforcement. Jar-metadata dependency and conflict scan. |
| S3 | Client artifacts | The client pack from the same blueprint: a Prism instance that keeps itself up to date (from a hosted pack, or carrying the pack when there's no hosting), and a `.mrpack` for other launchers, both listing the server. |
| S4 | Locks | Recorded in each revision: Minecraft, mod loader, image digest, and each mod's version and checksum. The test run checks the mods that loaded. |
| S5 | Skills, knowledge, and catalog | `minecraft-research`, `minecraft-mod-management` (absorbs modpack management), `minecraft-catalog-management`. Catalog seed. Modrinth search. |
| S6 | Migration | A guide and tooling for moving a hand-maintained setup into a worlds repository. |
| S7 | Change it safely | Add or remove a mod: drift check, a world snapshot first, a test run (loads, the right mods, nothing lost, a brand-new chunk, a scan of the mod jars), rollback. |
| S8 | Upgrade Minecraft | A version plan (every mod has a build for the target, or the plan stops), packwiz's migration, and a new image only when Java must change. |
| S9 | Any setup | External drivers: the documented protocol with its test suite, `driver list`, `check` and `test`, and the manual driver as a choice. |
| S10 | Retire, move, and more | Pause, archive or delete a server; move it to another host; CurseForge; servers from a published modpack. |

Build order, each step usable end to end:

1. S0, the prototype.
2. A server on this computer that players can join: S1, S2, S3 and S4 together. **Built** (2026-12-07): `server create`, `add-mod`, `remove-mod`, `plan`, `deploy` (localhost driver), `history` and `export-client` (`.mrpack` and `servers.dat`), and the `minecraft-server-management` skill. Verified live: a real modded server deployed, redeployed while running, and exported. `server create --new-world [--seed]` starts a server on a brand-new world. The Prism instance (2026-12-09): `export-client` makes it, hosted with `--pack-url` or carrying the pack, with packwiz-installer pinned; verified live by running the real packwiz-installer on an exported instance, and in Prism itself: imported, launched, and joined a server deployed on this computer.
3. S7, change it safely. **Built** (2026-12-08): `server rollback`, `server update-mod`, and `server test-run` with the jar scan, all verified live on a running modded server: a rollback with its world restored, a mod moved to an older release and back, and a test run whose result the next deploy recorded. Not yet: test runs on the host itself (the `host` test run location).
4. S8, upgrade Minecraft. **Built** (2026-12-08): `server upgrade` (with `--dry-run`), a deploy block on any Minecraft version older than the world's, and rollback across an upgrade, verified live: 1.21.1 to 1.21.4 tested, deployed, and rolled back with the world restored.
5. S9, any setup. **Built** (2026-12-08): external-driver protocol version 1, one driver interface for localhost and external drivers, `driver list`, `driver check` and `driver test`, the manual driver, with steps that wait for the person and `--resume`, and the Docker-over-SSH reference driver. Verified live on a dedicated test server: the reference driver over real SSH passes `driver test`, and a separately written external driver deployed, redeployed and rolled back a modded server with its world restored, with no change to the protocol. Not yet: `driver test` against an existing test server, for drivers that can't create a throwaway one.
6. S6, migration. **In progress** (2026-12-09): `server import` reads an existing Fabric or NeoForge server folder into a world profile, blueprint and pack, matching each mod jar to its exact Modrinth release by checksum. Verified on a 42-mod test server: 37 jars matched their exact releases (betas included), and the other 5 weren't on Modrinth. Mods that aren't on Modrinth are listed, and added afterwards with `server add-mod --url`; the other 5 went in that way. Not yet: servers reached only through a driver, and Forge.
7. Snapshot clean-up. **Next.** Snapshots are never deleted today, so they pile up: on this computer each is a full compressed copy of the world. Keep the newest few per server (default 3, a setting), as [server management: retention](design/server-management.md) already says; delete only Minecraft Assistant's own snapshots, never one a rollback still needs; say in the deploy report what was removed. Through a driver this needs a new protocol step to delete a snapshot, proposed for sign-off first.
8. S10, the rest. Also not yet: a rollback preview (`server rollback --dry-run`), showing what a rollback would change before it runs.

S5 (skills, knowledge and catalog) isn't placed yet. Started (2026-12-09): `server find-mod`, Modrinth search ranked by community picks counted from popular modpacks, instead of a curated catalog ([ADR-0027](decisions/ADR-0027-community-picks-from-evidence.md), draft). The `minecraft-mod-management` skill (2026-12-09), split from the server skill: finding, adding, updating and removing mods.

#### To look into: driver setups

Not planned work: setups worth understanding before anyone builds a driver
for them. S9 builds Docker over SSH and the manual driver; how access works,
and whether least privilege is available, differs for each
([server management: Access and trust](design/server-management.md#access-and-trust-decided)).

| Setup | How access works | Least privilege built in? |
|---|---|---|
| This computer | the person's own user | no: Docker is root-equivalent |
| Docker over SSH (home server, VPS, NAS) | SSH keys | only with a dedicated user or a restricted key |
| Kubernetes | kubeconfig | yes: a role limited to one namespace |
| Control panels (Pterodactyl, Pelican, Crafty, AMP) | the panel's API key | yes: keys and sub-users with per-server permissions |
| Hosting companies | usually a panel; sometimes nothing | depends on the host |
| Realms, or hosts with no API | none | none: the manual driver |

Also to look into: a keyhole for drivers, where the identity a driver uses can
only ask for a short list of verbs that a privileged program checks and runs;
and where a setup's one approval of a change should live, with a `waiting`
outcome for approvals that belong to someone else
([server management: Access and trust](design/server-management.md#access-and-trust-decided)).

Also to look into: whether a long-running helper beside remote servers would
ever be worth its cost (a network service with control of the server and its
world, and a second conductor beside the infrastructure tool), or whether
SSH and the manual driver cover the need.

#### To look into: client updates without hosting

Not planned work. Without hosting, a new revision means a new Prism instance.
A synced folder (Google Drive, Dropbox or OneDrive with their desktop apps, or
Syncthing) could stand in for hosting: the instance would read the pack from
the player's copy of the folder. Open: the folder's path differs for each
player and system, every player needs the sync app, and a launch mid-sync
could see half a pack.

Also to look into: letting hosted instances update packwiz-installer itself.
The bootstrap can check a web address for a newer installer
(`--bootstrap-update-url`), which reads a small release-shaped JSON file. The
hosted pack could carry that file, naming the exact version, so upgrading
every player is one change, and each revision still records the version.
Open: the bootstrap doesn't check the downloaded jar against a hash, so the
pack's host could hand players any program. Instances without hosting stay
pinned. Worth doing when a newer installer is needed.

### Early extensions

| Capability | Notes |
|---|---|
| CurseForge modpacks | `AUTO_CURSEFORGE` server definitions. API key supplied externally. |
| Bedrock servers | `itzg/minecraft-bedrock-server` definitions. |
| Activity-based trimming | `InhabitedTime` and content-based keep rules, alongside the protected regions. |
| Before/after counts for conversions | **Entities done** (2026-12-01): `world inspect` counts a Bedrock world's chunks and entities; `world convert` and `world entities compare` match mobs one by one and list the named and tamed ones lost ([architecture: Entity comparison](design/system-architecture.md#entity-comparison)). Block-entity counts remain, if a lost chest or sign ever needs catching. |
| Whole-world item check after conversion | **Done** (2026-12-01): the `items-known` check in `world convert`, `world items check` for any Java world, and `world items fix` for the obvious replacements ([architecture: Item checks](design/system-architecture.md#item-checks)). |
| Starter worlds repository | `ModernArcade/minecraft-worlds-starter`, a GitHub template people start their own worlds repository from, with example packs, structures, and recommended worlds ([ADR-0021](decisions/ADR-0021-starter-worlds-repository.md)). Created on 2026-12-01 as a placeholder; content is added as each kind is supported: structures after M5, packs after S2. |
| Backup prerequisites | Require a verified recovery point from the consumer's backup tooling before destructive operations. |
| Troubleshooting | Log and crash-report analysis skill and commands. |
| No-player server checks | **Done** (2026-12-01): `world simulate` runs a copy with chunks kept loaded and nobody playing, at the world's own version: it saves mobs stranded in chunks Bedrock hasn't built, and shows what the game removes on its own. `max_forced_chunks` (default 256) caps it ([architecture: World simulation](design/system-architecture.md#world-simulation)). |
| Upgrade planning | Minecraft, loader, and mod upgrades, with a dependency re-scan and a startup test. Every upgrade takes a verified snapshot of the world and records the server's previous lock first, so it can be rolled back. |
| Restore and roll back | Restore a world from a verified snapshot, and roll a server back to its previous lock, in one step each. Undoing a change today means unpacking a snapshot by hand. |
| Profiles | Shared defaults across server definitions, once duplication is demonstrated. |

### Later extensions

- Pictures of builds, made automatically: render a saved structure to an image, such as an isometric or top-down view, for READMEs, catalogs and the starter repository, without anyone taking screenshots in game. To look into: render the schematic directly, or photograph a paste on a disposable server.
- A ready-to-play Prism instance for each workbench session: a zip Prism imports, with the world's Minecraft version, WorldEdit CUI, and the workbench's address set to join on launch, so joining is import, then Play. See [Prism Launcher](../knowledge/prism-launcher.md).
- Workbench for modded worlds: the world's own loader and mods plus WorldEdit, using the server definitions and mod lists from S1 and S2.
- Resetting `WasModded` (and the server brands) in a world copy, after a workbench or on request. The design is undecided: part of the workbench, or its own command.
- Trim rules based on blocks: player-made blocks, and marker blocks such as lodestone. Revisit once MCA Selector reads Minecraft 26.x chunks' block lists ([trial](evals/mca-selector.md#hands-on-trial)), and only with a self-check that the block filter works for the world.
- Structure copying across editions, and Bedrock-native trimming. See [evals/structure-migration.md](evals/structure-migration.md) and [evals/world-trimming-tools.md](evals/world-trimming-tools.md).
- Offline world editing with Amulet (licensing to verify).
- Paper and plugin support.
- Collections and expanded catalog recommendations.
- Drift detection against running servers.
- Separate deployment releases from instances.
- External pack directories, in addition to the single worlds repository.
- Other people's worlds repositories, read-only: use a friend's structures or worlds, from a path or a git URL, while your own repository stays the primary and the only one written to. Needs a way to name what comes from where, like the pack-source prefixes, and a decision replacing [ADR-0002](decisions/ADR-0002-two-repositories.md), which allows one repository at a time.
- Optional MCP interface.
- Generated catalog index.
- Evaluating `PACKWIZ_URL` as a replacement for the generated server mod list ([Open Decisions and Investigations](#open-decisions-and-investigations)).

### Advanced future

Structure and asset libraries, AI-assisted building, autonomous gameplay, public pack registries, and graphical interfaces.
See [architecture: Advanced Future Capabilities](design/system-architecture.md#advanced-future-capabilities).

### Knowledge and design backlog

Technology evaluations are knowledge-base deliverables. They do not imply a matching implementation.

| Evaluation | Priority |
|---|---|
| Minecraft server implementations | High |
| Mod loaders | High |
| Minecraft Docker containers | High |
| Java and Bedrock crossplay | High |
| Backup and recovery tools | High |
| Performance monitoring and profiling | High |
| World inspection tools | High |
| World mapping tools | Medium |
| Terrain generation and pre-generation | Medium |
| Schematic formats | Medium |
| Client synchronization | Medium |
| Permissions and administration | Medium |
| Server management panels | Medium |
| Proxies and multi-server networking | Medium |
| Resource packs and shaders | Medium |
| Datapacks | Medium |
| World repair and recovery | Medium |
| Mod and plugin development tooling | Medium |
| Minecraft authentication | Medium |
| AI-assisted construction | Future |
| Autonomous gameplay tooling | Future |

Write an additional component design only when implementation needs more detail than the existing documents give:

| Design | When |
|---|---|
| World Management | Before substantial world-management implementation |
| Environment Inventory | When several environments need coordination |
| Backup and Recovery | Before automated destructive production workflows |
| Testing and Compatibility Lab | When basic startup tests become insufficient |
| Tool Integration | When adapters show recurring integration problems |
| Artifact Management | When artifact volume or complexity justifies it |
| Server Operations | Before comprehensive production orchestration |
| Structure and Asset Libraries | When advanced asset management becomes a priority |

---

## Open Decisions and Investigations

| Item | Needed by | Current direction |
|---|---|---|
| Worlds-repository layout, including `worlds/<id>/world.yaml` | M0 | Draft: [ADR-0009](decisions/ADR-0009-worlds-repository-layout.md); confirm before implementation |
| CLI exit codes and output streams | M0 | Draft: [ADR-0010](decisions/ADR-0010-exit-codes.md), [ADR-0011](decisions/ADR-0011-messages-on-stderr.md) |
| Chunker and MCA Selector headless use in a container | M3, M4 | Verify CLI flags against current releases. MCA Selector is a JavaFX application. |
| WorldEdit build resolution per Minecraft version | M5 | Resolve from Modrinth by game version and loader |
| Server mod list source | S2 | Draft: [ADR-0008](decisions/ADR-0008-server-mods-from-packwiz.md); `PACKWIZ_URL` evaluated later |
| itzg datapack detection for generated Modrinth datapack projects | S2 | Verify against a disposable server |
| Pinning the packwiz binary version | S2 | Pin; detect a missing binary and print install guidance |
| Server management names (blueprint, client pack) | S1 | Working names; see the [glossary](glossary.md) |
| The exact shapes: blueprint (with `pack`), `instance.yaml`, revisions, history events, driver step JSON | S1 | Sign off before implementation ([ADR-0016](decisions/ADR-0016-owner-signs-off-data-structures.md)) |

Decided items are recorded in [decisions/](decisions/README.md); this table holds only what is still open.

## Risks

| Risk | Mitigation |
|---|---|
| Chunker discards every mob (villagers, pets, named mobs) | The skill warns before converting and helps the user note mobs to recreate. Evidence compares entity counts before and after. A documented manual je2be procedure exists for worlds whose mobs matter. |
| Opening a world in a newer Minecraft version upgrades it irreversibly | Disposable servers and the workbench run the world's own version. They refuse newer versions. Only copies are opened. |
| Activity data is unreliable after conversion | The MVP uses coordinate-based protection only |
| Wrong chunk math deletes protected areas | Independent post-deletion check of every protected chunk. Unit tests for negative coordinates and region boundaries. |
| Tool CLIs change between releases | Pinned versions in containers. Versions recorded in evidence. |
| A startup test is mistaken for gameplay validation | Evidence reports list untested behavior explicitly. Manual in-game checks are recorded separately. |
| Golden fixtures encode hand-written quirks (S1) | Review differences. The definition wins, and changes are recorded. |
