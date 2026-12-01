"""world simulate: run a copy with nobody playing, on synthetic worlds and a fake server."""

from __future__ import annotations

import json
import struct
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest
from pynbt import TAG_Byte, TAG_Compound, TAG_Double, TAG_Float, TAG_Int_Array, TAG_List, TAG_Long, TAG_String
from worldgen import bedrock_actors, make_bedrock_world, make_java_world, nbt_bytes, write_leveldb, write_region

from minecraft_assistant.cli import run as cli
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, EXIT_FAILED, EXIT_OK
from minecraft_assistant.world import simulate, snapshot
from minecraft_assistant.world.entities import Entity

OVERWORLD, NETHER = "minecraft:overworld", "minecraft:the_nether"


def mob(identifier: str, x: float, z: float, dimension: str = OVERWORLD, **kwargs: object) -> Entity:
    return Entity(identifier, dimension, (x, 64.0, z), **kwargs)  # type: ignore[arg-type]


def test_bedrock_keeps_only_named_or_tamed_mobs_in_unbuilt_chunks_loaded() -> None:
    found = [
        mob("minecraft:cat", -40, 212, NETHER, tamed=True, unbuilt=True),
        mob("minecraft:wolf", 0, 0, name="Biscuit", tamed=True),
        mob("minecraft:cow", 40, 40, unbuilt=True),
    ]
    assert simulate.choose_chunks(found, "bedrock", [], 256) == [(NETHER, -3, 13)]
    assert simulate.choose_chunks(found, "java", [(OVERWORLD, 5, 5)], 256) == [(OVERWORLD, 0, 0), (OVERWORLD, 5, 5), (NETHER, -3, 13)]


def test_choosing_refuses_nothing_and_too_much() -> None:
    with pytest.raises(simulate.CannotSimulate) as nothing:
        simulate.choose_chunks([mob("minecraft:cow", 0, 0)], "bedrock", [], 256)
    assert (str(nothing.value), nothing.value.details) == (
        "Nothing to keep loaded", ["no named or tamed mobs need it in chunks Bedrock hasn't built"]
    )
    with pytest.raises(simulate.CannotSimulate) as many:
        simulate.choose_chunks([mob("minecraft:cat", n * 16, 0, tamed=True) for n in range(5)], "java", [], 4)
    assert (str(many.value), many.value.details) == (
        "Too many chunks to keep loaded: 5", ["the most is 4, set by max_forced_chunks in the settings file"]
    )


def test_bedrock_ticking_areas_stay_within_its_limits() -> None:
    few = [(OVERWORLD, n, 0) for n in range(3)]
    assert simulate.ticking_areas(few) == [(OVERWORLD, 0, 0, 0, 0), (OVERWORLD, 1, 0, 1, 0), (OVERWORLD, 2, 0, 2, 0)]
    twelve = [(OVERWORLD, n * 2, 0) for n in range(12)]
    areas = simulate.ticking_areas(twelve)
    assert len(areas) == 10
    assert all(any(a[1] <= x <= a[3] and a[2] <= z <= a[4] for a in areas) for _, x, z in twelve)
    with pytest.raises(simulate.CannotSimulate, match="too spread out"):
        simulate.ticking_areas([(OVERWORLD, n * 100, 0) for n in range(11)])
    spread = [(OVERWORLD, 0, 0), (NETHER, 0, 0)] + [(NETHER, n * 20, 0) for n in range(1, 10)]
    mixed = simulate.ticking_areas(spread)
    assert all(any(a[0] == d and a[1] <= x <= a[3] and a[2] <= z <= a[4] for a in mixed) for d, x, z in spread), (
        "each chunk is in an area of its own dimension"
    )


def test_server_commands() -> None:
    assert simulate.commands("bedrock", [(NETHER, -3, 13)]) == [
        "gamerule domobspawning false",
        "execute in nether run tickingarea add -48 0 208 -33 0 223 simulate0 true",
    ]
    assert simulate.commands("java", [(NETHER, -3, 13), (OVERWORLD, -1, 2)]) == [
        "gamerule doMobSpawning false",
        "execute in minecraft:the_nether run forceload add -48 208",
        "execute in minecraft:overworld run forceload add -16 32",
    ]


def test_bedrock_server_version_names_the_download() -> None:
    assert simulate.bedrock_server_version((1, 20, 51, 1, 0)) == "1.20.51.01"
    assert simulate.bedrock_server_version((1, 26, 30, 25)) == "1.26.30.25"
    with pytest.raises(simulate.CannotSimulate, match="version is unknown"):
        simulate.bedrock_server_version((1, 20))


