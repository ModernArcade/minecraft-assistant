"""Run pinned tools in containers with only explicit mounts (ADR-0014)."""

from __future__ import annotations

import os
import shutil
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path


class DockerUnavailable(Exception):
    """Docker is not installed or its daemon is not reachable."""


class UnpinnedImage(Exception):
    """An image reference has no exact version."""

    def __init__(self, image: str) -> None:
        super().__init__(f"{image} is not pinned to a version or digest")
        self.image = image


@dataclass(frozen=True)
class Mount:
    source: Path
    target: str
    read_only: bool = True


def check_pinned(image: str) -> None:
    """Refuse an image without a tag or digest, or one tagged ``latest``."""
    if "@sha256:" in image:
        return
    name = image.rsplit("/", 1)[-1]
    if ":" not in name or name.endswith(":latest"):
        raise UnpinnedImage(image)


def run_args(
    image: str,
    command: Sequence[str],
    mounts: Sequence[Mount],
    *,
    workdir: str | None = None,
    network: bool = False,
    entrypoint: str | None = None,
) -> list[str]:
    """Build the ``docker run`` argument list for a one-off tool invocation."""
    check_pinned(image)
    args = ["docker", "run", "--rm"]
    if not network:
        args += ["--network", "none"]
    if hasattr(os, "getuid"):
        # Run as the caller so output files are theirs. That user has no home
        # inside the container, and some tools write a cache there, so point
        # HOME at the container's own scratch space (discarded with --rm).
        args += ["--user", f"{os.getuid()}:{os.getgid()}", "--env", "HOME=/tmp"]
    for mount in mounts:
        args += ["--mount", mount_spec(mount)]
    if workdir:
        args += ["--workdir", workdir]
    if entrypoint:
        args += ["--entrypoint", entrypoint]
    return [*args, image, *command]


LABEL = "minecraft-assistant"


def mount_spec(mount: Mount) -> str:
    """The --mount value. Docker reads it as one CSV row, so a field holding a comma or quote is quoted."""
    fields = ["type=bind", f"source={mount.source.resolve()}", f"target={mount.target}"]
    if mount.read_only:
        fields.append("readonly")
    return ",".join(f'"{f.replace(chr(34), chr(34) * 2)}"' if "," in f or '"' in f else f for f in fields)


def server_args(
    image: str,
    name: str,
    mounts: Sequence[Mount],
    env: dict[str, str],
    *,
    purpose: str,
) -> list[str]:
    """Build ``docker run`` arguments for a detached, disposable server.

    No ports are published. Containers carry a label so leftovers can be
    found and removed.
    """
    check_pinned(image)
    args = ["docker", "run", "--detach", "--name", name, "--label", f"{LABEL}={purpose}"]
    for key, value in sorted(env.items()):
        args += ["--env", f"{key}={value}"]
    for mount in mounts:
        args += ["--mount", mount_spec(mount)]
    return [*args, image]


def image_digest(image: str) -> str | None:
    """The registry digest of a locally present image, or None."""
    done = subprocess.run(
        ["docker", "image", "inspect", "--format", "{{index .RepoDigests 0}}", image],
        capture_output=True,
        text=True,
    )
    _, _, digest = done.stdout.strip().partition("@")
    return digest or None


def require_docker() -> None:
    """Raise ``DockerUnavailable`` unless the Docker CLI can reach a daemon."""
    if shutil.which("docker") is None:
        raise DockerUnavailable("docker is not installed")
    probe = subprocess.run(
        ["docker", "version", "--format", "{{.Server.Version}}"],
        capture_output=True,
        text=True,
        timeout=15,
    )
    if probe.returncode != 0:
        raise DockerUnavailable("the Docker daemon is not running")


def run(
    image: str,
    command: Sequence[str],
    mounts: Sequence[Mount],
    *,
    workdir: str | None = None,
    network: bool = False,
) -> subprocess.CompletedProcess[str]:
    require_docker()
    return subprocess.run(
        run_args(image, command, mounts, workdir=workdir, network=network),
        capture_output=True,
        text=True,
    )
