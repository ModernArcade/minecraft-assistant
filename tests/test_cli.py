"""CLI behavior: help pages, exit codes, output streams, and message shapes."""

from __future__ import annotations

import json
import re
import shlex
from collections.abc import Callable, Iterator
from pathlib import Path

import click
import pytest

from minecraft_assistant.cli import cli, run
from minecraft_assistant.cli.base import HelpCommand, HelpGroup
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, EXIT_FAILED, EXIT_OK


def invoke(capsys: pytest.CaptureFixture[str], *args: str) -> tuple[int, str, str]:
    code = run(list(args))
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def all_commands(
    command: click.Command, path: tuple[str, ...] = ()
) -> Iterator[tuple[tuple[str, ...], click.Command]]:
    yield path, command
    if isinstance(command, click.Group):
        for name, sub in command.commands.items():
            yield from all_commands(sub, (*path, name))


COMMANDS = list(all_commands(cli))


def test_bare_invocation_prints_help(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, err = invoke(capsys)
    assert code == EXIT_OK
    assert out.startswith("A knowledge base")
    assert err == ""


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = invoke(capsys, "--version")
    assert code == EXIT_OK
    assert re.fullmatch(r"minecraft-assistant \d+\.\d+\.\d+\n", out)


@pytest.mark.parametrize(("path", "command"), COMMANDS, ids=lambda v: " ".join(v) if isinstance(v, tuple) else "")
def test_every_command_has_a_complete_help_page(
    capsys: pytest.CaptureFixture[str], path: tuple[str, ...], command: click.Command
) -> None:
    assert isinstance(command, (HelpCommand, HelpGroup))
    code, out, err = invoke(capsys, *path, "--help")
    assert code == EXIT_OK and err == ""
    sections = re.findall(r"^([A-Z][A-Z ]+)$", out, flags=re.M)
    assert sections[0] == "USAGE"
    assert "EXAMPLES" in sections
    if isinstance(command, HelpGroup):
        listed = set(re.findall(r"^  (\S+)\s{2,}", out.split("FLAGS")[0].split("USAGE")[1], flags=re.M))
        assert listed - {"minecraft-assistant"} == set(command.commands)
    else:
        assert sections[-1] == "EXIT CODES"
        flags = {opt for param in command.params for opt in param.opts if opt.startswith("--")}
        assert flags | {"--help"} == set(re.findall(r"(--[a-z][a-z-]*)", out.split("FLAGS")[1].split("EXAMPLES")[0]))
    assert "`" not in out


@pytest.mark.parametrize(("path", "command"), COMMANDS, ids=lambda v: " ".join(v) if isinstance(v, tuple) else "")
def test_help_examples_name_real_commands_and_flags(
    capsys: pytest.CaptureFixture[str], path: tuple[str, ...], command: click.Command
) -> None:
    _, out, _ = invoke(capsys, *path, "--help")
    examples = re.findall(r"^  \$ (.+)$", out, flags=re.M)
    assert examples
    for example in examples:
        words = shlex.split(example)
        assert words[0] == "minecraft-assistant"
        target: click.Command = cli
        args = words[1:]
        while isinstance(target, click.Group) and args and args[0] in target.commands:
            target = target.commands[args.pop(0)]
        known = {opt for param in target.params for opt in param.opts}
        assert all(arg in known for arg in args if re.match(r"--?[a-z]", arg)), example


def test_unknown_command_suggests_and_cannot_run(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, err = invoke(capsys, "wrolds")
    assert code == EXIT_CANNOT_RUN
    assert out == ""
    assert err.splitlines() == [
        "Unknown command wrolds",
        "  did you mean worlds",
        "See the commands with:",
        "  minecraft-assistant --help",
    ]


def test_unknown_flag_suggests_and_cannot_run(capsys: pytest.CaptureFixture[str]) -> None:
    code, _, err = invoke(capsys, "worlds", "check", "--wrlds", "x")
    assert code == EXIT_CANNOT_RUN
    assert err.splitlines() == [
        "Unknown flag --wrlds",
        "  did you mean --worlds",
        "See the flags with:",
        "  minecraft-assistant worlds check --help",
    ]


def test_missing_worlds_repository_names_the_fix(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, err = invoke(capsys, "worlds", "check")
    assert code == EXIT_CANNOT_RUN
    assert out == ""
    lines = err.splitlines()
    assert lines[0] == "No worlds repository found"
    assert lines[-2:] == ["Point at one with:", "  minecraft-assistant worlds check --worlds <path>"]


def test_folder_without_marker_states_the_condition(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    code, _, err = invoke(capsys, "worlds", "check", "--worlds", str(tmp_path))
    assert code == EXIT_CANNOT_RUN
    assert err.splitlines()[0] == "Not a worlds repository"
    assert err.splitlines()[-1] == "A worlds repository is a folder that contains minecraft-worlds.yaml."


def test_check_reports_on_stderr_only(
    capsys: pytest.CaptureFixture[str], make_worlds_repo: Callable[..., Path]
) -> None:
    code, out, err = invoke(capsys, "worlds", "check", "--worlds", str(make_worlds_repo()))
    assert code == EXIT_OK
    assert out == ""
    assert err.splitlines()[0] == "Worlds repository is valid"


def test_check_json_is_data_on_stdout(
    capsys: pytest.CaptureFixture[str], make_worlds_repo: Callable[..., Path]
) -> None:
    root = make_worlds_repo(marker="schema_version: 2\n")
    code, out, err = invoke(capsys, "worlds", "check", "--worlds", str(root), "--json")
    assert code == EXIT_FAILED
    assert err == ""
    payload = json.loads(out)
    assert payload["valid"] is False
    assert payload["source"] == "flag"
    assert payload["messages"] == [
        {
            "level": "error",
            "source": "minecraft-assistant",
            "file": "minecraft-worlds.yaml",
            "text": "schema_version 2: this version of minecraft-assistant reads 1",
        }
    ]


def test_check_finds_repository_from_current_folder(
    capsys: pytest.CaptureFixture[str],
    make_worlds_repo: Callable[..., Path],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = make_worlds_repo()
    monkeypatch.chdir(root)
    code, _, err = invoke(capsys, "worlds", "check")
    assert code == EXIT_OK
    assert "found from the current folder" in err


def _repo_with_server(make_worlds_repo: Callable[..., Path], folder: str, extra: str = "") -> Path:
    root = make_worlds_repo()
    world = root / "worlds" / "family-survival"
    world.mkdir(parents=True)
    (world / "world.yaml").write_text("schema_version: 1\nid: family-survival\nedition: java\n")
    server = root / "servers" / folder
    server.mkdir(parents=True)
    (server / "blueprint.yaml").write_text(
        "schema_version: 1\nid: family-survival\nminecraft:\n  edition: java\n  version: \"1.21.1\"\n"
        "world: family-survival\nexpects:\n  memory: 3G\n  ports:\n    - {port: 25565, protocol: tcp}\n" + extra
    )
    return root


def test_check_lists_server_warnings_and_stays_valid(
    capsys: pytest.CaptureFixture[str], make_worlds_repo: Callable[..., Path]
) -> None:
    root = _repo_with_server(make_worlds_repo, "survival")
    code, out, err = invoke(capsys, "worlds", "check", "--worlds", str(root))
    assert (code, out) == (EXIT_OK, "")
    lines = err.splitlines()
    assert lines[0] == "Worlds repository is valid"
    assert lines[-1] == "  warning: servers/survival/blueprint.yaml: the folder is survival but the id is family-survival"


def test_check_fails_on_a_server_error(
    capsys: pytest.CaptureFixture[str], make_worlds_repo: Callable[..., Path]
) -> None:
    root = _repo_with_server(make_worlds_repo, "family-survival", "settings:\n  server-port: 25566\n")
    code, out, err = invoke(capsys, "worlds", "check", "--worlds", str(root))
    assert (code, out) == (EXIT_FAILED, "")
    lines = err.splitlines()
    assert lines[0] == "Worlds repository has problems"
    assert lines[-1] == (
        "  servers/family-survival/blueprint.yaml: settings: server-port can't be set here: "
        "ports go in expects.ports; exposing them is the infrastructure's job"
    )
    code, out, _ = invoke(capsys, "worlds", "check", "--worlds", str(root), "--json")
    assert code == EXIT_FAILED
    payload = json.loads(out)
    assert payload["valid"] is False
    assert payload["messages"] == [
        {
            "level": "error",
            "source": "minecraft-assistant",
            "file": "servers/family-survival/blueprint.yaml",
            "text": "settings: server-port can't be set here: ports go in expects.ports; "
            "exposing them is the infrastructure's job",
        }
    ]
