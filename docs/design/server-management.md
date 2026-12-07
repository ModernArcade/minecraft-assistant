# Server Management — Design in Progress

**Status:** In design. Nothing here is implemented. Where a choice is marked
*leaning*, it is the current direction, not yet confirmed; *decided* means the
owner confirmed it. File shapes are illustrative: each needs the owner's
sign-off before it is implemented ([ADR-0016](../decisions/ADR-0016-owner-signs-off-data-structures.md)).  
**Delivery scope:** [roadmap: Next: server management](../roadmap.md#next-server-management) · **Terms:** [glossary](../glossary.md)

This document records the design of running Minecraft servers with Minecraft
Assistant: what it owns, what it leaves to other tools, and the procedures it
follows. Terms are used as the [glossary](../glossary.md) defines them.

---

## The central idea: Minecraft truth and deployment truth

Running a server involves two kinds of knowledge that never overlap
(*leaning*):

| Minecraft truth: Minecraft Assistant owns it | Deployment truth: an infrastructure tool, or a driver, owns it |
|---|---|
| Minecraft version, mod loader, mods | the hosts, and how the server is started |
| `server.properties` values, mod config, which world | actual memory, CPU, outside ports, networks |
| What the server **expects** and **recommends** (memory, ports) | schedules, backups, secrets |

No value lives on both sides: "4 GB recommended" is advice, "4 GB allocated"
is a decision. Infrastructure tools don't know how much memory a modded
server needs; Minecraft Assistant does, so it says so, and the infrastructure
tool decides. When an infrastructure tool notices a symptom (a server keeps
hitting its memory limit), Minecraft Assistant can diagnose the Minecraft
cause.

Minecraft Assistant knows the safe order of Minecraft-specific steps, which no
generic deployment tool does. For example, rolling back an upgrade always
needs a world snapshot, not just the old configuration: once a newer
Minecraft has opened and saved a world, the older version can't read it.

## Principles

These apply throughout, and to the skills that drive the commands.

- **Clarify intent first.** If a request is ambiguous, the skill restates it
  in full, proper terms and asks "is that what you meant?" before planning.
- **Ask, explain, recommend; let configuration stop the asking.** Newcomers
  are asked each time, told in a line why it matters, and given a
  recommendation that fits the situation. Settings let experienced people
  choose once.
- **Defaults are guesses; make them configurable.** Numbers and behaviors
  chosen now (revisions kept, snapshots kept, test runs, driver choice) are
  best guesses. They are settings, so changing them later costs little.
- **Configuration order:** a command-line flag, then the server instance's
  own configuration, then the general settings file, then the default.
- **Advise, never impose, outside its own lane.** Minecraft Assistant sets
  sensible values when it creates a server package, then accepts whatever the
  infrastructure tool decides, pointing out what looks wrong or not ideal.
- **Free-text descriptions never drive tooling logic.**
- **Never assume who's playing.** "The people you'll play with" or
  "players", unless the person said otherwise.
- **Show plans in plain words, not files.**

## The pieces

```text
blueprint  ──makes──▶  server package  ──deployed on a host──▶  server instance
(Minecraft truth)      (compose.yaml)                           (with a history of revisions)
```

One blueprint has exactly one server instance (*decided*). Tests are
test runs on disposable copies, never second instances. A second lasting
instance is a copy of the blueprint.

### Server blueprint

The Minecraft truth for one server. Illustrative:

```yaml
name: Family Survival
description: A relaxed survival world with a few quality-of-life mods.

minecraft:
  edition: java
  version: "1.21.1"
  mod_loader: { type: fabric, version: "0.16.14" }

mods:
  - { source: modrinth,   project: lithium, version: mc1.21.1-0.15.0, side: server }
  - { source: curseforge, project: 238222, file: 5678901, side: both }
  - { source: url,   url: https://example.com/mod.jar, sha256: "…", side: both }
  - { source: local, file: mods/our-mod.jar, sha256: "…", side: both }

settings:
  difficulty: normal
  view-distance: 10

world: family-survival            # a world profile

expects:
  memory: 3G                       # worked out by Minecraft Assistant; the person has the final say
  ports:
    - { port: 25565, protocol: tcp, label: game }
recommends:                        # optional
  memory: 4G
```

- **Mods say where they came from** (*decided*): Modrinth (project and
  version), CurseForge (project and file id), a URL with its checksum, or a
  local file beside the blueprint with its checksum.
- **`expects` and `recommends`** (*decided*): `expects` is what the server
  counts on; `recommends` is optional. Neither is an order: the
  infrastructure tool takes them into account.
- **Memory** is worked out by Minecraft Assistant; the person has the final
  say (*decided*).
- **Never in a blueprint:** hosts, outside ports, actual memory allocated,
  schedules, backups, secrets, which driver. The Java version is not stored
  either: it follows from the Minecraft version.
- **Open, to settle by prototyping:** mods inline, or a packwiz pack beside
  the blueprint (packwiz already records all four sources with checksums, and
  powers auto-updating clients); whether settings distinguish *managed*
  (enforced) from *initial* (applied once at creation); whether settings are
  copied straight into `server.properties` or curated.
- Some settings live in the world, not the server: game rules and the
  in-game difficulty are world truth.

### Server package: create, hand over, stay in lane (*leaning*)

Minecraft Assistant creates a complete, runnable Compose file from the
blueprint. From then on, the infrastructure tool owns it and is assumed to
know best. When Minecraft Assistant updates it, it changes only its own lane,
editing in place and leaving everything else, including comments and layout,
as it found it.

| Minecraft Assistant's lane | The infrastructure tool's lane |
|---|---|
| Minecraft settings in `environment`: server type, Minecraft version, mod loader build, mod list, `server.properties` values | outside ports |
| the config mount | networks, labels, restart policy, secrets |
| its `x-minecraft-assistant` block | memory and CPU |
| the image, only when the Java version must change | where the world lives on the host |

```yaml
services:
  minecraft:
    image: itzg/minecraft-server:2026.11.1-java21
    environment:
      EULA: "TRUE"
      TYPE: FABRIC
      VERSION: "1.21.1"
      FABRIC_LOADER_VERSION: "0.16.14"
      MODRINTH_PROJECTS: "lithium:mc1.21.1-0.15.0"
      DIFFICULTY: normal
      MEMORY: 3G
    volumes:
      - ./config:/config:ro
      - ./world:/data/world
    ports:
      - "25565:25565"
    restart: unless-stopped
    stop_grace_period: 90s
x-minecraft-assistant:
  expects: { memory: 3G }
  recommends: { memory: 4G }
```

- **No new language.** Compose is an open specification; it already has
  words for volumes, environment, ports, health checks and stop grace. Only
  what Compose can't say goes in the `x-minecraft-assistant` extension block,
  which Compose reserves for tools and ignores.
- **The image** changes only when an upgrade needs a different Java version
  (*decided*). Minecraft Assistant may point out that a newer image release
  exists and let the person decide.
- **Memory** is set at creation from `expects` and `recommends`. If the
  infrastructure tool sets something else, Minecraft Assistant accepts it and
  only advises: "this server expects at least 3G but has 2G; it may crash".
- **Infrastructure tools that regenerate the whole file** from their own
  templates would erase Minecraft Assistant's lane. They need to take the
  Minecraft settings from Minecraft Assistant instead of keeping a copy.
- Considered and set aside: Minecraft Assistant inventing its own container
  description (a second language to maintain), and a separate override file
  layered on top by the infrastructure tool (two files, and Compose adds lists
  together unless told otherwise).

### Drift

Hand edits to Minecraft Assistant's lane since the current revision, such as
a mod added to the list by hand. Changes in the infrastructure tool's lane are
never drift.

- Found during a request ("add a mod"), the skill asks whether to resolve it
  first or carry it along, recommending: resolve first when the drift touches
  what the request changes, when it's risky (the Java version or mod loader
  changed by hand), or when it's unclear; carry it along when it's unrelated
  and harmless.
