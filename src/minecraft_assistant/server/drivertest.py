"""driver test: check that a driver does what it claims, on a throwaway server it creates.

It never touches a real server: the throwaway is named ``driver-test-<timestamp>``, runs a vanilla
server on a world it generates, with a small memory limit and no published ports, and is stopped at
the end. The protocol has no step to remove a deployment yet, so the record says what's left behind.
The record uses the evidence format (signed off 2026-12-08); a check for a step the driver doesn't
claim is ``skipped``, which is fine here: the result is ``passed`` unless a check failed.
"""

from __future__ import annotations

import base64
import io
import json
import re
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from importlib.metadata import version as package_version
from pathlib import Path, PurePosixPath
from typing import Any

from ruamel.yaml import YAML

from minecraft_assistant.server import package, revisions
from minecraft_assistant.server.blueprint import Blueprint
from minecraft_assistant.server.external import BadDriver, External
from minecraft_assistant.server.localhost import DriverFailed
from minecraft_assistant.world.evidence import Record
from minecraft_assistant.world.loadtest import READY

MINECRAFT = "1.21.1"  # a fixed release, so results compare across runs
CHECKS = [
    ("describe", "the answer follows the protocol"),
    ("placement", "placement answers"),
    ("package", "the package comes back as sent"),
    ("start", "the server starts and gets ready"),
    ("console", "console commands get a reply"),
    ("snapshot", "snapshots aren't taken twice"),
    ("stop", "stopping is safe to repeat"),
    ("restore", "restoring needs confirming"),
    ("read_world_file", "world files are read safely"),
    ("not_supported", "unlisted steps say not_supported"),
    ("no_secrets", "no secrets in results"),
]
SECRETS = [
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"(?i)\b(password|passwd|secret|api[_-]?key|token)\b\s*[:=]\s*\S{6,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
]


class CantTest(Exception):
    pass


@dataclass
class Recording(External):
    """The driver, with every result kept for the secrets check."""

    seen: list[str] = field(default_factory=list)

    def call(self, step: str, operation: str | None = None, confirmed: bool = False, **inputs: Any) -> dict[str, Any]:
        result = super().call(step, operation, confirmed, **inputs)
        self.seen.append(json.dumps(result))
        return result


def _outcome(call: Callable[[], Any]) -> tuple[str, str]:
    """('ok', '') or (the error kind, its message)."""
    try:
        call()
    except DriverFailed as error:
        return error.kind, str(error)
    return "ok", ""


