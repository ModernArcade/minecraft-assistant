# Minecraft Assistant

![Minecraft Assistant: AI help for managing your Minecraft worlds. Convert Bedrock worlds to Java, trim worlds, check any world loads cleanly, move builds between worlds, save builds to share, and back up worlds you can trust, with AI guiding you along the way.](assets/brand/minecraft-assistant-intro.png)

A knowledge base, management toolkit, and set of agent skills for managing Minecraft environments. It builds on established Minecraft tools such as packwiz, Prism Launcher, `itzg/minecraft-server`, Chunker, MCA Selector, and WorldEdit, and does not replace them.

The assistant holds the intelligence and the tooling. Your own world records, structures, and settings live in a separate **[worlds repository](https://github.com/ModernArcade/minecraft-worlds-starter)** that you own.

## What it does today

Every operation works on copies; your worlds are only ever read.

| You want to | Command |
|---|---|
| See what's in a world | `minecraft-assistant world inspect <path>` |
| Back a world up, with checksums | `minecraft-assistant world snapshot <path> --output <dir>` |
| Check a world still loads | `minecraft-assistant world test <path>` |
| Convert a Bedrock world to Java | `minecraft-assistant world convert <path> --output <dir> --minecraft <version> --snapshot-dir <dir>` |
| Find items Java would delete, and fix them | `minecraft-assistant world items check <path>` |
| Trim a Java world | `minecraft-assistant world trim plan <path> --output <dir>` |
| Copy a building between Java worlds | `minecraft-assistant world workbench start <path> --output <dir>` |

The Claude Code skills guide you through each of these, including the parts you do in game.

## Install

### What you need

- [uv](https://docs.astral.sh/uv/getting-started/installation/), to install the command.
- [Docker](https://docs.docker.com/get-docker/), running. Load tests, conversion, trimming, and the workbench run Minecraft servers and tools in containers.
- [Claude Code](https://code.claude.com/), to use the skills. Optional: the command works on its own.
- Minecraft Java Edition, to join the structure-copying workbench.

### Install the command

```bash
uv tool install git+https://github.com/ModernArcade/minecraft-assistant
minecraft-assistant --help
```

Upgrade later with `uv tool upgrade minecraft-assistant`.

### Create your worlds repository

Your worlds repository holds your world records, protected areas, and saved structures. It's any folder containing a `minecraft-worlds.yaml` marker file. Keeping it in git is recommended.

```bash
mkdir ~/minecraft-worlds && cd ~/minecraft-worlds
echo "schema_version: 1" > minecraft-worlds.yaml
git init
minecraft-assistant worlds check --worlds ~/minecraft-worlds
```

### Save your settings

Create `~/.config/minecraft-assistant/config.yaml` so you don't have to repeat flags. Every setting is optional:

```yaml
worlds: ~/minecraft-worlds            # your worlds repository
storage: ~/minecraft/worlds           # the folder holding your world files
minecraft_player: YourMinecraftName   # made operator on workbench servers
minecraft_eula: accepted              # you accept https://aka.ms/MinecraftEULA
```

Command-line flags always win over environment variables, which win over this file.

### Add the skills to Claude Code

Choose where the skills should be available.

**Everywhere** you use Claude Code:

```bash
claude plugin install minecraft-assistant --marketplace ModernArcade/minecraft-assistant
```

**Only in one folder**, such as your worlds repository, so the skills appear only when you work there. Run these inside that folder:

```bash
cd ~/minecraft-worlds
claude plugin marketplace add ModernArcade/minecraft-assistant --scope project
claude plugin install minecraft-assistant@minecraft-assistant --scope project
```

`--scope project` records the plugin in the folder's `.claude/settings.json`, so anyone who clones your worlds repository is offered it too. Use `--scope local` instead to keep it out of git, just for you. Either way, Claude Code keeps its downloaded copy of plugins in its own folder under your home directory. The scope only controls where the skills are active.

Then start Claude Code in your worlds repository and ask for what you want, such as "convert my old Bedrock world to Java" or "help me trim my survival world". Update with `claude plugin update minecraft-assistant`.

The skills follow the open [Agent Skills](https://agentskills.io) format, so other agents may be able to use the folders in `skills/` directly. Only Claude Code has been tested.

## License

[MIT](LICENSE). External tools the assistant downloads and runs, such as Chunker, MCA Selector, WorldEdit and Minecraft itself, keep their own licenses. The logo and images in [assets/brand/](assets/brand/README.md) are not covered by the MIT license.

Not an official Minecraft product. Not approved by or associated with Mojang or Microsoft. Minecraft is a trademark of Mojang Synergies AB.

## Contributing

Maintainers and contributors: see [docs/development.md](docs/development.md).

## Documentation

| Where | What |
|---|---|
| [docs/roadmap.md](docs/roadmap.md) | What is being built, in what order, and when it counts as done |
| [docs/decisions/](docs/decisions/README.md) | One record per decision |
| [docs/design/](docs/design/system-architecture.md) | The architecture and component designs, kept current with the implementation |
| [docs/evals/](docs/evals/) | Dated evaluations of external tools |
| [knowledge/](knowledge/) | How things work: versions, conversion, trimming, structure copying, testing worlds in Prism Launcher, debugging in game |
