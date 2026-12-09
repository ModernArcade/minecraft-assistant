# Minecraft Assistant

![Minecraft Assistant: AI help for managing your Minecraft worlds. Run servers for your friends and family, update safely and undo in one step, save, share, and import structures, trim worlds while keeping your builds, discover and setup popular mods, and convert from Bedrock to Java, with no expert knowledge required. On the horizon: repair broken worlds.](assets/brand/minecraft-assistant-intro.png)

A management toolkit, knowledge base, and set of agent skills for managing Minecraft environments. It builds on established Minecraft tools such as packwiz, Prism Launcher, `itzg/minecraft-server`, Chunker, MCA Selector, and WorldEdit.

The assistant holds the intelligence and the tooling. Your own world records, structures, and settings live in a separate [worlds repository](https://github.com/ModernArcade/minecraft-worlds-starter) that you own.

## What you can do

Every job works on a copy of your world and ends with a check on a real Minecraft server. Your agent guides you through each step, in plain language.

- [x] [Convert worlds](knowledge/world-conversion.md) from Bedrock to Java.
  - [x] See what won't survive, before you convert.
  - [x] Catch and fix missing chunks and lost items.
- [x] [Trim worlds](knowledge/world-trimming.md) - keeping your builds safe.
- [x] Check any world loads cleanly.
- [x] [Move builds](knowledge/structure-copying.md) between worlds, and save them to share.
- [x] Undo any change: your original is never touched.
- [x] Find out [what's wrong](knowledge/debugging-in-game.md) with a world before anything is lost.
- [x] Run a modded server for the people you play with: on this computer, on another machine over SSH, or through your own setup.
  - [x] Find mods, with the ones popular modpacks use marked, then add, update and remove them.
  - [x] Try changes on a copy of the world first, and roll back in one step.
  - [x] Upgrade Minecraft and every mod together.
  - [x] Give players one file to drag into [Prism Launcher](knowledge/prism-launcher.md) that keeps itself up to date.
  - [x] Bring in a server you already run.

#### On the horizon

- [ ] [Repair broken worlds](docs/roadmap.md#knowledge-and-design-backlog).
- [ ] Move servers between machines, and retire them.

See the [roadmap](docs/roadmap.md) for what's planned.

## Get started

Install the command and the agent skills by following [the install guide](docs/install.md). Then start your agent in your worlds repository and ask for what you want, such as "convert my old Bedrock world to Java", "help me trim my survival world" or "set up a modded server for my family".

## Contributing

Maintainers and contributors: see [docs/development.md](docs/development.md).

## License

[MIT](LICENSE). External tools the assistant downloads and runs, such as Chunker, MCA Selector, WorldEdit and Minecraft itself, keep their own licenses. The logo and images in [assets/brand/](assets/brand/README.md) are not covered by the MIT license.

Not an official Minecraft product. Not approved by or associated with Mojang or Microsoft. Minecraft is a trademark of Mojang Synergies AB.

## Documentation

| Where | What |
|---|---|
| [docs/install.md](docs/install.md) | Installing the command and the skills, and the commands at a glance |
| [docs/glossary.md](docs/glossary.md) | The project's vocabulary: what each term means |
| [docs/roadmap.md](docs/roadmap.md) | What is being built, in what order, and when it counts as done |
| [docs/decisions/](docs/decisions/README.md) | One record per decision |
| [docs/design/](docs/design/system-architecture.md) | The architecture and component designs, kept current with the implementation |
| [docs/evals/](docs/evals/) | Dated evaluations of external tools |
| [knowledge/](knowledge/) | How things work: versions, conversion, trimming, structure copying, testing worlds in Prism Launcher, debugging in game |
