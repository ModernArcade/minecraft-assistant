"""Pinned external tools, downloaded on first use into the user cache.

Each tool is pinned to an exact release and checksum. A download is verified
before it is moved into place, and the cached file is verified again before
every use, so a corrupted or replaced file is never run. Bump a pin
deliberately, in its own change, after the live tests pass.
"""

from __future__ import annotations

import hashlib
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from dataclasses import dataclass
from pathlib import Path

CACHE_ENV_VAR = "MINECRAFT_ASSISTANT_CACHE"

# Java runtime for Java-based tools (ADR-0014).
JAVA_RUNTIME_IMAGE = "eclipse-temurin:21.0.13_9-jre"


@dataclass(frozen=True)
class Tool:
    name: str
    version: str
    filename: str
    url: str
    sha256: str


CHUNKER = Tool(
    name="chunker",
    version="1.21.0",
    filename="chunker-cli-1.21.0.jar",
    url="https://github.com/HiveGamesOSS/Chunker/releases/download/1.21.0/chunker-cli-1.21.0.jar",
    sha256="63148e587f5ee5a2ca7ebae1079b235c82ae4d1eff8f7a8a8a3398332513dda6",
)


class ToolChecksumMismatch(Exception):
    def __init__(self, tool: Tool, path: Path, actual: str) -> None:
        super().__init__(f"{path} has sha256 {actual}, expected {tool.sha256}")
        self.tool = tool
        self.path = path
        self.actual = actual


class ToolDownloadFailed(Exception):
    pass


def cache_dir() -> Path:
    override = os.environ.get(CACHE_ENV_VAR)
    if override:
        return Path(override).expanduser()
    base = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    return Path(base) / "minecraft-assistant"


def tool_path(tool: Tool) -> Path:
    return cache_dir() / "tools" / tool.name / tool.version / tool.filename


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while block := handle.read(1024 * 1024):
            digest.update(block)
    return digest.hexdigest()


def ensure(tool: Tool, fetch: bool = True) -> Path:
    """Return the verified cached tool, downloading it first if needed."""
    path = tool_path(tool)
    if path.is_file():
        actual = _sha256(path)
        if actual != tool.sha256:
            raise ToolChecksumMismatch(tool, path, actual)
        return path
    if not fetch:
        raise ToolDownloadFailed(f"{tool.name} {tool.version} is not in the cache")
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, partial = tempfile.mkstemp(dir=path.parent, prefix=".download-")
    os.close(handle)
    partial_path = Path(partial)
    try:
        try:
            urllib.request.urlretrieve(tool.url, partial_path)
        except OSError as error:
            raise ToolDownloadFailed(f"could not download {tool.url}: {error}") from error
        actual = _sha256(partial_path)
        if actual != tool.sha256:
            raise ToolChecksumMismatch(tool, partial_path, actual)
        partial_path.replace(path)
    finally:
        partial_path.unlink(missing_ok=True)
    return path


MCA_SELECTOR = Tool(
    name="mcaselector",
    version="2.9",
    filename="mcaselector-2.9.jar",
    url="https://github.com/Querz/mcaselector/releases/download/2.9/mcaselector-2.9.jar",
    sha256="8e35eaa6a5119ce711b53530c22aaac531332e8fdffda2357d16eb6f52327267",
)


# Players' Prism instances run these before each launch to fetch the pack (MIT). The bootstrap is
# told never to update the installer, so each instance runs the version it was made with.
PACKWIZ_INSTALLER_BOOTSTRAP = Tool(
    name="packwiz-installer-bootstrap",
    version="v0.0.3",
    filename="packwiz-installer-bootstrap.jar",
    url="https://github.com/packwiz/packwiz-installer-bootstrap/releases/download/v0.0.3/packwiz-installer-bootstrap.jar",
    sha256="a8fbb24dc604278e97f4688e82d3d91a318b98efc08d5dbfcbcbcab6443d116c",
)

PACKWIZ_INSTALLER = Tool(
    name="packwiz-installer",
    version="v0.5.14",
    filename="packwiz-installer.jar",
    url="https://github.com/packwiz/packwiz-installer/releases/download/v0.5.14/packwiz-installer.jar",
    sha256="c9f646908d340d84773948a9a7d98bc1dae250d35e1016dc6e2b8459760b5598",
)


# packwiz publishes no releases, so it is built from a pinned version in a
# pinned Go image (ADR-0026). Go checks the source against sum.golang.org.
PACKWIZ_VERSION = "v0.0.0-20261014010756-170b22d78595"
GO_IMAGE = "golang@sha256:60deed95d3888cc5e4d9ff8a10c54e5edc008c6ae3fba6187be6fb592e19e8c0"


class ToolBuildFailed(Exception):
    pass


def _go_target() -> tuple[str, str]:
    system = {"darwin": "darwin", "linux": "linux", "win32": "windows"}.get(sys.platform)
    machine = {"arm64": "arm64", "aarch64": "arm64", "x86_64": "amd64", "amd64": "amd64"}.get(
        platform.machine().lower()
    )
    if system is None or machine is None:
        raise ToolBuildFailed(f"packwiz can't be built for {sys.platform} {platform.machine()}")
    return system, machine


def packwiz_path() -> Path:
    system, machine = _go_target()
    name = "packwiz.exe" if system == "windows" else "packwiz"
    return cache_dir() / "tools" / "packwiz" / PACKWIZ_VERSION / f"{system}-{machine}" / name


def build_command(output: Path, system: str, machine: str) -> list[str]:
    """The docker command that builds packwiz into ``output`` (a folder)."""
    user = [] if sys.platform == "win32" else ["--user", f"{os.getuid()}:{os.getgid()}"]
    script = (
        f"go install github.com/packwiz/packwiz@{PACKWIZ_VERSION} && "
        f"cp \"$(find /tmp/go/bin -name 'packwiz*' -type f)\" /out/"
    )
    return [
        "docker", "run", "--rm", *user,
        "--mount", f"type=bind,source={output},target=/out",
        "-e", f"GOOS={system}", "-e", f"GOARCH={machine}", "-e", "CGO_ENABLED=0",
        "-e", "HOME=/tmp", "-e", "GOPATH=/tmp/go", "-e", "GOCACHE=/tmp/cache",
        GO_IMAGE, "sh", "-c", script,
    ]


def ensure_packwiz(build: bool = True) -> Path:
    """Return the cached packwiz program, building it first if needed."""
    path = packwiz_path()
    if path.is_file():
        return path
    if not build:
        raise ToolBuildFailed(f"packwiz {PACKWIZ_VERSION} is not in the cache")
    system, machine = _go_target()
    path.parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(dir=path.parent, prefix=".build-"))
    try:
        result = subprocess.run(build_command(work, system, machine), capture_output=True, text=True)
        built = next(work.glob("packwiz*"), None)
        if result.returncode != 0 or built is None:
            detail = (result.stderr or result.stdout).strip().splitlines()[-1:] or ["no output"]
            raise ToolBuildFailed(f"building packwiz {PACKWIZ_VERSION} failed: {detail[0]}")
        built.chmod(0o755)
        built.replace(path)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return path
