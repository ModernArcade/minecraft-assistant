from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import Path

import pytest

from minecraft_assistant import worlds


@pytest.fixture(autouse=True)
def isolate_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Keep tests away from the real environment and current directory."""
    monkeypatch.delenv(worlds.ENV_VAR, raising=False)
    monkeypatch.delenv("MINECRAFT_STORAGE", raising=False)
    monkeypatch.setenv("MINECRAFT_ASSISTANT_CONFIG", str(tmp_path / "no-config.yaml"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    if os.environ.get("MINECRAFT_ASSISTANT_LIVE_TESTS") != "1":
        monkeypatch.setenv("MINECRAFT_ASSISTANT_CACHE", str(tmp_path / "cache"))
        # Anything that falls back to the home folder lands here instead. Live
        # tests keep the real home, which Docker needs for its settings.
        monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.chdir(tmp_path)


@pytest.fixture
def make_worlds_repo(tmp_path: Path) -> Callable[..., Path]:
    def make(name: str = "minecraft-worlds", marker: str | None = "schema_version: 1\n") -> Path:
        root = tmp_path / name
        root.mkdir(parents=True)
        if marker is not None:
            (root / worlds.MARKER).write_text(marker, encoding="utf-8")
        return root

    return make
