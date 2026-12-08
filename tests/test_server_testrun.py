"""Test runs, with a fake test server that keeps real files and fake jars checked by hash."""

from __future__ import annotations

import hashlib
import io
import json
import subprocess
import zipfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from pynbt import TAG_Compound, TAG_Int, TAG_List, TAG_String
from test_server_deploy import FakeLocalhost, context, events, fakes, invoke, setup, world  # noqa: F401 - fixtures
from worldgen import make_java_world, nbt_bytes, write_region

from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, EXIT_FAILED, EXIT_OK
from minecraft_assistant.server import deploy, revisions, testrun
from minecraft_assistant.world.entities import Entity

READY_LINE = 'Done (2.580s)! For help, type "help"'


class FakeTestServer(FakeLocalhost):
    """The disposable test server: generates the far chunk it's asked for and lists its mods like Fabric."""

    loaded: list[str] = []
    errors: list[str] = []
    generates = True
    removes: list[str] = []
    downs = 0

    def docker(self, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        assert args[0] == "down", args
        FakeTestServer.downs += 1
        (self.folder / ".running").unlink(missing_ok=True)
        return subprocess.CompletedProcess(args, 0, "", "")

    def mounted(self) -> Path:
        return Path(next(
            line.strip()[2:].rsplit(":/data/world", 1)[0]
            for line in (self.folder / "compose.yaml").read_text().splitlines() if line.strip().endswith(":/data/world")
        ))

    compose = ""

    def start(self) -> None:
        FakeTestServer.compose = (self.folder / "compose.yaml").read_text()
        super().start()
        copy = self.mounted()
        if FakeTestServer.removes and (copy / "entities" / "r.0.0.mca").exists():
            kept = [e for e in ENTITIES if e not in FakeTestServer.removes]
            payload = nbt_bytes({"Entities": TAG_List(TAG_Compound, [TAG_Compound({"id": TAG_String(e)}) for e in kept])})
            write_region(copy / "entities" / "r.0.0.mca", {(0, 0): payload})

    def logs(self, service: str, since: str) -> str:
        if not FakeTestServer.ready:
            return "crashed\n"
        listing = "".join(f"\t- {mod} 1.0\n" for mod in FakeTestServer.loaded)
        errors = "".join(f"[12:00:00] [Server thread/ERROR]: {e}\n" for e in FakeTestServer.errors)
        return f"[main/INFO]: Loading {len(FakeTestServer.loaded)} mods:\n{listing}[Server thread/INFO]: {READY_LINE}\n{errors}"

    def console(self, service: str, command: str) -> str:
        FakeLocalhost.console_log.append(command)
        if command.startswith("forceload add") and FakeTestServer.generates:
            x, z = (int(v) // 16 for v in command.split()[2:4])
            payload = nbt_bytes({"DataVersion": TAG_Int(3955), "Status": TAG_String("minecraft:full"), "sections": TAG_List(TAG_Compound, [])})
            write_region(self.mounted() / "region" / f"r.{x // 32}.{z // 32}.mca", {(x % 32, z % 32): payload})
        return ""


ENTITIES = ["minecraft:cow", "minecraft:cow", "examplemod:robot"]


def jar(mod_id: str, depends: dict[str, str] | None = None, environment: str = "*") -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        archive.writestr("fabric.mod.json", json.dumps(
            {"id": mod_id, "version": "1.0.0", "name": mod_id.title(), "environment": environment, "depends": depends or {}}
        ))
    return out.getvalue()


JARS: dict[str, bytes] = {}


@pytest.fixture(autouse=True)
def test_server(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(testrun, "Localhost", FakeTestServer)
    original = testrun.tempfile.mkdtemp

    def mkdtemp(*args: Any, **kwargs: Any) -> str:
        if kwargs.get("prefix") == "minecraft-assistant-test-run-":
            (tmp_path / "scratch").mkdir()
            return str(tmp_path / "scratch")
        return original(*args, **kwargs)

    monkeypatch.setattr(testrun.tempfile, "mkdtemp", mkdtemp)
    monkeypatch.setattr(testrun, "CHUNK_WAIT", 0.5)
    FakeTestServer.loaded, FakeTestServer.errors, FakeTestServer.generates = ["chunky"], [], True
    FakeTestServer.removes, FakeTestServer.downs = [], 0


def add_jar(folder: Path, slug: str, side: str, content: bytes) -> None:
    JARS[f"https://e.com/{slug}.jar"] = content
    (folder / "pack" / "mods" / f"{slug}.pw.toml").write_text(
        f'name = "{slug}"\nfilename = "{slug}.jar"\nside = "{side}"\n\n[download]\nurl = "https://e.com/{slug}.jar"\n'
        f'hash-format = "sha256"\nhash = "{hashlib.sha256(content).hexdigest()}"\n\n'
        f'[update]\n[update.modrinth]\nmod-id = "{slug.upper()}"\nversion = "{slug}1"\n'
    )


def download(url: str) -> bytes:
    return JARS[url]


@pytest.fixture
def modded(setup: Path, tmp_path: Path) -> Path:  # noqa: F811
    """A deployed Fabric server with Chunky, on a lived-in world, and a client mod added since."""
    folder = setup / "servers" / "family-survival"
    (folder / "pack" / "mods").mkdir(parents=True)
    (folder / "pack" / "pack.toml").write_text("")
    add_jar(folder, "chunky", "server", jar("chunky", {"minecraft": ">=1.21-"}))
    text = (folder / "blueprint.yaml").read_text().replace(
        '  version: "1.21.1"\n', '  version: "1.21.1"\n  mod_loader:\n    type: fabric\n    version: "0.16.14"\n'
    ) + "pack: pack/\n"
    (folder / "blueprint.yaml").write_text(text)
    FakeLocalhost.jars = ["chunky.jar"]
    assert deploy.deploy(context(setup), "First deploy").passed
    make_java_world(world(tmp_path), seed=1234, entities={"": ENTITIES})
    add_jar(folder, "sodium", "client", jar("sodium", environment="client"))
    return folder


def run(setup: Path) -> testrun.TestRun:  # noqa: F811
    return testrun.test_run(context(setup), timeout=0, sleep=lambda _: None, download=download)


def test_a_passing_test_run(setup: Path, modded: Path, tmp_path: Path) -> None:  # noqa: F811
    done = run(setup)
    record = done.record
    assert done.passed and record["result"] == "passed"
    assert list(record) == [
        "format", "kind", "assistant_version", "result", "server", "current_revision", "changes",
        "fingerprint", "snapshot", "checks", "messages",
    ]
    assert record["kind"] == "server-test-run" and record["current_revision"] == revisions.read(modded).current()
    assert [c["key"] for c in record["changes"]] == ["sodium"]
    assert [(c["id"], c["result"]) for c in record["checks"]] == [
        ("server-ready", "passed"), ("world-loaded", "passed"), ("mods-loaded", "passed"),
        ("nothing-lost", "passed"), ("new-chunk", "passed"), ("jar-scan", "passed"),
    ]
    assert record["checks"][2]["detail"] == "1 of 1 mods in the loader's list"
    assert record["checks"][5]["detail"] == "2 jars, no problems"
    assert json.loads((modded / "test-runs" / f"{done.id}.json").read_text()) == record
    last = revisions.read(modded).events[-1]
    assert (last["event"], last["test_run"], last["result"]) == ("test_run", done.id, "passed")
    assert FakeTestServer.downs == 1 and not (tmp_path / "scratch").exists(), "the copy and its server are gone"
    assert FakeLocalhost.console_log[:3] == ["save-off", "save-all flush", "save-on"], "the real server saves again"
    assert "ports:" not in FakeTestServer.compose and "restart:" not in FakeTestServer.compose
    assert "minecraft-family-survival-test-run" in FakeTestServer.compose
    added = next(c for c in FakeLocalhost.console_log if c.startswith("forceload add"))
    assert FakeLocalhost.console_log[-1] == added.replace("add", "remove"), "the chunk isn't left force-loaded"


def test_a_passing_test_run_is_noted_by_plan_and_deploy(setup: Path, modded: Path) -> None:  # noqa: F811
    tid = run(setup).id
    assert deploy.plan(context(setup)).data["test_run"] == {"id": tid, "result": "passed"}
    done = deploy.deploy(context(setup), "Add Sodium")
    assert revisions.read_revision(modded, done.report["revision"])["test_run"] == tid
    add_jar(modded, "lithium", "both", jar("lithium"))
    assert deploy.plan(context(setup)).data["test_run"] is None, "other contents than were tested"


def test_a_failing_test_run(setup: Path, modded: Path) -> None:  # noqa: F811
    add_jar(modded, "sodium-extra", "client", jar("sodium-extra", {"sodium": ">=2.0"}, "client"))
    FakeTestServer.loaded, FakeTestServer.removes, FakeTestServer.generates = [], ["examplemod:robot"], False
    done = run(setup)
    assert not done.passed
    checks = {c["id"]: (c["result"], c["detail"]) for c in done.record["checks"]}
    assert checks["mods-loaded"] == ("failed", "1 of 1 not in the loader's list: chunky")
    assert checks["nothing-lost"][0] == "failed"
    assert checks["new-chunk"][0] == "failed"
    assert checks["jar-scan"] == ("failed", "1 problem in 3 jars")
    texts = [m["text"] for m in done.record["messages"]]
    assert "Sodium-Extra 1.0.0 needs Sodium >=2.0; the pack has 1.0.0" in texts
    assert "every examplemod:robot (1) is gone" in texts
    assert revisions.read(modded).events[-1]["result"] == "failed"
    assert deploy.plan(context(setup)).data["test_run"]["result"] == "failed"
    assert "test_run" not in revisions.read_revision(modded, deploy.deploy(context(setup), "x").report["revision"])


def test_errors_while_generating_fail_the_new_chunk(setup: Path, modded: Path) -> None:  # noqa: F811
    FakeTestServer.errors = ["Couldn't generate chunk: examplemod crashed"]
    check = next(c for c in run(setup).record["checks"] if c["id"] == "new-chunk")
    assert check["result"] == "failed" and check["detail"].endswith("Couldn't generate chunk: examplemod crashed")


def test_a_server_that_never_gets_ready(setup: Path, modded: Path) -> None:  # noqa: F811
    FakeLocalhost.ready = False
    done = run(setup)
    assert [(c["id"], c["result"]) for c in done.record["checks"]][:5] == [
        ("server-ready", "failed"), ("world-loaded", "skipped"), ("mods-loaded", "skipped"),
        ("nothing-lost", "skipped"), ("new-chunk", "skipped"),
    ]
    assert FakeTestServer.downs == 1


def test_test_run_refusals(setup: Path, modded: Path, tmp_path: Path) -> None:  # noqa: F811
    (modded / "pack" / "mods" / "sodium.pw.toml").unlink()
    with pytest.raises(deploy.Blocked, match="nothing to test: the server already runs revision"):
        run(setup)
    add_jar(modded, "sodium", "client", jar("sodium", environment="client"))
    (world(tmp_path) / "level.dat").unlink()
    with pytest.raises(deploy.Blocked, match="the world doesn't exist yet"):
        run(setup)


def test_a_jar_that_doesnt_match_its_hash_is_refused(setup: Path, modded: Path) -> None:  # noqa: F811
    JARS["https://e.com/sodium.jar"] = b"tampered"
    with pytest.raises(deploy.Blocked, match="sodium.jar doesn't match the pack's sha256 hash"):
        run(setup)
    JARS["https://e.com/sodium.jar"] = jar("sodium", environment="client")


@pytest.mark.parametrize(
    ("before", "after", "result", "errors"),
    [
        ([Entity("minecraft:cow", "o", None, uid="1"), Entity("minecraft:wolf", "o", None, name="Rex", uid="2")],
         [Entity("minecraft:cow", "o", None, uid="1")], "failed", ["Rex minecraft:wolf was lost"]),
        ([Entity("minecraft:cat", "o", None, tamed=True, uid="3")], [], "failed", ["a tamed minecraft:cat was lost"]),
        ([Entity("minecraft:zombie", "o", None, uid="4"), Entity("minecraft:zombie", "o", None, uid="5")],
         [Entity("minecraft:zombie", "o", None, uid="5")], "passed", []),
        ([Entity("minecraft:horse", "o", None, leashed=True, uid="6")],
         [Entity("minecraft:horse", "o", None, uid="6")], "failed", ["1 leashed mob lost its leash"]),
        # Without ids: named and tamed mobs by what they are, the rest by count.
        ([Entity("minecraft:wolf", "o", None, name="Rex"), Entity("minecraft:cow", "o", None)],
         [Entity("minecraft:cow", "o", None)], "failed", ["Rex minecraft:wolf was lost"]),
        ([Entity("minecraft:cow", "o", None), Entity("minecraft:cow", "o", None), Entity("examplemod:robot", "o", None)],
         [Entity("minecraft:cow", "o", None)], "failed", ["every examplemod:robot (1) is gone"]),
    ],
)
def test_nothing_lost(before: list[Entity], after: list[Entity], result: str, errors: list[str]) -> None:
    found, _, lost, _ = testrun.nothing_lost(before, after)
    assert (found, lost) == (result, errors)


def test_cli_test_run(capsys: pytest.CaptureFixture[str], setup: Path, modded: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    original = testrun.test_run
    monkeypatch.setattr(testrun, "test_run", lambda ctx, timeout: original(ctx, timeout, sleep=lambda _: None, download=download))
    code, out, err = invoke(capsys, "server", "test-run", "family-survival", "--worlds", str(setup))
    assert (code, out) == (EXIT_OK, "")
    lines = err.splitlines()
    assert lines[0] == "Test run passed" and lines[1].startswith("  test run  ")
    assert lines[3:] == [
        "  add mod sodium sodium1",
        "  server ready: passed (Done (2.580s)! For help, type \"help\")",
        "  existing world was loaded: passed (level \"Test World\", seed unchanged)",
        "  expected mods loaded: passed (1 of 1 mods in the loader's list)",
        "  nothing was lost: passed (3 entities before, 3 after)",
        f"  a new chunk generates: passed ({lines[8].split('(', 1)[1]}",
        "  mod dependencies and conflicts: passed (2 jars, no problems)",
        "  The copy and its server were removed; the real server wasn't touched.",
    ]
    FakeTestServer.generates = False
    (modded / "pack" / "mods" / "sodium.pw.toml").write_text((modded / "pack" / "mods" / "sodium.pw.toml").read_text() + "\n")
    code, out, err = invoke(capsys, "server", "test-run", "family-survival", "--worlds", str(setup), "--json")
    assert (code, err) == (EXIT_FAILED, "") and json.loads(out)["result"] == "failed"
    (modded / "pack" / "mods" / "sodium.pw.toml").unlink()
    code, out, err = invoke(capsys, "server", "test-run", "family-survival", "--worlds", str(setup))
    assert (code, out) == (EXIT_CANNOT_RUN, "")
    assert err.splitlines()[0] == "Can't test yet"
