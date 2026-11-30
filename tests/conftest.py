from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

from minecraft_assistant import worlds


@pytest.fixture(autouse=True)
def isolate_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Keep tests away from the real environment and current directory."""
    monkeypatch.delenv(worlds.ENV_VAR, raising=False)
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