def run(
    name: str, program: Path, machine_settings: dict[str, Any], server_settings: dict[str, Any],
    timeout: float = 300, sleep: Callable[[float], None] = time.sleep, now: datetime | None = None,
) -> dict[str, Any]:
    stamp = revisions.revision_id(now)
    server = f"driver-test-{stamp.lower()}"
    driver = Recording(name, program, server, machine_settings, server_settings)
    evidence: Record = Record.with_checks(*CHECKS)
    record: dict[str, Any] = {
        "format": 1, "kind": "driver-test", "assistant_version": package_version("minecraft-assistant"),
        "result": "failed", "driver": name, "protocol": None, "version": None, "server": server,
    }
    left_behind: dict[str, Any] | None = None

    def check(check_id: str, passed: bool, detail: str) -> None:
        evidence.check(check_id).record("passed" if passed else "failed", detail)

    try:
        described = driver.describe()
    except (BadDriver, DriverFailed) as error:
        check("describe", False, str(error))
        return _finish(record, evidence, left_behind)
    record.update(protocol=described.protocol, version=described.version)
    check("describe", True, f"protocol {described.protocol}, {len(described.steps)} steps")
    claims = described.supports

    placement = package.Placement(f"minecraft-{server}", PurePosixPath("world"))
    if claims("placement"):
        found = driver.call("placement")
        good = isinstance(found.get("compose_project_name"), str) and isinstance(found.get("world_path"), str)
        check("placement", good, f"{found.get('compose_project_name')}, {found.get('world_path')}" if good
              else "compose_project_name and world_path must both be text")
        if good:
            placement = package.Placement(found["compose_project_name"], PurePosixPath(found["world_path"]))
    left_behind = {"compose_project_name": placement.compose_project_name, "world_path": str(placement.world_path)}

    blueprint = Blueprint.model_validate({
        "schema_version": 1, "id": server, "minecraft": {"edition": "java", "version": MINECRAFT}, "world": "driver-test",
        "expects": {"memory": "1G", "ports": [{"port": 25565, "protocol": "tcp"}]},
    })
    with tempfile.TemporaryDirectory(prefix="minecraft-assistant-driver-test-") as scratch:
        text = package.render(blueprint, Path(scratch), stamp, placement)
    yaml = YAML()
    compose = yaml.load(text)
    for key in ("ports", "restart"):
        compose["services"][package.SERVICE].pop(key, None)
    out = io.StringIO()
    yaml.dump(compose, out)
    text = out.getvalue()

    try:
        if claims("read_package") and claims("deploy_package"):
            before = driver.call("read_package").get("compose")
            driver.call("deploy_package", stamp, compose=text)
            after = driver.call("read_package").get("compose")
            check("package", before is None and after == text,
                  "null before, the same text after" if before is None and after == text
                  else "before deploying it must be null" if before is not None else "it came back different")
        elif claims("deploy_package"):
            driver.call("deploy_package", stamp, compose=text)
        if claims("start"):
            driver.call("start", stamp)
            started_at = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
            running = driver.call("status").get("running") if claims("status") else None
            ready = None
            if claims("logs"):
                deadline = time.monotonic() + timeout
                while ready is None and time.monotonic() < deadline:
                    ready = READY.search(str(driver.call("logs", since=started_at).get("log", "")))
                    if ready is None:
                        sleep(3)
            check("start", running is not False and (ready is not None or not claims("logs")),
                  "status says stopped after start" if running is False
                  else f"not ready within {timeout:.0f} seconds" if claims("logs") and ready is None
                  else "running, and ready" if ready else "running")
        if claims("console"):
            reply = driver.call("console", command="list").get("reply")
            check("console", isinstance(reply, str) and bool(reply.strip()), f"list: {str(reply).strip()[:80]}")
        snapshot_id = None
        if claims("snapshot"):
            first = driver.call("snapshot", stamp, label="driver test").get("snapshot")
            again = driver.call("snapshot", stamp, label="driver test, again").get("snapshot")
            check("snapshot", isinstance(first, str) and first == again,
                  f"operation {stamp} gave {first} both times" if first == again else f"operation {stamp} gave {first}, then {again}")
            snapshot_id = first
        if claims("stop"):
            driver.call("stop", stamp)
            stopped = driver.call("status").get("running") is False if claims("status") else True
            kind, why = _outcome(lambda: driver.call("stop", stamp))
            check("stop", stopped and kind == "ok",
                  "stopped, and stopping again succeeded" if stopped and kind == "ok"
                  else "status still says running" if not stopped else f"stopping again: {kind}: {why}")
        if claims("restore") and snapshot_id:
            kind, _ = _outcome(lambda: driver.call("restore", stamp, snapshot=snapshot_id))
            done, why = _outcome(lambda: driver.call("restore", stamp, confirmed=True, snapshot=snapshot_id))
            check("restore", kind == "refused" and done == "ok",
                  "refused without confirmed, done with it" if kind == "refused" and done == "ok"
                  else f"without confirmed it answered {kind}; it must be refused" if kind != "refused"
                  else f"with confirmed: {done}: {why}")
        if claims("read_world_file"):
            level = driver.call("read_world_file", path="level.dat").get("content")
            missing = driver.call("read_world_file", path="no-such-file.dat").get("content", "absent")
            escape, _ = _outcome(lambda: driver.call("read_world_file", path="../outside.dat"))
            readable = isinstance(level, str) and len(base64.b64decode(level)) > 0
            problems = [p for p, bad in (("level.dat didn't come back", not readable),
                                         ("a missing file must be null", missing is not None),
                                         ("../outside.dat must be refused", escape != "refused")) if bad]
            check("read_world_file", not problems, "; ".join(problems) or "level.dat read; a missing file is null; ../ refused")
        kind, _ = _outcome(lambda: driver.call("remove_everything"))
        check("not_supported", kind == "not_supported", f"an unlisted step answered {kind}")
    except (DriverFailed, BadDriver) as error:
        pending = next((c for c in evidence.checks if c.checked_at is None and c.id != "no_secrets"), None)
        if pending is not None:
            check(pending.id, False, str(error))
    finally:
        if claims("stop"):
            try:
                driver.call("stop", stamp)
            except (DriverFailed, BadDriver):
                pass
    leaks = [pattern.pattern for pattern in SECRETS if any(pattern.search(seen) for seen in driver.seen)]
    check("no_secrets", not leaks, "nothing that looks like a key, token or password" if not leaks
          else f"results matched {', '.join(leaks)}")
    return _finish(record, evidence, left_behind)


def _finish(record: dict[str, Any], evidence: Record, left_behind: dict[str, Any] | None) -> dict[str, Any]:
    for item in evidence.checks:
        if item.checked_at is None:
            item.record("skipped", "the driver doesn't claim this step")
    failed = any(c.result == "failed" for c in evidence.checks)
    record["result"] = "failed" if failed else "passed"
    record.update(evidence.tail())
    record["left_behind"] = left_behind
    return record
