# Development

For maintainers and contributors. Users should follow the [README](../README.md).
The working rules for agents and people are in [CLAUDE.md](../CLAUDE.md).

## Set up

You need [uv](https://docs.astral.sh/uv/), [Docker](https://docs.docker.com/get-docker/)
for the live tests, and [Claude Code](https://code.claude.com/) to work on the skills.

```bash
git clone https://github.com/ModernArcade/minecraft-assistant
cd minecraft-assistant
uv sync
uv run minecraft-assistant --help
```

On Windows, clone with `git config core.symlinks true` so the skill links in
`.claude/skills/` work.

## Test

```bash
uv run pytest                                            # unit tests
uv run mypy                                              # type check
MINECRAFT_ASSISTANT_LIVE_TESTS=1 uv run pytest -k live   # real Docker, servers, and tools
uv run python -m minecraft_assistant.schemas             # regenerate JSON Schemas after changing a model
```

The live tests pull `itzg/minecraft-server`, `itzg/minecraft-bedrock-server`,
and a Java runtime image, and download pinned Chunker and MCA Selector into
`~/.cache/minecraft-assistant`. They take a few minutes.

### Stand-ins in tests

Tests never touch the real environment: `tests/conftest.py` points the home,
data and settings folders at temporary ones for every test. To stand in for
something else, use whichever fits:

| Use | When | For example |
|---|---|---|
| Monkeypatch | the edge of the program: the environment, the network, outside commands | the home folder, Modrinth's responses, `docker pull` |
| Inject | what the code takes, or naturally could take, as a parameter | a driver in the context, `sleep`, `download` |
| A real stand-in | something that talks to us through a boundary we own | the fake driver program on the PATH, stand-in `docker` and `ssh` programs |

Never call `monkeypatch.undo()`: it also undoes the temporary folders, and the
test then runs against the real ones. A test enforces this.

## Work on the skills

The skills live in `skills/`, which is the only real copy. Each one is linked
from `.claude/skills/` with a relative symbolic link, so Claude Code loads
them whenever it runs in this repository, and picks up edits live.

To add a skill:

```bash
mkdir skills/minecraft-new-skill        # then write skills/minecraft-new-skill/SKILL.md
ln -s ../../skills/minecraft-new-skill .claude/skills/minecraft-new-skill
```

The tests check that every skill is linked, that its `name` matches its
folder, and that every `minecraft-assistant` command and flag it mentions
exists.

## Use your development copy from your worlds repository

To try your working copy on your own worlds, without installing the plugin:

```bash
uv tool install --editable /path/to/minecraft-assistant   # the command, always running your current code
cd ~/minecraft-worlds
claude --add-dir /path/to/minecraft-assistant             # loads the skills from .claude/skills/
```

An alias saves typing the flag each time:

```bash
alias mca-claude='claude --add-dir /path/to/minecraft-assistant'
```

## The plugin

This repository is a Claude Code plugin and its own marketplace:

- `.claude-plugin/plugin.json` describes the plugin. Its skills come from
  `skills/`, and the plugin root is the repository root, so the `knowledge/`
  and `docs/` pages that skills link to are included.
- `.claude-plugin/marketplace.json` lists the plugin, so users can install
  from `ModernArcade/minecraft-assistant` directly.

Check both before releasing:

```bash
claude plugin validate .
claude plugin validate .claude-plugin/marketplace.json
```

## Release

1. Update `version` in `pyproject.toml` and `.claude-plugin/plugin.json`. A
   test fails if they differ.
2. Run the unit tests, the live tests, and the plugin validation above.
3. Tag the release.

Pinned tools and images (Chunker, MCA Selector, `itzg/minecraft-server`, the
Java runtime) are bumped deliberately, each in its own change, only after
the live tests pass on the new version.

`src/minecraft_assistant/data/acceptable-losses.yaml` has no review schedule
and may not be complete. When a harmless entity type keeps turning up as
unexplained, add it, under both editions' names
([architecture: Acceptable losses](design/system-architecture.md#acceptable-losses)).
