"""Generate the checked-in JSON Schema files from the pydantic models.

Regenerate after changing a model:

    uv run python -m minecraft_assistant.schemas
"""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel

from minecraft_assistant.server.blueprint import Blueprint, Instance
from minecraft_assistant.settings import Settings
from minecraft_assistant.world.records import WorldRecord
from minecraft_assistant.worlds import WorldsConfig

MODELS: dict[str, type[BaseModel]] = {
    "minecraft-worlds.schema.json": WorldsConfig,
    "world.schema.json": WorldRecord,
    "config.schema.json": Settings,
    "blueprint.schema.json": Blueprint,
    "instance.schema.json": Instance,
}

SCHEMA_DIR = Path(__file__).resolve().parents[2] / "schemas"


def render(model: type[BaseModel]) -> str:
    return json.dumps(model.model_json_schema(), indent=2, sort_keys=True) + "\n"


def main() -> None:
    SCHEMA_DIR.mkdir(exist_ok=True)
    for name, model in MODELS.items():
        (SCHEMA_DIR / name).write_text(render(model), encoding="utf-8")


if __name__ == "__main__":
    main()
