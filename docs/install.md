# Installing Minecraft Assistant

## What you need

- [uv](https://docs.astral.sh/uv/getting-started/installation/), to install the command.
- [Docker](https://docs.docker.com/get-docker/), running. Load tests, conversion, trimming, and the workbench run Minecraft servers and tools in containers.
- [Claude Code](https://code.claude.com/), to use the skills. Optional: the command works on its own.
- Minecraft Java Edition, to join the structure-copying workbench.

## Install the command

```bash
uv tool install git+https://github.com/ModernArcade/minecraft-assistant
minecraft-assistant --help
```

Upgrade later with `uv tool upgrade minecraft-assistant`.

## Create your worlds repository

Your worlds repository holds your world records, protected areas, and saved structures. It's any folder containing a `minecraft-worlds.yaml` marker file. Keeping it in git is recommended. **Keep it private** (a private repository, if you put it on GitHub or similar): it can hold where your worlds are, your servers' settings and addresses, and the names of the people who play. You can also start from the [starter worlds repository](https://github.com/ModernArcade/minecraft-worlds-starter) with **Use this template**.

```bash
mkdir ~/minecraft-worlds && cd ~/minecraft-worlds
echo "schema_version: 1" > minecraft-worlds.yaml
git init
minecraft-assistant worlds check --worlds ~/minecraft-worlds
```

## Save your settings

Create `~/.config/minecraft-assistant/config.yaml` so you don't have to repeat flags. Every setting is optional:

```yaml
worlds: ~/minecraft-worlds            # your worlds repository
storage: ~/minecraft/worlds           # the folder holding your world files
minecraft_player: YourMinecraftName   # made operator on workbench servers
minecraft_eula: accepted              # you accept https://aka.ms/MinecraftEULA
scratch_dir: ~/scratch/minecraft-assistant  # where test runs and other disposable work go
snapshots_dir: /Volumes/backup/minecraft-snapshots  # default ~/.local/share/minecraft-assistant/snapshots
conversions_dir: ~/minecraft/worlds/converted       # default ~/.local/share/minecraft-assistant/conversions
```

Snapshots go to `~/.local/share/minecraft-assistant/snapshots` unless you set `snapshots_dir`. Point it at another disk or a backed-up folder if you can: a snapshot on the same disk as your worlds won't survive that disk failing.

Command-line flags always win over environment variables, which win over this file. See every setting, and where its value comes from, with `minecraft-assistant config show`.

## Add the skills to Claude Code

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

Then start Claude Code in your worlds repository and ask for what you want, such as "convert my old Bedrock world to Java", "help me trim my survival world" or "set up a modded server for my family". Update with `claude plugin update minecraft-assistant`.

The skills follow the open [Agent Skills](https://agentskills.io) format, so other agents may be able to use the folders in [skills/](../skills/) directly. Only Claude Code has been tested.

## Commands

Every operation works on copies; your worlds are only ever read. Run any command with `--help` for its flags and examples.

| You want to | Command |
|---|---|
| See what's in a world | `minecraft-assistant world inspect <path>` |
| Back a world up, with checksums | `minecraft-assistant world snapshot <path>` |
| Check a world still loads | `minecraft-assistant world test <path>` |
| Convert a Bedrock world to Java | `minecraft-assistant world convert <path> --minecraft <version>` |
| Find items Java would delete, and fix them | `minecraft-assistant world items check <path>` |
| Trim a Java world | `minecraft-assistant world trim plan <path> --output <dir>` |
| Share a saved build without where and when it was saved | `minecraft-assistant structure scrub <schematic> --output <dir>` |
| Make a saved build paste from one of its corners | `minecraft-assistant structure anchor <schematic> --output <dir> --ground 1` |
| Copy a building between Java worlds | `minecraft-assistant world workbench start <path> --output <dir>` |
| Save mobs stranded in chunks Bedrock hasn't built, before converting | `minecraft-assistant world simulate <path>` |
| See which mobs survived a conversion | `minecraft-assistant world entities compare <source> <converted>` |
| See what's stored around a spot, to explain holes | `minecraft-assistant world chunks <path> --at <x> <z>` |

For servers, nothing changes until you deploy, and every deploy snapshots the world first:

| You want to | Command |
|---|---|
| Set up a server | `minecraft-assistant server create <server> --world <world> --minecraft <version> --memory <size>` |
| Bring in a server you already run | `minecraft-assistant server import <server> --from <folder> --dry-run` |
| Find a mod | `minecraft-assistant server find-mod <server> <what>` |
| Add, update or remove a mod | `minecraft-assistant server add-mod <server> <mod>`, `update-mod`, `remove-mod` |
| Move to a newer Minecraft | `minecraft-assistant server upgrade <server> --minecraft <version> --dry-run` |
| Try changes on a copy first | `minecraft-assistant server test-run <server>` |
| See what deploying would do | `minecraft-assistant server plan <server>` |
| Deploy | `minecraft-assistant server deploy <server>` |
| Go back to an earlier revision | `minecraft-assistant server rollback <server> --to <revision>` |
| Give players the pack | `minecraft-assistant server export-client <server> --output <dir> --address <host:port>` |
| Run servers somewhere else | `minecraft-assistant driver list`, `driver check <driver>`, `driver test <driver>` |