def test_watch_follows_mobs_by_their_ids() -> None:
    kept = {(OVERWORLD, 0, 0), (NETHER, -3, 13)}
    before = [
        mob("minecraft:wolf", 5, 5, name="Biscuit", tamed=True, uid="1"),
        mob("minecraft:cat", -40, 212, NETHER, tamed=True, uid="2"),
        mob("minecraft:trader_llama", 8, 8, uid="3"),
        mob("minecraft:cow", 9, 9, uid="4"),
        mob("minecraft:sheep", 500, 500, uid="5"),
    ]
    after = [mob("minecraft:wolf", 3, 4, name="Biscuit", tamed=True, uid="1"), mob("minecraft:cow", 20, 9, uid="4")]
    watched, gone = simulate.watch(before, after, kept)
    assert watched == [
        {"name": "Biscuit", "type": "minecraft:wolf", "tamed": True, "dimension": OVERWORLD,
         "before": {"x": 5, "y": 64, "z": 5}, "after": {"x": 3, "y": 64, "z": 4}},
        {"name": None, "type": "minecraft:cat", "tamed": True, "dimension": NETHER,
         "before": {"x": -40, "y": 64, "z": 212}, "after": None},
    ]
    assert gone == {"minecraft:trader_llama": 1}


def test_report() -> None:
    result = simulate.Simulation(
        source={}, output={}, server={}, kept_loaded=[(NETHER, -3, 13)],
        watched=[
            {"name": "Biscuit", "type": "minecraft:wolf", "tamed": True, "dimension": OVERWORLD,
             "before": {"x": 120, "y": 64, "z": -40}, "after": {"x": 118, "y": 64, "z": -41}},
            {"name": None, "type": "minecraft:cat", "tamed": True, "dimension": NETHER,
             "before": {"x": -40, "y": 70, "z": 212}, "after": None},
        ],
        chunks_built=1,
        gone=simulate.Counter({"minecraft:trader_llama": 2}),
    )
    assert simulate.report(result) == [
        "named and tamed mobs: 1 of 2 still there",
        "  cat (tamed) [-40 70 212, Nether] → gone",
        "  Biscuit (wolf, tamed) [120 64 -40] → [118 64 -41]",
        "chunks Bedrock hadn't built, now built: 1",
        "gone: 2",
        "  trader_llama ×2",
    ]
    assert result.lost == 1


class FakeDocker:
    """Pretends to be the server: on stop, ``change`` edits the world copy as the game would."""

    def __init__(self, change: Callable[[Path], None], ready: bool = True) -> None:
        self.change, self.ready = change, ready
        self.commands: list[str] = []
        self.env: dict[str, str] = {}
        self.world: Path | None = None

    def start(self, args: list[str]) -> None:
        self.env = {v.split("=", 1)[0]: v.split("=", 1)[1] for k, v in zip(args, args[1:]) if k == "--env"}
        mounts = [v for k, v in zip(args, args[1:]) if k == "--mount" and "/data/world" in v]
        self.world = Path(mounts[0].split("source=")[1].split(",")[0])

    def logs(self, name: str) -> str:
        return 'Version: 1.20.51.01\nServer started.\nDone (1.0s)! For help, type "help"' if self.ready else "boom"

    def running(self, name: str) -> bool:
        return self.ready

    def run_command(self, name: str, edition: str, command: str) -> str:
        self.commands.append(command)
        return ""

    def stop(self, name: str, edition: str, timeout: float = 120) -> None:
        assert self.world is not None
        self.change(self.world)

    def remove(self, name: str) -> None:
        pass

    def image_digest(self, image: str) -> str | None:
        return None


def java_mob(identifier: str, pos: tuple[float, float, float], uuid: int, **extra: object) -> TAG_Compound:
    return TAG_Compound({"id": TAG_String(identifier), "Pos": TAG_List(TAG_Double, list(pos)),
                         "UUID": TAG_Int_Array([0, 0, 0, uuid]), **extra})


def java_world_with(root: Path, mobs: list[TAG_Compound]) -> Path:
    world = make_java_world(root, chunks={"": 1})
    write_region(world / "entities" / "r.0.0.mca", {(0, 0): nbt_bytes({"Entities": TAG_List(TAG_Compound, mobs)})})
    return world


def invoke(capsys: pytest.CaptureFixture[str], *args: str) -> tuple[int, str, str]:
    code = cli(list(args))
    out, err = capsys.readouterr()
    return code, out, err


