"""Load a copy of a Java world on a disposable vanilla server and record evidence.

The original world is only read. The server runs on a verified copy in a
temporary folder, which is deleted afterwards. The evidence format is
documented under "Load-test evidence" in the architecture and was signed off
by the owner (ADR-0016).
"""

from __future__ import annotations

import re
import secrets
import shutil
import subprocess
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from importlib.metadata import version as package_version
from pathlib import Path
from typing import Any, Literal, Protocol

from minecraft_assistant import containers
from minecraft_assistant.world import java, snapshot
from minecraft_assistant.world.inspection import WorldReport

# The itzg wrapper release used by default. It versions itzg's scripts only;
# the Minecraft version is chosen separately. Bump it deliberately and run the
# live tests (MINECRAFT_ASSISTANT_LIVE_TESTS=1) before committing the bump.
IMAGE_RELEASE = "2026.11.1"
READY = re.compile(r'Done \([\d.,]+s\)! For help, type "help"')
LOG_ERROR = re.compile(r"\[[^\]]*/(ERROR|FATAL)\]")
NEW_WORLD = re.compile(r"Generating new world|Creating new level", re.IGNORECASE)

CheckResult = Literal["passed", "failed", "skipped"]

CHECKS = [
    ("world-copied", "world copied and verified"),
    ("server-ready", "server ready"),
    ("world-loaded", "existing world was loaded"),
    ("no-load-errors", "no errors while loading"),
]

NOT_TESTED = ["gameplay", "entity behaviour", "chunks away from spawn"]


class UnsupportedVersion(Exception):
    pass


def java_runtime(minecraft_version: str) -> int:
    """The Java major version a vanilla server of this Minecraft version needs."""
    parts = parse_version(minecraft_version)
    if parts >= (26,):
        return 25
    if parts >= (1, 20, 5):
        return 21
    if parts >= (1, 17):
        return 17
    return 8


def image_for(minecraft_version: str) -> str:
    return f"itzg/minecraft-server:{IMAGE_RELEASE}-java{java_runtime(minecraft_version)}"


def parse_version(text: str) -> tuple[int, ...]:
    if not re.fullmatch(r"\d+(\.\d+)*", text):
        raise UnsupportedVersion(f"{text} is not a release version")
    return tuple(int(part) for part in text.split("."))


def check_not_older(world_version: str | None, server_version: str) -> None:
    """Refuse a server older than the world: Minecraft can't safely downgrade a world."""
    if world_version and parse_version(server_version) < parse_version(world_version):
        raise UnsupportedVersion(
            f"Minecraft {server_version} is older than the world's {world_version}"
        )


class Docker(Protocol):
    def start(self, args: list[str]) -> None: ...
    def logs(self, name: str) -> str: ...
    def running(self, name: str) -> bool: ...
    def remove(self, name: str) -> None: ...
    def image_digest(self, image: str) -> str | None: ...


class DockerCLI:
    def start(self, args: list[str]) -> None:
        subprocess.run(args, check=True, capture_output=True, text=True)

    def logs(self, name: str) -> str:
        done = subprocess.run(["docker", "logs", name], capture_output=True, text=True)
        return done.stdout + done.stderr

    def running(self, name: str) -> bool:
        done = subprocess.run(
            ["docker", "inspect", "--format", "{{.State.Running}}", name],
            capture_output=True,
            text=True,
        )
        return done.stdout.strip() == "true"

    def remove(self, name: str) -> None:
        subprocess.run(["docker", "stop", "--time", "30", name], capture_output=True)
        subprocess.run(["docker", "rm", "--force", name], capture_output=True)

    def image_digest(self, image: str) -> str | None:
        done = subprocess.run(
            ["docker", "image", "inspect", "--format", "{{index .RepoDigests 0}}", image],
            capture_output=True,
            text=True,
        )
        _, _, digest = done.stdout.strip().partition("@")
        return digest or None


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


