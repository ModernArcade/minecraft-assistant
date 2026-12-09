"""Every relative link in the documentation resolves to a file and heading."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

import click
import pytest

from minecraft_assistant.cli import cli

ROOT = Path(__file__).resolve().parents[1]
DOCS = sorted(
    [
        *ROOT.glob("docs/**/*.md"),
        *ROOT.glob("skills/**/*.md"),
        *ROOT.glob("knowledge/**/*.md"),
        ROOT / "README.md",
        ROOT / "CLAUDE.md",
    ]
)
GUIDES = sorted([*ROOT.glob("skills/**/*.md"), *ROOT.glob("knowledge/**/*.md"), ROOT / "docs" / "install.md", ROOT / "README.md"])
LINK = re.compile(r"\]\(([^)\s]+)\)")


def slug(heading: str) -> str:
    text = re.sub(r"[^\w\- ]", "", heading.strip().lower())
    return text.replace(" ", "-")


def anchors(path: Path) -> set[str]:
    seen: Counter[str] = Counter()
    found: set[str] = set()
    in_code = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("```"):
            in_code = not in_code
        match = None if in_code else re.match(r"^#{1,6} (.*)$", line)
        if match:
            base = slug(match.group(1))
            found.add(base if not seen[base] else f"{base}-{seen[base]}")
            seen[base] += 1
    return found


@pytest.mark.parametrize("doc", DOCS, ids=lambda p: str(p.relative_to(ROOT)))
def test_relative_links_resolve(doc: Path) -> None:
    broken = []
    prose = re.sub(r"^```.*?^```", "", doc.read_text(encoding="utf-8"), flags=re.M | re.S)
    for target in LINK.findall(prose):
        if target.startswith(("http://", "https://", "mailto:")):
            continue
        path, _, anchor = target.partition("#")
        resolved = (doc.parent / path).resolve() if path else doc
        if not resolved.exists():
            broken.append(target)
        elif anchor and resolved.suffix == ".md" and anchor not in anchors(resolved):
            broken.append(target)
    assert not broken, f"broken links in {doc.relative_to(ROOT)}: {broken}"


def test_headings_are_not_numbered() -> None:
    numbered = [
        f"{doc.relative_to(ROOT)}: {line}"
        for doc in DOCS
        if "decisions" not in doc.parts
        for line in doc.read_text(encoding="utf-8").splitlines()
        if re.match(r"^#{1,6} (\d+(\.\d+)*\.? |Part [IVXL]+ —)", line)
    ]
    assert not numbered


COMMAND = re.compile(r"`(minecraft-assistant [^`]+)`")


@pytest.mark.parametrize("guide", GUIDES, ids=lambda p: str(p.relative_to(ROOT)))
def test_guides_only_mention_real_commands_and_flags(guide: Path) -> None:
    problems = []
    for text in COMMAND.findall(guide.read_text(encoding="utf-8")):
        words = text.split()[1:]
        target: click.Command = cli
        while isinstance(target, click.Group) and words and words[0] in target.commands:
            target = target.commands[words.pop(0)]
        if isinstance(target, click.Group):
            if words not in (["--help"], ["-h"]):
                problems.append(f"{text}: no such command")
            continue
        known = {opt for param in target.params for opt in param.opts} | {"--help", "-h"}
        problems += [f"{text}: unknown flag {w}" for w in words if w.startswith("--") and w not in known]
    assert not problems


@pytest.mark.parametrize("skill", sorted(ROOT.glob("skills/*/SKILL.md")), ids=lambda p: p.parent.name)
def test_skill_frontmatter(skill: Path) -> None:
    text = skill.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n", text, flags=re.S)
    assert match, "SKILL.md must start with YAML frontmatter"
    fields = dict(line.split(": ", 1) for line in match.group(1).splitlines() if ": " in line)
    assert fields.get("name") == skill.parent.name
    assert len(fields.get("description", "")) > 50


@pytest.mark.parametrize("page", sorted(ROOT.glob("knowledge/*.md")), ids=lambda p: p.name)
def test_knowledge_pages_are_dated_and_sourced(page: Path) -> None:
    lines = page.read_text(encoding="utf-8").splitlines()
    assert lines[0].startswith("# ")
    assert re.match(r"\*\*Checked:\*\* \d{4}-\d\d-\d\d, against .+", lines[2]), "line 3 must be the Checked date"
    assert lines[3].startswith("**Upstream:** [") and "](http" in lines[3], "line 4 must link upstream"


def test_every_skill_is_linked_for_claude_code() -> None:
    skills = sorted(p.name for p in (ROOT / "skills").iterdir() if (p / "SKILL.md").is_file())
    links = ROOT / ".claude" / "skills"
    for name in skills:
        link = links / name
        assert link.is_symlink(), f"missing link .claude/skills/{name}"
        assert link.readlink() == Path("../../skills") / name, f"{link} must be a relative link"
    assert sorted(p.name for p in links.iterdir()) == skills


def test_plugin_version_matches_package_version() -> None:
    import json
    import tomllib

    plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())
    package = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    assert plugin["version"] == package
    marketplace = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
    assert [p["name"] for p in marketplace["plugins"]] == [plugin["name"]]
