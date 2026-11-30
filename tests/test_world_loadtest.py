"""World load tests, using a fake Docker. A live test runs only when enabled."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

import pytest
from worldgen import make_bedrock_world, make_java_world

from minecraft_assistant.cli import run as cli
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, EXIT_FAILED, EXIT_OK
from minecraft_assistant.world import loadtest, snapshot
from minecraft_assistant.world.inspection import inspect

READY = 'Done (3.214s)! For help, type "help"'


class FakeDocker:
    def __init__(self, log: str, *, stays_up: bool = True, regenerate: bool = False) -> None:
        self.log = log
        self.stays_up = stays_up
        self.regenerate = regenerate
        self.started: list[list[str]] = []
        self.removed: list[str] = []
        self.data: Path | None = None

    def start(self, args: list[str]) -> None:
        self.started.append(args)
        mount = next(a for a in args if a.startswith("type=bind"))
        self.data = Path(re.search(r"source=([^,]+)", mount).group(1))  # type: ignore[union-attr]
        if self.regenerate:
            make_java_world(self.data / "world", seed=999, chunks={"": 1})

    def logs(self, name: str) -> str:
        return self.log

    def running(self, name: str) -> bool:
        return self.stays_up

    def remove(self, name: str) -> None:
        self.removed.append(name)

    def image_digest(self, image: str) -> str | None:
        return "sha256:" + "a" * 64


@pytest.fixture
def world(tmp_path: Path) -> Path:
    return make_java_world(tmp_path / "family-survival", name="Family Survival")


def run_with(world: Path, docker: FakeDocker, **kwargs: object) -> loadtest.Evidence:
    return loadtest.run(world, inspect(world), "1.21.1", docker=docker, sleep=lambda _: None, **kwargs)  # type: ignore[arg-type]


def results(evidence: loadtest.Evidence) -> dict[str, str]:
    return {c.id: c.result for c in evidence.checks}


def test_clean_load_passes_every_check(world: Path) -> None:
    docker = FakeDocker(f"[Server thread/INFO]: Preparing level \"world\"\n[Server thread/INFO]: {READY}\n")
    evidence = run_with(world, docker)
    assert evidence.result == "passed"
    assert results(evidence) == dict.fromkeys(results(evidence), "passed")
    assert evidence.check("server-ready").detail == READY
    assert evidence.check("world-loaded").detail == 'level "Family Survival", seed unchanged'
    assert evidence.world["content_sha256"] == snapshot.fingerprint_folder(world)
    assert docker.removed and docker.data is not None and not docker.data.exists()


def test_server_args_are_pinned_unpublished_and_labelled(world: Path) -> None:
    docker = FakeDocker(READY)
    run_with(world, docker)
    args = docker.started[0]
    assert args[-1] == "itzg/minecraft-server:2026.11.1-java21"
    assert "--publish" not in args and "-p" not in args
    assert "minecraft-assistant=world-test" in args
    assert "EULA=TRUE" in args and "VERSION=1.21.1" in args


def test_tmp_dir_holds_the_copy_and_is_cleaned(world: Path, tmp_path: Path) -> None:
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    docker = FakeDocker(READY)
    run_with(world, docker, work_root=scratch)
    assert docker.data is not None and docker.data.is_relative_to(scratch)
    assert list(scratch.iterdir()) == []


def test_server_image_override_is_used_and_recorded(world: Path) -> None:
    docker = FakeDocker(READY)
    evidence = run_with(world, docker, image="itzg/minecraft-server:2026.10.1-java21")
    assert docker.started[0][-1] == "itzg/minecraft-server:2026.10.1-java21"
    assert evidence.server["image"] == "itzg/minecraft-server:2026.10.1-java21"


def test_errors_while_loading_fail_the_last_check(world: Path) -> None:
    log = "[Server thread/ERROR]: Couldn't load chunk [3, 4]\n" + READY
    evidence = run_with(world, FakeDocker(log))
    assert results(evidence)["no-load-errors"] == "failed"
    assert evidence.messages == [
        {
            "level": "error",
            "source": "minecraft-server",
            "check": "no-load-errors",
            "text": "[Server thread/ERROR]: Couldn't load chunk [3, 4]",
        }
    ]
    assert evidence.result == "failed"


def test_server_that_stops_early_fails_and_skips_the_rest(world: Path) -> None:
    evidence = run_with(world, FakeDocker("[main/FATAL]: crashed", stays_up=False))
    assert results(evidence) == {
        "world-copied": "passed",
        "server-ready": "failed",
        "world-loaded": "skipped",
        "no-load-errors": "skipped",
    }
    assert evidence.check("server-ready").detail == "server stopped before it was ready"
    assert evidence.check("world-loaded").checked_at is None


def test_timeout_fails_server_ready(world: Path) -> None:
    evidence = run_with(world, FakeDocker("still starting"), timeout=0)
    assert evidence.check("server-ready").detail == "not ready after 0 seconds"


def test_a_regenerated_world_is_not_a_pass(world: Path) -> None:
    evidence = run_with(world, FakeDocker(READY, regenerate=True))
    assert results(evidence)["world-loaded"] == "failed"
    assert evidence.check("world-loaded").detail == "the server generated a new world instead"


def test_unreadable_seed_fails_rather_than_passes(tmp_path: Path) -> None:
    world = make_java_world(tmp_path / "noseed", layout_26=True)
    (world / "data" / "minecraft" / "world_gen_settings.dat").unlink()
    evidence = run_with(world, FakeDocker(READY))
    assert results(evidence)["world-loaded"] == "failed"
    assert evidence.check("world-loaded").detail == "the world's seed could not be read, so this can't be confirmed"


def test_26x_world_seed_is_checked(tmp_path: Path) -> None:
    world = make_java_world(tmp_path / "w26", version="26.3", data_version=5023, layout_26=True)
    assert loadtest.run(world, inspect(world), "26.3", docker=FakeDocker(READY), sleep=lambda _: None).result == "passed"


def test_the_original_world_is_never_changed(world: Path) -> None:
    before = snapshot.fingerprint_folder(world)
    run_with(world, FakeDocker(READY, regenerate=True))
    assert snapshot.fingerprint_folder(world) == before


def test_evidence_json_matches_the_signed_off_shape(world: Path) -> None:
    payload = run_with(world, FakeDocker(READY), record="family-survival").to_json()
    assert list(payload) == ["format", "kind", "assistant_version", "result", "world", "server", "checks", "messages"]
    assert list(payload["world"]) == [
        "record", "edition", "version", "data_version", "last_played", "last_modified", "content_sha256",
    ]
    assert list(payload["server"]) == ["type", "minecraft_version", "image", "image_digest"]
    assert set(payload["checks"][0]) == {"id", "name", "result", "checked_at"}
    assert set(payload["checks"][1]) == {"id", "name", "result", "checked_at", "detail"}
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", payload["checks"][0]["checked_at"])


@pytest.mark.parametrize(
    ("minecraft", "java"), [("1.16.5", 8), ("1.17.1", 17), ("1.20.4", 17), ("1.20.5", 21), ("1.21.1", 21), ("26.1", 25)]
)
def test_java_runtime_for_version(minecraft: str, java: int) -> None:
    assert loadtest.java_runtime(minecraft) == java


@pytest.mark.parametrize("version", ["26.4-pre-2", "25w14a", "1.21-rc1", "1.21.11-pre1", "26.1-snapshot-3", "latest"])
def test_only_release_versions_are_accepted(version: str) -> None:
    with pytest.raises(loadtest.UnsupportedVersion):
        loadtest.parse_version(version)


def test_trailing_zeros_do_not_matter() -> None:
    assert loadtest.parse_version("26.3.0") == loadtest.parse_version("26.3")
    assert loadtest.same_version("26.3.0", "26.3")
    assert not loadtest.same_version("26.3.1", "26.3")
    loadtest.check_not_older("26.3.0", "26.3")


def test_older_server_than_world_is_refused() -> None:
    with pytest.raises(loadtest.UnsupportedVersion):
        loadtest.check_not_older("1.21.4", "1.21.1")
    loadtest.check_not_older("1.21.1", "1.21.4")


# --- CLI refusals (no Docker needed) ----------------------------------------


def invoke(capsys: pytest.CaptureFixture[str], *args: str) -> tuple[int, str]:
    code = cli(list(args))
    return code, capsys.readouterr().err


def test_cli_requires_explicit_eula(capsys: pytest.CaptureFixture[str], world: Path) -> None:
    code, err = invoke(capsys, "world", "test", str(world))
    assert code == EXIT_CANNOT_RUN
    assert err.splitlines()[0] == "Minecraft EULA not accepted"
    assert f"  minecraft-assistant world test {world} --accept-eula" in err.splitlines()
    assert err.splitlines()[-1].startswith("Or accept it once for every command by adding minecraft_eula: accepted to ")


def test_cli_refuses_bedrock(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    code, err = invoke(capsys, "world", "test", str(make_bedrock_world(tmp_path / "b")), "--accept-eula")
    assert code == EXIT_CANNOT_RUN and err.startswith("Only Java worlds can be load-tested")


def test_cli_refuses_older_version(capsys: pytest.CaptureFixture[str], world: Path) -> None:
    code, err = invoke(capsys, "world", "test", str(world), "--accept-eula", "--minecraft", "1.20.1")
    assert code == EXIT_CANNOT_RUN and err.startswith("Cannot test on that Minecraft version")


def test_cli_refuses_unpinned_server_image(capsys: pytest.CaptureFixture[str], world: Path) -> None:
    code, err = invoke(capsys, "world", "test", str(world), "--accept-eula", "--server-image", "itzg/minecraft-server:latest")
    assert code == EXIT_CANNOT_RUN and err.startswith("Server image is not pinned")


def test_cli_refuses_missing_tmp_dir(capsys: pytest.CaptureFixture[str], world: Path, tmp_path: Path) -> None:
    code, err = invoke(capsys, "world", "test", str(world), "--accept-eula", "--tmp-dir", str(tmp_path / "nope"))
    assert code == EXIT_CANNOT_RUN and err.startswith("Temporary folder does not exist")


def test_cli_never_overwrites_a_report(capsys: pytest.CaptureFixture[str], world: Path, tmp_path: Path) -> None:
    existing = tmp_path / "load.json"
    existing.write_text("{}")
    code, err = invoke(capsys, "world", "test", str(world), "--accept-eula", "--report", str(existing))
    assert code == EXIT_CANNOT_RUN and err.startswith("Report file already exists")
    assert existing.read_text() == "{}"


# --- Live test: real Docker and itzg image ----------------------------------

LIVE = os.environ.get("MINECRAFT_ASSISTANT_LIVE_TESTS") == "1"


def generate_real_world(data: Path, minecraft_version: str) -> Path:
    """Let a real server create a world in ``data/world``, then stop it."""
    import time

    from minecraft_assistant import containers

    docker = loadtest.DockerCLI()
    name = "minecraft-assistant-test-generate"
    docker.remove(name)
    data.mkdir(parents=True)
    env = {"EULA": "TRUE", "TYPE": "VANILLA", "VERSION": minecraft_version, "LEVEL": "world", "MEMORY": "2G"}
    image = loadtest.image_for(minecraft_version)
    try:
        docker.start(containers.server_args(image, name, [containers.Mount(data, "/data", read_only=False)], env, purpose="world-test"))
        deadline = time.monotonic() + 600
        while not loadtest.READY.search(docker.logs(name)):
            assert docker.running(name) and time.monotonic() < deadline, docker.logs(name)[-2000:]
            time.sleep(3)
    finally:
        docker.remove(name)
    return data / "world"


@pytest.mark.skipif(not LIVE, reason="set MINECRAFT_ASSISTANT_LIVE_TESTS=1 to run against real Docker")
def test_live_load_test_of_a_real_world(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    world = generate_real_world(tmp_path / "generated", "1.21.1")
    before = snapshot.fingerprint_folder(world)
    code = cli(["world", "test", str(world), "--accept-eula", "--json", "--timeout", "600"])
    payload = json.loads(capsys.readouterr().out)
    assert code == EXIT_OK, payload
    assert [c["result"] for c in payload["checks"]] == ["passed"] * 4
    assert payload["server"]["image_digest"].startswith("sha256:")
    assert snapshot.fingerprint_folder(world) == before
