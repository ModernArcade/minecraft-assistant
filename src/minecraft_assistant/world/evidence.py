"""Checks and messages shared by evidence records (load tests, conversions).

Formats are documented in the architecture and were signed off by the owner
(ADR-0016).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from importlib.metadata import version as package_version
from typing import Any, Literal

CheckResult = Literal["passed", "failed", "skipped"]
Level = Literal["error", "warning"]


def now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class Check:
    id: str
    name: str
    result: CheckResult = "skipped"
    checked_at: str | None = None
    detail: str | None = None

    def record(self, result: CheckResult, detail: str | None = None) -> bool:
        self.result = result
        self.checked_at = now()
        self.detail = detail
        return result == "passed"

    def to_json(self) -> dict[str, Any]:
        return {key: value for key, value in vars(self).items() if value is not None}


@dataclass
class Record:
    """Checks run in order; a record passes only if every check passed."""

    checks: list[Check]
    messages: list[dict[str, str]] = field(default_factory=list)

    @classmethod
    def with_checks(cls, *definitions: tuple[str, str], **kwargs: Any) -> Any:
        return cls(checks=[Check(i, n) for i, n in definitions], **kwargs)

    def message(self, level: Level, source: str, text: str, check: str | None = None) -> None:
        entry = {"level": level, "source": source}
        if check:
            entry["check"] = check
        entry["text"] = text
        self.messages.append(entry)

    @property
    def errors(self) -> list[str]:
        return [m["text"] for m in self.messages if m["level"] == "error"]

    @property
    def result(self) -> Literal["passed", "failed"]:
        return "passed" if all(c.result == "passed" for c in self.checks) else "failed"

    def check(self, check_id: str) -> Check:
        return next(c for c in self.checks if c.id == check_id)

    def header(self, kind: str) -> dict[str, Any]:
        return {
            "format": 1,
            "kind": kind,
            "assistant_version": package_version("minecraft-assistant"),
            "result": self.result,
        }

    def tail(self) -> dict[str, Any]:
        return {"checks": [c.to_json() for c in self.checks], "messages": self.messages}
