"""config show: every setting, its value, and where the value comes from."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from minecraft_assistant import settings
from minecraft_assistant.cli import run
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, EXIT_OK


def invoke(capsys: pytest.CaptureFixture[str], *args: str) -> tuple[int, str, str]:
    code = run(list(args))
    out, err = capsys.readouterr()
    return code, out, err


def test_defaults_when_there_is_no_file(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    code, out, err = invoke(capsys, "config", "show")
    assert (code, err) == (EXIT_OK, "")
    scratch = str(tmp_path / "cache" / "scratch")
    data = tmp_path / "data" / "minecraft-assistant"
    snapshots, conversions = str(data / "snapshots"), str(data / "conversions")
    width = len(conversions)
    system_tmp = "the system's temporary folder"
    assert out.splitlines() == [
        f"config file  {tmp_path / 'no-config.yaml'}  (not found: defaults apply)",
        f"this computer  no id yet: one is made the first time a server is deployed here  ({tmp_path / 'machine.yaml'})",
        "",
        f"worlds                      {'found by searching up from the current folder'.ljust(width)}  default",
        "storage                     not set",
        f"tmp_dir                     {system_tmp.ljust(width)}  default",
        f"scratch_dir                 {scratch.ljust(width)}  default",
        f"snapshots_dir               {snapshots.ljust(width)}  default",
        f"conversions_dir             {conversions.ljust(width)}  default",
        "minecraft_eula              not set",
        "minecraft_player            not set",
        "test_run_mode               not set",
        f"schematics_dir              {'structures/ in the worlds repository'.ljust(width)}  default",
        f"max_forced_chunks           {'256'.ljust(width)}  default",
        f"trim.min_inhabited_minutes  {'5'.ljust(width)}  default",
        f"trim.buffer_blocks          {'32'.ljust(width)}  default",
    ]


def test_json_names_where_each_value_comes_from(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    path = tmp_path / "config.yaml"
    path.write_text(
        "worlds: ~/from-file\nscratch_dir: ~/scratch\nminecraft_eula: accepted\ntrim:\n  buffer_blocks: 8\n"
    )
    monkeypatch.setenv(settings.CONFIG_ENV_VAR, str(path))
    monkeypatch.setenv("MINECRAFT_WORLDS", str(tmp_path / "from-env"))
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    code, out, err = invoke(capsys, "config", "show", "--json")
    assert (code, err) == (EXIT_OK, "")
    assert json.loads(out) == {
        "file": str(path),
        "file_exists": True,
        "settings": {
            "worlds": {"value": str(tmp_path / "from-env"), "source": "environment"},
            "storage": {"value": None, "source": "unset"},
            "tmp_dir": {"value": None, "source": "default", "note": "the system's temporary folder"},
            "scratch_dir": {"value": str((tmp_path / "home" / "scratch").resolve()), "source": "file"},
            "snapshots_dir": {"value": str(tmp_path / "data" / "minecraft-assistant" / "snapshots"), "source": "default"},
            "conversions_dir": {"value": str(tmp_path / "data" / "minecraft-assistant" / "conversions"), "source": "default"},
            "minecraft_eula": {"value": "accepted", "source": "file"},
            "minecraft_player": {"value": None, "source": "unset"},
            "test_run_mode": {"value": None, "source": "unset"},
            "schematics_dir": {"value": None, "source": "default", "note": "structures/ in the worlds repository"},
            "max_forced_chunks": {"value": 256, "source": "default"},
            "trim.min_inhabited_minutes": {"value": 5, "source": "default"},
            "trim.buffer_blocks": {"value": 8, "source": "file"},
        },
        "machine": {"file": str(tmp_path / "machine.yaml"), "id": None, "name": None},
    }
    assert not (tmp_path / "machine.yaml").exists(), "showing settings makes no files"


def test_this_computer_is_shown_once_it_has_an_id(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    (tmp_path / "machine.yaml").write_text("id: a1b2c3d4e5f6\nname: gaming PC\n")
    code, out, err = invoke(capsys, "config", "show")
    assert out.splitlines()[1] == f"this computer  id a1b2c3d4e5f6, called gaming PC  ({tmp_path / 'machine.yaml'})"


def test_an_id_is_made_once_and_kept(tmp_path: Path) -> None:
    from minecraft_assistant import machine

    first = machine.this_machine()
    assert len(first.id) == 12 and first.name is None and str(first) == first.id
    assert machine.this_machine() == first, "the same id every time"
    assert "name:" in (tmp_path / "machine.yaml").read_text(), "the file says where a name goes"
    assert machine.is_this_machine(first.id) and not machine.is_this_machine("0f0f0f0f0f0f")


def test_the_environment_is_named_in_the_listing(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("MINECRAFT_STORAGE", str(tmp_path / "storage"))
    _, out, _ = invoke(capsys, "config", "show")
    storage = next(line for line in out.splitlines() if line.startswith("storage "))
    assert storage.split() == ["storage", str(tmp_path / "storage"), "environment", "MINECRAFT_STORAGE"]


def test_every_setting_the_file_accepts_is_listed(capsys: pytest.CaptureFixture[str]) -> None:
    _, out, _ = invoke(capsys, "config", "show", "--json")
    accepted = set(settings.Settings.model_fields) - {"schema_version", "trim", "drivers"}  # drivers: driver list
    accepted |= {f"trim.{name}" for name in settings.TrimSettings.model_fields}
    assert set(json.loads(out)["settings"]) == accepted


def test_a_broken_file_is_refused(capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    path = tmp_path / "config.yaml"
    path.write_text("scratch: ~/typo\n")
    monkeypatch.setenv(settings.CONFIG_ENV_VAR, str(path))
    code, out, err = invoke(capsys, "config", "show")
    assert (code, out) == (EXIT_CANNOT_RUN, "")
    assert err.splitlines()[:3] == ["Settings file has problems", f"  {path}", "  scratch: unknown setting"]
