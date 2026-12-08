"""Messages in the shared report format: ``{level, source, file?, text}``.

The same shape as the ``messages`` of evidence records, so every ``--json``
report reads messages one way. ``file`` is relative to the worlds repository.
"""

from __future__ import annotations

from typing import Literal

Level = Literal["error", "warning"]


def message(level: Level, text: str, file: str | None = None, source: str = "minecraft-assistant") -> dict[str, str]:
    entry = {"level": level, "source": source}
    if file:
        entry["file"] = file
    entry["text"] = text
    return entry


def line(entry: dict[str, str]) -> str:
    """One message as a line for people: errors plain, warnings marked."""
    where = f"{entry['file']}: " if "file" in entry else ""
    prefix = "warning: " if entry["level"] == "warning" else ""
    return f"{prefix}{where}{entry['text']}"