- A hand edit that's kept is adopted as a new revision, so history always
  matches what's running (*decided*).
- Drift is checked again just before applying a change.
- Mods rewrite their own config files while running. Those runtime changes
  are not drift; only the files the blueprint supplies are compared.
- The manual driver can't read the deployed file, so it asks the person, or
  has them paste it.

### Revisions and history (*decided*)

The blueprint only ever says what's wanted. Each deploy freezes a revision,
the way Helm keeps revisions of a release; the pending change is the
difference between the blueprint and the current revision.

```text
servers/family-survival/
├── blueprint.yaml
├── config/
├── instance.yaml         # where and how it runs: driver, test run choices, driver settings
├── history.jsonl         # one timeline: deploys, rollbacks, test runs, adopted hand edits
└── revisions/
    └── 20261206T140944Z/
        ├── revision.yaml # previous, driver, snapshot, lock, summary, test run, made by
        └── contents/     # the blueprint and config this revision was made of
            ├── blueprint.yaml
            └── config/
```

- **Revision ids are UTC timestamps**, like world snapshots: unique without
  coordination, sortable, and free of merge conflicts.
- **A revision never changes.** Its status (deploying, deployed, superseded,
  failed) is an event in the history; the current revision is the latest one
  the history records as deployed. A rollback writes a new revision.
- **`contents/`**, not "deployed": a failed deploy still has a revision.
- **Not stored:** the Compose file (regenerated from the blueprint and the
  lock; the revision records which Minecraft Assistant version made it),
  world files (the snapshot holds them), and mod jars that can be downloaded
  again by version and checksum. Local mod jars are kept beside the
  blueprint.
