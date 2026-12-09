"""server find-mod: Modrinth's search, ranked by how many popular modpacks include each mod."""

from __future__ import annotations

import io
import json
import zipfile
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from minecraft_assistant import modrinth
from minecraft_assistant.cli import run
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, EXIT_OK
from minecraft_assistant.server import create as create_module
from minecraft_assistant.server import packshare
from minecraft_assistant.server.create import create
from test_server_mods import FakePackwiz

NOW = datetime(2026, 12, 9, 15, 0, tzinfo=UTC)

# Four packs; mods by project id. "bad" isn't a readable .mrpack.
PACK_MODS = {"pack-a": ["MAP", "LIB", "SOD"], "pack-b": ["MAP", "LIB", "SOD"], "pack-c": ["LIB", "SOD"], "pack-d": ["SOD", "ODD"]}
MODS = [  # Modrinth's text-relevance order for the query
    {"project_id": "ODD", "slug": "odd-minimap", "title": "Odd Minimap", "description": "a minimap", "downloads": 900,
     "categories": ["utility"], "client_side": "required", "server_side": "unsupported"},
    {"project_id": "NEW", "slug": "new-minimap", "title": "New Minimap", "description": "another", "downloads": 50_000,
     "categories": ["utility"], "client_side": "required", "server_side": "unsupported"},
    {"project_id": "MAP", "slug": "big-minimap", "title": "Big Minimap", "description": "the usual one", "downloads": 2_500_000,
     "categories": ["utility"], "client_side": "optional", "server_side": "optional"},
    {"project_id": "LIB", "slug": "map-lib", "title": "Map Lib", "description": "a library", "downloads": 9_000_000,
     "categories": ["library"], "client_side": "required", "server_side": "required"},
]
calls: list[str] = []


def mrpack(mods: list[str]) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        archive.writestr("modrinth.index.json", json.dumps({"files": [
            {"path": f"mods/{m}.jar", "hashes": {"sha1": f"sha-{m}"}} for m in mods
        ] + [{"path": "resourcepacks/x.zip", "hashes": {"sha1": "sha-RP"}}]}))
    return out.getvalue()


def fake_search(query: str, facets: list[list[str]], limit: int, index: str = "relevance") -> list[dict[str, Any]]:
    calls.append(f"search {facets[0][0]} {facets[1][0]} {facets[2][0]}")
    if facets[0] == ["project_type:modpack"]:
        assert (index, limit) == ("downloads", packshare.PACKS)
        return [{"project_id": p, "slug": p} for p in [*PACK_MODS, "bad", "empty"]]
    return MODS if query == "minimap" else []


REQUIRES = {"MAP": ["LIB"], "SOD": ["LIB"], "NEW": ["BASE", "LIB"], "ODD": ["LIB"]}  # who requires whom
EXTRA = {"BASE": {"id": "BASE", "slug": "big-base", "categories": ["adventure"]},
         "LIB": {"id": "LIB", "slug": "map-lib", "categories": ["library"]}}


def release(project: str) -> dict[str, Any]:
    return {"id": f"{project}-v", "project_id": project, "version_number": "1", "version_type": "release",
            "date_published": "2026-11-01T00:00:00Z",
            "dependencies": [{"project_id": d, "dependency_type": "required"} for d in REQUIRES.get(project, [])]}


def fake_get(path: str, params: dict[str, str] | None = None) -> Any:
    if path == "/projects":
        return [EXTRA[i] for i in json.loads((params or {})["ids"]) if i in EXTRA]
    pack = path.split("/")[2]
    if pack in REQUIRES or pack in ("LIB", "BASE"):
        return [release(pack)]
    if pack == "empty":
        return []
    return [{"version_number": f"{pack}-1.0", "files": [{"primary": True, "url": f"https://cdn.example.com/{pack}.mrpack"}]}]


def fake_download(url: str) -> bytes:
    calls.append("download")
    pack = url.rsplit("/", 1)[1].removesuffix(".mrpack")
    return b"not a zip" if pack == "bad" else mrpack(PACK_MODS[pack])


def fake_post(path: str, body: dict[str, Any]) -> dict[str, Any]:
    assert "sha-RP" not in body["hashes"], "only mods are counted"
    return {h: release(h.removeprefix("sha-")) for h in body["hashes"]}


