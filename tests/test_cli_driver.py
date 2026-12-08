"""driver list and driver check, with drivers written for the test."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

from minecraft_assistant.cli import run
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, EXIT_FAILED, EXIT_OK

TESTS = Path(__file__).parent


def invoke(capsys: pytest.CaptureFixture[str], *args: str) -> tuple[int, str, str]:
    code = run(list(args))
    out, err = capsys.readouterr()
    return code, out, err


@pytest.fixture
def drivers(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    folder = tmp_path / "bin"
    folder.mkdir()
    good = folder / "minecraft-assistant-driver-fake"
    good.write_text(f"#!{sys.executable}\nimport sys\nsys.path.insert(0, {str(TESTS)!r})\nimport fake_driver\nfake_driver.main()\n")
    broken = folder / "minecraft-assistant-driver-future"
    broken.write_text(f"#!{sys.executable}\nimport json, sys\njson.dump({{'ok': True, 'protocol': 2, 'steps': []}}, sys.stdout)\n")
    for program in (good, broken):
        program.chmod(0o755)
    monkeypatch.setenv("PATH", f"{folder}:{os.environ['PATH']}")
    (tmp_path / "no-config.yaml").write_text(f"drivers:\n  fake:\n    settings:\n      root: {tmp_path / 'remote'}\n")
    return folder


def test_list(capsys: pytest.CaptureFixture[str], drivers: Path) -> None:
    code, out, err = invoke(capsys, "driver", "list", "--json")
    assert (code, err) == (EXIT_OK, "")
    found = {d["name"]: d for d in json.loads(out)["drivers"]}
    assert list(found)[0] == "localhost"
    assert {"fake", "future", "docker-ssh"} <= set(found), "docker-ssh is installed with Minecraft Assistant"
    assert found["localhost"]["built_in"] is True and found["localhost"]["program"] is None
    assert found["fake"] == {**found["fake"], "built_in": False, "program": str(drivers / "minecraft-assistant-driver-fake"),
                             "protocol": 1, "version": "1.0", "messages": []}
    assert {"step": "placement"} in found["fake"]["steps"]
    assert found["future"]["messages"] == [{
        "level": "error", "source": "minecraft-assistant",
        "text": "the future driver speaks protocol 2; this Minecraft Assistant speaks 1. "
                "Update Minecraft Assistant, or use an older version of the driver",
    }]
    assert list(found["fake"]) == ["name", "built_in", "program", "protocol", "version", "steps", "messages"]


def test_list_for_people(capsys: pytest.CaptureFixture[str], drivers: Path) -> None:
    code, out, err = invoke(capsys, "driver", "list")
    assert (code, out) == (EXIT_OK, "")
    lines = err.splitlines()
    assert lines[0] == "Drivers"
    assert f"  fake  {drivers / 'minecraft-assistant-driver-fake'}  version 1.0" in lines
    assert any(line.startswith("    error: the future driver speaks protocol 2") for line in lines)


def test_check(capsys: pytest.CaptureFixture[str], drivers: Path) -> None:
    code, out, err = invoke(capsys, "driver", "check", "fake")
    assert (code, out) == (EXIT_OK, "")
    assert err.splitlines()[0] == "The fake driver works"
    code, out, err = invoke(capsys, "driver", "check", "future", "--json")
    assert (code, err) == (EXIT_FAILED, "")
    assert json.loads(out)["messages"][0]["level"] == "error"
    code, out, err = invoke(capsys, "driver", "check", "future")
    assert err.splitlines()[0] == "The future driver has problems"


def test_check_a_driver_that_isnt_there(capsys: pytest.CaptureFixture[str], drivers: Path) -> None:
    code, out, err = invoke(capsys, "driver", "check", "nowhere")
    assert (code, out) == (EXIT_CANNOT_RUN, "")
    assert err.splitlines() == [
        "No such driver",
        "  there's no minecraft-assistant-driver-nowhere on the PATH, and the settings file names no path for it",
    ]
