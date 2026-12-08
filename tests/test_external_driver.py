"""The external-driver runner, against small driver scripts written for each test."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from minecraft_assistant.server import external
from minecraft_assistant.server.external import BadDriver, External
from minecraft_assistant.server.localhost import DriverFailed
from minecraft_assistant.settings import DriverSettings

DESCRIBE = {
    "ok": True, "protocol": 1, "name": "example", "version": "0.1.0",
    "steps": [{"step": "describe"}, {"step": "stop"}, {"step": "snapshot", "note": "instant"}],
}


def driver(tmp_path: Path, body: str, name: str = "example") -> Path:
    """A driver program: Python, given the request as `request` and the step as `step`."""
    program = tmp_path / "bin" / f"minecraft-assistant-driver-{name}"
    program.parent.mkdir(exist_ok=True)
    program.write_text(
        f"#!{sys.executable}\nimport json, sys, time\nstep = sys.argv[1]\nrequest = json.load(sys.stdin)\n{body}\n"
    )
    program.chmod(0o755)
    return program


def run(program: Path, **kwargs: object) -> External:
    return External("example", program, "family-survival", {"host": "you@example.com"}, {"folder": "/srv/a"}, **kwargs)  # type: ignore[arg-type]


def test_the_request_and_a_successful_result(tmp_path: Path) -> None:
    program = driver(tmp_path, "json.dump({'ok': True, 'request': request, 'step': step}, sys.stdout)")
    result = run(program).call("console", operation="20261208T150000Z", command="save-off")
    assert result["step"] == "console"
    assert result["request"] == {
        "protocol": 1, "step": "console", "server": "family-survival", "operation": "20261208T150000Z",
        "confirmed": False, "machine_settings": {"host": "you@example.com"}, "server_settings": {"folder": "/srv/a"},
        "command": "save-off",
    }


def test_an_outcome_that_isnt_ok(tmp_path: Path) -> None:
    program = driver(tmp_path, "json.dump({'ok': False, 'error': {'kind': 'unreachable', 'message': 'no route', 'retry': True}}, sys.stdout)")
    with pytest.raises(DriverFailed) as failed:
        run(program).call("stop")
    assert (failed.value.kind, str(failed.value), failed.value.retry) == ("unreachable", "no route", True)


def test_progress_lines_are_shown_as_they_come(tmp_path: Path) -> None:
    program = driver(tmp_path, "print('copying 50%', file=sys.stderr, flush=True)\nprint('copying 100%', file=sys.stderr)\njson.dump({'ok': True}, sys.stdout)")
    seen: list[str] = []
    assert run(program, on_progress=seen.append).call("snapshot") == {}
    assert seen == ["copying 50%", "copying 100%"]


@pytest.mark.parametrize(
    ("body", "error", "message"),
    [
        ("print('ssh: connection refused', file=sys.stderr)\nsys.exit(3)", DriverFailed,
         "the example driver's stop step failed: ssh: connection refused"),
        ("print('not json')", BadDriver, "the example driver's stop step didn't write one JSON object"),
        ("json.dump({'stopped': True}, sys.stdout)", BadDriver, "answered without ok: true or false"),
        ("json.dump({'ok': False, 'error': {'kind': 'oops'}}, sys.stdout)", BadDriver, "failed without a known error kind"),
        ("pass", BadDriver, "wrote nothing to stdout"),
    ],
)
def test_broken_answers(tmp_path: Path, body: str, error: type[Exception], message: str) -> None:
    with pytest.raises(error, match=message):
        run(driver(tmp_path, body)).call("stop")


def test_a_step_past_its_time_limit_is_stopped(tmp_path: Path) -> None:
    program = driver(tmp_path, "time.sleep(30)")
    with pytest.raises(DriverFailed, match="took longer than 1 seconds") as failed:
        run(program, time_limit=1).call("stop")
    assert failed.value.kind == "failed"


def test_reserved_names_cant_be_step_inputs(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="reserved names: server"):
        run(driver(tmp_path, "pass")).call("stop", server="other")


def test_describe(tmp_path: Path) -> None:
    found = run(driver(tmp_path, f"json.dump({DESCRIBE!r}, sys.stdout)")).describe()
    assert (found.protocol, found.name, found.version) == (1, "example", "0.1.0")
    assert [(s.step, s.note) for s in found.steps] == [("describe", None), ("stop", None), ("snapshot", "instant")]
    assert found.supports("stop") and not found.supports("restore")


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"protocol": 2}, "speaks protocol 2; this Minecraft Assistant speaks 1"),
        ({"protocol": None}, "doesn't say which protocol it speaks"),
        ({"steps": {"stop": {}}}, "steps aren't a list"),
        ({"steps": [{"step": "describe"}, {"step": "stop"}, {"step": "stop"}]}, "lists stop more than once"),
        ({"steps": [{"step": "stop"}]}, "doesn't list describe"),
    ],
)
def test_describe_refuses_a_driver_that_breaks_the_rules(tmp_path: Path, change: dict[str, object], message: str) -> None:
    answer = {**DESCRIBE, **change}
    with pytest.raises(BadDriver, match=message):
        run(driver(tmp_path, f"sys.stdout.write({json.dumps(answer)!r})")).describe()


def test_finding_drivers(tmp_path: Path) -> None:
    on_path = driver(tmp_path, "pass", "docker-ssh")
    named = tmp_path / "elsewhere" / "my-driver"
    named.parent.mkdir()
    named.write_text("#!/bin/sh\n")
    configured = {"panel": DriverSettings(path=str(named))}
    env = {"PATH": str(on_path.parent)}
    assert external.find("docker-ssh", {}, env) == on_path
    assert external.find("panel", configured, env) == named
    assert external.installed(env, configured) == {"docker-ssh": on_path, "panel": named}
    with pytest.raises(external.DriverNotFound, match="no minecraft-assistant-driver-other on the PATH"):
        external.find("other", configured, env)
    with pytest.raises(external.DriverNotFound, match="there's no file there"):
        external.find("gone", {"gone": DriverSettings(path=str(tmp_path / "missing"))}, env)
