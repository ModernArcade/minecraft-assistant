"""MCA Selector selection files: one chunk set per file.

Each line is ``rx;rz`` (a whole region of 32×32 chunks) or ``rx;rz;cx;cz``
(one chunk, in absolute chunk coordinates). An optional first line,
``inverted``, means "everything except these"; protection never accepts it,
because "everything except" can't be turned into a fixed set of chunks.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from minecraft_assistant.world.coords import REGION_CHUNKS

Chunk = tuple[int, int]


class SelectionInvalid(Exception):
    def __init__(self, path: Path, line: int, reason: str) -> None:
        super().__init__(f"{path}, line {line}: {reason}")
        self.path = path
        self.line = line
        self.reason = reason


def read(path: Path) -> set[Chunk]:
    chunks: set[Chunk] = set()
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if number == 1 and line == "inverted":
            raise SelectionInvalid(path, number, "inverted selections can't be used")
        parts = line.split(";")
        try:
            values = [int(part) for part in parts]
        except ValueError:
            raise SelectionInvalid(path, number, f"not a selection line: {line!r}") from None
        if len(values) == 2:
            rx, rz = values
            chunks |= {
                (rx * REGION_CHUNKS + x, rz * REGION_CHUNKS + z)
                for x in range(REGION_CHUNKS)
                for z in range(REGION_CHUNKS)
            }
        elif len(values) == 4:
            chunks.add((values[2], values[3]))
        else:
            raise SelectionInvalid(path, number, f"not a selection line: {line!r}")
    return chunks


def write(path: Path, chunks: Iterable[Chunk]) -> None:
    """Write one ``rx;rz;cx;cz`` line per chunk, in a stable order."""
    lines = [
        f"{cx // REGION_CHUNKS};{cz // REGION_CHUNKS};{cx};{cz}"
        for cx, cz in sorted(chunks, key=lambda c: (c[0] // 32, c[1] // 32, c[1], c[0]))
    ]
    path.write_text("".join(f"{line}\n" for line in lines), encoding="utf-8")


def widen(chunks: set[Chunk], buffer_blocks: int) -> set[Chunk]:
    """Add every chunk within ``buffer_blocks`` of the set, rounded up to whole chunks."""
    radius = -(-buffer_blocks // 16)
    if radius <= 0:
        return set(chunks)
    return {
        (x + dx, z + dz)
        for x, z in chunks
        for dx in range(-radius, radius + 1)
        for dz in range(-radius, radius + 1)
    }
