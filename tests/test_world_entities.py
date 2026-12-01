"""world entities compare: which entities survived a conversion, on synthetic worlds."""

from __future__ import annotations

import json
import struct
from pathlib import Path

import pytest
from pynbt import TAG_Byte, TAG_Compound, TAG_Double, TAG_Float, TAG_Int_Array, TAG_List, TAG_String
from worldgen import bedrock_actors, make_bedrock_world, make_java_world, nbt_bytes, write_region

from minecraft_assistant.cli import run as cli
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, EXIT_FAILED, EXIT_OK
from minecraft_assistant.world import entities, snapshot
from minecraft_assistant.world.entities import Entity

OVERWORLD, NETHER = "minecraft:overworld", "minecraft:the_nether"


def bedrock_mob(identifier: str, pos: tuple[float, float, float], name: str | None = None, tamed: bool = False) -> dict[str, object]:
    tag: dict[str, object] = {"identifier": TAG_String(identifier), "Pos": TAG_List(TAG_Float, list(pos))}
    if name:
        tag["CustomName"] = TAG_String(name)
    if tamed:
        tag["IsTamed"] = TAG_Byte(1)
    return tag


def java_mob(identifier: str, pos: tuple[float, float, float], riders: list[TAG_Compound] = (), **extra: object) -> TAG_Compound:  # type: ignore[assignment]
    tag: dict[str, object] = {"id": TAG_String(identifier), "Pos": TAG_List(TAG_Double, list(pos)), **extra}
    if riders:
        tag["Passengers"] = TAG_List(TAG_Compound, list(riders))
    return TAG_Compound(tag)


def java_with(root: Path, mobs: list[TAG_Compound], nether: list[TAG_Compound] = ()) -> Path:  # type: ignore[assignment]
    world = make_java_world(root, chunks={"": 1, "DIM-1": 1})
    write_region(world / "entities" / "r.0.0.mca", {(0, 0): nbt_bytes({"Entities": TAG_List(TAG_Compound, mobs)})})
    if nether:
        write_region(world / "DIM-1" / "entities" / "r.0.0.mca", {(0, 0): nbt_bytes({"Entities": TAG_List(TAG_Compound, list(nether))})})
    return world


def bedrock_with(root: Path) -> Path:
    """A named tamed wolf, a tamed cat, a villager and a cow in a built chunk;
    a cow in a chunk Bedrock hasn't built; a piglin in the Nether; an entity
    record no chunk lists; and a pig kept inside its chunk, as older worlds do."""
    records = bedrock_actors([
        bedrock_mob("minecraft:wolf", (120.5, 64, -39.5), name="Biscuit", tamed=True),
        bedrock_mob("minecraft:cat", (-309.5, 70, 88.2), tamed=True),
        bedrock_mob("minecraft:villager_v2", (4, 64, 4)),
        bedrock_mob("minecraft:cow", (8, 64, 8)),
    ])
    records += bedrock_actors([bedrock_mob("minecraft:cow", (40, 64, 40))], 2, 2, built=False, first=6000)
    records += bedrock_actors([bedrock_mob("minecraft:piglin", (1, 40, 1))], 0, 0, dimension=1, first=7000)
    records.append((b"actorprefix" + struct.pack("<q", 9999), 8000, nbt_bytes(bedrock_mob("minecraft:zombie", (0, 64, 0)), little_endian=True)))
    records += [
        (struct.pack("<ii", 3, 3) + b"\x2c", 8001, b"\x28"),
        (struct.pack("<ii", 3, 3) + b"\x32", 8002, nbt_bytes(bedrock_mob("minecraft:pig", (50, 64, 50)), little_endian=True)),
    ]
    return make_bedrock_world(root, tables=[records])


