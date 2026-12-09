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
- **Unset means ask.** A choice that matters is never made silently: if no
  setting covers it, the skill asks. If a default is ever used instead, it
  says so as it happens, so the person knows they can change it.
- **When something is off, make it clear,** wherever fits the situation: the
  command's output, the agent saying it, or the history.
- **One change at a time** is recommended, not enforced: a move and an
  upgrade together make failures hard to pin down.
- **Advise, never impose, outside its own lane.** Minecraft Assistant sets
  sensible values when it creates a server package, then accepts whatever the
  infrastructure tool decides, pointing out what looks wrong or not ideal.
- **Free-text descriptions never drive tooling logic.**
- **Never assume who's playing.** "The people you'll play with" or
  "players", unless the person said otherwise.
- **Show plans in plain words, not files.**

## Requirements

The requirements this design is checked against. Numbers are labels, not
positions.

**Source of truth**
- R1. One source of truth for a server's Minecraft side: the blueprint. The
  deployment side belongs to the infrastructure tool.
- R2. Every value lives in one place; two at most, and only if the source of
  truth isn't the Compose file itself.
- R3. Docker is the default way to run a server.
- R4. Other ways (Kubernetes, control panels, other tools) may be supported
  later through drivers, without changing the source of truth. A driver for a
  setup without Compose translates the server package, or falls back to
  manual.

**Staying in sync**
- R5. Notice when the source of truth and the running setup disagree in
  Minecraft Assistant's own lane.
- R6. When they disagree, ask which way to apply the changes (keep them,
  adopted as a revision, or overwrite) and recover without making a mess.
- R7. Keeping things in sync must not become a chore that people skip.
- R7a. Things never fall out of sync except through other tools or hand edits.

**End to end, but light**
- R8. It feels end to end: say what you want (a mod, an upgrade), and the
  server gets changed, snapshotted, deployed and checked.
- R9. Minecraft Assistant stays light: it doesn't become a deployment system.
- R10. It reaches for other tools to deploy, back up and run things, states
  its assumptions and defaults, and asks before proceeding.
- R11. It works for many kinds of people and setups, not tied to any one
  infrastructure tool.
- R12. The project never learns any particular infrastructure
  ([ADR-0003](../decisions/ADR-0003-consumer-independence.md)). It knows a
  setup only through what a driver reports, and passes driver settings
  through unread.

**Mods**
- R13. First: vanilla, Fabric and NeoForge, with mods from Modrinth.
- R14. Soon after: CurseForge, for mods only available there; URLs and local
  files too.
- R15. Paper: not yet; worth exploring later.

**Safety, players and trust**
- R16. Logs aren't always safe to throw away. Removing a deployment keeps its
  logs unless explicitly deleted.
- R17. A server says which ports it needs; how they reach the network is
  decided elsewhere. Port labels are optional.
- R18. Never lose a world: a snapshot before any change touching the world;
  destructive steps confirmed; the final snapshot kept when retiring.
- R19. When something is off, make it clear: in the command's output, by the
  agent, or in the history, whichever fits.
- R20. Newcomers are asked, experts configure: asking is the default, saved
  choices stop it, defaults are configurable.
- R21. The players' side is kept in step: the client pack comes from the same
  mod list.
