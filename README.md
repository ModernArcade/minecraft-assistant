# Minecraft Assistant

A knowledge base, management toolkit, and set of Agent Skills for managing Minecraft environments. It builds on established Minecraft tools such as packwiz, Prism Launcher, `itzg/minecraft-server`, Chunker, MCA Selector, and WorldEdit, and does not replace them.

The assistant holds the intelligence and the tooling. Your own servers, modpacks, and world records live in a separate **worlds repository** that you own.

## Status

Early development. Working today: inspecting, snapshotting, copying, recording, and load-testing worlds, and converting Bedrock worlds to Java. Trimming and structure copying are next.

The first milestones deliver three safe, verified Java world workflows ([roadmap: MVP](docs/roadmap.md#mvp)):

1. Convert a Bedrock world to Java.
2. Trim a Java world.
3. Copy structures between Java worlds.

## Development

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run minecraft-assistant --help
uv run minecraft-assistant worlds check --worlds examples/minecraft-worlds
uv run pytest
```

## Documentation

| Where | What |
|---|---|
| [docs/roadmap.md](docs/roadmap.md) | What is being built, in what order, and when it counts as done |
| [docs/decisions/](docs/decisions/README.md) | One record per decision |
| [docs/design/](docs/design/system-architecture.md) | The architecture and component designs, kept current with the implementation |
| [docs/evals/](docs/evals/) | Dated evaluations of external tools |