def test_bedrock_entities_are_the_ones_bedrock_loads(tmp_path: Path) -> None:
    found = entities.bedrock_entities(bedrock_with(tmp_path / "b"))
    assert sorted(found, key=lambda e: (e.id, e.position)) == [
        Entity("minecraft:cat", OVERWORLD, (-309.5, 70.0, pytest.approx(88.2)), tamed=True),  # type: ignore[arg-type]
        Entity("minecraft:cow", OVERWORLD, (8.0, 64.0, 8.0)),
        Entity("minecraft:cow", OVERWORLD, (40.0, 64.0, 40.0), unbuilt=True),
        Entity("minecraft:pig", OVERWORLD, (50.0, 64.0, 50.0)),
        Entity("minecraft:piglin", NETHER, (1.0, 40.0, 1.0)),
        Entity("minecraft:villager_v2", OVERWORLD, (4.0, 64.0, 4.0)),
        Entity("minecraft:wolf", OVERWORLD, (120.5, 64.0, -39.5), name="Biscuit", tamed=True),
    ]


def test_java_entities_include_riders_names_and_tamed_state(tmp_path: Path) -> None:
    villager = java_mob("minecraft:villager", (4, 64, 4), CustomName=TAG_String('{"text":"Farmer Joe"}'))
    world = java_with(tmp_path / "j", [
        java_mob("minecraft:oak_boat", (4, 63, 4), riders=[villager]),
        java_mob("minecraft:wolf", (120, 64, -40), CustomName=TAG_Compound({"text": TAG_String("Biscuit")}), Owner=TAG_Int_Array([1, 2, 3, 4])),
        java_mob("minecraft:horse", (0, 64, 0), CustomName=TAG_String("Plain"), Tame=TAG_Byte(1)),
        java_mob("minecraft:cow", (8, 64, 8), Tame=TAG_Byte(0)),
    ])
    assert [(e.id, e.name, e.tamed) for e in entities.java_entities(world)] == [
        ("minecraft:oak_boat", None, False),
        ("minecraft:villager", "Farmer Joe", False),
        ("minecraft:wolf", "Biscuit", True),
        ("minecraft:horse", "Plain", True),
        ("minecraft:cow", None, False),
    ]


def test_java_worlds_older_than_1_17_cannot_be_compared(tmp_path: Path) -> None:
    with pytest.raises(entities.CannotCompare, match="before Minecraft 1.17"):
        entities.java_entities(make_java_world(tmp_path / "old", version="1.16.5", data_version=2586))


def mob(identifier: str, x: float, z: float, dimension: str = OVERWORLD, **kwargs: object) -> Entity:
    return Entity(identifier, dimension, (x, 64.0, z), **kwargs)  # type: ignore[arg-type]


def test_compare_sorts_every_entity() -> None:
    source = [
        mob("minecraft:villager_v2", 0, 0),
        mob("minecraft:cow", 10, 10),
        mob("minecraft:wolf", 120.5, -39.5, name="Biscuit", tamed=True),
        mob("minecraft:cat", 30, 30, tamed=True),
        mob("minecraft:sheep", 40, 40, unbuilt=True),
        mob("minecraft:arrow", 50, 50),
        mob("minecraft:zombie", 60, 60, name="Pebble", unbuilt=True),
        mob("minecraft:pig", 70, 70),
    ]
    output = [
        mob("minecraft:villager", 0.3, 0.3),
        mob("minecraft:cow", 10, 10),
        mob("minecraft:pig", 72.5, 70),
        mob("minecraft:item_frame", 5, 5),
    ]
    assert entities.compare(source, output).to_json() == {
        "kept": 2,
        "changed_type": [{"from": "minecraft:villager_v2", "to": "minecraft:villager", "count": 1}],
        "lost_named": [
            {"name": "Biscuit", "type": "minecraft:wolf", "tamed": True, "unbuilt": False, "dimension": OVERWORLD, "x": 120, "y": 64, "z": -40},
            {"name": "Pebble", "type": "minecraft:zombie", "tamed": False, "unbuilt": True, "dimension": OVERWORLD, "x": 60, "y": 64, "z": 60},
        ],
        "lost_tamed": [{"type": "minecraft:cat", "unbuilt": False, "dimension": OVERWORLD, "x": 30, "y": 64, "z": 30}],
        "lost_unbuilt": {"minecraft:sheep": 1},
        "lost_other": {"minecraft:arrow": 1, "minecraft:pig": 1},
        "added": {"minecraft:item_frame": 1, "minecraft:pig": 1},
    }


