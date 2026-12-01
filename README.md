# Minecraft Assistant

![Minecraft Assistant: AI help for managing your Minecraft worlds. Convert Bedrock worlds to Java, trim worlds, check any world loads cleanly, move builds between worlds, save builds to share, and back up worlds you can trust, with AI guiding you along the way.](assets/brand/minecraft-assistant-intro.png)

A management toolkit, knowledge base, and set of agent skills for managing Minecraft environments. It builds on established Minecraft tools such as packwiz, Prism Launcher, `itzg/minecraft-server`, Chunker, MCA Selector, and WorldEdit.

The assistant holds the intelligence and the tooling. Your own world records, structures, and settings live in a separate **[worlds repository](https://github.com/ModernArcade/minecraft-worlds-starter)** that you own.

## What you can do

- **Convert Bedrock worlds to Java.** Before converting, you see what won't survive, such as villagers and pets, with real counts from your world. Afterwards, the holes and unknown items converters leave behind are found and fixed.
- **Trim worlds.** Clear out junk and old terrain so it regenerates fresh, and save disk space, while your bases stay protected.
- **Check any world loads cleanly**, on a real, throwaway Minecraft server.
- **Move builds between worlds**, and save them as schematics to share.
- **Back up worlds you can trust.** Every file is checksummed, and any backup can be verified later.
- **Find out what's wrong.** See what's stored around a hole in the ground, or which items Java will delete and where they are.

## Why use it

- **Your worlds are never at risk.** Every operation works on a verified copy, and anything that changes a world starts with a backup. The original is only ever read.
- **Proof, not hope.** Each job ends by opening the result on a real Minecraft server and reporting what passed, and plainly what wasn't tested.
- **Expert help built in.** Ask Claude in plain language, and it walks you through each job, including the parts you do in game. No file formats or server commands to learn.
- **It catches what other tools miss.** Conversions are checked for holes to the void, items Java would delete, and lost mobs, so nothing disappears silently.
- **Open, and yours.** Free and open source, built on tools the Minecraft community already trusts. Your world records live in your own repository.

## Get started

Install the command and the Claude Code skills by following [the install guide](docs/install.md). Then start Claude Code in your worlds repository and ask for what you want, such as "convert my old Bedrock world to Java" or "help me trim my survival world".

## Coming next

Repairing broken worlds, and managing all your servers and modpacks in one place. See the [roadmap](docs/roadmap.md).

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
