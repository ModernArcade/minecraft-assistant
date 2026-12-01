"""Finding and fixing items a Java world's version doesn't know, on synthetic worlds."""

from __future__ import annotations

import gzip
import hashlib
import io
import json
import os
import subprocess
from pathlib import Path

import pytest
from pynbt import NBTFile, TAG_Byte, TAG_Compound, TAG_Double, TAG_Int, TAG_List, TAG_String
from worldgen import make_java_world, nbt_bytes, write_region

from minecraft_assistant.cli import run as cli
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, EXIT_FAILED, EXIT_OK
from minecraft_assistant.world import items, java, loadtest, snapshot
from minecraft_assistant.world.inspection import WorldReport, inspect

KNOWN = frozenset({"minecraft:stone", "minecraft:torch", "minecraft:redstone_torch", "minecraft:shulker_box"})
REGISTRY = items.Registry(KNOWN, "a" * 40)


def stack(identifier: str, count: int, *, old: bool = False) -> TAG_Compound:
    return TAG_Compound({"id": TAG_String(identifier), ("Count" if old else "count"): TAG_Int(count)})


def items_world(root: Path) -> Path:
    """A chest holding torches and a shulker box of torches, an item frame,
    the host player, and a second player's ender chest."""
    world = make_java_world(root, chunks={"": 0})
    shulker = stack("minecraft:shulker_box", 1)
    shulker["components"] = TAG_Compound(
        {"minecraft:container": TAG_List(TAG_Compound, [TAG_Compound({"slot": TAG_Int(0), "item": stack("minecraft:wall_torch", 2)})])}
    )
    chest = TAG_Compound(
        {
            "id": TAG_String("minecraft:chest"), "x": TAG_Int(120), "y": TAG_Int(64), "z": TAG_Int(-88),
            "Items": TAG_List(TAG_Compound, [stack("minecraft:wall_torch", 5), stack("minecraft:stone", 1), shulker]),
        }
    )
    chunk = {"DataVersion": TAG_Int(3955), "sections": TAG_List(TAG_Compound, []), "block_entities": TAG_List(TAG_Compound, [chest])}
    write_region(world / "region" / "r.0.0.mca", {(0, 0): nbt_bytes(chunk)})
    frame = TAG_Compound(
        {
            "id": TAG_String("minecraft:item_frame"),
            "Pos": TAG_List(TAG_Double, [48.5, 65.0, -27.5]),
            "Item": stack("minecraft:wall_torch", 1),
        }
    )
    write_region(world / "entities" / "r.0.0.mca", {(0, 0): nbt_bytes({"Entities": TAG_List(TAG_Compound, [frame])})})
    level = NBTFile(io.BytesIO(gzip.decompress((world / "level.dat").read_bytes())))
    level["Data"]["Player"] = TAG_Compound({"Inventory": TAG_List(TAG_Compound, [stack("minecraft:mystery", 3, old=True)])})
    buffer = io.BytesIO()
    level.save(buffer)
    (world / "level.dat").write_bytes(gzip.compress(buffer.getvalue()))
    player = nbt_bytes({"EnderItems": TAG_List(TAG_Compound, [stack("minecraft:redstone_wall_torch", 4)])})
    (world / "playerdata").mkdir()
    (world / "playerdata" / "0000-1111.dat").write_bytes(gzip.compress(player))
    return world


def test_scan_finds_unknown_items_everywhere(tmp_path: Path) -> None:
    found = items.scan(items_world(tmp_path / "w"), KNOWN)
    assert [(u.id, u.stacks, u.count, u.fix) for u in found.unknown.values()] == [
        ("minecraft:wall_torch", 3, 8, "minecraft:torch"),
        ("minecraft:mystery", 1, 3, None),
        ("minecraft:redstone_wall_torch", 1, 4, "minecraft:redstone_torch"),
    ]
    assert found.unknown["minecraft:wall_torch"].locations == [
        {"dimension": "minecraft:overworld", "x": 120, "y": 64, "z": -88, "holder": "minecraft:chest"},
        {"dimension": "minecraft:overworld", "x": 48, "y": 65, "z": -28, "holder": "minecraft:item_frame"},
    ]
    assert found.unknown["minecraft:mystery"].locations == [{"player": "level.dat"}]
    assert found.unknown["minecraft:redstone_wall_torch"].locations == [{"player": "playerdata/0000-1111.dat"}]
    assert found.summary() == "5 stacks of 3 unknown items: minecraft:wall_torch, minecraft:mystery, minecraft:redstone_wall_torch"


