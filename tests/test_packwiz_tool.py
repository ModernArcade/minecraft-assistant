from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pytest

from minecraft_assistant import tools


@pytest.fixture(autouse=True)
def cache(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv(tools.CACHE_ENV_VAR, str(tmp_path / "cache"))
    return tmp_path / "cache"


def test_a_cached_packwiz_is_used_without_building(monkeypatch: pytest.MonkeyPatch) -> None:
    path = tools.packwiz_path()
    path.parent.mkdir(parents=True)
    path.write_text("built earlier")
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: pytest.fail("should not build"))
    assert tools.ensure_packwiz() == path


def test_the_build_is_pinned_and_verified_by_go(tmp_path: Path) -> None:
    command = tools.build_command(tmp_path, "darwin", "arm64")
    assert tools.GO_IMAGE.startswith("golang@sha256:")
    assert tools.GO_IMAGE in command
    assert "GOOS=darwin" in command and "GOARCH=arm64" in command and "CGO_ENABLED=0" in command
    assert f"github.com/packwiz/packwiz@{tools.PACKWIZ_VERSION}" in command[-1]
    assert f"type=bind,source={tmp_path},target=/out" in command


def test_a_build_puts_the_program_in_the_cache(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_run(command: list[str], **_: Any) -> subprocess.CompletedProcess[str]:
        out = Path(command[command.index("--mount") + 1].split(",")[1].removeprefix("source="))
        (out / "packwiz").write_text("program")
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(subprocess, "run", fake_run)
    path = tools.ensure_packwiz()
    assert path.read_text() == "program"
    assert path.stat().st_mode & 0o111
    assert [p.name for p in path.parent.iterdir()] == [path.name]


def test_a_failed_build_says_why_and_leaves_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        subprocess, "run",
        lambda command, **_: subprocess.CompletedProcess(command, 1, "", "go: module lookup disabled\n"),
    )
    with pytest.raises(tools.ToolBuildFailed, match="go: module lookup disabled"):
        tools.ensure_packwiz()
    assert list(tools.packwiz_path().parent.iterdir()) == []


def test_without_building_a_missing_packwiz_is_reported() -> None:
    with pytest.raises(tools.ToolBuildFailed, match="not in the cache"):
        tools.ensure_packwiz(build=False)
