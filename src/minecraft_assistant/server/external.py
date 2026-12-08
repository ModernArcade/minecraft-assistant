"""External drivers: a program per step, one JSON object in, one out.

The protocol (version 1, signed off 2026-12-08) is in the server management
design. A driver is ``minecraft-assistant-driver-<name>`` on the PATH, or the
program the settings file names under ``drivers.<name>.path``. It's called
with the step's name as its only argument; the request goes to its stdin and
its result comes from its stdout. Each line it writes to stderr is progress.
"""

from __future__ import annotations

import base64
import json
import shutil
import subprocess
import tempfile
import threading
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

from minecraft_assistant.server.localhost import DriverFailed, parse_players
from minecraft_assistant.server.package import Placement
from minecraft_assistant.settings import DriverSettings

PROTOCOL = 1
PREFIX = "minecraft-assistant-driver-"
KINDS = ("failed", "not_supported", "unreachable", "busy", "refused")
RESERVED = ("protocol", "step", "server", "operation", "confirmed", "machine_settings", "server_settings")
DEFAULT_TIME_LIMIT = 600.0


class DriverNotFound(Exception):
    pass


class BadDriver(Exception):
    """A driver that broke the protocol: its answer can't be trusted."""


@dataclass(frozen=True)
class Step:
    step: str
    note: str | None = None


@dataclass(frozen=True)
class Description:
    protocol: int
    name: str
    version: str
    steps: list[Step]

    def supports(self, step: str) -> bool:
        return any(s.step == step for s in self.steps)


def find(name: str, configured: Mapping[str, DriverSettings], env: Mapping[str, str]) -> Path:
    """The driver's program: the settings file's path for it, or the PATH."""
    setting = configured.get(name)
    if setting and setting.path:
        path = Path(setting.path).expanduser()
        if not path.is_file():
            raise DriverNotFound(f"the settings file says the {name} driver is {path}, but there's no file there")
        return path
    found = shutil.which(PREFIX + name, path=env.get("PATH"))
    if found is None:
        raise DriverNotFound(f"there's no {PREFIX}{name} on the PATH, and the settings file names no path for it")
    return Path(found)


def installed(env: Mapping[str, str], configured: Mapping[str, DriverSettings]) -> dict[str, Path]:
    """Every driver found: on the PATH, and named in the settings file."""
    found: dict[str, Path] = {}
    for folder in (env.get("PATH") or "").split(":"):
        directory = Path(folder) if folder else None
        if directory is None or not directory.is_dir():
            continue
        for program in sorted(directory.glob(PREFIX + "*")):
            name = program.name.removeprefix(PREFIX)
            if name and name not in found and shutil.which(program.name, path=folder):
                found[name] = program
    for name, setting in configured.items():
        if setting.path:
            found[name] = Path(setting.path).expanduser()
    return dict(sorted(found.items()))


@dataclass
class External:
    """One external driver for one server."""

    name: str
    program: Path
    server: str
    machine_settings: dict[str, Any] = field(default_factory=dict)
    server_settings: dict[str, Any] = field(default_factory=dict)
    time_limit: float = DEFAULT_TIME_LIMIT
    on_progress: Callable[[str], None] = lambda line: None

    def call(self, step: str, operation: str | None = None, confirmed: bool = False, **inputs: Any) -> dict[str, Any]:
        """Run one step. Returns the result's own keys; raises DriverFailed for an outcome that isn't ok."""
        clash = sorted(set(inputs) & set(RESERVED))
        if clash:
            raise ValueError(f"step inputs can't use reserved names: {', '.join(clash)}")
        request = {
            "protocol": PROTOCOL, "step": step, "server": self.server, "operation": operation, "confirmed": confirmed,
            "machine_settings": self.machine_settings, "server_settings": self.server_settings, **inputs,
        }
        try:
            process = subprocess.Popen(
                [str(self.program), step], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True,
            )
        except OSError as error:
            raise DriverFailed("failed", f"the {self.name} driver couldn't be started: {error.strerror or error}") from error
        last: list[str] = []

        def read_progress() -> None:
            assert process.stderr is not None
            for line in process.stderr:
                text = line.rstrip("\n")
                if text:
                    last[:] = [text]
                    self.on_progress(text)

        reader = threading.Thread(target=read_progress, daemon=True)
        reader.start()
        try:
            out, _ = process.communicate(json.dumps(request), timeout=self.time_limit)
        except subprocess.TimeoutExpired:
            process.kill()
            process.communicate()
            raise DriverFailed("failed", f"the {self.name} driver's {step} step took longer than {self.time_limit:.0f} seconds") from None
        reader.join(timeout=5)
        text = out.strip()
        if not text:
            if process.returncode != 0:
                why = last[0] if last else f"it exited with code {process.returncode}"
                raise DriverFailed("failed", f"the {self.name} driver's {step} step failed: {why}")
            raise BadDriver(f"the {self.name} driver's {step} step wrote nothing to stdout")
        try:
            result = json.loads(text)
        except json.JSONDecodeError as error:
            raise BadDriver(f"the {self.name} driver's {step} step didn't write one JSON object: {error.msg}") from error
        if not isinstance(result, dict) or not isinstance(result.get("ok"), bool):
            raise BadDriver(f"the {self.name} driver's {step} step answered without ok: true or false")
        if result["ok"]:
            return {k: v for k, v in result.items() if k != "ok"}
        problem = result.get("error")
        if not isinstance(problem, dict) or problem.get("kind") not in KINDS:
            raise BadDriver(f"the {self.name} driver's {step} step failed without a known error kind")
        raise DriverFailed(str(problem["kind"]), str(problem.get("message") or "no message"), bool(problem.get("retry", False)))

    def describe(self) -> Description:
        found = self.call("describe")
        protocol = found.get("protocol")
        if not isinstance(protocol, int) or protocol < 1:
            raise BadDriver(f"the {self.name} driver doesn't say which protocol it speaks")
        if protocol > PROTOCOL:
            raise BadDriver(
                f"the {self.name} driver speaks protocol {protocol}; this Minecraft Assistant speaks {PROTOCOL}. "
                "Update Minecraft Assistant, or use an older version of the driver"
            )
        steps = found.get("steps")
        if not isinstance(steps, list) or not all(isinstance(s, dict) and isinstance(s.get("step"), str) for s in steps):
            raise BadDriver(f"the {self.name} driver's steps aren't a list of {{step, note}}")
        names = [s["step"] for s in steps]
        repeated = sorted({n for n in names if names.count(n) > 1})
        if repeated:
            raise BadDriver(f"the {self.name} driver lists {', '.join(repeated)} more than once")
        if "describe" not in names:
            raise BadDriver(f"the {self.name} driver doesn't list describe, which every driver must")
        return Description(
            protocol, str(found.get("name") or self.name), str(found.get("version") or "unknown"),
            [Step(s["step"], s.get("note")) for s in steps],
        )


