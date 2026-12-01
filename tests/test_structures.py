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