- R22. Bedrock servers are out of scope for now.
- R23. Never restart under people's feet: if anyone's online, the person
  chooses (warn and count down, wait until nobody's on, schedule, go ahead).
- R24. Players can always join after a change: the client pack is published
  in time with the restart; players are told when the address changes.
- R25. Every change has a way back while its snapshot is kept: configuration
  and world restored together.
- R26. Never left half-done: an interrupted change can be resumed or rolled
  back, and it says which state it's in.
- R27. Copies of worlds are verified by checksums; the old copy is kept until
  the person confirms a move.
- R28. Changes can be tried on a disposable copy first (a test run), offered
  whenever it's worth it.
- R29. Say what protection actually exists: a snapshot is never called a
  backup.
- R30. Everything is recorded: deploys, rollbacks, test runs, adopted hand
  edits and failures, in one history.
- R31. No secrets in Minecraft Assistant's files or results; it runs only
  drivers the person installed or named.
- R42. Least privilege lives where it can be enforced: the infrastructure,
  not Minecraft Assistant. A driver acts with the person's existing access and
  never grants more; the skill recommends the narrowest identity the setup
  offers.
- R32. It changes only its own lane of the server package; elsewhere it
  advises, and the infrastructure tool's rules win when they refuse.
- R33. It works even when a driver can do very little: missing steps fall
  back to the person, said aloud.
- R34. Do only what the change needs: a client-only mod changes only the
  client pack; the image changes only when Java must.
- R35. One change at a time: recommended, not enforced.
- R36. Clarify intent before planning: restate the request and confirm.
- R37. Everything that can be derived is generated from one source, never
  copied by hand: the server's mod list, the client files, the server list.
- R38. Test runs check what a boot doesn't: a brand-new chunk generates
  cleanly, and a dependency and conflict scan of the actual mod jars gives a
  real pass or fail.
- R39. The auto-updating client's risk is said plainly (if the pack host is
  down, players may not be able to start), and a fallback is considered.
  (Superseded 2026-12-09 by the instance carrying the pack when there's no
  hosting; see [the client side](#the-client-side-decided).)
- R40. Tools are pinned, packwiz included, so results are the same on every
  machine.
- R41. Servers can be built from a published modpack (Modrinth or
  CurseForge), referenced by project and version. The pack's author owns its
  mod list; Minecraft Assistant owns the rest of the blueprint, as for any
  server.

## The pieces

```text
blueprint  ──makes──▶  server package  ──deployed on a host──▶  server instance
(Minecraft truth)      (compose.yaml)                           (with a history of revisions)
```

One blueprint has exactly one server instance (*decided*). Tests are
test runs on disposable copies, never second instances. A second lasting
instance is a copy of the blueprint.

### Server blueprint

The Minecraft truth for one server, in `servers/<id>/blueprint.yaml`. The
layout was signed off on 2026-12-07
([ADR-0016](../decisions/ADR-0016-owner-signs-off-data-structures.md)).

```yaml
schema_version: 1
id: family-survival
name: Family Survival
description: A relaxed survival world with a few quality-of-life mods.

minecraft:
  edition: java
  version: "1.21.1"
  mod_loader:
    type: fabric
    version: "0.16.14"

pack: pack/

settings:
  difficulty: normal
  view-distance: 10
  max-players: 8
  motd: Welcome back!

world: family-survival

expects:
  memory: 3G
  ports:
    - port: 25565
      protocol: tcp
      label: game
recommends:
  memory: 4G
```

| Field | Required | Meaning |
|---|---|---|
| `schema_version` | yes | the file format's version, `1` for now |
| `id` | yes | the server's identity: lowercase words joined by hyphens, unique in the worlds repository; it survives a folder rename, and a folder that doesn't match gets a note |
| `name` | no | a display name for people; never drives logic |
| `description` | no | free text; never drives logic |
| `minecraft.edition` | yes | `java`, for now |
| `minecraft.version` | yes | the exact Minecraft version, quoted; also the source of the pack's versions |
| `minecraft.mod_loader` | modded only | `type` (`fabric` or `neoforge`) and the exact `version`; left out for vanilla |
| `pack` | modded only | the folder holding the packwiz pack, relative to the blueprint; almost always `pack/`; left out for vanilla |
| `settings` | no | `server.properties` values by their own names |
| `world` | yes | the id of the world profile it plays |
| `expects.memory` | yes | memory the server counts on, such as `3G` or `1536M` |
| `expects.ports` | yes | each port: `port` (1–65535), `protocol` (`tcp` or `udp`), optional `label` |
| `recommends` | no | optional suggestions, the same fields as `expects` |

Beside it: `config/`, for mod config files, and the pack folder.

**Rules:**

- Unknown fields get a warning.
- **A setting that leaves the blueprint goes back to Minecraft's default**
  (signed off 2026-12-08). The server image writes only the settings it's
  given, so a setting simply left out keeps its old value. When a deploy or a
  rollback removes one, the package sends it once more at its default, from
  `data/server-properties-defaults.yaml` (taken from a fresh vanilla 1.21.1
  server). That isn't necessarily what it was before the blueprint set it,
  and the plan says so; a setting whose default isn't known is left as it is
  on the server, and the plan says that too. A setting at its default is
  never reported as a hand edit.
- Six settings are refused, with a message saying where each belongs:
  `server-port`, `query.port` and `rcon.port` (ports go in `expects.ports`;
  exposing them is the infrastructure tool's lane), `rcon.password` and
  `enable-rcon` (console access is the driver's job, and passwords never go
  in these files), and `level-name` (the world is chosen by `world`). The
  list doesn't change between Minecraft releases.
- Other settings pass through. Once the server has started, or after a test
  run, each key is compared with the `server.properties` the server wrote,
  its own complete list, and one it didn't recognise gets a warning with the
  closest match ("did you mean `view-distance`?").
- `pack` must hold a `pack.toml`; `world` must name a world profile;
  `mod_loader` and `pack` come together.

- **The mod list is a packwiz pack** (*decided*) beside the blueprint, in
  `pack/`. The blueprint is still the source of truth: the source of truth is
  the server's folder, and the pack is the format of its mod list, as
  Compose is the format of the server package. packwiz already records each
  mod's source (Modrinth, CurseForge, a URL), exact file, hash and side, and
  other tools read it: the auto-updating client, `.mrpack` export, and the
  server image. Server-only mods are in the pack as `side = "server"`.
- **The blueprint holds the Minecraft version and mod loader** (*decided*),
  for every kind of server: vanilla, modded, built from a published modpack,
  and Bedrock later. The pack's `pack.toml` `[versions]` is generated from
  the blueprint before every packwiz command and build, and never edited by
  hand; a change made there with packwiz directly is drift. Upgrading
  Minecraft changes the blueprint, then packwiz's own migration moves the
  mods along.
- **The server's mod list is generated at deploy** (*decided*, from a
  prototype): Minecraft Assistant reads the pack and writes the exact,
  pinned list into the server package. The server never fetches the pack
  itself (the image's `PACKWIZ_URL`): that would make editing the pack a
  deploy, applied on the next restart with no snapshot, test run or
  revision, and would need a pack host up at every start. The pack is still
  served to players.
- **Sides are decided deliberately:** Modrinth's side data isn't reliable (a
  server-only tool can arrive marked for both), so each mod's side is checked
  when it's added.
- **Nothing derivable is copied by hand** (*decided*): the server's mod list,
  the client files and the server list are generated from the pack and the
  blueprint, never kept alongside them.
- **`expects` and `recommends`** (*decided*): `expects` is what the server
  counts on; `recommends` is optional. Neither is an order: the
  infrastructure tool takes them into account.
- **Memory** is worked out by Minecraft Assistant; the person has the final
  say (*decided*).
- **Never in a blueprint:** hosts, outside ports, actual memory allocated,
  schedules, backups, secrets, which driver. The Java version is not stored
  either: it follows from the Minecraft version.
- **Settings are copied straight** (*decided*): keys are `server.properties`
  names, passed through unchanged. A curated list would have to be maintained
  every Minecraft release
  ([ADR-0017](../decisions/ADR-0017-lean-on-tools-not-readers.md)); the
  assistant can still check values it knows matter.
- **Every setting is managed, for now** (*decided*): the blueprint wins on
  every deploy. A hand edit is drift, so it's noticed and the person is asked
  whether to keep it. Settings applied only once at creation may come later
  if real use shows a need.
- **Open, to settle by prototyping:** mods listed in the blueprint, or a
  packwiz pack beside it (packwiz already records all four sources with
  checksums, and powers auto-updating clients).
- Some settings live in the world, not the server: game rules and the
  in-game difficulty are world truth.

### Server package: create, hand over, stay in lane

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
| the image, only when the Java version must change | where `/data` lives on the host |

The server package the localhost driver creates (layout signed off on
2026-12-07), in `~/.local/share/minecraft-assistant/servers/<id>/` beside a
`config/` folder copied from the blueprint on each deploy and a `data/`
folder for the server's `/data`. The world stays where its world profile
says and is mounted, never copied, so the profile always points at the live
world.

```yaml
name: minecraft-family-survival
services:
  minecraft:
    image: itzg/minecraft-server:2026.11.1-java21
    environment:
      EULA: "TRUE"
      TYPE: FABRIC
      VERSION: "1.21.1"
      FABRIC_LOADER_VERSION: "0.16.14"
      MODRINTH_PROJECTS: |-
        P7dR8mSH:xAFIszFy
        fALzjamp:RVFHfo1D
      MODRINTH_DOWNLOAD_DEPENDENCIES: none
      REMOVE_OLD_MODS: "TRUE"
      CUSTOM_SERVER_PROPERTIES: |-
        difficulty=normal
        view-distance=10
      MEMORY: 4G
    volumes:
      - ./config:/config:ro
      - ./data:/data
      - /Users/you/minecraft-storage/family-survival:/data/world
    ports:
      - "25565:25565"
    restart: unless-stopped
    stop_grace_period: 90s
    x-minecraft-assistant:
      server: family-survival
      revision: 20261206T140801Z
      expects: { memory: 3G, persistent: [/data] }
      recommends: { memory: 4G }
```

| Part | Lane | Meaning |
|---|---|---|
| `name` | localhost driver | the Compose project, `minecraft-<id>` |
| `image` | Minecraft Assistant, only when Java must change | the pinned server image, with the Java this Minecraft version needs |
| `EULA` | Minecraft Assistant | written only when the person has accepted (`minecraft_eula`) |
| `TYPE`, `VERSION`, `FABRIC_LOADER_VERSION` or `NEOFORGE_VERSION` | Minecraft Assistant | from the blueprint |
| `MODRINTH_PROJECTS`, `MODS` | Minecraft Assistant | generated from the pack: every mod that isn't client-only, pinned as `project:version` one per line, and `MODS` for mods downloaded by URL |
| `MODRINTH_DOWNLOAD_DEPENDENCIES` | Minecraft Assistant | `none`: the pack already lists every dependency |
| `REMOVE_OLD_MODS` | Minecraft Assistant | a removed mod really leaves the server |
| `CUSTOM_SERVER_PROPERTIES` | Minecraft Assistant | the blueprint's `settings`, one `key=value` per line, passed through unchanged and rewritten on every start |
| `MEMORY` | infrastructure, set once | from `recommends`, else `expects`; afterwards only advised on |
| `volumes` | config: Minecraft Assistant; data and world: the driver | as above |
| `ports` | infrastructure | from `expects.ports`, the same port on this computer |
| `restart`, `stop_grace_period` | infrastructure | defaults at creation: restart unless stopped, 90 seconds to save on shutdown |
| `x-minecraft-assistant` | Minecraft Assistant | `server`, the `revision` this package came from (so the running server's own file says what was deployed), `expects` with `persistent: [/data]`, and `recommends` |

On Linux the driver also sets `UID` and `GID` to the person's user, so the
files in `data/` and the world stay theirs.

- **Which service is Minecraft Assistant's** (*decided*): the one carrying
  the `x-minecraft-assistant` block, whatever it's called. The block sits
  inside the service, so a file with several services, or a renamed service,
  is never a problem.
- **All of `/data` must persist** (*decided*), not just the world: the server
  also keeps operators, the allowlist, bans and logs there. Where it lives is
  the infrastructure tool's lane, so the block says it's expected, and
  Minecraft Assistant warns if it isn't.
- **Built on `itzg/minecraft-server`** (*decided*): the lane's environment
  variables belong to that image, an established tool
  ([ADR-0017](../decisions/ADR-0017-lean-on-tools-not-readers.md)). If another
  image is in use, Minecraft Assistant says so and advises, rather than
  guessing.
- **The EULA** is written as accepted only when the person has accepted it
  (the `minecraft_eula` setting); otherwise they're asked first.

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

Hand edits to Minecraft Assistant's lane since the package was last written
(by the current revision, or by a later deploy that failed), such as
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
├── pack/                 # the mod list: a packwiz pack
├── config/
├── instance.yaml         # where and how it runs: driver, test run choices, driver settings
├── history.jsonl         # one timeline: deploys, rollbacks, test runs, adopted hand edits
└── revisions/
    └── 20261206T140944Z/
        ├── revision.yaml # previous, driver, snapshot, lock, description, assistant version
        └── contents/     # the blueprint, pack and config this revision was made of
            ├── blueprint.yaml
            ├── pack/
            └── config/
```

- **Revision ids are UTC timestamps**, like world snapshots: unique without
  coordination, sortable, and free of merge conflicts.
- **A revision never changes.** Its status (deploying, deployed, failed) is
  an event in the history; the current revision is the latest one the
  history records as deployed, and every earlier deployed one is superseded
  (worked out, never stored). A rollback writes a new revision.
- **`contents/`**, not "deployed": a failed deploy still has a revision.
- **Not stored:** the Compose file (regenerated from the blueprint and the
  lock; the revision records which Minecraft Assistant version made it),
  world files (the snapshot holds them), and mod jars that can be downloaded
  again by version and checksum. Mod files that aren't published anywhere are
  kept in the pack.
- **Retention:** revisions kept, default 10; world snapshots kept separately,
  default the last 3. Both are settings, for the whole machine for now. A revision whose snapshot has
  expired still records what changed and can restore configuration that
  doesn't affect the world (settings, memory, a client-only mod), but can't
  undo a world change.
- **`description` always describes its own file's subject:** the server in a
  blueprint, the change in a revision. Free text, for people; never drives
  logic.
- **Kept snapshots** (*decided*): a world snapshot can be marked kept, and
  retention skips it. The final snapshot taken when retiring a server is kept
  automatically.
- **History events** (*decided*): deploying, step, deployed and failed (signed
  off, below); later slices add test run, hand edit adopted,
  moved, paused, archived and deleted, each signed off when its slice needs
  it.
- **Safe to write** (*decided*): each event is one complete line, flushed to
  disk before the step it describes starts; an unfinished last line is
  ignored, with a warning. In a git worlds repository, `history.jsonl` is
  marked `merge=union` in `.gitattributes`, so lines added on two machines
  merge instead of conflicting; their timestamps keep the order.

Illustrative contents:

```yaml
# revision.yaml (layout signed off 2026-12-07)
schema_version: 1
server: family-survival
previous: 20261201T201004Z
description: Add Create 6.0.4
assistant_version: 0.3.0
driver: localhost
snapshot:
  driver: localhost
  id: family-survival-20261206T140801Z
lock:
  image: itzg/minecraft-server:2026.11.1-java21
  image_digest: sha256:4f1c…
```

| Field | Required | Meaning |
|---|---|---|
| `schema_version` | yes | the file format's version, `1` for now |
| `server` | yes | the server's `id` at the time of the deploy |
| `previous` | no | the revision this one replaced; left out for the first deploy |
| `contents_from` | no | the revision whose blueprint, pack and config this one copies, as a rollback does; left out when the contents are new (signed off 2026-12-08) |
| `description` | yes | the change, for people; short, like a commit's subject line; never drives logic |
| `assistant_version` | yes | the Minecraft Assistant version that made it, since the Compose file is regenerated rather than stored |
| `driver` | yes | the driver that deployed it; it changes when a server moves |
| `snapshot` | unless skipped | the world snapshot taken just before: the `driver` that holds it, and its `id` |
| `snapshot_skipped` | when no snapshot | why there's none: `client_only` (only the client pack changed) or `new_world` (nothing to protect yet), so a missing snapshot never looks like a mistake |
| `test_run` | no | the id of a passing test run of exactly these contents (matched by fingerprint); left out when there's none (signed off 2026-12-08) |
| `world_from` | no | the copy of the world this revision put in place of the current one, as `{driver, id}`, such as the snapshot a rollback restored; left out when the world carried on as it was (signed off 2026-12-08) |
| `lock` | yes | what the revision pins beyond its contents: the image and its digest, and anything else resolved at deploy time |

The revision's id is its folder name; only the tool creates revision
folders. Mod versions and checksums are pinned in the pack, and the
Minecraft version and mod loader in the blueprint, both frozen in
`contents/`, so the lock doesn't repeat them. A passing test run of exactly
these contents is linked by `test_run`; its record stays in `test-runs/`.

```json
{"at":"2026-12-06T14:08:01Z","event":"deploying","revision":"20261206T140801Z","description":"Add Create 6.0.4","changes":[{"kind":"mod","action":"add","key":"create","version":"6.0.4","side":"both"}]}
{"at":"2026-12-06T14:08:01Z","event":"step","revision":"20261206T140801Z","step":"snapshot"}
{"at":"2026-12-06T14:08:30Z","event":"step","revision":"20261206T140801Z","step":"stop"}
{"at":"2026-12-06T14:08:41Z","event":"step","revision":"20261206T140801Z","step":"deploy_package"}
{"at":"2026-12-06T14:08:43Z","event":"step","revision":"20261206T140801Z","step":"start"}
{"at":"2026-12-06T14:09:40Z","event":"step","revision":"20261206T140801Z","step":"check"}
{"at":"2026-12-06T14:09:44Z","event":"deployed","revision":"20261206T140801Z"}
{"at":"2026-12-07T09:12:05Z","event":"failed","revision":"20261207T091130Z","step":"start","kind":"failed","message":"server exited: mod 'create' needs Fabric API 0.92 or newer"}
```

History events, layout signed off 2026-12-07:

| Field | In | Meaning |
|---|---|---|
| `at` | every event | when it was written, UTC, as `2026-12-06T14:09:44Z` (revision ids keep the compact form) |
| `event` | every event | `deploying`, `step`, `waiting`, `deployed`, `failed` or `test_run` |
| `revision` | every event | the revision it's about |
| `description` | `deploying` | the revision's description, so the history reads on its own |
| `contents_from` | `deploying` | as in `revision.yaml`; only when the revision copies another's contents |
| `changes` | `deploying` | what this revision changed from the one before, as data: the same entries `plan` lists (signed off 2026-12-09); empty when nothing changed. Kept with the history, which is never pruned, unlike revisions |
| `world_from` | `deploying` | the revision whose snapshot a rollback put the world back from; only when it did |
| `test_run`, `result` | `test_run` | the test run's id and `passed` or `failed`; the event's `revision` is the deployed revision the tested changes sit on (`null` before the first deploy) (signed off 2026-12-08) |
| `step` | `step`, `waiting`, `failed` | the step about to start, or the one that failed: `snapshot`, `stop`, `restore_world` (a rollback putting the world back), `deploy_package`, `start`, `check` |
| `kind` | `failed` | the driver's outcome kind, or `players_online` when people joined while the snapshot was taken, so the deploy stopped before stopping the server |
| `message` | `failed` | what went wrong, for people; never drives logic |

A `waiting` event (signed off 2026-12-08) follows the `step` it's about when the
person has to do that step by hand; `--resume` then carries on from the step
after it. A revision whose last line is a `step`, with no `deployed` or `failed`
after it, was interrupted at that step; every step is safe to repeat, so it
resumes there. A reader skips unknown events and fields with a warning,
never failing: a newer Minecraft Assistant may write kinds an older one
doesn't know. Who made a change isn't recorded yet.

```yaml
# instance.yaml (layout signed off 2026-12-07)
schema_version: 1
driver: localhost
driver_settings:
  machine: a1b2c3d4e5f6
test_run_mode: ask
test_run_location: localhost
```

| Field | Required | Meaning |
|---|---|---|
| `schema_version` | yes | the file format's version, `1` for now |
| `driver` | yes | the driver that runs this server: `localhost`, `manual`, or an external driver's name; if the file doesn't exist yet, the skill asks, then writes it |
| `driver_settings` | no | settings only the driver reads, passed through unread; each driver documents its own |
| `test_run_mode` | no | `ask`, `always` or `never`, for this server; left out, the settings file decides, then `ask` |
| `test_run_location` | no | `localhost` (this computer) or `host` (the server's own host); left out, the settings file decides, then ask |

The localhost driver's settings: `machine`, the id of the computer that runs
the server (from any other computer the driver refuses, saying which one runs
it, so a worlds repository shared between computers never starts a second
copy). The id is random and says nothing about the computer, so a shared
worlds repository reveals nothing (signed off 2026-12-09). Each computer keeps
its own in `machine.yaml`, beside the settings file and never shared: `id`,
made the first time it's needed, and an optional `name` for messages ("gaming
PC"), set by hand. `config show` shows both. Earlier versions stored the
computer's network name; it's still recognized, and the next deploy replaces
it with the id (`plan` says so). If `machine.yaml` is lost, the refusal says
to put the old id back, or to set `machine` to this computer's new id; and optionally `data_path`, where the server's `/data` lives,
defaulting to `~/.local/share/minecraft-assistant/servers/<id>/`. Unknown
fields get a warning; per-step time limits come later.

**File formats** (*decided*): files people edit are YAML (blueprint,
instance, world profile); files only the tool writes but people read may be
YAML (revisions); append-only logs are JSONL (the history, which survives a
crash mid-write); machine reports and command output are JSON.

## Commands

The first commands, signed off on 2026-12-07 with their `--json` output
([ADR-0016](../decisions/ADR-0016-owner-signs-off-data-structures.md)). They
follow the project's [CLI conventions](system-architecture.md#cli-conventions):
`<group> <verb>`, never interactive (the skill asks, then passes flags), and
risky actions refuse and name the flag that proceeds. Each does something
that needs Minecraft knowledge; starting, stopping and reading logs are left
to the tools people already use, such as `docker compose`.

| Command | What it does |
|---|---|
| `server create <server> --world <world> [--new-world [--seed <seed>]] --minecraft <version> [--mod-loader fabric\|neoforge [--mod-loader-version <v>]] --memory <size>` | writes the blueprint, and an empty pack when there's a mod loader, pinning the newest mod loader build unless one is given; refuses if the server exists. `--new-world` also records the world's profile, pointing at an empty folder named after it in storage; the server makes a normal world there on its first start, with a random seed unless `--seed` is given (written as the `level-seed` setting). It refuses a world that already has a profile or a non-empty folder, and `--seed` without `--new-world` |
| `server import <server> --from <folder> [--world <world>] [--memory <size>] [--dry-run]` | brings an existing server in (signed off 2026-12-09): reads a server folder on this computer, plain or `itzg/minecraft-server`, and writes the world profile, blueprint, pack and `config/`. It only reads the folder. Versions come from the server's log (`libraries/` only when it holds one version, since old loader versions stay there); each jar in `mods/` is matched to its exact Modrinth release by SHA-1, and added dependencies first so the server's own library releases are kept; jars Modrinth doesn't know are listed, never added. Settings that differ from Minecraft's defaults go in the blueprint, except the refused ones and `level-seed`; the port comes from `server-port`, and memory from `-Xmx` in `user_jvm_args.txt` or `--memory`. The world is recorded where it is, so it must be under the storage root; otherwise it says how to copy it in. A world another server's blueprint already plays is refused, as `server create` refuses it, and `worlds check` reports two servers on one world: each would save over the other's changes. The refusal says how to give a second server its own copy. Forge is refused. Nothing on the old server changes; deploying it is the cutover |
| `server find-mod <server> <what> [--limit <n>] [--refresh]` | searches Modrinth for mods with a build for the server's exact version and loader, and ranks them by the share of the 50 most-downloaded Modrinth modpacks for that version and loader that include each, then by downloads (signed off 2026-12-09; [ADR-0027](../decisions/ADR-0027-community-picks-from-evidence.md)). A mod in at least 20% of them that isn't a library is a `community_pick`; a library is tagged one on Modrinth and pulled in by other mods in at least half the counted packs that include it. The count is cached in the cache folder (`pack-share/<minecraft>-<loader>.json`, format 2: `format`, `minecraft`, `mod_loader`, `counted_at`, `packs` as `{key, version}`, `counts` and `pulled` by Modrinth project id) and redone after a week or with `--refresh`. Each result: `key`, `name`, `summary`, `downloads`, `pack_share`, `community_pick`, `library`, `side` (as add-mod would choose), `in_pack`, `needs` (the slugs of mods its newest release requires that aren't libraries or in the pack; such results come last); with `evidence` (`packs`, `counted_at`) and `messages` (no match; no pick) |
| `server add-mod <server> <mod> [--version <version>] [--side <side>] [--update-dependencies]` | adds the newest release (by date) for the exact Minecraft version and mod loader, or the build `--version` names, betas included (signed off 2026-12-08; a mod already in the pack at another version is refused, pointing to `update-mod`), with its required dependencies; refuses a mod Modrinth lists as incompatible with one in the pack, either way round; a mod already present is left alone and reported, with any newer version; a dependency that needs updating refuses unless `--update-dependencies` |
| `server add-mod <server> <mod> --url <url> [--side <side>]` | adds a mod from a direct download link (signed off 2026-12-09); `<mod>` is its name in the pack. The file is downloaded once: if its SHA-1 is on Modrinth, it's added from Modrinth at that exact release instead, with dependencies and updates. Otherwise it must be a Fabric or NeoForge mod for the server's loader, and packwiz pins the link with the file's SHA-256. The side comes from the jar's own `environment` when it says, `both` otherwise. Modrinth links are refused (add those from Modrinth). Nothing adds what it requires (the report lists the requirements not in the pack), and nothing can update it; `upgrade` stops on it. The JSON is add-mod's |
| `server update-mod <server> <mod> [--version <version>] [--update-dependencies]` | moves a mod in the pack to the newest release (by date) for the exact Minecraft version and mod loader, or to the release `--version` names, even an older one; keeps the mod's side; adds dependencies the new release needs, and refuses a dependency that would need updating unless `--update-dependencies`, a release incompatible with the pack, and a mod not in the pack. A mod already on that release is reported and left alone (signed off 2026-12-08) |
| `server upgrade <server> --minecraft <version> [--mod-loader-version <version>] [--dry-run]` | sets the blueprint's Minecraft version and mod loader build (the newest for the version unless given), and moves every mod to its newest release for it, keeping each mod's side and adding new dependencies; a mod with no build for the version stops it, and nothing is written. Refuses a version that isn't newer. `--dry-run` works it out without writing (signed off 2026-12-08) |
| `server remove-mod <server> <mod>` | removes a mod; refuses while another mod needs it |
| `server plan <server>` | what a deploy would do; changes nothing. Shows, apart from the plan, whether the server is running and who is online right now |
| `server deploy <server> [--driver <name>] [--description <text>] [--players-online ok] [--overwrite-hand-edits] [--timeout <seconds>] [--resume] [--log <file>]` | snapshot (pausing saving if the server is running), stop, revision, deploy the package, start, check, record; refuses while anything is blocked (including a blueprint whose Minecraft version is older than the one that last saved the world), or while players are online without `--players-online ok` (asked again just before the deploy starts and again just before the server is stopped, since people come and go; players who joined during the snapshot cancel the deploy, saving resumes, and the server keeps running); hand edits block it until they're put in the blueprint or `--overwrite-hand-edits` is given; a failure leaves the server stopped and names the snapshot to restore. The first deploy with `--driver` saves the choice in `instance.yaml`, with this computer as the localhost driver's `machine`. A deploy interrupted earlier is closed with a `failed` event when the next one starts; two deploys in the same second get distinct revision ids. When only client-side mods change (the server's part of the package comes out the same), it only records the revision and rewrites `compose.yaml` for its revision label: no snapshot, stop, start, image pull or players check; the previous lock carries over, and the report lists only the steps run |
| `server test-run <server> [--timeout <seconds>]` | runs the server as the blueprint now describes it on a disposable copy of the world, made from a fresh verified snapshot, on this computer with no ports; checks it (below), keeps the record in `test-runs/<id>.json`, and adds a `test_run` event. Refuses when nothing changed since the deployed revision, or the world doesn't exist yet. The copy and its container are always removed (signed off 2026-12-08) |
| `server rollback <server> --to <revision> [--world restore\|keep] [--players-online ok] [--description <text>]`, or `--resume [--log <file>]` | deploys a new revision copying an earlier one's contents (`contents_from`), and writes its blueprint, pack and config back into the server's folder. `--world` is required when a deploy since then took a snapshot, so could have changed the world: `restore` puts the world back from the first such snapshot (`world_from`), losing play since; `keep` leaves it. The current world is snapshotted first either way, and a world that's replaced is removed only after the checks pass. Refuses changes that haven't been deployed, a revision it no longer keeps, a different world, or the revision already running. Its report is deploy's, with `contents_from` and `world_from` |
| `server history <server>` | the history, oldest first: one line per revision with its description and how it ended (current, superseded, failed at a step, cancelled because players joined, or unfinished at a step) |
| `server export-client <server> --output <dir> --address <host:port> [--pack-url <url>]` | the Prism instance and the `.mrpack`, always from the deployed revision, so players never get mods the server doesn't have; with `--pack-url`, also the hosted pack folder to upload there ([the client side](#the-client-side-decided)). The Prism instance is named after the blueprint's `name` (or `id`) alone, since Prism suggests the instance's name from the file's; the `.mrpack` and the hosted pack add the revision, so a launcher shows which version it is; server-only mods stay in the pack marked for the server, so players' launchers skip them. The port can be left out. Files already in the folder are never overwritten; a vanilla server is refused, since players need no client pack |

Blueprints and `instance.yaml` are checked by `worlds check`.

```json
// server create --json
{ "server": "family-survival",
  "folder": "/Users/you/minecraft-worlds/servers/family-survival",
  "written": ["blueprint.yaml", "pack/pack.toml", "pack/index.toml"] }

// server add-mod --json
{ "server": "family-survival",
  "mods": [
    { "key": "create-fabric", "name": "Create", "action": "add", "from": null, "to": "6.0.4", "side": "both", "reason": "requested" },
    { "key": "fabric-api", "name": "Fabric API", "action": "add", "from": null, "to": "0.116.19+1.21.1", "side": "both", "reason": "required by create-fabric" },
    { "key": "lithium", "name": "Lithium", "action": "keep", "from": "mc1.21.1-0.15.0", "to": "mc1.21.1-0.15.0", "side": "both", "reason": "already in the pack" } ],
  "upgradable": [
    { "key": "lithium", "name": "Lithium", "from": "mc1.21.1-0.15.0", "to": "mc1.21.1-0.15.4" } ] }

// server update-mod --json
{ "server": "family-survival",
  "mods": [
    { "key": "create-fabric", "name": "Create", "action": "change", "from": "6.0.4", "to": "6.0.6", "side": "both", "reason": "requested" },
    { "key": "fabric-api", "name": "Fabric API", "action": "change", "from": "0.116.0+1.21.1", "to": "0.116.19+1.21.1", "side": "both", "reason": "required by create-fabric" } ] }

// server remove-mod --json
{ "server": "family-survival",
  "mods": [
    { "key": "create-fabric", "name": "Create", "action": "remove", "from": "6.0.4", "to": null, "side": "both", "reason": "requested" } ] }

// server upgrade --json
{ "server": "family-survival",
  "dry_run": false,
  "minecraft": { "from": "1.21.1", "to": "1.21.4" },
  "mod_loader": { "type": "fabric", "from": "0.16.14", "to": "0.17.2" },
  "mods": [
    { "key": "lithium", "name": "Lithium", "action": "change", "from": "mc1.21.1-0.15.4-fabric", "to": "mc1.21.4-0.15.3-fabric", "side": "both", "reason": "for 1.21.4" },
    { "key": "chunky", "name": "Chunky", "action": "keep", "from": "1.4.27", "to": "1.4.27", "side": "server", "reason": "already supports 1.21.4" } ] }

// server import --json (signed off 2026-12-09)
{ "server": "family-survival", "dry_run": true, "imported_from": "/Users/you/old-server",
  "minecraft": "1.21.1", "mod_loader": { "type": "fabric", "version": "0.16.14" },
  "world": { "id": "family-survival", "path": "/Users/you/storage/old-server/world" },
  "mods": [ { "key": "lithium", "name": "Lithium", "action": "add", "from": null, "to": "mc1.21.1-0.15.4-fabric", "side": "both", "reason": "found in mods/" } ],
  "unknown_jars": [ { "file": "custom-tweaks-1.0.jar", "mod_id": "customtweaks" } ],
  "settings": { "difficulty": "hard", "view-distance": 12 },
  "messages": [] }

// server export-client --json (signed off 2026-12-09)
{ "server": "family-survival", "revision": "20261206T140801Z",
  "written": { "prism_instance": "/Users/you/out/Family Survival.zip",
               "mrpack": "/Users/you/out/Family Survival-20261206T140801Z.mrpack",
               "hosted_pack": "/Users/you/out/family-survival-pack-20261206T140801Z" },
  "address": "192.168.1.20:25565",
  "pack_url": "https://example.com/family-survival/",
  "mods": { "client": 14, "skipped_server_only": 2 } }
```

The mod commands share one entry shape for each mod (signed off
2026-12-08): `key` (the mod's name in the pack: its packwiz file name, which for a Modrinth mod is the project's slug), `name`, `action` (`add`, `change`, `remove`, `keep`
or `no_build`), `from` and `to` (version numbers, `null` where they don't
apply), `side`, and `reason` (for people: `requested`, `required by <mod>`,
`needed by <mods>` when a mod is kept because others need it, `already in
the pack`, `no build for <version>`). `add-mod` also lists `upgradable`
mods, as apt does: each mod it found already in the pack with a newer
release for this server, as `{key, name, from, to}`; always present,
empty when there are none. A
`remove-mod` refused because other mods need it, and an `upgrade` stopped
by a `no_build`, change nothing and exit 1. `upgrade`'s `mod_loader` is
`null` on a vanilla server; `dry_run` says whether anything was written.

`server history --json` prints the history's events as stored, oldest
first.

```json
// server plan --json
{ "server": "family-survival",
  "plan": {
    "current_revision": "20261201T201004Z",
    "driver": "localhost",
    "changes": [
      { "kind": "mod", "action": "add", "key": "create-fabric", "version": "6.0.4", "side": "both" },
      { "kind": "setting", "action": "change", "key": "view-distance", "from": 10, "to": 12 } ],
    "drift": [
      { "kind": "setting", "key": "motd", "expected": "Welcome back!", "found": "Happy birthday!" } ],
    "touches_world": true,
    "snapshot": "take",
    "test_run": { "id": "20261208T150000Z", "result": "passed" },
    "messages": [
      { "level": "warning", "source": "minecraft-assistant",
        "text": "level-seed has no effect: the world already exists and keeps its own seed" } ],
    "blocked": [] },
  "status": {
    "checked_at": "2026-12-07T21:14:03Z",
    "running": true,
    "players_online": ["you", "someone"] } }
```

- `plan` depends only on the blueprint, the deployed revision and the
  server's files, so planning twice gives the same answer. `status` is what
  the server is doing at `checked_at`, and is kept outside the plan because
  it changes from minute to minute; deploy asks for it again itself.
- `current_revision`, `driver`: `null` before the first deploy, or before a
  driver is chosen. `running`, `players_online`: `null` when the driver can't
  tell.
- `changes`: `kind` is `mod`, `setting`, `minecraft`, `mod_loader`, `memory`
  or `config`; `action` is `add`, `remove` or `change`.
- `drift`: `expected` is the value in the current revision; `found` is the
  value in the server's files now.
- `snapshot`: `take`, or why it's skipped (`client_only`, `new_world`).
- `test_run`: the newest test run of exactly what would be deployed, or
  `null`. It never blocks a deploy.
- `messages`: warnings about the plan, in the shared message format; today,
  a change to a setting Minecraft only reads when it makes a world
  (`level-seed`, `level-type`, `generator-settings`) once the world exists.
  They never block a deploy.
- `blocked`: why a deploy can't go ahead now; empty means ready.

```json
// server deploy --json
{ "format": 1, "kind": "server-deploy", "assistant_version": "0.3.0", "result": "passed",
  "server": "family-survival",
  "revision": "20261206T140801Z",
  "previous": "20261201T201004Z",
  "snapshot": { "driver": "localhost", "id": "family-survival-20261206T140801Z" },
  "steps": [
    { "step": "snapshot", "outcome": "done" },
    { "step": "stop", "outcome": "done" },
    { "step": "deploy_package", "outcome": "done" },
    { "step": "start", "outcome": "done" },
    { "step": "check", "outcome": "done" } ],
  "checks": [
    { "id": "server-ready", "name": "server ready", "result": "passed", "checked_at": "2026-12-06T14:09:41Z",
      "detail": "Done (3.214s)! For help, type \"help\"" },
    { "id": "world-loaded", "name": "existing world was loaded", "result": "passed", "checked_at": "2026-12-06T14:09:41Z",
      "detail": "level \"Family Survival\", seed unchanged" },
    { "id": "mods-loaded", "name": "expected mods loaded", "result": "passed", "checked_at": "2026-12-06T14:09:42Z",
      "detail": "14 of 14 mods loaded" } ],
  "messages": [] }
```

- `steps`: in order; a failed step adds `kind` (the driver's outcome kind)
  and `message`; steps after a failure aren't listed.
- `checks`: the same evidence format as the load test; `detail` is what was
  seen, the proof behind each result.

## Configuration

Settings live in two places (*decided*):

| File | Holds |
|---|---|
| the settings file (`~/.config/minecraft-assistant/config.yaml`) | this machine: folders, EULA acceptance, installed drivers and their machine settings, general defaults |
| `servers/<id>/instance.yaml` | this one server: its driver, its driver settings, its own choices |

**Order** (*decided*): a command-line flag, then an environment variable, then
the server's `instance.yaml`, then the settings file, then the default. This
extends [ADR-0018](../decisions/ADR-0018-settings-precedence.md), which a new
decision will replace.

| Setting | Values | When unset | Where |
|---|---|---|---|
| `driver` | a driver's name | ask | settings file or `instance.yaml` |
| `test_run_mode` | `ask`, `always`, `never` | ask | settings file or `instance.yaml` |
| `test_run_location` | `localhost`, `host` | ask | settings file or `instance.yaml` |
| `revisions_kept` | a number | 10 | settings file only, for now |
| `snapshots_kept` | a number | 3 | settings file only, for now |
| step time limits | per driver step | a sensible limit per step | settings file or `instance.yaml` |
| `drivers.<name>` | path and machine settings | — | settings file |
| `driver_settings` | read only by the driver | — | `instance.yaml` |

- **Unset means ask** (*decided*) for choices that matter; after asking, the
  skill offers to save the answer, for this server or for all of them.
- **Safety rules aren't settings, for now** (*decided*): a world snapshot
  before any change touching the world, confirmation before destructive steps,
  and keeping the final snapshot when retiring. The person can decline at the
  confirmation, but can't switch the question off. This may be revisited.
- **No secrets** in either file, and free text never drives logic.

## Drivers (*decided*)

Minecraft Assistant decides what happens and in what order; a driver carries
out each step on one kind of setup. Every step is small and generic: none
needs Minecraft knowledge, except `console`, which passes along text Minecraft
Assistant chose.

**The first drivers:**

- **manual**, built in and always available: walks the person through each
  step and waits for them to say it's done;
- **localhost**, built in, Docker on this computer: handles what it
  reasonably can, proves each step worked, repairs what it can, and hands any
  step it can't do to the person with an explanation;
- **external drivers**, written by infrastructure tools or by anyone for
  their own setup. Minecraft Assistant reaches every other setup only this
  way ([ADR-0003](../decisions/ADR-0003-consumer-independence.md)).

### The steps

| Step | What it does | Given | Returns |
|---|---|---|---|
| describe | what this driver can and can't do, and its protocol version | — | the steps it supports, and how (e.g. "snapshots: instant") |
| list servers | which server instances this driver runs | — | their names and status |
| status | running? anyone online? a stop scheduled? | a server instance | running or stopped, players online, anything coming up |
| mark busy / unmark busy | ask the infrastructure tool to leave the server alone | a server instance | whether it was honored |
| stop / start | | a server instance | done, or why not |
| console | send a console command (pause saving, warn players) | the command | the server's reply |
| logs | read the server's log | since when | the log lines |
| snapshot / restore | take or restore a world snapshot | a server instance and label; or a snapshot id | the snapshot's id; or done |
| read package | what's actually deployed now | a server instance | the Compose file as it is |
| deploy package | put a new or updated server package in place | the Compose file (only Minecraft Assistant's lane changed) and its config | done, or why not |
| remove deployment | take a server instance off its host (archive or delete) | a server instance, archive or delete | done; never touches the world unless explicitly asked, with confirmation |
| export world / import world | hand over a copy of the world, or receive one | where to, or from | done, with checksums |
| test run (optional) | run a disposable copy on the host (a filesystem clone can be instant) | the server package and a snapshot or clone | the server's log, for Minecraft Assistant to judge |
| publish / notify | share the client pack; tell players | the file; a message | where it was published |

**The steps built so far** (protocol version 1, inputs and results signed
off 2026-12-08). A driver needs no Minecraft knowledge: who is online, which
world loaded and which mods loaded, Minecraft Assistant works out itself
from these.

| Step | Inputs | Result |
|---|---|---|
| `placement` | — | `compose_project_name` (Docker Compose's project name on that host) and `world_path` (the world folder there, mounted as the server's world); used before the first deploy |
| `status` | — | `running` |
| `stop`, `start` | — | nothing; stopping a stopped server succeeds |
| `console` | `command` | `reply` |
| `logs` | `since` | `log` |
| `read_package` | — | `compose`, `null` before the first deploy |
| `deploy_package` | `compose`; `config`, a folder on this computer to copy, left out to keep the server's config as it is | `image_digest`, optional: the digest of the image the host used, for the lock (signed off 2026-12-08); `unknown` in the lock when left out |
| `snapshot` | `label` | `snapshot`, the driver's own id, recorded as `{driver, id}` |
| `restore` | `snapshot` | nothing; needs `confirmed` |
| `read_world_file` | `path`, inside the world folder | `content` (base64), `null` when the file doesn't exist |

The server's user and group are left to the infrastructure on other hosts;
only the localhost driver sets them (the image's `UID` and `GID`), as this
computer's infrastructure. Test runs for a server on an external driver are
refused for now: they need `export world`, which comes later.

```json
// driver list --json; driver check <name> --json prints one entry, and exits 1 when it has errors
{ "drivers": [
    { "name": "localhost", "built_in": true, "program": null, "protocol": null, "version": "0.3.0",
      "steps": [ { "step": "describe" }, { "step": "status" } ], "messages": [] },
    { "name": "old-panel", "built_in": false, "program": "/opt/drivers/old-panel",
      "protocol": null, "version": null, "steps": [],
      "messages": [ { "level": "error", "source": "minecraft-assistant",
                      "text": "the old-panel driver speaks protocol 2; this Minecraft Assistant speaks 1" } ] } ] }
```

- `built_in`: shipped with Minecraft Assistant. `program`: an external
  driver's file. `protocol`, `version`, `steps`: from `describe`; built-in
  drivers carry Minecraft Assistant's version and no protocol. `messages`:
  the shared format; a driver with an `error` can't be used. Listing runs
  each external driver's harmless `describe`.

**Only `describe` is required.** Anything a driver can't do falls back to the
manual way, and Minecraft Assistant says so: "your driver can't take
snapshots, so I'll make one from a copy; that takes a few minutes". A driver
that only starts and stops servers still works; the procedures just ask the
person more. Without a driver test run, Minecraft Assistant does the test run
itself, using a copy from `export world`.

### How a driver talks to Minecraft Assistant

A driver is **a program called once per step, with JSON in and JSON out**,
the same shape as git credential helpers and kubectl plugins. It can be
written in anything, even a shell script, and each step is independent and
easy to test. Long steps print progress lines, which Minecraft Assistant
shows.

**Protocol version 1** (signed off 2026-12-08). The step's name is the
program's only argument; one JSON object goes to its stdin, and one comes
back on its stdout:

```text
$ minecraft-assistant-driver-docker-ssh stop < request.json
```

```json
{ "protocol": 1,
  "step": "stop",
  "server": "family-survival",
  "operation": "20261208T150000Z",
  "confirmed": false,
  "machine_settings": { "host": "you@example.com" },
  "server_settings": { "folder": "/srv/minecraft/family-survival" } }
```

- `protocol`: the version Minecraft Assistant speaks. `step`: the step, as
  given on the command line. `server`: the server's id.
- `operation`: what makes a repeat safe, such as the revision being
  deployed or the test run; a step repeated with the same `operation` must
  not act twice.
- `confirmed`: `true` only when the person confirmed a destructive step;
  drivers refuse destructive steps without it.
- `machine_settings`: this computer's settings for the driver, from the
  settings file's `drivers.<name>.settings`. `server_settings`: this
  server's, from `instance.yaml`'s `driver_settings`. Both are passed
  through unread.
- A step's own inputs are further keys beside these, which are reserved.

```json
{ "ok": true, "stopped": true }
```
```json
{ "ok": false, "error": { "kind": "unreachable", "message": "can't reach example.com over SSH", "retry": true } }
```

- `ok`: whether the step did what was asked. A success's own result keys
  sit beside it, signed off with each step. `error.kind` is one of the
  outcome kinds below; `message` is for people; `retry` says whether trying
  again later could work.
- stdout holds exactly one JSON object; each line on stderr is progress,
  shown as it arrives. The exit code is 0 whenever an object was written,
  even when `ok` is false; a non-zero exit without one counts as `failed`,
  with the last stderr line as the message. A step past its time limit is
  stopped and counts as `failed`.

`describe`, the one step every driver has:

```json
{ "ok": true,
  "protocol": 1,
  "name": "docker-ssh",
  "version": "0.1.0",
  "steps": [
    { "step": "describe" },
    { "step": "status" },
    { "step": "stop" },
    { "step": "start" },
    { "step": "snapshot", "note": "tar of the world folder, over SSH; takes a while for big worlds" } ] }
```

- `protocol`: the highest version the driver speaks; a driver speaking a
  newer one than Minecraft Assistant knows is refused, saying so.
- `name`, `version`: the driver's own, for the history and bug reports.
- `steps`: what it supports, each named once; `note` is optional, for
  people. A step not listed is `not_supported`, and falls back to the
  manual way. Step names use underscores, as the history's do.

A driver is found as a program named `minecraft-assistant-driver-<name>` on
the PATH, or by a path in the settings file. The localhost driver starts as
plain internal code; the documented protocol is built when a real second
driver exists to prove it. `driver list` shows the drivers found and what each
supports; `driver check` runs a harmless `describe` to prove a driver works
before it's used on a real server (command names illustrative).

### Outcomes, safety and confirmation

Every result says what kind of outcome it was:

```json
{"ok": false, "error": {"kind": "unreachable", "message": "can't reach the host", "retry": true}}
```

| Kind | Meaning | What Minecraft Assistant does |
|---|---|---|
| failed | tried, and it didn't work | stop or roll back, and explain |
| not_supported | this driver can't do it | fall back to the manual way, and say so |
| unreachable | can't reach the host right now | offer to retry, or wait |
| busy | something else is changing this server | wait, or tell the person |
| refused | the infrastructure tool's own rules said no | tell the person why; never work around it |

- **Every step is safe to repeat.** Each call carries an operation id (the
  revision's timestamp): repeating "snapshot" for the same operation returns
  the snapshot already taken; "stop" on a stopped server succeeds.
- **Resuming after a crash:** before each step, Minecraft Assistant records in
  the history which step it's on; the deploying revision and the last recorded
  step say where to pick up.
- **Destructive steps** (restore, remove a deployment, delete a world):
  Minecraft Assistant always asks the person first, then calls the step marked
  as confirmed. A driver may still refuse; its infrastructure's rules win.
- **Time limits** per step are configurable, like every default.
- **Secrets never come back.** Results may be shown to people, so drivers
  never return passwords or keys.

### Choosing and configuring a driver

In the MVP, Minecraft Assistant asks which driver to use, with a `--driver`
flag; once agreed, the choice is saved in `instance.yaml`. The configuration
order applies (see [Configuration](#configuration)); with nothing set, it
asks, and the skill offers to save the choice so people aren't asked again.

```yaml
# the settings file: this machine's settings for each driver
drivers:
  example:
    path: /opt/drivers/minecraft-assistant-driver-example   # only if not on the PATH
    settings: { target: games }
```

```yaml
# servers/family-survival/instance.yaml: this server's settings for its driver
driver: example
driver_settings: { priority: low }        # only the driver reads these
```

- **No secrets in either file.** The worlds repository is usually a git
  repository, often shared; drivers get passwords and keys from their own
  configuration or the environment.
- **Running a driver means trusting it.** Minecraft Assistant only runs drivers
  the person installed or named, never downloads one, and says which program
  it's about to run the first time.
- **Drivers state their protocol version** in `describe`, so a newer Minecraft
  Assistant can refuse an incompatible driver clearly.

### The manual driver, and waiting for the person (*decided*)

Signed off 2026-12-08. The command line never asks questions, so waiting
happens between runs: when a step can't be done by the driver (every step,
for the manual driver; any step an external driver answers `not_supported`),
deploy records the step and a `waiting` event, prints exactly what to do,
and exits with code 3. When the person (or the skill, walking them through
it) has done it, `server deploy <server> --resume` carries on from the next
step; `server rollback <server> --resume` does the same for a rollback. A
deploy interrupted by a crash, with no wait recorded, resumes by repeating
the step it was on, since every step is safe to repeat. A new deploy is
refused while one is waiting.

- What carries over between runs (the package, the lock, the snapshot, the
  world's seed before the change) is kept in
  `<data folder>/servers/<id>/deploying.json` on this computer, and removed
  when the deploy ends: working state, not history.
- The manual driver keeps the package it last handed over in
  `<data folder>/servers/<id>/package/`, for the person to copy to the
  server, and reads it back for the next deploy. It needs the world's path
  on the server's machine in `instance.yaml`: `driver_settings: {world_path: …}`.
- What it can't see, it says: the plan warns that hand edits on the server
  and who is online can't be checked. The checks use the server's log, given
  with `--log <file>`: the ready line, no "new world" message, and Fabric's
  mod list. Without a log they fail; they never pass on someone's word.
- `deploy --json` while waiting: the report with `"result": "waiting"` and
  `"waiting": {"step": "stop", "instructions": ["…"]}`; steps the person did
  are marked `"by": "you"`.
- The image is pulled before the deploy only on this computer; other drivers
  report the digest the host used from `deploy_package`, and the lock says
  `unknown` when they can't.

### The Docker-over-SSH driver (*decided*)

The reference external driver, `minecraft-assistant-driver-docker-ssh`,
installed with Minecraft Assistant (signed off 2026-12-08). One file, using
only Python's standard library and nothing from Minecraft Assistant, so it
proves the protocol stands on its own and is the example to copy. Every step
is a shell command run with `ssh <host>`; files travel over the same
connection as tar streams, so the host needs only SSH and Docker.

```yaml
# servers/family-survival/instance.yaml
driver: docker-ssh
driver_settings:
  host: you@example.com          # as typed after ssh; ~/.ssh/config names work
  folder: ~/.local/share/minecraft-assistant/servers/family-survival   # optional; the default
  world_path: /srv/worlds/family-survival                              # optional; default <folder>/world
```

- `host`: required in use, per server, since servers can live on different
  machines; it isn't a secret, and SSH keeps the keys. Left out, the commands
  run on this computer, which is how the live tests prove the protocol
  against real Docker.
- `folder`: the localhost driver's layout on the other host (`compose.yaml`,
  `config/`, `data/`), so a server looks the same wherever it runs.
- No machine settings: SSH's own configuration covers keys, ports and jump
  hosts.
- Snapshots are tar archives in `<folder>/snapshots/<operation>.tar.gz`, on
  the same machine as the server: protection against mistakes, not a
  backup. A restore keeps the world it replaced until the next restore.

### Access and trust (*decided*)

Who may do what is the infrastructure's decision, enforced there; Minecraft
Assistant adds no access of its own (R31, R42). The same rules hold for every
setup; only how each setup applies them differs.

1. **Minecraft Assistant never holds credentials and never grants access.** A
   driver runs as the person, with access they already have to that setup:
   their SSH keys, their Docker context, their kubeconfig, a control panel's
   own login. Whoever can run the driver could already do the same things by
   hand, so no new keys, passwords or tokens live in its files.
2. **Least privilege happens on the far side, where it can be enforced,** not
   by trusting Minecraft Assistant, or an agent driving it, to behave. To let
   it only stop, start and snapshot Minecraft servers, give it an identity
   that can only do that.
3. **Destructive steps are always confirmed by a person,** and the
   infrastructure can still say no (`refused`).
4. **Every step is recorded** in the history; a driver may also log on its
   side.
5. **Only drivers the person installed are run;** the first run says which
   program is about to start, and results never contain secrets.

**Access to Docker is effectively root on its machine.** That holds for the
localhost driver on this computer and for Docker reached over SSH. For a
remote host, the safer choices, safest first: a dedicated user running
rootless Docker, which reaches only its own containers; an SSH key limited to
one fixed command, a small wrapper that allows only the driver's steps on
Minecraft servers; or the person's own admin key, which is simplest and
trusts the most. The skill explains these and lets the person choose.

**A keyhole, for later** (an idea to keep, not planned work). The strongest
form of least privilege a driver can use: the identity it connects as can
only *ask*. A privileged program on the other side checks each request
against a short allowlist of verbs (stop, start, status, console, logs,
snapshot, restore, read a world file) for Minecraft servers only, and runs
it; anything else is refused. Typically it's an SSH key whose forced command
dispatches those verbs. It needs nothing from Minecraft Assistant, which only
talks to the driver; the driver talks to the keyhole instead of running
commands itself. So a driver's remote side should be that small, fixed set of
verbs from the start, never arbitrary commands: that set becomes the keyhole's
allowlist when there is one. A keyhole can run a verb straight away, or hold
it for a person to approve; restoring, which replaces a world, is the natural
candidate for approval.

**Ask once** (an idea to keep). Approving a plan in Minecraft Assistant,
approving a pull request in an infrastructure repository, and confirming a
deploy there are the same decision, given in different places. They differ
in who may give it, where it's recorded, and whether anything enforces it:
Minecraft Assistant's approval isn't enforced (an agent could deploy without
really asking), while an infrastructure's gate is. A setup should ask once,
in the place it chooses: on a test server, Minecraft Assistant's approval is
enough and the driver carries it through the infrastructure's process; on
real servers, the infrastructure's enforced gate may be the one that counts,
and the plan is then information. Two cases need a driver to wait for someone
else, and would add a `waiting` outcome kind to the protocol, with the
driver's own instructions and `--resume` repeating the step to check it's
done: when the approval belongs to someone other than the person at the
keyboard, and when a step takes outside time, such as a rollout pipeline.
Neither is built until a real case needs it.

The setups beyond Docker over SSH, and how access works for each, are listed
as things to look into on the [roadmap](../roadmap.md#to-look-into-driver-setups).

### The driver test suite

`minecraft-assistant driver test <driver> [--settings <file>] [--json]`
(signed off 2026-12-08) runs it. The throwaway server is
`driver-test-<timestamp>`: vanilla, a new world, 1G of memory and no ports;
`--settings` gives its server settings, such as where the driver may put it.
Its record is the evidence format, with checks `describe`, `placement`,
`package`, `start`, `console`, `snapshot`, `stop`, `restore`,
`read_world_file`, `not_supported` and `no_secrets`; a step the driver
doesn't claim is `skipped`, which is fine here, so the result is `passed`
unless a check failed. The protocol has no step to remove a deployment yet,
so the record ends with `left_behind`: the project name and world path to
remove. Exit codes: 0 passed, 1 failed, 2 could not run.

Some drivers can only reach servers their infrastructure already knows about,
so they can't create `driver-test-<timestamp>`. For them, a later option could
point the test at an existing, dedicated test server instead; it isn't
designed yet, and changing the command needs the owner's sign-off.

A test suite every driver can run, for
each step the driver claims: results have the specified shapes and outcome
kinds; claimed steps really work and unsupported ones say `not_supported`;
repeats with the same operation id don't act twice; destructive steps without
confirmation are refused; results contain nothing that looks like a secret;
progress lines and time limits behave; the protocol version is stated.

- It **never touches a real server**: it creates a throwaway test server
  through the driver (a generated world, an obviously temporary name), runs
  against it, and removes it. A driver's settings can point it at a safe
  place for this.
- The built-in drivers run it in the project's own tests: localhost against
  real Docker in the live tests, manual with scripted answers standing in for
  a person. An external driver runs it wherever it lives; its results never
  need to leave that machine.
- **Passing it is advisory:** Minecraft Assistant warns if a driver hasn't
  passed, and the person decides.

**Pitfalls the design handles:** failing halfway (safe repeats, resuming);
rollback needing configuration and data together (a revision carries both);
two conductors (mark busy, which works only if the infrastructure tool honors
it); uneven drivers (`describe` and manual fallback); remote data (export and
import); seeing what happened (logs); power (confirmation); consistency (the
test suite).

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
  `test_run_mode: ask | always | never`, default `ask` (*decided*).
- **Where it runs** (*decided*, `test_run_location: localhost | host`): on this computer (simple, but the world
  may have to be copied off the host), or on the host beside the real server
  (a filesystem clone can be instant). If the driver can't hand over a copy,
  the manual driver asks the person for one.
- Test runs have a history, passed and failed (*decided*): each one is
  `servers/<id>/test-runs/<id>.json`, and a `test_run` history event.
- **What's tested is pinned by a fingerprint** of the blueprint, pack and
  config, so a deploy knows whether it's deploying exactly what passed.
- **Checks beyond "it started"** (*decided*): the world loads and the expected
  mods loaded; nothing was lost (the entity comparison); a brand-new chunk,
  far from anything generated, generates without errors, since some
  world-generation problems appear only there; and a scan of the actual mod
  jars' declared dependencies and conflicts, across the whole pack in both
  directions, which catches client-only conflicts a clean server start
  misses. Each check gives a real pass or fail.
- **As built** (2026-12-08): the expected mods are read from Fabric's own
  "Loading N mods" list; on NeoForge the check falls back to the mod files
  being installed, and says so. Entities are matched by their ids, so a
  lost named, tamed or leashed mob, or a kind of entity gone entirely,
  fails; other losses are warnings, since mobs can die while the copy runs.
  The new chunk is force-loaded well beyond every region the world has. The
  jar scan reads `fabric.mod.json` and NeoForge's `mods.toml`, nested jars
  included, checks each side's mods separately, and compares versions with
  each loader's own range syntax; a version that isn't numeric is only
  compared for equality. Jars are downloaded from the pack's URLs, checked
  against its hashes, and cached. No logs are kept in the worlds repository.

```json
// servers/<id>/test-runs/<id>.json, and server test-run --json (signed off 2026-12-08)
{ "format": 1, "kind": "server-test-run", "assistant_version": "0.3.0",
  "result": "failed",
  "server": "family-survival",
  "current_revision": "20261201T201004Z",
  "changes": [
    { "kind": "mod", "action": "add", "key": "create-fabric", "version": "6.0.4", "side": "both" } ],
  "fingerprint": "sha256:3f9a…",
  "snapshot": { "driver": "localhost", "id": "family-survival-20261208T150000Z.tar.gz" },
  "checks": [
    { "id": "jar-scan", "name": "mod dependencies and conflicts", "result": "failed",
      "checked_at": "2026-12-08T15:04:10Z", "detail": "1 problem in 16 jars" } ],
  "messages": [
    { "level": "error", "source": "minecraft-assistant", "check": "jar-scan",
      "text": "Sodium Extra 0.9.5 needs Sodium >=0.8.15; the pack has 0.8.14" } ] }
```

The checks, in order: `server-ready`, `world-loaded`, `mods-loaded`,
`nothing-lost`, `new-chunk`, `jar-scan`; a check that couldn't run is
`skipped`, with why.

### Upgrading Minecraft

`server upgrade` does step 1, `server test-run` step 2, and `server deploy`
the rest; `server rollback --world restore` is the way back. Rolling back
to an older version with `--world keep` is refused before anything is
written, since the world can't be opened in an older version.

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

Rolling back restores the earlier revision's configuration and, when the
person chooses, the world from its snapshot, then checks again
(`server rollback`).

### Adding a mod

1. Clarify intent, then the situation check.
2. Plan: check a build exists for the exact Minecraft version and mod loader;
   the mod and its required dependencies, read from the jars themselves; each
   one's side (default `both`, unless Modrinth says a side can't run it; a
   required mod then goes wherever each mod that requires it goes, since a
   library or worldgen mod tagged server-only still crashes a client mod that
   needs it); conflicts across the whole pack; exact, pinned versions. Sources,
   in order: Modrinth, the mod's own releases, then CurseForge where the mod
   allows distribution.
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

### Retiring a server

1. Clarify intent: **pause** (stop it, keep everything ready to start again),
   **archive** (stop it, keep the world safe, remove it from the host), or
   **delete** (remove it and its world). Archiving is recommended; deleting
   can't be undone.
2. Situation check: anyone playing, when it was last played.
3. A final world snapshot, kept until someone removes it, and offered as a
   backup somewhere else. Nothing is removed if this fails.
4. Stop, and remove the deployment (archive or delete). Its logs are kept
   unless explicitly deleted.
5. Record it in the history. The blueprint, revisions and history stay in the
   worlds repository: they're small, and they're the way back.
6. Notify players, optionally.
7. The world: kept, still described by its world profile, or deleted only on
   an explicit, confirmed request.

An archived server comes back by deploying its last revision again, with the
world from its final snapshot. The world outlives the server: it can be played
again, converted or trimmed later.

### Moving a server to another host

1. Clarify intent; a move is only a move, not also an upgrade.
2. Situation check on both sides: the old and new drivers, whether each host
   can be reached, space on the new host.
3. A test run on the new host, with a copy of the world. If it fails, the old
   server is untouched.
4. Players online: the usual choices.
5. Pause saving, take a world snapshot, stop the old server.
6. Copy the world across and verify it by checksums. If that fails, restart
   the old server; nothing is lost.
7. Make the server package for the new host: Minecraft Assistant's lane from
   the blueprint; the infrastructure tool's lane decided fresh, with Minecraft
   Assistant advising from `expects`.
8. Start and check: the same world, the right mods, no errors. If it fails,
   start the old server again.
9. Tell players the address changed, and update the client side where it
   carries the address.
10. Record a new revision (the driver changed) and a "moved" event.
11. Keep the old copy, stopped, until the person confirms the move is good;
    then retire it as above.

Moving needs two drivers at once: the old one hands the world over, the new
one receives it, or the manual driver has the person copy it.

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
two can't drift apart. Minecraft Assistant makes the files; sharing them is
the person's choice, which the skill helps with. The command line never
uploads or sends anything.

**The Prism instance is the main thing** (signed off 2026-12-09): a `.zip`
players drag into Prism Launcher once. It holds no mods. Before each launch,
packwiz-installer brings the instance up to date from the pack: it downloads
the mods from where the pack says (Modrinth, mostly), keeps the instance's
Minecraft and loader versions in step with the pack, and syncs two more files:

- `servers.dat`, the game's server list holding this server, kept current.
  It replaces the instance's list, which is fine because each server gets its
  own instance.
- `options.txt` with `skipMultiplayerWarning:true`, marked `preserve` in the
  pack's index: written once, then left as the player has it.

Where the pack comes from:

| | Updates | What gets hosted |
|---|---|---|
| With `--pack-url` | automatic, before each launch | the hosted pack folder, served as static files at that address |
| Without | a new revision means a new instance | nothing: the pack is inside the instance |

The `.mrpack` is made too, for other launchers (Modrinth App, ATLauncher). It
carries `servers.dat` as an override but not `options.txt`, since the format
can't leave a player's copy alone. A mod whose download site a `.mrpack` can't link
to goes inside it as a file, as packwiz does it: a `.mrpack` links only to
Modrinth, GitHub and a few others, so a CurseForge download, for one, is
carried inside. Whether sharing those files is allowed is for the pack's maintainer to know;
Minecraft Assistant doesn't warn about it. The Prism instance only ever holds
links. Prism can update an instance made from it
with **Update from file**.

**packwiz-installer is pinned.** The instance carries packwiz-installer and its
bootstrap at fixed versions, checked against their hashes, and the bootstrap
is told never to update it, so an instance runs the version it was made with.
The instance's notes in Prism say which. A newer version comes with a new
instance.

**Where to host, in the order the skill offers it:**

1. A small static download service on a machine the person runs: advanced,
   and needs port forwarding for players outside the home. Automatic updates.
2. GitHub: the easiest hosting, but public, so anyone can see the mod list and
   the server's address. GitHub Pages serves the hosted pack, for automatic
   updates.
3. No hosting: send the instance (or the `.mrpack`) over a chat app or a file
   share. Easy, but each new revision is a new file.

If the host is down, packwiz-installer fails before the game starts; how
Prism reacts hasn't been checked yet.

## Open questions

- Who decides the user and group a server runs as on another host.
  Leaning: the infrastructure tool; Minecraft Assistant sets none for
  external drivers.
- Names: "server blueprint" is a working name.
- Whether the server image can start with the mods already on disk when its
  download sources (Modrinth, Fabric's servers) can't be reached; today it
  stops.
- Servers from a published modpack (R41): whether people can add their own
  mods on top, and how pack versions are compared before an upgrade. The
  server image can install such packs itself; a CurseForge API key, where
  needed, stays in the infrastructure tool's lane.
- Whether a saved choice is mentioned each time it's used (suggested: a short
  line in the plan).
- How long the old copy is kept after a move: until the person confirms, for
  now; perhaps a setting later.
- Whether a stopped server instance is still a server instance.
- The exact shapes, to sign off before implementation: the blueprint (with
  `pack`), `instance.yaml`, revisions, history events, and each driver step's
  JSON.
