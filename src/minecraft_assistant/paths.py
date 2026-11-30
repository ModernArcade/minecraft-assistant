"""Path safety: keep reads and writes inside the locations a caller supplied."""

from __future__ import annotations

from pathlib import Path


class PathEscape(Exception):
    """A path resolves outside the root it must stay within."""

    def __init__(self, path: Path, root: Path) -> None:
        super().__init__(f"{path} is outside {root}")
        self.path = path
        self.root = root


class OutputNotEmpty(Exception):
    """An output directory already has content that would be overwritten."""

    def __init__(self, path: Path) -> None:
        super().__init__(f"{path} is not empty")
        self.path = path


def resolve_within(root: Path, candidate: str | Path) -> Path:
    """Resolve ``candidate`` against ``root`` and refuse anything that escapes it.

    Symbolic links are resolved first, so a link pointing outside ``root`` is
    an escape even when its own path is inside.
    """
    base = root.resolve()
    target = (base / candidate).resolve()
    if not target.is_relative_to(base):
        raise PathEscape(target, base)
    return target


def prepare_output_dir(path: Path) -> Path:
    """Create ``path`` if missing; refuse one that already has content."""
    target = path.resolve()
    if target.exists() and any(target.iterdir()):
        raise OutputNotEmpty(target)
    target.mkdir(parents=True, exist_ok=True)
    return target
