"""The settings file and resolution order: flag, environment, settings file, default."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest
from worldgen import make_java_world

from minecraft_assistant import settings
from minecraft_assistant.cli import run
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, EXIT_OK
from minecraft_assistant.world import records


@pytest.fixture
def config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Callable[[str], Path]:
    def write(text: str) -> Path:
        path = tmp_path / "config" / "config.yaml"
        path.parent.mkdir(exist_ok=True)
        path.write_text(text)
        monkeypatch.setenv(settings.CONFIG_ENV_VAR, str(path))
        return path

    return write


def test_missing_file_means_defaults(tmp_path: Path) -> None:
    assert settings.load({settings.CONFIG_ENV_VAR: str(tmp_path / "none.yaml")}) == settings.Settings()


def test_default_location_honours_xdg(tmp_path: Path) -> None:
    assert settings.config_path({"XDG_CONFIG_HOME": str(tmp_path)}) == tmp_path / "minecraft-assistant" / "config.yaml"


def test_empty_file_means_defaults(config: Callable[[str], Path]) -> None:
    config("")
    assert settings.load() == settings.Settings()


@pytest.mark.parametrize(
    ("text", "problem"),
    [
        ("worldz: ~/x\n", "worldz: unknown setting"),
        ("minecraft_eula: yes\n", "minecraft_eula: the only accepted value is accepted"),
        ("- 1\n", "must be a mapping of settings"),
        ("worlds: [\n", "not valid YAML"),
    ],
)
def test_invalid_settings_are_refused(
    config: Callable[[str], Path], capsys: pytest.CaptureFixture[str], text: str, problem: str
) -> None:
    path = config(text)
    code = run(["worlds", "check"])
    err = capsys.readouterr().err
    assert code == EXIT_CANNOT_RUN
    assert err.splitlines()[:2] == ["Settings file has problems", f"  {path}"]
    assert any(problem in line for line in err.splitlines())


def test_worlds_from_settings_file(
    config: Callable[[str], Path], capsys: pytest.CaptureFixture[str], make_worlds_repo: Callable[..., Path]
) -> None:
    repo = make_worlds_repo()
    config(f"worlds: {repo}\n")
    assert run(["worlds", "check"]) == EXIT_OK
    assert "settings file" in capsys.readouterr().err


def test_flag_beats_env_beats_settings(
    config: Callable[[str], Path],
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    make_worlds_repo: Callable[..., Path],
) -> None:
    from_config, from_env, from_flag = make_worlds_repo("c"), make_worlds_repo("e"), make_worlds_repo("f")
    config(f"worlds: {from_config}\n")
    monkeypatch.setenv("MINECRAFT_WORLDS", str(from_env))
    run(["worlds", "check", "--json"])
    assert '"source": "env"' in capsys.readouterr().out
    run(["worlds", "check", "--json", "--worlds", str(from_flag)])
    assert '"source": "flag"' in capsys.readouterr().out


def test_storage_from_settings_file(
    config: Callable[[str], Path], capsys: pytest.CaptureFixture[str], make_worlds_repo: Callable[..., Path], tmp_path: Path
) -> None:
    repo = make_worlds_repo()
    world = make_java_world(tmp_path / "storage" / "family-survival")
    config(f"worlds: {repo}\nstorage: {tmp_path / 'storage'}\n")
    assert run(["world", "add", str(world), "--id", "family-survival"]) == EXIT_OK
    assert records.load(records.record_path(repo, "family-survival")).location == "family-survival"


def test_eula_accepted_in_settings_file(config: Callable[[str], Path], capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    world = make_java_world(tmp_path / "w")
    config("minecraft_eula: accepted\n")
    run(["world", "test", str(world), "--minecraft", "1.20.1"])
    assert "EULA" not in capsys.readouterr().err, "the EULA check must pass via the settings file"