@dataclass
class ExternalDriver:
    """An external driver for one server, offering the same steps as the localhost driver."""

    runner: External
    description: Description | None = None

    @property
    def name(self) -> str:
        return self.runner.name

    def supports(self, step: str) -> bool:
        if self.description is None:
            self.description = self.runner.describe()
        return self.description.supports(step)

    def _call(self, step: str, operation: str | None = None, confirmed: bool = False, **inputs: Any) -> dict[str, Any]:
        if not self.supports(step):
            raise DriverFailed("not_supported", f"the {self.name} driver can't {step.replace('_', ' ')}")
        return self.runner.call(step, operation, confirmed, **inputs)

    def wrong_machine(self) -> str | None:
        return None  # which machine runs the server is the driver's business

    def placement(self) -> Placement:
        found = self._call("placement")
        return Placement(str(found["compose_project_name"]), PurePosixPath(str(found["world_path"])))

    def read_package(self) -> str | None:
        compose = self._call("read_package").get("compose")
        return None if compose is None else str(compose)

    def deploy_package(self, text: str, config: Path | None, operation: str | None = None) -> str | None:
        """Returns the image digest the host used, when the driver says."""
        if config is None:
            found = self._call("deploy_package", operation, compose=text)
        elif config.is_dir():
            found = self._call("deploy_package", operation, compose=text, config=str(config.resolve()))
        else:
            with tempfile.TemporaryDirectory(prefix="minecraft-assistant-config-") as empty:
                found = self._call("deploy_package", operation, compose=text, config=empty)
        digest = found.get("image_digest")
        return str(digest) if digest else None

    def running(self) -> bool:
        return bool(self._call("status").get("running"))

    def console(self, service: str, command: str) -> str:
        return str(self._call("console", command=command).get("reply", ""))

    def players(self, service: str) -> list[str] | None:
        try:
            return parse_players(self.console(service, "list"))
        except DriverFailed:
            return None

    def stop(self) -> None:
        self._call("stop")

    def start(self) -> None:
        self._call("start")

    def logs(self, service: str, since: str) -> str:
        try:
            return str(self._call("logs", since=since).get("log", ""))
        except DriverFailed:
            return ""

    def read_world_file(self, path: str) -> bytes | None:
        content = self._call("read_world_file", path=path).get("content")
        return None if content is None else base64.b64decode(content)

    def snapshot(self, label: str, operation: str) -> dict[str, str]:
        return {"driver": self.name, "id": str(self._call("snapshot", operation, label=label)["snapshot"])}

    def check_snapshot(self, snapshot_id: str) -> str | None:
        return None  # the driver keeps its own snapshots; restore says if one is gone

    def restore(self, snapshot_id: str, operation: str) -> None:
        self._call("restore", operation, confirmed=True, snapshot=snapshot_id)

    def forget_replaced(self) -> None:
        pass

    def installed_mods(self) -> set[str] | None:
        return None  # not visible from here; the loader's own list in the log is checked instead