- **Retention:** revisions kept, default 10; world snapshots kept separately,
  default the last 3. Both are settings. A revision whose snapshot has
  expired still records what changed and can restore configuration that
  doesn't affect the world (settings, memory, a client-only mod), but can't
  undo a world change.
- **The change summary** is free text, for display only.

Illustrative contents:

```yaml
# revision.yaml
previous: 20261201T201004Z
summary: add Create 6.0.4
made_by: minecraft-assistant 0.2.0
driver: localhost
snapshot: { driver: localhost, id: family-survival-20261206T140801Z.tar.gz }
lock:
  image: itzg/minecraft-server@sha256:…
  minecraft: "1.21.1"
  mod_loader: { type: fabric, version: "0.16.14" }
  mods:
    - { project: lithium, version: mc1.21.1-0.15.0, sha512: "…" }
    - { project: create-fabric, version: 6.0.4, sha512: "…" }
test_run:
  at: 20261206T140102Z
  result: passed
  checks: { loaded: true, mods_present: true, named_mobs_lost: 0, items_lost: 0 }
```

```json
{"at":"20261206T140102Z","event":"test_run","result":"passed","for":"add Create 6.0.4"}
{"at":"20261206T140944Z","event":"deployed","revision":"20261206T140944Z","summary":"add Create 6.0.4"}
{"at":"20261206T140944Z","event":"superseded","revision":"20261201T201004Z"}
{"at":"20261206T153010Z","event":"test_run","result":"failed","for":"add a world-generation mod","reason":"mod failed to load"}
```

```yaml
# instance.yaml
driver: localhost
test_run_on: localhost
test_run: ask
driver_settings: {}        # read only by the driver
```

**File formats** (*decided*): files people edit are YAML (blueprint,
instance, world profile); files only the tool writes but people read may be
YAML (revisions); append-only logs are JSONL (the history, which survives a
crash mid-write); machine reports and command output are JSON.

## Drivers

Minecraft Assistant decides what happens and in what order; a driver carries
out each step on one kind of setup (*leaning*):

- stop and start the server;
- take and restore a world snapshot;
- deploy a server package;
- send a console command (for example, to pause saving);
- read status and logs;
- hand over a copy of the world;
- publish the client pack, and notify players.

**The first three drivers:**

- **manual**, always available: walks the person through each step and
  waits for them to say it's done;
- **localhost**, Docker on this computer: handles what it reasonably can,
  proves each step worked, repairs what it can, and hands any step it can't
  do to the person with an explanation (*decided*);
- **infrastructure tool drivers**, written by those tools.

**External drivers** (*decided*): drivers can live outside Minecraft
Assistant, as separate programs speaking a small documented protocol, the
way Terraform has providers and git has credential helpers. Minecraft
Assistant defines and documents the protocol, ships the localhost driver as
its reference driver, and provides a test suite every driver must pass. A
driver for a private setup can then live privately, and nothing about that
setup enters this project.

**Choosing a driver** (*decided*): in the MVP, Minecraft Assistant asks which
driver to use, with a flag on the command line; later this becomes
configurable, and the skill offers to save the choice.

**Pitfalls the design must handle:**

1. Failing halfway: procedures are resumable, and every driver step is safe to
   repeat.
2. Rollback needs configuration and data together: a revision carries both
   (its contents and its snapshot).
3. Two conductors: a scheduler that stops servers can collide with a change
   in progress, so a driver can mark a server busy, which only works if the
   infrastructure tool honors it.
4. Uneven drivers: not every setup can snapshot instantly; drivers offer
   fallbacks, or say honestly they can't.
5. Reaching the data: when the world is on another machine, the driver hands
   over a copy.
6. Seeing what happened: drivers provide logs, not just "it's running".
7. Power: restore and console commands need confirmation.
8. Consistency: the driver test suite.

## Procedures

### Situation check

Before any plan: which server instance, which driver, where it runs and
whether it can be reached now, whether it's running and anyone is playing,
how risky the change is, and what the user may do. A baseline, not an
exhaustive survey. Drift is one line of it.

### Test run

Trying a change on a disposable copy of the world before touching the real
server instance. The copy runs the changed server package, the results are
checked (it loads, the right mods loaded, nothing was lost), and the copy is
thrown away. Also called a rehearsal; not "staging", which means a lasting
environment.

- Asked each time by default, with a recommendation that fits: valuable on a
  lived-in world, pointless on a brand-new one. Setting
  `test_run: ask | always | never`, default `ask` (*decided*).
