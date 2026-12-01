"""structure scrub: copies of schematics without where, when, or who."""

from __future__ import annotations

import gzip
import io
import json
from pathlib import Path

import pytest
from pynbt import NBTFile, TAG_Byte_Array, TAG_Compound, TAG_Int, TAG_Int_Array, TAG_Long, TAG_Short, TAG_String

from minecraft_assistant import structures
from minecraft_assistant.cli import run as cli
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, EXIT_OK

SECRET = [-4711, 64, 9123]  # coordinates that must never reach the copy or the output


def write(path: Path, root: NBTFile) -> Path:
    data = io.BytesIO()
    root.save(data)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(data.getvalue()))
    return path


def sponge3(path: Path) -> Path:
    blocks = TAG_Compound({"Palette": TAG_Compound({"minecraft:stone": TAG_Int(0)}), "Data": TAG_Byte_Array(b"\x00" * 8)})
    metadata = TAG_Compound({
        "Date": TAG_Long(1_796_157_185_293),
        "Author": TAG_String("someone"),
        "Name": TAG_String("gazebo"),
        "WorldEdit": TAG_Compound({"Version": TAG_String("7.3.8"), "Origin": TAG_Int_Array(SECRET)}),
    })
    schematic = TAG_Compound({
        "Version": TAG_Int(3), "DataVersion": TAG_Int(3955), "Metadata": metadata,
        "Width": TAG_Short(2), "Height": TAG_Short(2), "Length": TAG_Short(2),
        "Offset": TAG_Int_Array([-1, 0, 1]), "Blocks": blocks,
    })
    return write(path, NBTFile(value={"Schematic": schematic}))


def sponge2(path: Path, offset: list[int]) -> Path:
    root = NBTFile(name="Schematic", value={
        "Version": TAG_Int(2), "DataVersion": TAG_Int(2586),
        "Metadata": TAG_Compound({"WEOffsetX": TAG_Int(-1), "WEOffsetY": TAG_Int(0), "WEOffsetZ": TAG_Int(1), "Date": TAG_Long(1)}),
        "Width": TAG_Short(2), "Height": TAG_Short(2), "Length": TAG_Short(2),
        "Offset": TAG_Int_Array(offset), "Palette": TAG_Compound({"minecraft:stone": TAG_Int(0)}),
        "BlockData": TAG_Byte_Array(b"\x00" * 8),
    })
    return write(path, root)


def read(path: Path) -> NBTFile:
    return NBTFile(io.BytesIO(gzip.decompress(path.read_bytes())))


def test_sponge_3_loses_where_when_and_who_and_keeps_the_rest(tmp_path: Path) -> None:
    source = sponge3(tmp_path / "mine" / "gazebo.schem")
    original = source.read_bytes()
    result = structures.scrub(source, tmp_path / "out")
    assert result.to_json() == {"source": str(source), "output": str(tmp_path / "out" / "gazebo.schem"), "format": "sponge-3",
                                "removed": ["origin", "date", "author", "name"]}
    copy = read(result.output)["Schematic"]
    assert list(copy["Metadata"].keys()) == ["WorldEdit"] and list(copy["Metadata"]["WorldEdit"].keys()) == ["Version"]
    assert (list(copy["Offset"].value), copy["Width"].value, copy["DataVersion"].value) == ([-1, 0, 1], 2, 3955)
    assert copy["Blocks"]["Data"].value == read(source)["Schematic"]["Blocks"]["Data"].value
    assert source.read_bytes() == original, "the original is only read"


def test_sponge_2_moves_its_absolute_offset_to_zero(tmp_path: Path) -> None:
    result = structures.scrub(sponge2(tmp_path / "old.schem", SECRET), tmp_path / "out")
    assert (result.format, result.removed) == ("sponge-2", ["origin", "date"])
    copy = read(result.output)
    assert copy.name == "Schematic"
    assert list(copy["Offset"].value) == [0, 0, 0]
    assert [copy["Metadata"][k].value for k in ("WEOffsetX", "WEOffsetY", "WEOffsetZ")] == [-1, 0, 1], "the paste handle is kept"


def test_an_already_scrubbed_copy_has_nothing_to_remove(tmp_path: Path) -> None:
    first = structures.scrub(sponge3(tmp_path / "a" / "g.schem"), tmp_path / "b")
    assert structures.scrub(first.output, tmp_path / "c").removed == []
    assert structures.scrub(sponge2(tmp_path / "zero.schem", [0, 0, 0]), tmp_path / "d").removed == ["date"]


def test_other_files_are_refused(tmp_path: Path) -> None:
    (tmp_path / "notes.schem").write_text("not a schematic")
    with pytest.raises(structures.NotAStructure, match="not a gzip"):
        structures.scrub(tmp_path / "notes.schem", tmp_path / "out")
    legacy = write(tmp_path / "old.schematic", NBTFile(name="Schematic", value={"Materials": TAG_String("Alpha"), "WEOriginX": TAG_Int(5)}))
    with pytest.raises(structures.NotAStructure, match="old MCEdit"):
        structures.scrub(legacy, tmp_path / "out")
    other = write(tmp_path / "level.dat", NBTFile(value={"Data": TAG_Compound({})}))
    with pytest.raises(structures.NotAStructure, match="isn't a Sponge schematic"):
        structures.scrub(other, tmp_path / "out")


