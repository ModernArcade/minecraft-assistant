"""Planning and deploying, with a fake localhost driver that keeps real files."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from worldgen import make_java_world

from minecraft_assistant import containers, modrinth
from minecraft_assistant import settings as settings_file
from minecraft_assistant.cli import run
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, EXIT_FAILED, EXIT_OK
from minecraft_assistant.server import deploy, revisions
from minecraft_assistant import machine as machine_module
from minecraft_assistant.server import localhost as localhost_module
from minecraft_assistant.server.blueprint import find
from minecraft_assistant.server.create import create
from minecraft_assistant.server.localhost import DriverFailed, Localhost

READY_LINE = 'Done (2.580s)! For help, type "help"'


class FakeLocalhost(Localhost):
    """Keeps real files; plays the server's part instead of running Docker."""

    players_online: list[str] = []
    ready = True
    console_log: list[str] = []
    install_mods = True

    def docker(self, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        raise AssertionError(f"docker should not run: {args}")

    def running(self) -> bool:
        return (self.folder / ".running").exists()

    joins_during_snapshot: list[str] = []

    def console(self, service: str, command: str) -> str:
        FakeLocalhost.console_log.append(command)
        if command == "save-all flush":
            FakeLocalhost.players_online = list(FakeLocalhost.joins_during_snapshot)
        return ""

    def players(self, service: str) -> list[str] | None:
        return list(FakeLocalhost.players_online) if self.running() else []

    def stop(self) -> None:
        (self.folder / ".running").unlink(missing_ok=True)

    def start(self) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        if FakeLocalhost.ready:
            (self.folder / ".running").touch()
            mounted = next(
                line.strip()[2:].rsplit(":/data/world", 1)[0]
                for line in (self.folder / "compose.yaml").read_text().splitlines()
                if line.strip().endswith(":/data/world")
            )
            if not (Path(mounted) / "level.dat").exists():
                make_java_world(Path(mounted), name="New World", seed=99)
        if FakeLocalhost.install_mods:
            mods = self.mods_folder()
            mods.mkdir(parents=True, exist_ok=True)
            for jar in FakeLocalhost.jars:
                (mods / jar).write_text("jar")

    jars: list[str] = []

    hangs = False

    def logs(self, service: str, since: str) -> str:
        if FakeLocalhost.hangs:
            return "Preparing spawn area: 0%\n"
        return f"[Server thread/INFO]: {READY_LINE}\n" if FakeLocalhost.ready else "crashed\n"


MACHINE_ID = "a1b2c3d4e5f6"


@pytest.fixture(autouse=True)
def fakes(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(deploy, "Localhost", FakeLocalhost)
    # this computer, as its machine file says: an id, and a name for messages (tests run in tmp_path, beside the config)
    Path("machine.yaml").write_text(f"id: {MACHINE_ID}\nname: family PC\n")
    monkeypatch.setattr(machine_module.socket, "gethostname", lambda: "family-pc.local")
    monkeypatch.setattr(deploy.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 0, "", ""))
    monkeypatch.setattr(containers, "image_digest", lambda image: "sha256:abc")
    monkeypatch.setattr(modrinth, "get", lambda path, params=None: [])
    FakeLocalhost.players_online, FakeLocalhost.ready, FakeLocalhost.install_mods = [], True, True
    FakeLocalhost.console_log, FakeLocalhost.jars, FakeLocalhost.hangs = [], [], False
    FakeLocalhost.joins_during_snapshot = []


@pytest.fixture
def setup(make_worlds_repo: Callable[..., Path], tmp_path: Path) -> Path:
    repo = make_worlds_repo()
    world = repo / "worlds" / "family-survival"
    world.mkdir(parents=True)
    (world / "world.yaml").write_text("schema_version: 1\nid: family-survival\nedition: java\nlocation: family-survival\n")
    (tmp_path / "storage").mkdir()
    (tmp_path / "no-config.yaml").write_text(f"minecraft_eula: accepted\nstorage: {tmp_path / 'storage'}\n")
    create(repo, "family-survival", "family-survival", "1.21.1", "3G")
    return repo


def context(repo: Path, driver: str | None = "localhost") -> deploy.Context:
    folder, blueprint = find(repo, "family-survival")
    return deploy.context(repo, folder, blueprint, driver, settings_file.load(), os.environ)


def world(tmp_path: Path) -> Path:
    return tmp_path / "storage" / "family-survival"


def events(repo: Path) -> list[tuple[str, str]]:
    history = revisions.read(repo / "servers" / "family-survival")
    return [(e["event"], e.get("step", "")) for e in history.events]


def test_plan_for_a_first_deploy(setup: Path) -> None:
    data = deploy.plan(context(setup)).data
    assert data["current_revision"] is None and data["driver"] == "localhost"
    assert "running" not in data and "players_online" not in data
    now = deploy.status(context(setup))
    assert (now["running"], now["players_online"]) == (False, [])
    assert {(c["kind"], c["action"]) for c in data["changes"]} == {("minecraft", "add"), ("memory", "add")}
    assert data["snapshot"] == "new_world" and data["blocked"] == [] and data["touches_world"] is True


@pytest.mark.parametrize(
    ("config", "driver", "reason"),
    [
        ("storage: {storage}\n", "localhost", "the Minecraft EULA isn't accepted: set minecraft_eula: accepted in the settings file"),
        ("minecraft_eula: accepted\n", "localhost", "no storage folder is set, so the world's files can't be found"),
        ("minecraft_eula: accepted\nstorage: {storage}\n", None, "no driver chosen: deploy with --driver localhost"),
    ],
)
def test_plan_says_what_blocks_a_deploy(setup: Path, tmp_path: Path, config: str, driver: str | None, reason: str) -> None:
    (tmp_path / "no-config.yaml").write_text(config.format(storage=tmp_path / "storage"))
    assert deploy.plan(context(setup, driver)).data["blocked"] == [reason]


def test_a_server_saved_for_another_computer_is_blocked(setup: Path, tmp_path: Path) -> None:
    folder = setup / "servers" / "family-survival"
    (folder / "instance.yaml").write_text("schema_version: 1\ndriver: localhost\ndriver_settings:\n  machine: 0f0f0f0f0f0f\n")
    assert deploy.plan(context(setup, None)).data["blocked"] == [
        "this server runs on another computer (0f0f0f0f0f0f), not on this one (family PC). If this is the same "
        f"computer, put id: 0f0f0f0f0f0f back in {tmp_path / 'machine.yaml'}, or set machine: {MACHINE_ID} in "
        "servers/family-survival/instance.yaml"
    ]


def test_a_server_named_by_network_name_is_moved_to_the_id(setup: Path, tmp_path: Path) -> None:
    folder = setup / "servers" / "family-survival"
    (folder / "instance.yaml").write_text("schema_version: 1\ndriver: localhost\ndriver_settings:\n  machine: family-pc\n")
    planned = deploy.plan(context(setup, None)).data
    assert planned["blocked"] == [], "an earlier version's network name is still this computer"
    assert any("network name" in m["text"] for m in planned["messages"])
    assert deploy.deploy(context(setup, None), "First deploy").passed
    assert (folder / "instance.yaml").read_text().endswith(f"  machine: {MACHINE_ID}\n")
    assert "family-pc" not in (folder / "instance.yaml").read_text()


def test_a_first_deploy(setup: Path, tmp_path: Path) -> None:
    done = deploy.deploy(context(setup), "First deploy")
    report = done.report
    assert done.passed and report["result"] == "passed"
    assert (report["format"], report["kind"], report["previous"]) == (1, "server-deploy", None)
    assert report["snapshot_skipped"] == "new_world"
    assert [s["step"] for s in report["steps"]] == ["snapshot", "stop", "deploy_package", "start", "check"]
    assert [(c["id"], c["name"], c["result"]) for c in report["checks"]] == [
        ("server-ready", "server ready", "passed"),
        ("world-loaded", "new world was created", "passed"),
        ("mods-loaded", "expected mods loaded", "passed"),
    ]
    assert events(setup) == [
        ("deploying", ""), ("step", "snapshot"), ("step", "stop"), ("step", "deploy_package"),
        ("step", "start"), ("step", "check"), ("deployed", ""),
    ]
    folder = setup / "servers" / "family-survival"
    assert (folder / "instance.yaml").read_text() == (
        f"schema_version: 1\ndriver: localhost\ndriver_settings:\n  machine: {MACHINE_ID}\n"
    )
    revision = revisions.read_revision(folder, report["revision"])
    assert revision["snapshot_skipped"] == "new_world" and revision["lock"]["image_digest"] == "sha256:abc"
    assert "servers/*/history.jsonl merge=union" in (setup / ".gitattributes").read_text()


def deployed_with_world(setup: Path, tmp_path: Path) -> None:
    deploy.deploy(context(setup), "First deploy")
    make_java_world(world(tmp_path), seed=1234)
    blueprint = setup / "servers" / "family-survival" / "blueprint.yaml"
    blueprint.write_text(blueprint.read_text() + "settings:\n  view-distance: 12\n")


def test_a_change_to_a_running_server_snapshots_with_saving_paused(setup: Path, tmp_path: Path) -> None:
    deployed_with_world(setup, tmp_path)
    data = deploy.plan(context(setup)).data
    assert data["changes"] == [{"kind": "setting", "action": "add", "key": "view-distance", "to": 12}]
    assert data["snapshot"] == "take" and deploy.status(context(setup))["running"] is True
    done = deploy.deploy(context(setup), "Add view-distance")
    assert done.passed
    assert FakeLocalhost.console_log == ["save-off", "save-all flush"]
    archive = done.report["snapshot"]["id"]
    assert (tmp_path / "data" / "minecraft-assistant" / "snapshots" / archive).is_file()
    assert done.report["checks"][1] == {
        **done.report["checks"][1], "id": "world-loaded", "name": "existing world was loaded",
        "result": "passed", "detail": 'level "Test World", seed unchanged',
    }


def test_a_version_older_than_the_world_is_blocked(setup: Path, tmp_path: Path) -> None:
    deployed_with_world(setup, tmp_path)
    blueprint = setup / "servers" / "family-survival" / "blueprint.yaml"
    blueprint.write_text(blueprint.read_text().replace('version: "1.21.1"', 'version: "1.20.4"'))
    assert deploy.plan(context(setup)).data["blocked"] == [
        "the world was last saved by Minecraft 1.21.1, and this blueprint's 1.20.4 is older: "
        "a world can't be opened in an older version"
    ]
    blueprint.write_text(blueprint.read_text().replace('version: "1.20.4"', 'version: "1.21.4"'))
    assert deploy.plan(context(setup)).data["blocked"] == [], "newer is an upgrade, not blocked"


def test_world_creation_settings_on_an_existing_world_are_flagged(setup: Path, tmp_path: Path) -> None:
    deployed_with_world(setup, tmp_path)
    blueprint = setup / "servers" / "family-survival" / "blueprint.yaml"
    blueprint.write_text(blueprint.read_text().replace("settings:\n", "settings:\n  level-seed: \"42\"\n  level-type: minecraft:flat\n"))
    data = deploy.plan(context(setup)).data
    assert [m["text"] for m in data["messages"]] == [
        "level-seed has no effect: the world already exists and keeps its own seed",
        "level-type has no effect: the world already exists and keeps its own world generation",
    ]
    assert data["messages"][0] == {"level": "warning", "source": "minecraft-assistant", "text": data["messages"][0]["text"]}
    assert data["blocked"] == [], "a warning, not a block"


def test_a_seed_for_a_world_not_made_yet_is_not_flagged(setup: Path) -> None:
    blueprint = setup / "servers" / "family-survival" / "blueprint.yaml"
    blueprint.write_text(blueprint.read_text() + "settings:\n  level-seed: \"42\"\n")
    assert deploy.plan(context(setup)).data["messages"] == []


def test_cli_plan_shows_warnings(capsys: pytest.CaptureFixture[str], setup: Path, tmp_path: Path) -> None:
    deployed_with_world(setup, tmp_path)
    blueprint = setup / "servers" / "family-survival" / "blueprint.yaml"
    blueprint.write_text(blueprint.read_text().replace("settings:\n", "settings:\n  level-seed: \"42\"\n"))
    code, out, err = invoke(capsys, "server", "plan", "family-survival", "--worlds", str(setup))
    assert "  warning: level-seed has no effect: the world already exists and keeps its own seed" in err.splitlines()


def test_hand_edits_block_until_overwritten(setup: Path, tmp_path: Path) -> None:
    deploy.deploy(context(setup), "First deploy")
    compose = tmp_path / "data" / "minecraft-assistant" / "servers" / "family-survival" / "compose.yaml"
    compose.write_text(compose.read_text().replace('TYPE: VANILLA', 'TYPE: PAPER'))
    data = deploy.plan(context(setup)).data
    assert data["drift"] == [{"kind": "mod_loader", "key": "TYPE", "expected": "VANILLA", "found": "PAPER"}]
    assert data["blocked"] == [
        "the server's package was edited by hand: put the edits in the blueprint, or deploy with --overwrite-hand-edits"
    ]
    with pytest.raises(deploy.Blocked):
        deploy.deploy(context(setup), "x")
    assert deploy.deploy(context(setup), "Overwrite", overwrite_hand_edits=True).passed
    assert "TYPE: VANILLA" in compose.read_text()


def test_players_online_need_a_go_ahead(setup: Path, tmp_path: Path) -> None:
    deployed_with_world(setup, tmp_path)
    FakeLocalhost.players_online = ["you"]
    before = deploy.plan(context(setup)).data
    with pytest.raises(deploy.PlayersOnline) as refused:
        deploy.deploy(context(setup), "Add view-distance")
    assert refused.value.status["players_online"] == ["you"]
    assert events(setup)[-1] == ("deployed", ""), "refused before anything was recorded"
    FakeLocalhost.players_online = ["you", "someone"]
    assert deploy.plan(context(setup)).data == before, "who is online never changes the plan"
    assert deploy.deploy(context(setup), "Add view-distance", players_ok=True).passed


def test_players_who_join_during_the_snapshot_stop_the_deploy(setup: Path, tmp_path: Path) -> None:
    deployed_with_world(setup, tmp_path)
    FakeLocalhost.joins_during_snapshot = ["someone"]
    with pytest.raises(deploy.PlayersOnline) as refused:
        deploy.deploy(context(setup), "Add view-distance")
    assert refused.value.status["players_online"] == ["someone"]
    assert FakeLocalhost.console_log == ["save-off", "save-all flush", "save-on"]
    assert (tmp_path / "data" / "minecraft-assistant" / "servers" / "family-survival" / ".running").exists()
    folder = setup / "servers" / "family-survival"
    last = revisions.read(folder).events[-1]
    assert (last["event"], last["step"], last["kind"]) == ("failed", "stop", "players_online")
    assert last["message"] == "players joined during the snapshot: someone"
    assert not (folder / "revisions" / last["revision"]).exists()
    FakeLocalhost.console_log = []
    done = deploy.deploy(context(setup), "Add view-distance", players_ok=True)
    assert done.passed, "a retry in the same second gets its own snapshot"
    assert done.report["snapshot"]["id"] == f"family-survival-{done.report['revision']}.tar.gz"
    assert FakeLocalhost.console_log == ["save-off", "save-all flush"]


def test_a_server_that_never_gets_ready_fails_and_is_left_stopped(setup: Path, tmp_path: Path) -> None:
    deployed_with_world(setup, tmp_path)
    FakeLocalhost.ready = False
    done = deploy.deploy(context(setup), "Add view-distance", timeout=0, sleep=lambda _: None)
    assert not done.passed and done.report["result"] == "failed"
    assert done.report["steps"][-1] == {
        "step": "check", "outcome": "failed", "kind": "failed",
        "message": "server ready: the server stopped before it was ready",
    }
    assert "snapshot" in done.report
    assert events(setup)[-1] == ("failed", "check")
    assert revisions.read(setup / "servers" / "family-survival").current() != done.report["revision"]


def test_missing_mods_fail_the_check(setup: Path, tmp_path: Path) -> None:
    folder, blueprint = find(setup, "family-survival")
    (folder / "pack" / "mods").mkdir(parents=True)
    (folder / "pack" / "pack.toml").write_text("")
    (folder / "pack" / "mods" / "chunky.pw.toml").write_text(
        'name = "Chunky"\nfilename = "Chunky-1.4.23.jar"\nside = "server"\n\n[download]\nurl = "https://e.com/c.jar"\n\n'
        '[update]\n[update.modrinth]\nmod-id = "CH"\nversion = "ch1"\n'
    )
    text = (folder / "blueprint.yaml").read_text().replace(
        '  version: "1.21.1"\n', '  version: "1.21.1"\n  mod_loader:\n    type: fabric\n    version: "0.16.14"\n'
    ) + "pack: pack/\n"
    (folder / "blueprint.yaml").write_text(text)
    FakeLocalhost.install_mods = False
    done = deploy.deploy(context(setup), "First deploy")
    assert not done.passed
    assert done.report["checks"][2]["detail"] == "1 of 1 mods missing: Chunky-1.4.23.jar"
    FakeLocalhost.install_mods, FakeLocalhost.jars = True, ["Chunky-1.4.23.jar"]
    assert deploy.deploy(context(setup), "Again").report["checks"][2]["detail"] == "1 of 1 mods installed; the server started"


def modded_and_deployed(setup: Path, tmp_path: Path) -> Path:
    """A running Fabric server with Chunky (server) and Fabric API (both), and a world."""
    folder = setup / "servers" / "family-survival"
    (folder / "pack" / "mods").mkdir(parents=True)
    (folder / "pack" / "pack.toml").write_text("")
    for slug, side, pid in (("chunky", "server", "CH"), ("fabric-api", "both", "FA")):
        (folder / "pack" / "mods" / f"{slug}.pw.toml").write_text(
            f'name = "{slug}"\nfilename = "{slug}.jar"\nside = "{side}"\n\n[download]\nurl = "https://e.com/{slug}.jar"\n\n'
            f'[update]\n[update.modrinth]\nmod-id = "{pid}"\nversion = "{pid.lower()}1"\n'
        )
    text = (folder / "blueprint.yaml").read_text().replace(
        '  version: "1.21.1"\n', '  version: "1.21.1"\n  mod_loader:\n    type: fabric\n    version: "0.16.14"\n'
    ) + "pack: pack/\n"
    (folder / "blueprint.yaml").write_text(text)
    FakeLocalhost.jars = ["chunky.jar", "fabric-api.jar"]
    assert deploy.deploy(context(setup), "First deploy").passed
    make_java_world(world(tmp_path), seed=1234)
    return folder


def add_pack_mod(folder: Path, slug: str, side: str) -> None:
    (folder / "pack" / "mods" / f"{slug}.pw.toml").write_text(
        f'name = "{slug}"\nfilename = "{slug}.jar"\nside = "{side}"\n\n[download]\nurl = "https://e.com/{slug}.jar"\n\n'
        f'[update]\n[update.modrinth]\nmod-id = "{slug.upper()}"\nversion = "{slug}1"\n'
    )


def test_a_client_only_change_never_restarts_the_server(setup: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    folder = modded_and_deployed(setup, tmp_path)
    driver_folder = tmp_path / "data" / "minecraft-assistant" / "servers" / "family-survival"
    (driver_folder / "config" / "kept.txt").write_text("the running server's mount")
    first = revisions.read(folder).current()
    add_pack_mod(folder, "sodium", "client")
    assert deploy.plan(context(setup)).data["snapshot"] == "client_only"
    FakeLocalhost.players_online = ["someone"]
    monkeypatch.setattr(FakeLocalhost, "stop", lambda self: pytest.fail("the server was stopped"))
    monkeypatch.setattr(FakeLocalhost, "start", lambda self: pytest.fail("the server was started"))
    monkeypatch.setattr(deploy.subprocess, "run", lambda *a, **k: pytest.fail("the image was pulled"))
    done = deploy.deploy(context(setup), "Add Sodium")
    assert done.passed and done.report["snapshot_skipped"] == "client_only"
    assert done.report["steps"] == [{"step": "deploy_package", "outcome": "done"}] and done.report["checks"] == []
    assert FakeLocalhost.console_log == []
    assert (driver_folder / "config" / "kept.txt").exists(), "config/ is left alone"
    assert f"revision: {done.report['revision']}" in (driver_folder / "compose.yaml").read_text()
    rid = done.report["revision"]
    assert revisions.read_revision(folder, rid)["lock"] == revisions.read_revision(folder, first)["lock"]
    assert revisions.read(folder).current() == rid
    assert [e for e, _ in events(setup)][-3:] == ["deploying", "step", "deployed"]


def test_a_mod_moved_to_the_client_side_still_changes_the_server(setup: Path, tmp_path: Path) -> None:
    folder = modded_and_deployed(setup, tmp_path)
    chunky = folder / "pack" / "mods" / "chunky.pw.toml"
    chunky.write_text(chunky.read_text().replace('side = "server"', 'side = "client"'))
    data = deploy.plan(context(setup)).data
    assert data["changes"][0]["side"] == "client" and data["snapshot"] == "take"


def test_an_interrupted_deploy_is_closed_by_the_next(setup: Path) -> None:
    folder = setup / "servers" / "family-survival"
    revisions.append(folder, "deploying", "20261201T000000Z", description="Lost")
    revisions.append(folder, "step", "20261201T000000Z", step="start")
    deploy.deploy(context(setup), "First deploy")
    history = revisions.read(folder)
    closing = next(e for e in history.events if e["event"] == "failed")
    assert closing["revision"] == "20261201T000000Z" and closing["step"] == "start"
    assert closing["message"] == "interrupted at the start step; a new deploy replaced it"
    assert history.interrupted() is None


def test_nothing_to_deploy(setup: Path) -> None:
    rid = deploy.deploy(context(setup), "First deploy").report["revision"]
    assert deploy.plan(context(setup)).data["blocked"] == [f"nothing to deploy: the server already runs revision {rid}"]


def invoke(capsys: pytest.CaptureFixture[str], *args: str) -> tuple[int, str, str]:
    code = run(list(args))
    out, err = capsys.readouterr()
    return code, out, err


def test_cli_plan(capsys: pytest.CaptureFixture[str], setup: Path) -> None:
    code, out, err = invoke(capsys, "server", "plan", "family-survival", "--driver", "localhost", "--worlds", str(setup))
    assert (code, out) == (EXIT_OK, "")
    assert err.splitlines() == [
        "Ready to deploy",
        "  current revision  none: never deployed",
        "  driver            localhost",
        "  snapshot          not needed: the world doesn't exist yet",
        "  add minecraft 1.21.1",
        "  add memory 3G",
        "  test run: none for these changes",
        "Right now",
        "  running         no",
        "  players online  none",
    ]


def test_cli_plan_with_nothing_to_deploy_mentions_no_snapshot(
    capsys: pytest.CaptureFixture[str], setup: Path, tmp_path: Path,
) -> None:
    deployed_with_world(setup, tmp_path)
    assert deploy.deploy(context(setup), "Deploy what's waiting", timeout=0, sleep=lambda _: None).passed
    code, out, err = invoke(capsys, "server", "plan", "family-survival", "--worlds", str(setup))
    assert err.splitlines()[0] == "Can't deploy yet"
    assert not any("snapshot" in line for line in err.splitlines()), err


def test_cli_plan_json_keeps_status_outside_the_plan(capsys: pytest.CaptureFixture[str], setup: Path) -> None:
    code, out, err = invoke(
        capsys, "server", "plan", "family-survival", "--driver", "localhost", "--worlds", str(setup), "--json"
    )
    assert (code, err) == (EXIT_OK, "")
    data = json.loads(out)
    assert list(data) == ["server", "plan", "status"]
    assert list(data["plan"]) == [
        "current_revision", "driver", "changes", "drift", "touches_world", "snapshot", "test_run", "messages", "blocked"
    ]
    assert data["server"] == "family-survival"
    assert data["status"] == {**data["status"], "running": False, "players_online": []}
    assert list(data["status"]) == ["checked_at", "running", "players_online"]


def test_cli_deploy_refuses_while_players_are_online(
    capsys: pytest.CaptureFixture[str], setup: Path, tmp_path: Path
) -> None:
    deployed_with_world(setup, tmp_path)
    FakeLocalhost.players_online = ["you", "someone"]
    code, out, err = invoke(capsys, "server", "deploy", "family-survival", "--worlds", str(setup))
    assert (code, out) == (EXIT_CANNOT_RUN, "")
    assert err.splitlines() == [
        "Players are online", "  you, someone", "Warn them, wait, or go ahead with --players-online ok.",
    ]


def test_cli_deploy_refuses_while_blocked(capsys: pytest.CaptureFixture[str], setup: Path) -> None:
    code, out, err = invoke(capsys, "server", "deploy", "family-survival", "--worlds", str(setup))
    assert (code, out) == (EXIT_CANNOT_RUN, "")
    assert err.splitlines() == ["Can't deploy yet", "  no driver chosen: deploy with --driver localhost"]


def test_cli_deploy_json_and_failure(capsys: pytest.CaptureFixture[str], setup: Path, tmp_path: Path) -> None:
    code, out, err = invoke(capsys, "server", "deploy", "family-survival", "--driver", "localhost", "--worlds", str(setup), "--json")
    assert (code, err) == (EXIT_OK, "")
    assert json.loads(out)["result"] == "passed"
    make_java_world(world(tmp_path), seed=1234)
    blueprint = setup / "servers" / "family-survival" / "blueprint.yaml"
    blueprint.write_text(blueprint.read_text() + "settings:\n  view-distance: 12\n")
    FakeLocalhost.ready = False
    code, out, err = invoke(capsys, "server", "deploy", "family-survival", "--worlds", str(setup), "--timeout", "30")
    assert (code, out) == (EXIT_FAILED, "")
    lines = err.splitlines()
    assert lines[0] == "Deploy failed"
    assert lines[-1].startswith("  The server is stopped. Restore the world from snapshot family-survival-")


def test_cli_deploy_report_shows_a_skipped_snapshot(capsys: pytest.CaptureFixture[str], setup: Path) -> None:
    code, out, err = invoke(capsys, "server", "deploy", "family-survival", "--driver", "localhost", "--worlds", str(setup))
    assert (code, out) == (EXIT_OK, "")
    lines = err.splitlines()
    assert lines[0] == "Server deployed"
    assert "  snapshot  skipped: new_world" in lines
    assert "  snapshot: skipped (new_world)" in lines and "  stop: done" in lines


def test_a_failed_deploy_is_not_mistaken_for_hand_edits(setup: Path, tmp_path: Path) -> None:
    deployed_with_world(setup, tmp_path)
    FakeLocalhost.ready = False
    assert not deploy.deploy(context(setup), "Add view-distance", timeout=0, sleep=lambda _: None).passed
    data = deploy.plan(context(setup)).data
    assert data["drift"] == [] and data["blocked"] == []
    assert data["changes"] == [{"kind": "setting", "action": "add", "key": "view-distance", "to": 12}]


def test_a_hung_server_is_stopped(setup: Path, tmp_path: Path) -> None:
    deployed_with_world(setup, tmp_path)
    FakeLocalhost.hangs = True
    done = deploy.deploy(context(setup), "Add view-distance", timeout=0, sleep=lambda _: None)
    assert not done.passed
    assert done.report["steps"][-1]["message"] == "server ready: not ready after 0 seconds"
    assert not (tmp_path / "data" / "minecraft-assistant" / "servers" / "family-survival" / ".running").exists()


def two_deploys(setup: Path, tmp_path: Path) -> tuple[str, str]:
    """A first deploy, then a settings change that snapshotted the world: (first, second)."""
    deployed_with_world(setup, tmp_path)
    folder = setup / "servers" / "family-survival"
    first = revisions.read(folder).current()
    second = deploy.deploy(context(setup), "Add view-distance").report["revision"]
    assert first and second != first
    return first, second


def test_rollback_needs_a_world_choice_when_the_world_may_have_changed(setup: Path, tmp_path: Path) -> None:
    first, second = two_deploys(setup, tmp_path)
    with pytest.raises(deploy.WorldChoiceNeeded) as needed:
        deploy.rollback(context(setup), first, None)
    assert needed.value.snapshot_id == f"family-survival-{second}.tar.gz"
    assert "view-distance" in (setup / "servers" / "family-survival" / "blueprint.yaml").read_text(), "nothing written"


def test_rollback_keeping_the_world(setup: Path, tmp_path: Path) -> None:
    first, _ = two_deploys(setup, tmp_path)
    (world(tmp_path) / "played-since.txt").write_text("a new house")
    done = deploy.rollback(context(setup), first, "keep")
    assert done.passed and done.report["contents_from"] == first and "world_from" not in done.report
    folder = setup / "servers" / "family-survival"
    assert "view-distance" not in (folder / "blueprint.yaml").read_text()
    assert (world(tmp_path) / "played-since.txt").exists()
    revision = revisions.read_revision(folder, done.report["revision"])
    assert revision["contents_from"] == first and "world_from" not in revision
    deploying = [e for e in revisions.read(folder).events if e["event"] == "deploying"][-1]
    assert deploying == {
        **deploying, "contents_from": first, "description": f"Roll back to {first}: removed view-distance 12",
        "changes": [{"kind": "setting", "action": "remove", "key": "view-distance", "from": 12}],
    }
    assert "world_from" not in deploying, "the world was kept"
    assert deploy.plan(context(setup)).data["blocked"][0].startswith("nothing to deploy")


def test_rollback_restoring_the_world(setup: Path, tmp_path: Path) -> None:
    first, second = two_deploys(setup, tmp_path)
    (world(tmp_path) / "played-since.txt").write_text("a new house")
    done = deploy.rollback(context(setup), first, "restore")
    assert done.passed
    assert done.report["world_from"] == {"driver": "localhost", "id": f"family-survival-{second}.tar.gz"}
    assert [s["step"] for s in done.report["steps"]] == [
        "snapshot", "stop", "restore_world", "deploy_package", "start", "check",
    ]
    assert done.report["checks"][1]["name"] == "restored world was loaded"
    assert done.report["checks"][1]["result"] == "passed"
    assert not (world(tmp_path) / "played-since.txt").exists()
    assert (world(tmp_path) / "level.dat").is_file()
    snapshots = tmp_path / "data" / "minecraft-assistant" / "snapshots"
    assert (snapshots / done.report["snapshot"]["id"]).is_file(), "the replaced world was snapshotted first"
    assert sorted(p.name for p in world(tmp_path).parent.iterdir()) == ["family-survival"], "nothing left beside it"
    folder = setup / "servers" / "family-survival"
    assert revisions.read_revision(folder, done.report["revision"])["world_from"] == done.report["world_from"]
    assert ("step", "restore_world") in events(setup)
    deploying = [e for e in revisions.read(folder).events if e["event"] == "deploying"][-1]
    assert (deploying["description"], deploying["world_from"]) == (
        f"Roll back to {first}: removed view-distance 12; world restored", second,
    ), "the revision whose snapshot the world came from"
    assert list(deploying) == ["at", "event", "revision", "description", "contents_from", "changes", "world_from"]


def test_every_deploy_records_its_changes(setup: Path, tmp_path: Path) -> None:
    first, second = two_deploys(setup, tmp_path)
    found = {e["revision"]: e for e in revisions.read(setup / "servers" / "family-survival").events if e["event"] == "deploying"}
    assert found[second]["changes"] == [{"kind": "setting", "action": "add", "key": "view-distance", "to": 12}]
    assert {c["kind"] for c in found[first]["changes"]} >= {"minecraft"}, "a first deploy: everything is new"


@pytest.mark.parametrize(("changes", "words"), [
    ([{"kind": "mod", "action": "remove", "key": "chunky", "version": "1.4.27"}], "removed chunky 1.4.27"),
    ([{"kind": "mod", "action": "add", "key": "lithium", "version": "0.15.4"}], "added lithium 0.15.4"),
    ([{"kind": "mod", "action": "change", "key": "sodium", "from": "0.6.1", "to": "0.6.3"}], "updated sodium 0.6.1 → 0.6.3"),
    ([{"kind": "setting", "action": "change", "key": "view-distance", "from": 10, "to": 12}], "view-distance 10 → 12"),
    ([{"kind": "minecraft", "action": "change", "from": "1.21.1", "to": "1.21.4"}], "Minecraft 1.21.1 → 1.21.4"),
    ([{"kind": "setting", "action": "add", "key": f"s{i}", "to": i} for i in range(6)],
     "added s0 0; added s1 1; added s2 2; added s3 3 and 2 more"),
])
def test_changes_in_words(changes: list[dict[str, Any]], words: str) -> None:
    assert deploy.describe_changes(changes) == words


def test_rollback_after_a_failed_deploy(setup: Path, tmp_path: Path) -> None:
    deployed_with_world(setup, tmp_path)
    first = revisions.read(setup / "servers" / "family-survival").current()
    assert first is not None
    FakeLocalhost.ready = False
    assert not deploy.deploy(context(setup), "Add view-distance", timeout=0, sleep=lambda _: None).passed
    FakeLocalhost.ready = True
    done = deploy.rollback(context(setup), first, "keep")
    assert done.passed and revisions.read(setup / "servers" / "family-survival").current() == done.report["revision"]


@pytest.mark.parametrize(
    ("case", "reason"),
    [
        ("unknown", "20200101T000000Z isn't a revision this server deployed and still keeps; see server history"),
        ("unsaved", "the blueprint or pack has changes that haven't been deployed: deploy them or undo them first"),
        ("current", "nothing to roll back: the server already runs {second}"),
        ("world", "{first} played the world creative-build, not family-survival; rolling back across worlds isn't supported"),
        ("restore", "no deploy since {second} could have changed the world, so there's nothing to put back; leave out --world"),
    ],
)
def test_rollback_refusals(setup: Path, tmp_path: Path, case: str, reason: str) -> None:
    first, second = two_deploys(setup, tmp_path)
    blueprint = setup / "servers" / "family-survival" / "blueprint.yaml"
    to = {"unknown": "20200101T000000Z", "unsaved": first, "current": second, "restore": second, "world": first}[case]
    if case == "world":
        frozen = setup / "servers" / "family-survival" / "revisions" / first / "contents" / "blueprint.yaml"
        frozen.write_text(frozen.read_text().replace("world: family-survival", "world: creative-build"))
    if case == "unsaved":
        blueprint.write_text(blueprint.read_text().replace("view-distance: 12", "view-distance: 14"))
    if case == "restore":  # a later client-only deploy, which never touches the world
        folder = setup / "servers" / "family-survival"
        third = "29991231T000000Z"
        shutil.copytree(folder / "revisions" / second, folder / "revisions" / third)
        record = folder / "revisions" / third / "revision.yaml"
        text = record.read_text()
        record.write_text(text[: text.index("snapshot:")] + "snapshot_skipped: client_only\n" + text[text.index("lock:"):])
        revisions.append(folder, "deployed", third)
    before = blueprint.read_text()
    with pytest.raises(deploy.Blocked) as blocked:
        deploy.rollback(context(setup), to, "restore" if case == "restore" else "keep")
    assert blocked.value.reasons == [reason.format(first=first, second=second)]
    assert blueprint.read_text() == before


def test_cli_rollback_asks_about_the_world(capsys: pytest.CaptureFixture[str], setup: Path, tmp_path: Path) -> None:
    first, second = two_deploys(setup, tmp_path)
    code, out, err = invoke(capsys, "server", "rollback", "family-survival", "--to", first, "--worlds", str(setup))
    assert (code, out) == (EXIT_CANNOT_RUN, "")
    assert err.splitlines() == [
        "Choose what happens to the world",
        f"  a deploy since {first} could have changed it; the world as it was is in snapshot family-survival-{second}.tar.gz",
        "Use --world restore to put it back, losing play since, or --world keep to keep it as it is.",
    ]
    code, out, err = invoke(capsys, "server", "rollback", "family-survival", "--to", first, "--world", "keep",
                            "--worlds", str(setup))
    assert code == EXIT_OK and err.splitlines()[0] == "Rolled back"
    assert err.splitlines()[2] == f"  contents from  {first}"


def upgraded(setup: Path, tmp_path: Path) -> str:
    """Deployed on 1.21.1, then upgraded to 1.21.4, which the world is now saved by. Returns the 1.21.1 revision."""
    deployed_with_world(setup, tmp_path)
    folder = setup / "servers" / "family-survival"
    first = revisions.read(folder).current()
    assert first is not None
    blueprint = folder / "blueprint.yaml"
    blueprint.write_text(blueprint.read_text().replace('version: "1.21.1"', 'version: "1.21.4"'))
    assert deploy.deploy(context(setup), "Upgrade to 1.21.4").passed
    make_java_world(world(tmp_path), seed=1234, version="1.21.4")
    return first


def test_rolling_back_an_upgrade_needs_the_world_restored(setup: Path, tmp_path: Path) -> None:
    first = upgraded(setup, tmp_path)
    blueprint = setup / "servers" / "family-survival" / "blueprint.yaml"
    before = blueprint.read_text()
    with pytest.raises(deploy.Blocked) as blocked:
        deploy.rollback(context(setup), first, "keep")
    assert blocked.value.reasons == [
        f"{first} runs Minecraft 1.21.1, older than the 1.21.4 that last saved the world: "
        "use --world restore to put back the world as it was then"
    ]
    assert blueprint.read_text() == before, "refused before anything was written"
    frozen = setup / "servers" / "family-survival" / "revisions" / first / "contents" / "blueprint.yaml"
    blueprint.write_text(frozen.read_text())  # as an interrupted rollback leaves it; a retry must still work
    done = deploy.rollback(context(setup), first, "restore")
    assert done.passed, done.report
    assert 'version: "1.21.1"' in blueprint.read_text()


def test_mod_hand_edits_are_named_by_key_and_version(setup: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    modded_and_deployed(setup, tmp_path)
    compose = tmp_path / "data" / "minecraft-assistant" / "servers" / "family-survival" / "compose.yaml"
    text = compose.read_text()
    compose.write_text(text.replace("CH:ch1", "CH:ch2").replace("FA:fa1", "FA:fa1\n        XY:xy1"))
    releases = {"ch1": "1.4.23", "ch2": "1.4.27", "xy1": "3.0"}
    monkeypatch.setattr(modrinth, "get", lambda path, params=None: [
        {"id": v, "project_id": "", "version_number": n, "date_published": "", "dependencies": []} for v, n in releases.items()
    ] if path == "/versions" else {"id": "XY", "slug": "xaeros-minimap", "title": "Minimap", "client_side": "required", "server_side": "optional"})
    assert deploy.plan(context(setup)).data["drift"] == [
        {"kind": "mod", "key": "chunky", "expected": "1.4.23", "found": "1.4.27"},
        {"kind": "mod", "key": "xaeros-minimap", "expected": None, "found": "3.0"},
    ]
    monkeypatch.setattr(modrinth, "get", lambda path, params=None: (_ for _ in ()).throw(modrinth.ModrinthUnavailable("down")))
    assert deploy.plan(context(setup)).data["drift"][1] == {"kind": "mod", "key": "XY", "expected": None, "found": "xy1"}, \
        "Modrinth's ids when it can't be reached"


@pytest.fixture
def on_fake_driver(setup: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The server set up to run on the fake external driver; returns its "remote" folder."""
    import sys

    tests = Path(__file__).parent
    program = tmp_path / "bin" / "minecraft-assistant-driver-fake"
    program.parent.mkdir()
    program.write_text(f"#!{sys.executable}\nimport sys\nsys.path.insert(0, {str(tests)!r})\nimport fake_driver\nfake_driver.main()\n")
    program.chmod(0o755)
    monkeypatch.setenv("PATH", f"{program.parent}:{os.environ['PATH']}")
    remote = tmp_path / "remote"
    (tmp_path / "no-config.yaml").write_text(
        f"minecraft_eula: accepted\nstorage: {tmp_path / 'storage'}\n"
        f"drivers:\n  fake:\n    settings:\n      root: {remote}\n      tests: {tests}\n"
    )
    return remote


def calls(remote: Path) -> list[tuple[str, bool]]:
    return [(c["step"], c["confirmed"]) for c in map(json.loads, (remote / "calls.jsonl").read_text().splitlines())
            if c["step"] != "describe"]


def test_deploying_through_an_external_driver(setup: Path, on_fake_driver: Path) -> None:
    remote = on_fake_driver
    done = deploy.deploy(context(setup, "fake"), "First deploy")
    assert done.passed, done.report
    assert done.report["snapshot_skipped"] == "new_world"
    assert [c["result"] for c in done.report["checks"]] == ["passed", "passed", "passed"]
    assert done.report["checks"][2]["detail"] == "no mods: a vanilla server"
    compose = (remote / "compose.yaml").read_text()
    assert "name: mc-family-survival" in compose and "/srv/fake/world:/data/world" in compose
    assert "UID" not in compose, "the infrastructure decides the user on other hosts"
    assert (setup / "servers" / "family-survival" / "instance.yaml").read_text() == "schema_version: 1\ndriver: fake\n"

    blueprint = setup / "servers" / "family-survival" / "blueprint.yaml"
    blueprint.write_text(blueprint.read_text() + "settings:\n  view-distance: 12\n")
    (remote / "calls.jsonl").unlink()
    second = deploy.deploy(context(setup, None), "Add view-distance")
    assert second.passed, second.report
    assert second.report["snapshot"] == {"driver": "fake", "id": second.report["revision"]}
    assert second.report["checks"][1]["detail"] == 'level "New World", seed unchanged'
    steps = [s for s, _ in calls(remote)]
    assert steps.count("read_package") == 2, "once for the plan, once for the package being updated"
    operations = {c["step"]: c["operation"] for c in map(json.loads, (remote / "calls.jsonl").read_text().splitlines())}
    assert operations["deploy_package"] == operations["snapshot"] == second.report["revision"], \
        "the steps that act carry the revision as their operation, so repeating them is safe"
    assert "snapshot" in steps and steps.index("snapshot") < steps.index("stop") < steps.index("deploy_package") < steps.index("start")


def test_rolling_back_through_an_external_driver(setup: Path, on_fake_driver: Path) -> None:
    remote = on_fake_driver
    first = deploy.deploy(context(setup, "fake"), "First deploy").report["revision"]
    blueprint = setup / "servers" / "family-survival" / "blueprint.yaml"
    blueprint.write_text(blueprint.read_text() + "settings:\n  view-distance: 12\n")
    deploy.deploy(context(setup, None), "Add view-distance")
    (remote / "world" / "played-since.txt").write_text("a new house")
    done = deploy.rollback(context(setup, None), first, "restore")
    assert done.passed, done.report
    assert ("restore", True) in calls(remote), "restoring is confirmed by --world restore"
    assert not (remote / "world" / "played-since.txt").exists()


def test_an_external_driver_missing_a_step_says_so(setup: Path, on_fake_driver: Path, tmp_path: Path) -> None:
    config = tmp_path / "no-config.yaml"
    config.write_text(config.read_text() + "      skip: [placement]\n")
    with pytest.raises(DriverFailed, match="the fake driver can't placement"):
        deploy.deploy(context(setup, "fake"), "First deploy")


def test_a_driver_that_cant_be_found_blocks_the_plan(setup: Path) -> None:
    assert deploy.plan(context(setup, "nowhere")).data["blocked"] == [
        "there's no minecraft-assistant-driver-nowhere on the PATH, and the settings file names no path for it"
    ]


def test_test_runs_on_external_drivers_are_refused_for_now(setup: Path, on_fake_driver: Path) -> None:
    from minecraft_assistant.server import testrun

    deploy.deploy(context(setup, "fake"), "First deploy")
    with pytest.raises(deploy.Blocked, match="test runs for servers on other hosts come later: this one runs on the fake driver"):
        testrun.test_run(context(setup, None))


@pytest.fixture
def manual(setup: Path, tmp_path: Path) -> Path:
    """The server on the manual driver, with its world on "the server's machine" (a folder here)."""
    there = tmp_path / "server-machine" / "world"
    make_java_world(there, seed=4321)
    (setup / "servers" / "family-survival" / "instance.yaml").write_text(
        f"schema_version: 1\ndriver: manual\ndriver_settings:\n  world_path: {there}\n"
    )
    return there


def test_a_manual_deploy_waits_for_each_step(setup: Path, manual: Path, tmp_path: Path) -> None:
    data = tmp_path / "data" / "minecraft-assistant"
    first = deploy.deploy(context(setup, None), "First deploy")
    assert first.result == "waiting" and first.report["waiting"]["step"] == "snapshot"
    assert first.report["waiting"]["instructions"][1].startswith(f"Copy the world folder {manual} to {manual}-before-")
    assert (data / "servers" / "family-survival" / "deploying.json").is_file()
    with pytest.raises(deploy.Blocked, match="is waiting for you to snapshot: finish it, then run with --resume"):
        deploy.deploy(context(setup, None), "Another")
    waits = []
    done = first
    while done.result == "waiting" and done.report["waiting"]["step"] != "check":
        waits.append(done.report["waiting"]["step"])
        done = deploy.deploy(context(setup, None), "", resume=True)
    assert waits == ["snapshot", "stop", "deploy_package", "start"]
    handed = data / "servers" / "family-survival" / "package" / "compose.yaml"
    assert f"{manual}:/data/world" in handed.read_text() and "UID" not in handed.read_text()
    log = tmp_path / "latest.log"
    log.write_text(f"[Server thread/INFO]: Preparing level \"world\"\n[Server thread/INFO]: {READY_LINE}\n")
    finished = deploy.deploy(context(setup, None), "", resume=True, log_file=log)
    assert finished.passed, finished.report
    assert [(c["id"], c["detail"]) for c in finished.report["checks"]][1:] == [
        ("world-loaded", "no new world was generated, per the log"),
        ("mods-loaded", "no mods: a vanilla server"),
    ]
    assert [s.get("by") for s in finished.report["steps"]] == ["you", "you", "you", "you", None]
    folder = setup / "servers" / "family-survival"
    revision = revisions.read_revision(folder, finished.report["revision"])
    assert revision["snapshot"] == {"driver": "manual", "id": f"{manual}-before-{finished.report['revision']}"}
    assert revision["lock"]["image_digest"] == "unknown"
    assert [e for e, _ in events(setup)].count("waiting") == 5
    assert not (data / "servers" / "family-survival" / "deploying.json").exists()


def test_the_checks_need_a_log_when_the_driver_cant_read_one(setup: Path, manual: Path, tmp_path: Path) -> None:
    done = deploy.deploy(context(setup, None), "First deploy")
    while done.result == "waiting" and done.report["waiting"]["step"] != "check":
        done = deploy.deploy(context(setup, None), "", resume=True)
    assert done.report["waiting"]["instructions"][-1] == "Then resume with --log <file>."
    log = tmp_path / "crashed.log"
    log.write_text("[Server thread/ERROR]: Exception in server tick loop\n")
    failed = deploy.deploy(context(setup, None), "", resume=True, log_file=log)
    assert not failed.passed
    assert failed.report["steps"][-1]["message"] == "server ready: the log you gave doesn't show the server getting ready"


def test_a_step_an_external_driver_lacks_waits_for_the_person(setup: Path, on_fake_driver: Path, tmp_path: Path) -> None:
    deploy.deploy(context(setup, "fake"), "First deploy")
    config = tmp_path / "no-config.yaml"
    config.write_text(config.read_text() + "      skip: [snapshot]\n")
    blueprint = setup / "servers" / "family-survival" / "blueprint.yaml"
    blueprint.write_text(blueprint.read_text() + "settings:\n  view-distance: 12\n")
    waiting = deploy.deploy(context(setup, None), "Add view-distance")
    assert (waiting.result, waiting.report["waiting"]["step"]) == ("waiting", "snapshot")
    assert "Copy the world folder /srv/fake/world to /srv/fake/world-before-" in waiting.report["waiting"]["instructions"][1]
    done = deploy.deploy(context(setup, None), "", resume=True)
    assert done.passed, done.report
    assert done.report["steps"][0] == {"step": "snapshot", "outcome": "done", "by": "you"}


def test_resume_without_a_waiting_deploy(setup: Path) -> None:
    with pytest.raises(deploy.Blocked, match="there's no deploy to resume"):
        deploy.deploy(context(setup), "", resume=True)


def test_cli_waiting(capsys: pytest.CaptureFixture[str], setup: Path, manual: Path) -> None:
    code, out, err = invoke(capsys, "server", "deploy", "family-survival", "--worlds", str(setup))
    assert (code, out) == (3, "")
    lines = err.splitlines()
    assert lines[0] == "Waiting for you: snapshot"
    assert lines[1] == "  1. Pause saving: in the server's console, type save-off, then save-all flush."
    assert lines[-2:] == ["  When it's done, run:", "    minecraft-assistant server deploy family-survival --resume"]
    code, out, err = invoke(capsys, "server", "deploy", "family-survival", "--worlds", str(setup), "--resume", "--json")
    assert code == 3 and json.loads(out)["waiting"]["step"] == "stop"


def test_resume_repeats_a_step_a_crash_interrupted(setup: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    deployed_with_world(setup, tmp_path)

    def crash(self: FakeLocalhost) -> None:
        raise SystemExit("power cut")

    working = FakeLocalhost.start
    monkeypatch.setattr(FakeLocalhost, "start", crash)
    with pytest.raises(SystemExit):
        deploy.deploy(context(setup), "Add view-distance")
    assert events(setup)[-1] == ("step", "start")
    monkeypatch.setattr(FakeLocalhost, "start", working)  # never monkeypatch.undo(): it would undo the safe environment too
    done = deploy.deploy(context(setup), "", resume=True)
    assert done.passed, done.report
    assert [s["step"] for s in done.report["steps"]] == ["snapshot", "stop", "deploy_package", "start", "check"]
    assert "snapshot" in done.report, "the snapshot taken before the crash is kept"


def compose_of(tmp_path: Path) -> str:
    return (tmp_path / "data" / "minecraft-assistant" / "servers" / "family-survival" / "compose.yaml").read_text()


def test_a_setting_leaving_the_blueprint_goes_back_to_its_default(setup: Path, tmp_path: Path) -> None:
    first, _ = two_deploys(setup, tmp_path)  # the second deploy added view-distance: 12
    blueprint = setup / "servers" / "family-survival" / "blueprint.yaml"
    blueprint.write_text(blueprint.read_text().replace("settings:\n  view-distance: 12\n", "settings:\n  some-mod-option: 3\n"))
    data = deploy.plan(context(setup)).data
    assert [m["text"] for m in data["messages"]] == [
        "view-distance leaves the blueprint, so it goes back to Minecraft's default (10), not necessarily to what it was before",
    ]
    assert deploy.deploy(context(setup), "Drop view-distance").passed
    assert "view-distance=10" in compose_of(tmp_path) and "some-mod-option=3" in compose_of(tmp_path)
    blueprint.write_text(blueprint.read_text().replace("settings:\n  some-mod-option: 3\n", ""))
    data = deploy.plan(context(setup)).data
    assert data["drift"] == [], "a setting at its default isn't a hand edit"
    assert [m["text"] for m in data["messages"]] == [
        "some-mod-option leaves the blueprint but its default isn't known, so it stays as it is on the server",
    ]
    assert deploy.deploy(context(setup), "Drop some-mod-option").passed
    assert "some-mod-option" not in compose_of(tmp_path) and "view-distance" not in compose_of(tmp_path)
    assert deploy.plan(context(setup)).data["drift"] == []


def test_a_rollback_resets_settings_the_earlier_revision_didnt_have(setup: Path, tmp_path: Path) -> None:
    first, _ = two_deploys(setup, tmp_path)
    assert deploy.rollback(context(setup), first, "keep").passed
    assert "view-distance=10" in compose_of(tmp_path)


def test_the_defaults_come_from_a_fresh_server() -> None:
    from minecraft_assistant.server import package
    from minecraft_assistant.server.blueprint import REFUSED_SETTINGS

    defaults = package.property_defaults()
    assert len(defaults) == 55 and all(isinstance(v, str) for v in defaults.values())
    assert (defaults["view-distance"], defaults["motd"], defaults["level-seed"]) == ("10", "A Minecraft Server", "")
    assert not set(defaults) & set(REFUSED_SETTINGS), "the refused settings are never sent"


def test_neoforge_mods_are_checked_against_its_own_list(setup: Path, on_fake_driver: Path, tmp_path: Path) -> None:
    folder = setup / "servers" / "family-survival"
    (folder / "pack" / "mods").mkdir(parents=True)
    (folder / "pack" / "pack.toml").write_text("")
    for slug, side in (("create", "both"), ("chunky", "server"), ("sodium", "client")):
        (folder / "pack" / "mods" / f"{slug}.pw.toml").write_text(
            f'name = "{slug}"\nfilename = "{slug}.jar"\nside = "{side}"\n\n[download]\nurl = "https://e.com/{slug}.jar"\n'
        )
    text = (folder / "blueprint.yaml").read_text().replace(
        '  version: "1.21.1"\n', '  version: "1.21.1"\n  mod_loader:\n    type: neoforge\n    version: "21.1.244"\n'
    ) + "pack: pack/\n"
    (folder / "blueprint.yaml").write_text(text)
    config = tmp_path / "no-config.yaml"
    config.write_text(config.read_text() + "      neoforge_files: [create.jar, chunky.jar]\n")
    done = deploy.deploy(context(setup, "fake"), "First deploy")
    assert done.passed, done.report
    assert done.report["checks"][2]["detail"] == "2 of 2 mod files found by NeoForge, and the server got ready"
    config.write_text(config.read_text().replace("neoforge_files: [create.jar, chunky.jar]", "neoforge_files: [create.jar]"))
    (folder / "pack" / "mods" / "lithium.pw.toml").write_text(
        'name = "lithium"\nfilename = "lithium.jar"\nside = "both"\n\n[download]\nurl = "https://e.com/l.jar"\n')
    failed = deploy.deploy(context(setup, None), "Add lithium")
    assert not failed.passed
    assert failed.report["steps"][-1]["message"] == (
        "expected mods loaded: 2 of 3 mod files not found by NeoForge: chunky.jar, lithium.jar")


def test_neoforges_mod_file_lines() -> None:
    from minecraft_assistant.server import testrun

    log = ('[08Dec2026 17:03:39.804] [main/INFO] [net.neoforged.fml.loading.moddiscovery.ModDiscoverer/SCAN]: '
           'Found mod file "abridged-2.0.2-neoforge-21.1.jar" [locator: {mods folder locator at /data/mods}, reader: mod manifest]\n'
           '[main/INFO] [net.neoforged.fml.loading.moddiscovery.ModDiscoverer/SCAN]: '
           'Found mod file "neoforge-21.1.244-universal.jar" [locator: {maven libraries}, reader: mod manifest]\n')
    assert testrun.found_neoforge_files(log) == {"abridged-2.0.2-neoforge-21.1.jar"}, "only the mods folder"
    assert testrun.found_neoforge_files("Done (1.0s)!") is None
