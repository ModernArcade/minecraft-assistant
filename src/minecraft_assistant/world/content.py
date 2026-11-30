"""Does a Java world contain content from mods?

A world opened on a server without its mods loses their blocks. Minecraft
records the data packs a world uses in level.dat, and content mods register
their own there (biomesoplenty, mod:create). Fabric's own plumbing adds packs
named fabric*, and WorldEdit adds none. So a world counts as vanilla content
when its enabled packs are vanilla's built-ins, Fabric's, or the user's own
(file/...). The WasModded flag is not used: any non-vanilla server sets it,
including the workbench itself. Unknown packs are reported, never guessed.
"""

from __future__ import annotations

import gzip
import io
from pathlib import Path

from pynbt import NBTFile

# Vanilla's built-in packs, including feature packs. Mojang adds one now and
# then; an unknown name is reported, so the failure is a refusal, never loss.
VANILLA_PACKS = {
    "vanilla",
    "bundle",
    "trade_rebalance",
    "redstone_experiments",
    "minecart_improvements",
    "update_1_20",
    "update_1_21",
    "winter_drop",
    "villager_trade_rebalance",
    "tests",
}


def enabled_packs(world: Path) -> list[str]:
    root = NBTFile(io.BytesIO(gzip.decompress((world / "level.dat").read_bytes())))
    data = root["Data"]
    if "DataPacks" not in data or "Enabled" not in data["DataPacks"]:
        return []
    return [tag.value for tag in data["DataPacks"]["Enabled"].value]


def mod_packs(world: Path, allowed: set[str] | None = None) -> list[str]:
    """Enabled data packs that aren't vanilla's, Fabric's, the user's, or allowed."""
    allowed = allowed or set()
    return [
        name
        for name in enabled_packs(world)
        if name not in VANILLA_PACKS
        and name not in allowed
        and not name.startswith(("fabric", "file/"))
    ]
