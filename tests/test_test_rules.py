"""Rules for the tests themselves."""

from __future__ import annotations

import re
from pathlib import Path

TESTS = Path(__file__).parent


def test_no_test_undoes_the_safe_environment() -> None:
    """monkeypatch.undo() also undoes conftest's temporary home, data and settings folders."""
    offenders = [
        f"{path.name}:{number}"
        for path in sorted(TESTS.glob("*.py"))
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1)
        if re.match(r"\s*[\w.]*monkeypatch\.undo\(\)", line)
    ]
    assert not offenders, f"monkeypatch.undo() in {offenders}"