def test_compare_prefers_the_same_type_then_named_mobs() -> None:
    source = [mob("minecraft:sheep", 0, 0), mob("minecraft:cow", 1, 0), mob("minecraft:wolf", 10, 0), mob("minecraft:wolf", 10.5, 0, name="Biscuit")]
    output = [mob("minecraft:cow", 0.2, 0), mob("minecraft:sheep", 0.9, 0), mob("minecraft:wolf", 10.1, 0)]
    changes = entities.compare(source, output).to_json()
    assert (changes["kept"], changes["changed_type"]) == (3, [])
    assert changes["lost_named"] == [] and changes["lost_other"] == {"minecraft:wolf": 1}


def test_a_type_change_needs_the_same_spot() -> None:
    """Converters keep a renamed entity where it was; a villager beside an item frame is not one."""
    source = [mob("minecraft:villager_v2", 0, 0), mob("minecraft:boat", 20, 0)]
    output = [mob("minecraft:item_frame", 1, 0), mob("minecraft:oak_boat", 20.4, 0)]
    changes = entities.compare(source, output).to_json()
    assert changes["changed_type"] == [{"from": "minecraft:boat", "to": "minecraft:oak_boat", "count": 1}]
    assert (changes["lost_other"], changes["added"]) == ({"minecraft:villager_v2": 1}, {"minecraft:item_frame": 1})


def test_compare_never_matches_across_dimensions_or_unknown_positions() -> None:
    changes = entities.compare(
        [mob("minecraft:piglin", 0, 0, NETHER), Entity("minecraft:cow", OVERWORLD, None)],
        [mob("minecraft:piglin", 0, 0), Entity("minecraft:cow", OVERWORLD, None)],
    ).to_json()
    assert changes["kept"] == 0
    assert changes["lost_other"] == {"minecraft:cow": 1, "minecraft:piglin": 1}


def test_report_lists_named_and_tamed_mobs_first() -> None:
    changes = entities.compare(
        [
            mob("minecraft:llama", 0, 0),
            mob("minecraft:wolf", 120.5, -39.5, name="Biscuit", tamed=True),
            mob("minecraft:ghast", -8, 3, NETHER, name="Puff", unbuilt=True),
            mob("minecraft:cat", -309.5, 88, tamed=True),
            mob("minecraft:cow", 40, 40, unbuilt=True),
            mob("minecraft:arrow", 50, 50),
            mob("minecraft:arrow", 51, 51),
        ],
        [mob("minecraft:trader_llama", 0, 0), mob("minecraft:item_frame", 5, 5)],
    ).to_json()
    assert entities.report(changes) == [
        "Entities: 7 → 2",
        "  kept: 1",
        "    changed type: llama → trader_llama",
        "  lost, named: 2",
        "    Biscuit (wolf, tamed) [120 64 -40]",
        "    Puff (ghast) [-8 64 3, Nether] (chunk not built)",
        "  lost, tamed: 1",
        "    cat [-310 64 88]",
        "  lost in chunks Bedrock hasn't built: 1, none named or tamed",
        "  lost elsewhere: 2",
        "    arrow ×2",
        "  new in Java: 1",
        "    item_frame",
    ]
    assert entities.lost_precious(changes) == "2 named and 1 tamed mobs were lost"