@pytest.fixture
def no_docker_check(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("minecraft_assistant.cli.world.require_docker", lambda: None)
    monkeypatch.setattr(simulate, "time", type("T", (), {"monotonic": staticmethod(lambda: 0.0), "sleep": staticmethod(lambda s: None)}))


def test_cli_java_reports_what_changed(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path, no_docker_check: None
) -> None:
    wolf = java_mob("minecraft:wolf", (5, 64, 5), 1, CustomName=TAG_String("Biscuit"), Owner=TAG_Int_Array([1, 2, 3, 4]), Sitting=TAG_Byte(0))
    cow = java_mob("minecraft:cow", (8, 64, 8), 2)
    world = java_world_with(tmp_path / "w", [wolf, cow])
    before = snapshot.fingerprint_folder(world)

    def game(copy: Path) -> None:
        moved = java_mob("minecraft:wolf", (3, 64, 4), 1, CustomName=TAG_String("Biscuit"), Owner=TAG_Int_Array([1, 2, 3, 4]), Sitting=TAG_Byte(0))
        write_region(copy / "entities" / "r.0.0.mca", {(0, 0): nbt_bytes({"Entities": TAG_List(TAG_Compound, [moved])})})

    fake = FakeDocker(game)
    monkeypatch.setattr(simulate, "Docker", lambda: fake)
    code, out, err = invoke(capsys, "world", "simulate", str(world), "--output", str(tmp_path / "o"), "--accept-eula", "--minutes", "1")
    assert (code, out) == (EXIT_OK, ""), err
    assert err.splitlines() == [
        "Simulated a copy for 1 minute, with 1 chunk kept loaded",
        "  named and tamed mobs: 1 of 1 still there",
        "    Biscuit (wolf, tamed) [5 64 5] → [3 64 4]",
        "  gone: 1",
        "    cow",
        f"  output    {tmp_path / 'o'}",
    ]
    assert fake.commands == ["gamerule doMobSpawning false", "execute in minecraft:overworld run forceload add 0 0"]
    assert (fake.env["VERSION"], fake.env["TYPE"]) == ("1.21.1", "VANILLA")
    assert snapshot.fingerprint_folder(world) == before, "the source is only read"


def tamed_cat(pos: tuple[float, float, float], uid: int) -> dict[str, object]:
    return {"identifier": TAG_String("minecraft:cat"), "Pos": TAG_List(TAG_Float, list(pos)),
            "IsTamed": TAG_Byte(1), "UniqueID": TAG_Long(uid)}


def test_cli_bedrock_builds_chunks_and_keeps_their_mobs(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path, no_docker_check: None
) -> None:
    stranded = bedrock_actors([tamed_cat((-40, 70, 212), 42)], -3, 13, dimension=1, built=False)
    world = make_bedrock_world(tmp_path / "b", version=(1, 20, 51, 1, 0), tables=[stranded])

    def game(copy: Path) -> None:
        for f in (copy / "db").iterdir():
            f.unlink()
        built = bedrock_actors([tamed_cat((-37, 70, 209), 42)], -3, 13, dimension=1)
        built.append((struct.pack("<iii", -3, 13, 1) + b"\x2c", 9000, b"\x28"))
        write_leveldb(copy / "db", tables=[built])

    fake = FakeDocker(game)
    monkeypatch.setattr(simulate, "Docker", lambda: fake)
    code, out, err = invoke(capsys, "world", "simulate", str(world), "--output", str(tmp_path / "o"), "--accept-eula", "--json")
    assert code == EXIT_OK, err
    payload = json.loads(out)
    assert payload == {
        "format": 1,
        "kind": "world-simulation",
        "source": {"path": str(world.resolve()), "edition": "bedrock", "version": "1.20.51"},
        "output": {"path": str((tmp_path / "o").resolve()), "version": "1.20.51"},
        "server": {"image": simulate.BEDROCK_IMAGE, "minecraft_version": "1.20.51.01", "minutes": 3},
        "kept_loaded": [{"dimension": NETHER, "x": -3, "z": 13}],
        "watched": [{"name": None, "type": "minecraft:cat", "tamed": True, "dimension": NETHER,
                     "before": {"x": -40, "y": 70, "z": 212}, "after": {"x": -37, "y": 70, "z": 209}}],
        "chunks_built": 1,
        "gone": {},
    }
    assert fake.env["VERSION"] == "1.20.51.01"
    assert fake.commands[1] == "execute in nether run tickingarea add -48 0 208 -33 0 223 simulate0 true"


def test_cli_fails_when_a_watched_mob_is_gone(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path, no_docker_check: None
) -> None:
    world = java_world_with(tmp_path / "w", [java_mob("minecraft:cat", (5, 64, 5), 1, Owner=TAG_Int_Array([1, 2, 3, 4]), Sitting=TAG_Byte(0))])

    def game(copy: Path) -> None:
        write_region(copy / "entities" / "r.0.0.mca", {(0, 0): nbt_bytes({"Entities": TAG_List(TAG_Compound, [])})})

    monkeypatch.setattr(simulate, "Docker", lambda: FakeDocker(game))
    code, _, err = invoke(capsys, "world", "simulate", str(world), "--output", str(tmp_path / "o"), "--accept-eula")
    assert code == EXIT_FAILED
    assert err.splitlines()[1:3] == ["  named and tamed mobs: 0 of 1 still there", "    cat (tamed) [5 64 5] → gone"]


def test_cli_explains_a_server_that_wont_start(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path, no_docker_check: None
) -> None:
    world = make_bedrock_world(tmp_path / "b", version=(1, 20, 51, 1, 0),
                               tables=[bedrock_actors([tamed_cat((-40, 70, 212), 42)], -3, 13, dimension=1, built=False)])
    monkeypatch.setattr(simulate, "Docker", lambda: FakeDocker(lambda copy: None, ready=False))
    code, out, err = invoke(capsys, "world", "simulate", str(world), "--output", str(tmp_path / "o"), "--accept-eula")
    assert (code, out) == (EXIT_CANNOT_RUN, "")
    assert err.splitlines() == [
        "The server didn't start",
        "  the server stopped before it was ready",
        "  Bedrock 1.20.51.01 may no longer be downloadable; --allow-upgrade runs the newest version instead",
        "  server log:",
        "  boom",
    ]


def test_cli_refusals(capsys: pytest.CaptureFixture[str], tmp_path: Path, no_docker_check: None) -> None:
    code, _, err = invoke(capsys, "world", "simulate", str(tmp_path), "--accept-eula")
    assert (code, err.splitlines()[0]) == (EXIT_CANNOT_RUN, "Not a Minecraft world")
    plain = java_world_with(tmp_path / "w", [java_mob("minecraft:cow", (8, 64, 8), 2)])
    code, _, err = invoke(capsys, "world", "simulate", str(plain), "--output", str(tmp_path / "o"), "--accept-eula")
    assert (code, err.splitlines()) == (EXIT_CANNOT_RUN, ["Nothing to keep loaded", "  no named or tamed mobs need it"])
    (tmp_path / "full").mkdir()
    (tmp_path / "full" / "x").write_text("x")
    code, _, err = invoke(capsys, "world", "simulate", str(plain), "--output", str(tmp_path / "full"), "--accept-eula", "--at", "0", "0")
    assert (code, err.splitlines()[0]) == (EXIT_CANNOT_RUN, "Output folder is not empty")


def test_default_output_is_in_the_scratch_folder(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path, no_docker_check: None
) -> None:
    world = java_world_with(tmp_path / "family-java", [java_mob("minecraft:cow", (8, 64, 8), 2)])
    monkeypatch.setattr(simulate, "Docker", lambda: FakeDocker(lambda copy: None))
    code, _, err = invoke(capsys, "world", "simulate", str(world), "--accept-eula", "--at", "8", "8")
    assert code == EXIT_OK, err
    assert err.splitlines()[-1] == f"  output    {tmp_path / 'cache' / 'scratch' / 'family-java-simulated'}"


def test_cli_explains_a_container_that_wont_run(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path, no_docker_check: None
) -> None:
    world = java_world_with(tmp_path / "w", [java_mob("minecraft:cat", (5, 64, 5), 1, Owner=TAG_Int_Array([1, 2, 3, 4]), Sitting=TAG_Byte(0))])

    class Refused(FakeDocker):
        def start(self, args: list[str]) -> None:
            raise subprocess.CalledProcessError(125, args, "", "docker: invalid mount config\nmore")

    monkeypatch.setattr(simulate, "Docker", lambda: Refused(lambda copy: None))
    code, _, err = invoke(capsys, "world", "simulate", str(world), "--output", str(tmp_path / "o"), "--accept-eula")
    assert (code, err.splitlines()) == (EXIT_CANNOT_RUN, ["The server couldn't be started", "  docker: invalid mount config"])
