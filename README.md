# Minecraft Assistant

![Minecraft Assistant: AI help for managing your Minecraft worlds. Convert Bedrock worlds to Java, trim worlds, check any world loads cleanly, move builds between worlds, save builds to share, and back up worlds you can trust, with AI guiding you along the way.](assets/brand/minecraft-assistant-intro.png)

A management toolkit, knowledge base, and set of agent skills for managing Minecraft environments. It builds on established Minecraft tools such as packwiz, Prism Launcher, `itzg/minecraft-server`, Chunker, MCA Selector, and WorldEdit.

The assistant holds the intelligence and the tooling. Your own world records, structures, and settings live in a separate **[worlds repository](https://github.com/ModernArcade/minecraft-worlds-starter)** that you own.

## What you can do

Every job works on a copy of your world and ends with a check on a real Minecraft server. Claude guides you through each step, in plain language.

- **Convert Bedrock worlds to Java**\
  See what won't survive before you convert. Holes and lost items are caught and fixed.

- **Trim worlds**\
  Clear out junk and old terrain. Your bases stay protected.

- **Check any world loads cleanly**\
  On a real, throwaway Minecraft server.

- **Move builds between worlds**\
  And save them to share.

- **Back up worlds you can trust**\
  Every file is checksummed, so a backup can be verified any time.

- **Find out what's wrong**\
  Trace holes in the ground, and items Java would delete.

## Get started

Install the command and the Claude Code skills by following [the install guide](docs/install.md). Then start Claude Code in your worlds repository and ask for what you want, such as "convert my old Bedrock world to Java" or "help me trim my survival world".

## License

[MIT](LICENSE). External tools the assistant downloads and runs, such as Chunker, MCA Selector, WorldEdit and Minecraft itself, keep their own licenses. The logo and images in [assets/brand/](assets/brand/README.md) are not covered by the MIT license.

Not an official Minecraft product. Not approved by or associated with Mojang or Microsoft. Minecraft is a trademark of Mojang Synergies AB.

## Contributing

Maintainers and contributors: see [docs/development.md](docs/development.md).

## Documentation

| Where | What |
|---|---|
| [docs/install.md](docs/install.md) | Installing the command and the skills, and the commands at a glance |
| [docs/roadmap.md](docs/roadmap.md) | What is being built, in what order, and when it counts as done |
| [docs/decisions/](docs/decisions/README.md) | One record per decision |
| [docs/design/](docs/design/system-architecture.md) | The architecture and component designs, kept current with the implementation |
| [docs/evals/](docs/evals/) | Dated evaluations of external tools |
| [knowledge/](knowledge/) | How things work: versions, conversion, trimming, structure copying, testing worlds in Prism Launcher, debugging in game |