@dataclass
class Evidence:
    world: dict[str, Any]
    server: dict[str, Any]
    checks: list[Check] = field(default_factory=lambda: [Check(i, n) for i, n in CHECKS])
    messages: list[dict[str, str]] = field(default_factory=list)

    def message(self, level: str, source: str, text: str, check: str | None = None) -> None:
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

    def to_json(self) -> dict[str, Any]:
        return {
            "format": 1,
            "kind": "world-load-test",
            "assistant_version": package_version("minecraft-assistant"),
            "result": self.result,
            "world": self.world,
            "server": self.server,
            "checks": [
                {k: v for k, v in vars(c).items() if v is not None}
                for c in self.checks
            ],
            "messages": self.messages,
        }


def now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def run(
    world: Path,
    report: WorldReport,
    minecraft_version: str,
    *,
    record: str | None = None,
    image: str | None = None,
    docker: Docker | None = None,
    timeout: float = 300,
    poll: float = 2,
    sleep: Callable[[float], None] = time.sleep,
    work_root: Path | None = None,
) -> Evidence:
    docker = docker or DockerCLI()
    image = image or image_for(minecraft_version)
    evidence = Evidence(
        world={
            **({"record": record} if record else {}),
            "edition": report.edition,
            "version": report.version,
            "data_version": report.data_version,
            "last_played": report.last_played,
            "last_modified": report.last_modified,
            "content_sha256": None,
        },
        server={"type": "vanilla", "minecraft_version": minecraft_version, "image": image},
    )
    work = Path(tempfile.mkdtemp(prefix="minecraft-assistant-test-", dir=work_root))
    name = f"minecraft-assistant-test-{secrets.token_hex(4)}"
    try:
        copy = work / "data" / "world"
        try:
            snapshot.copy(world, copy)
        except OSError as error:
            evidence.check("world-copied").record("failed", str(error))
            return evidence
        evidence.world["content_sha256"] = snapshot.fingerprint_folder(copy)
        original = java.read_level(copy)
        evidence.check("world-copied").record("passed")

        env = {
            "EULA": "TRUE",
            "TYPE": "VANILLA",
            "VERSION": minecraft_version,
            "LEVEL": "world",
            "MEMORY": "2G",
        }
        args = containers.server_args(
            image, name, [containers.Mount(work / "data", "/data", read_only=False)], env,
            purpose="world-test",
        )
        docker.start(args)
        evidence.server["image_digest"] = docker.image_digest(image)

        log, ready_line = "", None
        deadline = time.monotonic() + timeout
        while True:
            log = docker.logs(name)
            match = READY.search(log)
            if match:
                ready_line = match.group(0)
                break
            if not docker.running(name) or time.monotonic() > deadline:
                break
            sleep(poll)
        before_ready = log[: log.find(ready_line)] if ready_line else log
        for line in before_ready.splitlines():
            if LOG_ERROR.search(line):
                evidence.message("error", "minecraft-server", line.strip(), check="no-load-errors")
        if ready_line is None:
            reason = "server stopped before it was ready" if not docker.running(name) else f"not ready after {timeout:.0f} seconds"
            evidence.check("server-ready").record("failed", reason)
            return evidence
        evidence.check("server-ready").record("passed", ready_line)

        loaded = java.read_level(copy)
        if NEW_WORLD.search(before_ready) or loaded.seed != original.seed:
            evidence.check("world-loaded").record("failed", "the server generated a new world instead")
            return evidence
        evidence.check("world-loaded").record(
            "passed", f'level "{loaded.name}", seed matches level.dat'
        )

        if evidence.errors:
            evidence.check("no-load-errors").record(
                "failed", f"{len(evidence.errors)} error lines in the server log"
            )
        else:
            evidence.check("no-load-errors").record("passed")
        return evidence
    finally:
        docker.remove(name)
        shutil.rmtree(work, ignore_errors=True)
