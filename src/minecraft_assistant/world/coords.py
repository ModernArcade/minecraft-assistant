"""Block, chunk, and region coordinates.

A chunk is 16×16 blocks and a region file holds 32×32 chunks. Conversion
uses floor division, so block -1 is in chunk -1, not chunk 0.
"""

from __future__ import annotations

from dataclasses import dataclass

CHUNK_BLOCKS = 16
REGION_CHUNKS = 32


def block_to_chunk(block: int) -> int:
    return block // CHUNK_BLOCKS


def chunk_to_region(chunk: int) -> int:
    return chunk // REGION_CHUNKS


@dataclass(frozen=True)
class ChunkBox:
    """An inclusive rectangle of chunks."""

    min_x: int
    min_z: int
    max_x: int
    max_z: int

    def contains(self, chunk_x: int, chunk_z: int) -> bool:
        return self.min_x <= chunk_x <= self.max_x and self.min_z <= chunk_z <= self.max_z

    @property
    def chunk_count(self) -> int:
        return (self.max_x - self.min_x + 1) * (self.max_z - self.min_z + 1)

    def regions(self) -> set[tuple[int, int]]:
        """Region files (x, z) that hold at least one chunk of this box."""
        return {
            (rx, rz)
            for rx in range(chunk_to_region(self.min_x), chunk_to_region(self.max_x) + 1)
            for rz in range(chunk_to_region(self.min_z), chunk_to_region(self.max_z) + 1)
        }


def chunks_covering(
    corner_a: tuple[int, int], corner_b: tuple[int, int], buffer_blocks: int = 0
) -> ChunkBox:
    """Every chunk touched by a block rectangle, widened by ``buffer_blocks`` on each side.

    Corners are block (x, z) coordinates in any order; both are inclusive.
    """
    if buffer_blocks < 0:
        raise ValueError("buffer must not be negative")
    min_x, max_x = sorted((corner_a[0], corner_b[0]))
    min_z, max_z = sorted((corner_a[1], corner_b[1]))
    return ChunkBox(
        block_to_chunk(min_x - buffer_blocks),
        block_to_chunk(min_z - buffer_blocks),
        block_to_chunk(max_x + buffer_blocks),
        block_to_chunk(max_z + buffer_blocks),
    )