@pytest.fixture(autouse=True)
def offline(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(modrinth, "search", fake_search)
    monkeypatch.setattr(modrinth, "get", fake_get)
    monkeypatch.setattr(modrinth, "download", fake_download)
    monkeypatch.setattr(modrinth, "post", fake_post)
    monkeypatch.setattr(create_module, "Packwiz", FakePackwiz)
    calls.clear()


def test_counting_reads_each_pack_once_a_week() -> None:
    first = packshare.evidence("1.21.1", "fabric", NOW)
    assert [p["key"] for p in first.packs] == ["pack-a", "pack-b", "pack-c", "pack-d"], "unreadable and empty packs left out"
    assert first.packs[0] == {"key": "pack-a", "version": "pack-a-1.0"}
    assert (first.counts, first.counted_at) == ({"MAP": 2, "LIB": 3, "SOD": 4, "ODD": 1}, "2026-12-09T15:00:00Z")
    assert first.share("MAP") == 0.5 and first.share("NEW") == 0.0
    saved = json.loads(packshare.cache_file("1.21.1", "fabric").read_text())
    assert list(saved) == ["format", "minecraft", "mod_loader", "counted_at", "packs", "counts", "pulled"]
    assert saved["format"] == 2 and saved["pulled"] == {"LIB": 3}, "pulled in wherever a mod that needs it is"
    calls.clear()
    assert packshare.evidence("1.21.1", "fabric", NOW + timedelta(days=6)) == first and calls == [], "kept for a week"
    packshare.evidence("1.21.1", "fabric", NOW + timedelta(days=8))
    assert "download" in calls, "counted again after a week"
    calls.clear()
    packshare.evidence("1.21.1", "fabric", NOW, refresh=True)
    assert "download" in calls


def test_results_are_ranked_by_the_evidence() -> None:
    found = packshare.find("1.21.1", "fabric", "minimap", in_pack={"MAP"}, now=NOW)
    assert [(r["key"], r["pack_share"], r["community_pick"]) for r in found.results] == [
        ("map-lib", 0.75, False), ("big-minimap", 0.5, True), ("odd-minimap", 0.25, True), ("new-minimap", 0.0, False),
    ], "a library is never a pick; ties broken by downloads"
    assert found.results[1] == {
        "key": "big-minimap", "name": "Big Minimap", "summary": "the usual one", "downloads": 2_500_000,
        "pack_share": 0.5, "community_pick": True, "library": False, "side": "both", "in_pack": True, "needs": [],
    }
    assert found.results[-1]["needs"] == ["big-base"], "the base mod it's an add-on for; the library isn't listed"
    assert found.results[2]["side"] == "client"
    assert found.messages == []
    assert len(packshare.find("1.21.1", "fabric", "minimap", set(), limit=2, now=NOW).results) == 2


def test_no_pick_and_no_match_say_so(monkeypatch: pytest.MonkeyPatch) -> None:
    packshare.evidence("1.21.1", "fabric", NOW)
    assert [m["text"] for m in packshare.find("1.21.1", "fabric", "nothing", set(), now=NOW).messages] == [
        'nothing on Modrinth matches "nothing" for 1.21.1 fabric: try other words, or a mod\'s name',
    ]
    only_new = [m for m in MODS if m["project_id"] == "NEW"]
    monkeypatch.setattr(modrinth, "search", lambda query, facets, limit, index="relevance": only_new)
    assert [m["text"] for m in packshare.find("1.21.1", "fabric", "x", set(), now=NOW).messages] == [
        "no community pick here: the packs counted don't agree on one, so it's a matter of taste",
    ]


@pytest.fixture
def repo(make_worlds_repo: Callable[..., Path]) -> Path:
    root = make_worlds_repo()
    (root / "worlds" / "family-survival").mkdir(parents=True)
    (root / "worlds" / "family-survival" / "world.yaml").write_text("schema_version: 1\nid: family-survival\nedition: java\n")
    create(root, "family-survival", "family-survival", "1.21.1", "3G", "fabric", "0.16.14")
    return root


def invoke(capsys: pytest.CaptureFixture[str], *args: str) -> tuple[int, str, str]:
    code = run(list(args))
    out, err = capsys.readouterr()
    return code, out, err


def test_cli_find_mod_json(capsys: pytest.CaptureFixture[str], repo: Path) -> None:
    code, out, err = invoke(capsys, "server", "find-mod", "family-survival", "minimap", "--worlds", str(repo), "--json")
    assert code == EXIT_OK
    assert err.startswith("Counting the mods in the 50 most-downloaded 1.21.1 fabric modpacks on Modrinth")
    found = json.loads(out)
    assert list(found) == ["server", "query", "minecraft", "mod_loader", "evidence", "results", "messages"]
    assert (found["server"], found["query"], found["minecraft"], found["mod_loader"]) == ("family-survival", "minimap", "1.21.1", "fabric")
    assert found["evidence"]["packs"] == 4 and found["evidence"]["counted_at"].endswith("Z")
    assert [r["key"] for r in found["results"]] == ["map-lib", "big-minimap", "odd-minimap", "new-minimap"]
    code, out, err = invoke(capsys, "server", "find-mod", "family-survival", "minimap", "--worlds", str(repo), "--json")
    assert err == "", "no counting while the count is fresh"


def test_cli_find_mod_report(capsys: pytest.CaptureFixture[str], repo: Path) -> None:
    packshare.evidence("1.21.1", "fabric")
    code, out, err = invoke(capsys, "server", "find-mod", "family-survival", "minimap", "--limit", "3", "--worlds", str(repo))
    assert (code, out) == (EXIT_OK, "")
    day = packshare.cached("1.21.1", "fabric").counted_at[:10]  # type: ignore[union-attr]
    assert err.splitlines() == [
        'Mods found for "minimap" (Minecraft 1.21.1, Fabric)',
        "  map-lib      Map Lib: in 75% of the packs counted, 9M downloads, both (library)",
        "  big-minimap  Big Minimap: in 50% of the packs counted, 2.5M downloads, both (community pick)",
        "  odd-minimap  Odd Minimap: in 25% of the packs counted, 900 downloads, client (community pick)",
        f"  Looked at: Modrinth only, and the 4 most-downloaded 1.21.1 Fabric modpacks there, counted {day}. "
        "Good mods can be missing from both.",
        "  Add one by the name on the left:",
        "    minecraft-assistant server add-mod family-survival big-minimap",
    ], "the suggestion is the first community pick, never a library"


def test_with_no_pick_no_mod_is_suggested(capsys: pytest.CaptureFixture[str], repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    packshare.evidence("1.21.1", "fabric")  # counted with the real packs first
    only_new = [m for m in MODS if m["project_id"] == "NEW"]
    monkeypatch.setattr(modrinth, "search", lambda query, facets, limit, index="relevance": only_new)
    code, out, err = invoke(capsys, "server", "find-mod", "family-survival", "x", "--worlds", str(repo))
    lines = err.splitlines()
    assert "  new-minimap  New Minimap: in none of the packs counted, 50K downloads, client, needs big-base (not in your pack)" in lines
    assert lines[-1] == "    minecraft-assistant server add-mod family-survival <mod>"


def test_a_vanilla_server_takes_no_mods(capsys: pytest.CaptureFixture[str], repo: Path) -> None:
    (repo / "worlds" / "plain").mkdir(parents=True)
    (repo / "worlds" / "plain" / "world.yaml").write_text("schema_version: 1\nid: plain\nedition: java\n")
    create(repo, "plain", "plain", "1.21.1", "2G")
    code, out, err = invoke(capsys, "server", "find-mod", "plain", "minimap", "--worlds", str(repo))
    assert (code, out, err.splitlines()) == (EXIT_CANNOT_RUN, "", ["A vanilla server takes no mods", "  plain has no mod loader"])


def test_a_library_is_tagged_and_mostly_pulled_in() -> None:
    counted = packshare.Evidence("1.21.1", "fabric", "2026-12-09T15:00:00Z", [{"key": "p", "version": "1"}] * 10,
                                 {"API": 10, "VIEWER": 5, "BASE": 8}, {"API": 10, "VIEWER": 1, "BASE": 7})
    assert counted.library("API", tagged=True), "tagged, and other mods pull it in"
    assert not counted.library("VIEWER", tagged=True), "tagged, but people choose it: a recipe viewer, say"
    assert not counted.library("BASE", tagged=False), "pulled in by its add-ons, but not tagged: a base mod"
    assert counted.library("UNSEEN", tagged=True), "nothing counted: the tag decides"