def test_report_limits_long_lists() -> None:
    source = [mob("minecraft:wolf", n * 10, 0, name=f"Pup {n:02}") for n in range(12)]
    source += [mob(f"minecraft:mob_{n:02}", n * 10, 50) for n in range(12)]
    changes = entities.compare(source, []).to_json()
    lines = entities.report(changes)
    assert lines[2:4] == ["  lost, named: 12", "    Pup 00 (wolf) [0 64 0]"]
    assert lines[13] == "    … 2 more, see --json"
    assert lines[-1].endswith("mob_09 …")
    assert entities.report(entities.compare([], []).to_json()) == ["Entities: 0 → 0", "  kept: 0", "  lost, named: 0", "  lost, tamed: 0"]
    assert entities.lost_precious(entities.compare([mob("minecraft:cat", 0, 0, tamed=True)], []).to_json()) == "1 tamed mob was lost"


def invoke(capsys: pytest.CaptureFixture[str], *args: str) -> tuple[int, str, str]:
    code = cli(list(args))
    out, err = capsys.readouterr()
    return code, out, err


def test_cli_reports_lost_named_mobs(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    source = bedrock_with(tmp_path / "b")
    converted = java_with(
        tmp_path / "j",
        [java_mob("minecraft:oak_boat", (4, 63, 4), riders=[java_mob("minecraft:villager", (4, 64, 4))]),
         java_mob("minecraft:cow", (8, 64, 8)), java_mob("minecraft:pig", (50, 64, 50))],
        nether=[java_mob("minecraft:piglin", (1, 40, 1))],
    )
    before = snapshot.fingerprint_folder(source), snapshot.fingerprint_folder(converted)
    code, out, err = invoke(capsys, "world", "entities", "compare", str(source), str(converted))
    assert (code, out) == (EXIT_FAILED, "")
    assert err.splitlines() == [
        "1 named and 1 tamed mobs were lost",
        "  Entities: 7 → 5",
        "    kept: 4",
        "      changed type: villager_v2 → villager",
        "    lost, named: 1",
        "      Biscuit (wolf, tamed) [120 64 -40]",
        "    lost, tamed: 1",
        "      cat [-310 70 88]",
        "    lost in chunks Bedrock hasn't built: 1, none named or tamed",
        "    new in Java: 1",
        "      oak_boat",
    ]
    assert (snapshot.fingerprint_folder(source), snapshot.fingerprint_folder(converted)) == before


def test_cli_passes_when_no_named_or_tamed_mob_is_lost(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    world = java_with(tmp_path / "j", [java_mob("minecraft:cow", (8, 64, 8))])
    code, out, err = invoke(capsys, "world", "entities", "compare", str(world), str(world), "--json")
    assert (code, err) == (EXIT_OK, "")
    assert json.loads(out) == {"kept": 1, "changed_type": [], "lost_named": [], "lost_tamed": [],
                               "lost_unbuilt": {}, "lost_other": {}, "added": {}}
    code, _, err = invoke(capsys, "world", "entities", "compare", str(world), str(world))
    assert (code, err.splitlines()[0]) == (EXIT_OK, "No named or tamed mobs were lost")


def test_cli_refuses_what_it_cannot_read(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    world = java_with(tmp_path / "j", [])
    code, _, err = invoke(capsys, "world", "entities", "compare", str(tmp_path), str(world))
    assert (code, err.splitlines()[0]) == (EXIT_CANNOT_RUN, "Not a Minecraft world")
    old = make_java_world(tmp_path / "old", version="1.16.5", data_version=2586)
    code, _, err = invoke(capsys, "world", "entities", "compare", str(world), str(old))
    assert (code, err.splitlines()) == (
        EXIT_CANNOT_RUN,
        ["Can't read this world's entities",
         f"  {old}: worlds saved before Minecraft 1.17 store entities inside chunks, which isn't supported"],
    )
    broken = make_bedrock_world(tmp_path / "b")
    (broken / "db" / "CURRENT").unlink()
    code, _, err = invoke(capsys, "world", "entities", "compare", str(broken), str(world))
    assert (code, err.splitlines()) == (EXIT_CANNOT_RUN, ["The world database can't be read", f"  {broken}: no CURRENT file"])
