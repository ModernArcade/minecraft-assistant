from __future__ import annotations

from pathlib import Path

import pytest

from minecraft_assistant import containers
from minecraft_assistant.containers import Mount, UnpinnedImage, run_args

IMAGE = "eclipse-temurin:21.0.5_11-jre"


@pytest.mark.parametrize(
    "image", ["eclipse-temurin", "eclipse-temurin:latest", "ghcr.io/example/tool:latest"]
)
def test_unpinned_images_are_refused(image: str) -> None:
    with pytest.raises(UnpinnedImage):
        run_args(image, ["java", "-version"], [])


@pytest.mark.parametrize(
    "image", [IMAGE, "registry.example.com:5000/tool:1.2.3", "tool@sha256:" + "a" * 64]
)
def test_pinned_images_are_accepted(image: str) -> None:
    assert image in run_args(image, [], [])


def test_mounts_are_explicit_and_read_only_by_default(tmp_path: Path) -> None:
    source, output = tmp_path / "world", tmp_path / "out"
    args = run_args(
        IMAGE,
        ["java", "-jar", "/tool.jar"],
        [Mount(source, "/input"), Mount(output, "/output", read_only=False)],
    )
    mounts = [args[i + 1] for i, arg in enumerate(args) if arg == "--mount"]
    assert mounts == [
        f"type=bind,source={source.resolve()},target=/input,readonly",
        f"type=bind,source={output.resolve()},target=/output",
    ]


def test_network_is_off_unless_requested() -> None:
    assert "none" in run_args(IMAGE, [], [])
    assert "--network" not in run_args(IMAGE, [], [], network=True)


def test_command_follows_image() -> None:
    args = run_args(IMAGE, ["java", "-version"], [])
    assert args[:3] == ["docker", "run", "--rm"]
    assert args[-3:] == [IMAGE, "java", "-version"]


def test_missing_docker_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(containers.shutil, "which", lambda _: None)
    with pytest.raises(containers.DockerUnavailable, match="not installed"):
        containers.require_docker()


def test_home_points_at_container_scratch_when_running_as_caller() -> None:
    args = run_args(IMAGE, [], [])
    assert "HOME=/tmp" in args


def test_mount_paths_with_commas_or_quotes_are_quoted(tmp_path: Path) -> None:
    """--mount is comma-separated, so a source holding a comma is quoted, as Docker's CSV parsing expects."""
    awkward = tmp_path / 'family-survival, converted "copy"'
    assert containers.mount_spec(containers.Mount(awkward, "/data/world", read_only=False)) == (
        f'type=bind,"source={awkward.resolve()}",target=/data/world'.replace('"copy"', '""copy""')
    )
    plain = tmp_path / "family-java"
    assert containers.mount_spec(containers.Mount(plain, "/in")) == f"type=bind,source={plain.resolve()},target=/in,readonly"
