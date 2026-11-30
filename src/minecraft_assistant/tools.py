"""Pinned external tools, downloaded on first use into the user cache.

Each tool is pinned to an exact release and checksum. A download is verified
before it is moved into place, and the cached file is verified again before
every use, so a corrupted or replaced file is never run. Bump a pin
deliberately, in its own change, after the live tests pass.
"""

from __future__ import annotations

import hashlib
import os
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