def test_a_fix_is_offered_only_when_its_target_is_known(tmp_path: Path) -> None:
    found = items.scan(items_world(tmp_path / "w"), KNOWN - {"minecraft:torch"})
    assert found.unknown["minecraft:wall_torch"].fix is None


def test_check_report_shape(tmp_path: Path) -> None:
    world = items_world(tmp_path / "w")
    payload = items.check_report(world, "1.21.1", REGISTRY, items.scan(world, KNOWN))
    assert list(payload) == ["world", "minecraft_version", "item_registry", "unknown_items"]
    assert payload["item_registry"] == {"count": 4, "server_sha1": "a" * 40}
    assert payload["unknown_items"][1] == {
        "id": "minecraft:mystery", "stacks": 1, "count": 3, "fix": None, "locations": [{"player": "level.dat"}]
    }


def test_describe_lists_up_to_ten_places() -> None:
    unknown = items.Unknown(
        "minecraft:wall_torch", stacks=12, count=40, fix="minecraft:torch",
        locations=[{"dimension": "minecraft:the_nether", "x": n, "y": 64, "z": 0, "holder": "minecraft:chest"} for n in range(11)]
        + [{"player": "level.dat"}],
    )
    text = items.describe(unknown)
    assert text.startswith("minecraft:wall_torch ×12 stacks: chest at nether 0 64 0; chest at nether 1 64 0;")
    assert text.endswith("chest at nether 9 64 0; and 2 more")


def test_fix_replaces_only_fixable_items(tmp_path: Path) -> None:
    world = items_world(tmp_path / "w")
    assert items.fix(world, KNOWN) == {"minecraft:wall_torch": 3, "minecraft:redstone_wall_torch": 1}
    after = items.scan(world, KNOWN)
    assert list(after.unknown) == ["minecraft:mystery"]
    chest = next(java.iter_chunk_nbt(world / "region" / "r.0.0.mca"))["block_entities"].value[0]
    assert [(s["id"].value, s["count"].value) for s in chest["Items"].value] == [
        ("minecraft:torch", 5), ("minecraft:stone", 1), ("minecraft:shulker_box", 1)
    ]


def test_fix_leaves_items_whose_replacement_this_version_lacks(tmp_path: Path) -> None:
    world = items_world(tmp_path / "w")
    assert items.fix(world, KNOWN - {"minecraft:torch"}) == {"minecraft:redstone_wall_torch": 1}
    assert items.scan(world, KNOWN).unknown["minecraft:wall_torch"].stacks == 3


def test_a_rewritten_chunk_that_grows_moves_to_the_end_of_the_file(tmp_path: Path) -> None:
    region = tmp_path / "r.0.0.mca"
    # Hex of hashes doesn't compress, so the grown chunk can't fit its one sector.
    def noise(start: int, count: int) -> str:
        return "".join(hashlib.sha256(str(n).encode()).hexdigest() for n in range(start, start + count))

    padding = noise(0, 60)
    write_region(region, {(0, 0): nbt_bytes({"pad": TAG_String(padding)}), (1, 0): nbt_bytes({"keep": TAG_Byte(1)})}, compression=3)
    size = region.stat().st_size

    def grow(chunk: NBTFile) -> bool:
        if "pad" not in chunk:
            return False
        chunk["pad"].value = noise(0, 240)
        return True

    assert java.rewrite_chunks(region, grow) == 1
    assert region.stat().st_size > size
    chunks = list(java.iter_chunk_nbt(region))
    assert chunks[0] is not None and chunks[0]["pad"].value == noise(0, 240)
    assert chunks[1] is not None and chunks[1]["keep"].value == 1


def passing_load_test(world: Path, report: WorldReport) -> loadtest.Evidence:
    evidence: loadtest.Evidence = loadtest.Evidence.with_checks(*loadtest.CHECKS)
    for check in evidence.checks:
        check.record("passed")
    return evidence


def test_fix_world_writes_a_checked_copy(tmp_path: Path) -> None:
    world = items_world(tmp_path / "w")
    before = snapshot.fingerprint_folder(world)
    archive = snapshot.create(world, tmp_path / "snaps").archive
    record = items.fix_world(world, inspect(world), archive, tmp_path / "out", REGISTRY, load_test=passing_load_test)
    payload = record.to_json()
    assert payload["result"] == "passed"
    assert list(payload) == ["format", "kind", "assistant_version", "result", "source", "output", "fixed", "unfixed", "checks", "messages"]
    assert payload["kind"] == "world-items-fix"
    assert payload["fixed"] == [
        {"from": "minecraft:redstone_wall_torch", "to": "minecraft:redstone_torch", "stacks": 1},
        {"from": "minecraft:wall_torch", "to": "minecraft:torch", "stacks": 3},
    ]
    assert payload["unfixed"] == [{"id": "minecraft:mystery", "stacks": 1}]
    assert [(c["id"], c["result"], c.get("detail")) for c in payload["checks"]][1:3] == [
        ("items-fixed", "passed", "4 stacks"), ("output-items-known", "passed", None)
    ]
    assert snapshot.fingerprint_folder(world) == before, "the source must never change"
    assert payload["output"]["content_sha256"] == snapshot.fingerprint_folder(tmp_path / "out")


