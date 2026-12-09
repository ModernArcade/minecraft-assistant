"""Community picks: which mods the most popular Modrinth modpacks include (ADR-0027).

For a Minecraft version and mod loader, the most-downloaded modpacks on Modrinth are read, and each
mod they include is counted. Nothing is curated: the counts are evidence, dated, and recounted after
a week. They're kept in the cache folder, never in the worlds repository.
"""

from __future__ import annotations

import io
import json
import zipfile
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from minecraft_assistant import modrinth, tools
from minecraft_assistant.messages import message
from minecraft_assistant.server.mods import default_side

PACKS = 50
FRESH = timedelta(days=7)
PICK_SHARE = 0.2  # a community pick is in at least this share of the counted packs


@dataclass(frozen=True)
class Evidence:
    minecraft: str
    mod_loader: str
    counted_at: str
    packs: list[dict[str, str]]  # {key, version}: which packs were counted
    counts: dict[str, int]  # Modrinth project id: how many of those packs include it

    def share(self, project_id: str) -> float:
        return round(self.counts.get(project_id, 0) / len(self.packs), 2) if self.packs else 0.0


def cache_file(minecraft: str, loader: str) -> Path:
    return tools.cache_dir() / "pack-share" / f"{minecraft}-{loader}.json"


def _stamp(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def count(minecraft: str, loader: str, now: datetime) -> Evidence:
    """Read the most-downloaded modpacks for this version and loader, and count the mods in them."""
    facets = [["project_type:modpack"], [f"versions:{minecraft}"], [f"categories:{loader}"]]
    packs: list[dict[str, str]] = []
    counts: dict[str, int] = {}
    for hit in modrinth.search("", facets, PACKS, index="downloads"):
        versions = modrinth.get(f"/project/{hit['project_id']}/version",
                                {"loaders": json.dumps([loader]), "game_versions": json.dumps([minecraft])})
        if not versions:
            continue
        files = versions[0]["files"]
        primary = next((f for f in files if f.get("primary")), files[0] if files else None)
        if primary is None:
            continue
        try:
            with zipfile.ZipFile(io.BytesIO(modrinth.download(primary["url"]))) as archive:
                index: dict[str, Any] = json.loads(archive.read("modrinth.index.json"))
        except (zipfile.BadZipFile, KeyError, ValueError):
            continue  # not a readable .mrpack: left out of the count
        shas = [f["hashes"]["sha1"] for f in index.get("files", []) if f.get("path", "").startswith("mods/")]
        for project_id in {r.project_id for r in modrinth.releases_by_file(shas).values()}:
            counts[project_id] = counts.get(project_id, 0) + 1
        packs.append({"key": hit["slug"], "version": versions[0]["version_number"]})
    return Evidence(minecraft, loader, _stamp(now), packs, counts)


def cached(minecraft: str, loader: str, now: datetime | None = None) -> Evidence | None:
    """The cached counts, while they're fresh and readable."""
    now = now or datetime.now(UTC)
    path = cache_file(minecraft, loader)
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        counted = datetime.strptime(data["counted_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
        if data.get("format") == 1 and now - counted < FRESH:
            return Evidence(data["minecraft"], data["mod_loader"], data["counted_at"], data["packs"], data["counts"])
    except (ValueError, KeyError):
        pass  # unreadable: counted again
    return None


def evidence(minecraft: str, loader: str, now: datetime | None = None, refresh: bool = False) -> Evidence:
    """The cached counts while they're fresh; otherwise counted again and cached."""
    now = now or datetime.now(UTC)
    if not refresh and (fresh := cached(minecraft, loader, now)) is not None:
        return fresh
    path = cache_file(minecraft, loader)
    found = count(minecraft, loader, now)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "format": 1, "minecraft": found.minecraft, "mod_loader": found.mod_loader, "counted_at": found.counted_at,
        "packs": found.packs, "counts": found.counts,
    }, indent=1) + "\n", encoding="utf-8")
    return found


CANDIDATES = 30  # Modrinth's best text matches, re-ranked by the evidence


@dataclass
class Found:
    minecraft: str
    mod_loader: str
    evidence: Evidence
    results: list[dict[str, Any]]
    messages: list[dict[str, str]]


def find(minecraft: str, loader: str, query: str, in_pack: set[str], limit: int = 10,
         refresh: bool = False, now: datetime | None = None) -> Found:
    """Mods for this version and loader matching ``query``, the community picks first."""
    counted = evidence(minecraft, loader, now, refresh)
    facets = [["project_type:mod"], [f"versions:{minecraft}"], [f"categories:{loader}"]]
    hits = modrinth.search(query, facets, CANDIDATES)
    results = []
    for hit in hits:
        share = counted.share(hit["project_id"])
        library = "library" in hit.get("categories", [])
        project = modrinth.Project(hit["project_id"], hit["slug"], hit["title"], hit.get("client_side", "unknown"),
                                   hit.get("server_side", "unknown"))
        results.append({
            "key": hit["slug"], "name": hit["title"], "summary": hit.get("description", ""),
            "downloads": hit.get("downloads", 0), "pack_share": share,
            "community_pick": share >= PICK_SHARE and not library, "library": library,
            "side": default_side(project), "in_pack": hit["project_id"] in in_pack,
        })
    results.sort(key=lambda r: (-r["pack_share"], -r["downloads"]))
    results = results[:limit]
    messages = []
    if not results:
        messages.append(message("warning", f"nothing on Modrinth matches \"{query}\" for {minecraft} {loader}: try other words, or a mod's name"))
    elif not any(r["community_pick"] for r in results):
        messages.append(message("warning", "no community pick here: the packs counted don't agree on one, so it's a matter of taste"))
    return Found(minecraft, loader, counted, results, messages)
