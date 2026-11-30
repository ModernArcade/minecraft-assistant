from __future__ import annotations

import pytest
from pydantic import BaseModel

from minecraft_assistant import schemas


@pytest.mark.parametrize(("name", "model"), schemas.MODELS.items())
def test_checked_in_schema_matches_model(name: str, model: type[BaseModel]) -> None:
    checked_in = (schemas.SCHEMA_DIR / name).read_text(encoding="utf-8")
    assert checked_in == schemas.render(model), (
        f"schemas/{name} is stale; regenerate with: uv run python -m minecraft_assistant.schemas"
    )