def test_fix_world_refuses_a_stale_snapshot(tmp_path: Path) -> None:
    world = items_world(tmp_path / "w")
    archive = snapshot.create(world, tmp_path / "snaps").archive
    (world / "level.dat").touch()
    (world / "extra.txt").write_text("changed")
    record = items.fix_world(world, inspect(world), archive, tmp_path / "out", REGISTRY, load_test=passing_load_test)
    assert (record.check("source-snapshot").result, record.check("source-snapshot").detail) == (
        "failed", "the snapshot is not of the world as it is now"
    )
    assert not (tmp_path / "out").exists()


def fake_report_runner(entries: list[str], *, returncode: int = 0) -> tuple[list[list[str]], items.Runner]:
    calls: list[list[str]] = []

    def runner(args: list[str]) -> subprocess.CompletedProcess[str]:
        calls.append(args)
        mount = next(a for a in args if a.startswith("type=bind"))
        work = Path(mount.split("source=")[1].split(",")[0])
        if returncode == 0:
            report = work / "out" / "reports" / "registries.json"
            report.parent.mkdir(parents=True)
            report.write_text(json.dumps({"minecraft:item": {"entries": {e: {} for e in entries}}}))
        return subprocess.CompletedProcess(args, returncode, "", "")

    return calls, runner