- **Where it runs** (open, leaning a setting such as
  `test_run_on: localhost | host`): on this computer (simple, but the world
  may have to be copied off the host), or on the host beside the real server
  (a filesystem clone can be instant). If the driver can't hand over a copy,
  the manual driver asks the person for one.
- Test runs have a history, passed and failed (*decided*).

### Upgrading Minecraft

1. Plan: the mod loader and every mod for the target version; a mod with no
   version for it blocks the plan (wait, drop, or replace).
2. Test run.
3. Mark the server busy.
4. Pause saving (`save-off`, `save-all flush`) and take a world snapshot.
5. Stop.
6. Write the revision.
7. Update the server package.
8. Start and watch the log: ready, the same world (not a new one), the
   expected mods loaded, no errors.
9. Unmark busy; record the deploy in the history.

Rolling back restores the earlier revision's configuration and the world
snapshot together, then checks again.

### Adding a mod

1. Clarify intent, then the situation check.
2. Plan: the mod and its required dependencies, each one's side (server,
   client, both), known conflicts, exact versions.
3. Change the blueprint; make the new server package and client pack, not yet
   live.
4. Test run (asked); pause saving and snapshot.
5. If players are online, the user chooses: warn players and count down, wait
   until nobody's online, schedule for later, or proceed now without notice.
6. Stop, update the server package, start, watch the log.
7. Publish the client pack and notify players, timed with the restart: the
   server refuses players whose mods don't match.
8. Record the revision as deployed.

Things to say plainly: a mod can be removed cleanly only until people use it;
after that, removing it deletes everything built with it, and undoing means
restoring the snapshot and losing play since. A client-only mod changes only
the client pack: no snapshot, restart or test run. World-generation mods only
affect new chunks.

### First-time setup on one computer

1. Explain the two editions before asking anything, then ask which one, then
   which devices. Only Java Edition has mods; it runs on computers and is easy
   to host yourself. Bedrock runs on almost everything else and is most simply
   hosted with Minecraft Realms. Java is recommended when all else is equal.
   Bedrock servers are out of scope for now.
2. Situation check on this computer: Docker running, memory and disk, the game
   port free, players on the same home network.
3. Set up the basics once: a worlds repository, EULA acceptance, where
   snapshots go.
4. Plan in plain words; confirm; write the blueprint and `instance.yaml`.
5. Test run: asked, with a recommendation to skip it for a new world.
6. Deploy, check the mods loaded, write the first revision.
7. Give players the client side (below), and the computer's address on the
   home network.

On one computer, everything lives in the data folder
(`~/.local/share/minecraft-assistant/`) by default; it's out of sight on
purpose, and the skill shows people where their world is when they need it.

### With an infrastructure tool

The same procedures, with the infrastructure tool's driver doing each step
its own way: it knows schedules and resource budgets, can clone the world for
a test run on the host, applies the server package through its own process,
and publishes and notifies through its own channels. The infrastructure tool's
backups are its own job; Minecraft Assistant takes its own named snapshot
before a risky change.

## Snapshots and backups (*decided*)

| | World snapshot | World backup |
|---|---|---|
| What it is | a point-in-time copy on the same machine or storage | a copy kept somewhere else |
| Protects against | mistakes: a bad upgrade, a broken mod | losing the machine: a dead disk, fire, ransomware |
| Whose job | Minecraft Assistant's: the rollback point | the infrastructure tool's |

A snapshot is never called a backup; after taking one, the skill says what it
protects against. Minecraft Assistant pauses saving itself around its own
snapshots. Infrastructure backups that want the same can use a Minecraft-aware
backup tool such as `itzg/mc-backup`, which pauses saving around each backup.

## The client side (*decided*)

Players need the same mods as the server, made from the same mod list so the
two can't drift apart. Minecraft Assistant produces a file people share
however they like; it assumes no channel.

| Form | Players do | Updates |
|---|---|---|
| `.mrpack` (the default) | double-click, or import into Prism, Modrinth App, ATLauncher | a new version is a new file |
| Prism instance `.zip` | import into Prism | only if set to auto-update |
| Auto-updating Prism instance | import once; it fetches the mod list from a web address on each start | automatic, but the pack must be hosted |

The auto-updating instance is preferred whenever hosting is available and the
person has said they're willing and able to host it. All three are offered.

## Open questions

- Names: "server blueprint" is a working name.
- Where test runs happen, and its setting.
- Mods inline or in a packwiz pack; managed vs initial settings; settings
  copied straight or curated.
- Whether a stopped server instance is still a server instance.
- The driver protocol itself: the exact steps, what each returns, how a driver
  is found and configured.
- [ADR-0003](../decisions/ADR-0003-consumer-independence.md) as written says
  Minecraft Assistant never refers to any particular deployment system. The
  external-driver design keeps that true for its own code; whether the
  decision should be narrowed or restated is open.