def invoke(capsys: pytest.CaptureFixture[str], *args: str) -> tuple[int, str, str]:
    code = cli(list(args))
    out, err = capsys.readouterr()
    return code, out, err


def test_cli_report_names_what_was_removed_but_never_the_values(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    source = sponge3(tmp_path / "gazebo.schem")
    code, out, err = invoke(capsys, "structure", "scrub", str(source), "--output", str(tmp_path / "out"))
    assert (code, out) == (EXIT_OK, "")
    assert err.splitlines() == [
        "Scrubbed copy written",
        f"  from     {source}",
        f"  to       {tmp_path / 'out' / 'gazebo.schem'}",
        "  removed  origin, date, author, name",
    ]
    code, out, _ = invoke(capsys, "structure", "scrub", str(tmp_path / "out" / "gazebo.schem"), "--output", str(tmp_path / "again"), "--json")
    assert (code, json.loads(out)["removed"]) == (EXIT_OK, [])
    assert "4711" not in out + err and "someone" not in out + err


def test_cli_refusals(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    source = sponge3(tmp_path / "gazebo.schem")
    assert invoke(capsys, "structure", "scrub", str(source), "--output", str(tmp_path / "out"))[0] == EXIT_OK
    code, out, err = invoke(capsys, "structure", "scrub", str(source), "--output", str(tmp_path / "out"))
    assert (code, out, err.splitlines()) == (EXIT_CANNOT_RUN, "", [
        "The scrubbed copy already exists",
        f"  {tmp_path / 'out' / 'gazebo.schem'}",
        "Files are never overwritten. Choose another --output folder, or remove that file first.",
    ])
    code, _, err = invoke(capsys, "structure", "scrub", str(tmp_path / "missing.schem"), "--output", str(tmp_path / "out"))
    assert (code, err.splitlines()) == (EXIT_CANNOT_RUN, ["No such schematic", f"  {tmp_path / 'missing.schem'}"])
    (tmp_path / "notes.schem").write_text("x")
    code, _, err = invoke(capsys, "structure", "scrub", str(tmp_path / "notes.schem"), "--output", str(tmp_path / "out"))
    assert (code, err.splitlines()) == (EXIT_CANNOT_RUN, ["Not a schematic this can scrub", f"  {tmp_path / 'notes.schem'}: not a gzip-compressed schematic"])


def sized(path: Path, layers: list[list[str]], width: int, length: int, offset: list[int]) -> Path:
    """A Sponge v3 schematic from layers of block names, bottom first, x fastest then z."""
    names = sorted({n for layer in layers for n in layer})
    data = bytes(names.index(n) for layer in layers for n in layer)
    blocks = TAG_Compound({"Palette": TAG_Compound({n: TAG_Int(i) for i, n in enumerate(names)}), "Data": TAG_Byte_Array(data)})
    schematic = TAG_Compound({
        "Version": TAG_Int(3), "DataVersion": TAG_Int(3955),
        "Width": TAG_Short(width), "Height": TAG_Short(len(layers)), "Length": TAG_Short(length),
        "Offset": TAG_Int_Array(offset), "Blocks": blocks,
    })
    return write(path, NBTFile(value={"Schematic": schematic}))


GROUND = ["minecraft:grass_block"] * 6
STATUE = ["minecraft:air", "minecraft:stone", "minecraft:air", "minecraft:stone", "minecraft:air", "minecraft:air"]


@pytest.mark.parametrize(("corner", "ground", "offset"), [
    ("north-west", 1, [0, -1, 0]),
    ("north-east", 1, [-2, -1, 0]),
    ("south-west", 0, [0, 0, -1]),
    ("south-east", 2, [-2, -2, -1]),
])
def test_the_anchor_moves_to_the_chosen_corner(tmp_path: Path, corner: str, ground: int, offset: list[int]) -> None:
    source = sized(tmp_path / "statue.schem", [GROUND, GROUND, STATUE], width=3, length=2, offset=[1, -2, 3])
    original = source.read_bytes()
    result = structures.anchor(source, tmp_path / "out", corner, ground)
    assert result.to_json() == {
        "source": str(source), "output": str(tmp_path / "out" / "statue.schem"), "format": "sponge-3",
        "corner": corner, "ground_layers": ground, "air_above": 0,
        "offset": {"before": [1, -2, 3], "after": offset},
        "bottom_layer": {"filled": 6, "of": 6},
    }
    assert list(read(result.output)["Schematic"]["Offset"].value) == offset
    assert source.read_bytes() == original


def test_the_bottom_layer_count_sees_only_air(tmp_path: Path) -> None:
    source = sized(tmp_path / "s.schem", [STATUE, GROUND], width=3, length=2, offset=[0, 0, 0])
    assert (structures.anchor(source, tmp_path / "out", "north-west", 0).filled, 6) == (2, 6)


def test_anchoring_refuses_what_it_cant_do(tmp_path: Path) -> None:
    with pytest.raises(structures.NotAStructure, match="only WorldEdit's current format"):
        structures.anchor(sponge2(tmp_path / "old.schem", [0, 0, 0]), tmp_path / "out", "north-west", 0)
    tall = sized(tmp_path / "t.schem", [GROUND, STATUE], width=3, length=2, offset=[0, 0, 0])
    with pytest.raises(structures.NotAStructure, match="2 blocks tall, so it can't have 2 layers of ground"):
        structures.anchor(tall, tmp_path / "out", "north-west", 2)


def test_cli_anchor_report_and_warning(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    source = sized(tmp_path / "statue.schem", [GROUND, STATUE], width=3, length=2, offset=[1, -2, 3])
    code, out, err = invoke(capsys, "structure", "anchor", str(source), "--output", str(tmp_path / "a"), "--corner", "north-west", "--ground", "1")
    assert (code, out, err.splitlines()) == (EXIT_OK, "", [
        "Anchor moved: stand on the north-west corner block, then paste",
        f"  from    {source}",
        f"  to      {tmp_path / 'a' / 'statue.schem'}",
        "  corner  north-west, 1 ground layer",
        "  bottom  6 of 6 blocks filled",
    ])
    code, _, err = invoke(capsys, "structure", "anchor", str(source), "--output", str(tmp_path / "b"), "--corner", "south-east", "--ground", "0")
    assert (code, err.splitlines()[0], err.splitlines()[-1]) == (
        EXIT_OK, "Anchor moved: stand at the south-east corner, then paste",
        "  warning: the bottom layer is full; if it's ground, use --ground 1 or more",
    )
    code, _, err = invoke(capsys, "structure", "anchor", str(source), "--output", str(tmp_path / "a"), "--corner", "north-west", "--ground", "1")
    assert (code, err.splitlines()[0]) == (EXIT_CANNOT_RUN, "The anchored copy already exists")


def test_cli_anchor_defaults_to_the_north_east_corner(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    source = sized(tmp_path / "statue.schem", [GROUND, STATUE], width=3, length=2, offset=[1, -2, 3])
    code, out, err = invoke(capsys, "structure", "anchor", str(source), "--output", str(tmp_path / "a"), "--ground", "1", "--json")
    assert (code, json.loads(out)["corner"], json.loads(out)["offset"]["after"]) == (EXIT_OK, "north-east", [-2, -1, 0])


def test_air_above_adds_clear_layers_on_top(tmp_path: Path) -> None:
    source = sized(tmp_path / "statue.schem", [GROUND, STATUE], width=3, length=2, offset=[1, -2, 3])
    result = structures.anchor(source, tmp_path / "out", "north-east", 1, air_above=2)
    copy = read(result.output)["Schematic"]
    names = {int(t.value): n for n, t in copy["Blocks"]["Palette"].items()}
    data = structures._varints(bytes(copy["Blocks"]["Data"].value))
    assert (copy["Height"].value, len(data), result.to_json()["air_above"]) == (4, 24, 2)
    assert [names[i] for i in data[:12]] == GROUND + STATUE, "the build itself is unchanged"
    assert {names[i] for i in data[12:]} == {"minecraft:air"}
    assert list(copy["Offset"].value) == [-2, -1, 0], "the anchor is measured from the bottom, so it doesn't move"


def test_air_above_adds_air_to_a_palette_without_it(tmp_path: Path) -> None:
    source = sized(tmp_path / "solid.schem", [GROUND], width=3, length=2, offset=[0, 0, 0])
    copy = read(structures.anchor(source, tmp_path / "out", "north-east", 0, air_above=1).output)["Schematic"]
    palette = {n: int(t.value) for n, t in copy["Blocks"]["Palette"].items()}
    assert palette == {"minecraft:grass_block": 0, "minecraft:air": 1}
    assert structures._varints(bytes(copy["Blocks"]["Data"].value)) == [0] * 6 + [1] * 6


def test_varints_round_trip_beyond_one_byte() -> None:
    assert structures._varints(b"".join(structures._varint(n) for n in (0, 127, 128, 300, 16384))) == [0, 127, 128, 300, 16384]


def test_cli_reports_the_air_added(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    source = sized(tmp_path / "statue.schem", [GROUND, STATUE], width=3, length=2, offset=[1, -2, 3])
    code, _, err = invoke(capsys, "structure", "anchor", str(source), "--output", str(tmp_path / "a"), "--ground", "1", "--air-above", "1")
    assert (code, err.splitlines()[-1]) == (EXIT_OK, "  air above  1 layer added")