def test_registry_comes_from_the_server_report_and_is_cached(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    jar = tmp_path / "server.jar"
    jar.write_bytes(b"jar")
    monkeypatch.setattr(items, "server_jar", lambda version: (jar, "b" * 40))
    calls, runner = fake_report_runner(["minecraft:torch", "minecraft:stone"])
    first = items.registry("1.21.1", runner=runner)
    assert first == items.Registry(frozenset({"minecraft:torch", "minecraft:stone"}), "b" * 40)
    args = calls[0]
    assert args[args.index("--entrypoint") + 1] == "java" and "--reports" in args
    assert "itzg/minecraft-server:" in " ".join(args) and "--network" in args
    assert items.registry("1.21.1", runner=runner) == first
    assert len(calls) == 1, "the second call is served from the cache"


def test_a_failed_server_report_is_explained(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    jar = tmp_path / "server.jar"
    jar.write_bytes(b"jar")
    monkeypatch.setattr(items, "server_jar", lambda version: (jar, "b" * 40))
    _, runner = fake_report_runner([], returncode=1)
    with pytest.raises(items.RegistryUnavailable, match=r"the 1\.21\.1 server's data report failed \(exit 1\)"):
        items.registry("1.21.1", runner=runner)


def invoke(capsys: pytest.CaptureFixture[str], *args: str) -> tuple[int, str, str]:
    code = cli(list(args))
    out, err = capsys.readouterr()
    return code, out, err


@pytest.fixture
def fake_registry(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(items, "registry", lambda version, **kwargs: REGISTRY)


def test_cli_check_lists_unknown_items_and_how_to_fix(capsys: pytest.CaptureFixture[str], tmp_path: Path, fake_registry: None) -> None:
    world = items_world(tmp_path / "w")
    code, out, err = invoke(capsys, "world", "items", "check", str(world))
    assert (code, out) == (EXIT_FAILED, "")
    lines = err.splitlines()
    assert lines[:3] == [
        "Unknown items in Test World",
        "  5 stacks of 3 unknown items: minecraft:wall_torch, minecraft:mystery, minecraft:redstone_wall_torch, checked against Minecraft 1.21.1",
        "  minecraft:wall_torch ×3 stacks: chest at overworld 120 64 -88; item frame at overworld 48 65 -28",
    ]
    assert lines[-2:] == [
        "Fix them in a copy, after a snapshot, with:",
        f"  minecraft-assistant world items fix {world} --output <dir>",
    ]


def test_cli_check_quotes_a_path_with_spaces(capsys: pytest.CaptureFixture[str], tmp_path: Path, fake_registry: None) -> None:
    world = items_world(tmp_path / "my world")
    _, _, err = invoke(capsys, "world", "items", "check", str(world))
    assert err.splitlines()[-1] == f"  minecraft-assistant world items fix '{world}' --output <dir>"


def test_cli_check_json(capsys: pytest.CaptureFixture[str], tmp_path: Path, fake_registry: None) -> None:
    world = items_world(tmp_path / "w")
    code, out, _ = invoke(capsys, "world", "items", "check", str(world), "--json", "--minecraft", "1.21.4")
    assert code == EXIT_FAILED
    payload = json.loads(out)
    assert (payload["minecraft_version"], len(payload["unknown_items"])) == ("1.21.4", 3)


def test_cli_check_passes_when_every_item_is_known(capsys: pytest.CaptureFixture[str], tmp_path: Path, fake_registry: None) -> None:
    world = make_java_world(tmp_path / "w")
    code, _, err = invoke(capsys, "world", "items", "check", str(world))
    assert (code, err.splitlines()) == (EXIT_OK, ["Every item is known to Minecraft 1.21.1", "  4 items in the item registry"])


def test_cli_check_explains_a_missing_registry(capsys: pytest.CaptureFixture[str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def unavailable(version: str, **kwargs: object) -> items.Registry:
        raise items.RegistryUnavailable("Mojang lists no Minecraft 9.9")

    monkeypatch.setattr(items, "registry", unavailable)
    code, _, err = invoke(capsys, "world", "items", "check", str(make_java_world(tmp_path / "w")))
    assert (code, err.splitlines()) == (EXIT_CANNOT_RUN, ["Can't get the list of known items", "  Mojang lists no Minecraft 9.9"])


def test_cli_fix_snapshots_into_the_default_folder(
    capsys: pytest.CaptureFixture[str], tmp_path: Path, fake_registry: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    world = items_world(tmp_path / "w")
    monkeypatch.setattr("minecraft_assistant.cli.world.require_docker", lambda: None)
    monkeypatch.setattr(loadtest, "run", lambda world, report, version, **kwargs: passing_load_test(world, report))
    code, _, err = invoke(capsys, "world", "items", "fix", str(world), "--output", str(tmp_path / "o"), "--accept-eula")
    assert code == EXIT_OK, err
    snapshots = tmp_path / "data" / "minecraft-assistant" / "snapshots"
    assert f"  snapshot  {next(snapshots.glob('*.tar.gz'))}" in err.splitlines()


def test_cli_fix_with_nothing_to_fix(capsys: pytest.CaptureFixture[str], tmp_path: Path, fake_registry: None) -> None:
    world = make_java_world(tmp_path / "w")
    code, _, err = invoke(
        capsys, "world", "items", "fix", str(world), "--output", str(tmp_path / "o"), "--snapshot-dir", str(tmp_path / "s"), "--accept-eula"
    )
    assert (code, err.splitlines()) == (EXIT_OK, ["Nothing to fix", "  every item is known to Minecraft 1.21.1"])
    assert not (tmp_path / "o").exists() and not (tmp_path / "s").exists()


def test_cli_fix_writes_a_fixed_copy(
    capsys: pytest.CaptureFixture[str], tmp_path: Path, fake_registry: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    world = items_world(tmp_path / "w")
    monkeypatch.setattr("minecraft_assistant.cli.world.require_docker", lambda: None)
    monkeypatch.setattr(loadtest, "run", lambda world, report, version, **kwargs: passing_load_test(world, report))
    code, _, err = invoke(
        capsys, "world", "items", "fix", str(world), "--output", str(tmp_path / "o"), "--snapshot-dir", str(tmp_path / "s"), "--accept-eula"
    )
    assert code == EXIT_OK, err
    lines = err.splitlines()
    assert lines[0] == "Fixed copy written; the world loads"
    assert "  replaced  minecraft:wall_torch → minecraft:torch  ×3" in lines
    assert "  left      minecraft:mystery  ×1, no obvious replacement" in lines
    assert list(items.scan(tmp_path / "o", KNOWN).unknown) == ["minecraft:mystery"]


LIVE = os.environ.get("MINECRAFT_ASSISTANT_LIVE_TESTS") == "1"


@pytest.mark.skipif(not LIVE, reason="set MINECRAFT_ASSISTANT_LIVE_TESTS=1 to download a server and run its data report")
def test_live_registry_from_the_real_server() -> None:
    found = items.registry("1.21.1")
    assert "minecraft:torch" in found.ids and "minecraft:wall_torch" not in found.ids
    assert len(found.server_sha1) == 40
