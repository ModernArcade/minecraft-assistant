"""Exact project versions from Modrinth, for pinning server-side mods.

Only release builds are used. Network access is required.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any

API = "https://api.modrinth.com/v2"
USER_AGENT = "minecraft-assistant (https://github.com/)"


class NoCompatibleVersion(Exception):
    def __init__(self, project: str, loader: str, minecraft_version: str) -> None:
        super().__init__(f"{project} has no {loader} release for Minecraft {minecraft_version}")
        self.project = project


class ModrinthUnavailable(Exception):
    pass


@dataclass(frozen=True)
class ProjectVersion:
    project: str
    version: str
    version_id: str


def get(path: str, params: dict[str, str] | None = None) -> Any:
    """One Modrinth API request. Tests replace this function."""
    query = f"?{urllib.parse.urlencode(params)}" if params else ""
    request = urllib.request.Request(f"{API}{path}{query}", headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise ProjectNotFound(path) from error
        raise ModrinthUnavailable(f"Modrinth answered {error.code} for {path}") from error
    except OSError as error:
        raise ModrinthUnavailable(f"could not reach Modrinth: {error}") from error


def post(path: str, body: Any) -> Any:
    """One Modrinth API request with a JSON body. Tests replace this function."""
    request = urllib.request.Request(
        f"{API}{path}", data=json.dumps(body).encode(), method="POST",
        headers={"User-Agent": USER_AGENT, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        raise ModrinthUnavailable(f"Modrinth answered {error.code} for {path}") from error
    except OSError as error:
        raise ModrinthUnavailable(f"could not reach Modrinth: {error}") from error


class ProjectNotFound(Exception):
    pass


@dataclass(frozen=True)
class Project:
    id: str
    slug: str
    title: str
    client_side: str
    server_side: str


@dataclass(frozen=True)
class Release:
    project_id: str
    version_id: str
    version_number: str
    published: str
    required: tuple[tuple[str | None, str | None], ...]
    """Required dependencies, each (project id, exact version id), either may be absent."""
    incompatible: tuple[tuple[str | None, str | None], ...] = ()
    """Projects (or exact versions) this release says it can't be used with."""


def project(name: str) -> Project:
    """A project by its slug or id."""
    data = get(f"/project/{urllib.parse.quote(name)}")
    return Project(data["id"], data["slug"], data["title"], data["client_side"], data["server_side"])


def _release(data: dict[str, Any]) -> Release:
    def of(kind: str) -> tuple[tuple[str | None, str | None], ...]:
        return tuple(
            (dep.get("project_id"), dep.get("version_id"))
            for dep in data.get("dependencies", [])
            if dep.get("dependency_type") == kind
        )

    return Release(
        data["project_id"], data["id"], data["version_number"], data["date_published"],
        of("required"), of("incompatible"),
    )


def _versions(name: str, loader: str, minecraft_version: str) -> list[dict[str, Any]]:
    params = {"loaders": json.dumps([loader]), "game_versions": json.dumps([minecraft_version])}
    found: list[dict[str, Any]] = get(f"/project/{urllib.parse.quote(name)}/version", params)
    return found


def builds(name: str, loader: str, minecraft_version: str) -> list[Release]:
    """Every build of a project for a mod loader and Minecraft version, betas included, newest first."""
    versions = sorted(_versions(name, loader, minecraft_version), key=lambda v: v["date_published"], reverse=True)
    return [_release(v) for v in versions]


def newest_release(name: str, loader: str, minecraft_version: str) -> Release:
    """The newest release build of a project for a mod loader and Minecraft version."""
    versions = _versions(name, loader, minecraft_version)
    releases = [v for v in versions if v.get("version_type") == "release"]
    if not releases:
        raise NoCompatibleVersion(name, loader, minecraft_version)
    return _release(max(releases, key=lambda v: v["date_published"]))


def releases(version_ids: list[str]) -> dict[str, Release]:
    """Several versions at once, by version id."""
    if not version_ids:
        return {}
    data = get("/versions", {"ids": json.dumps(sorted(set(version_ids)))})
    return {v["id"]: _release(v) for v in data}


def release_for(project: str, loader: str, minecraft_version: str) -> ProjectVersion:
    newest = newest_release(project, loader, minecraft_version)
    return ProjectVersion(project, newest.version_number, newest.version_id)


def projects(ids: list[str]) -> dict[str, Project]:
    """Several projects at once, by id."""
    if not ids:
        return {}
    data = get("/projects", {"ids": json.dumps(sorted(set(ids)))})
    return {p["id"]: Project(p["id"], p["slug"], p["title"], p["client_side"], p["server_side"]) for p in data}


def releases_by_file(sha1s: list[str]) -> dict[str, Release]:
    """The exact release each file is, by its SHA-1; files Modrinth doesn't know are left out."""
    if not sha1s:
        return {}
    data = post("/version_files", {"hashes": sorted(set(sha1s)), "algorithm": "sha1"})
    return {sha: _release(version) for sha, version in data.items()}


def search(query: str, facets: list[list[str]], limit: int, index: str = "relevance") -> list[dict[str, Any]]:
    """Modrinth's search: each hit has project_id, slug, title, description, downloads, categories and sides."""
    found: list[dict[str, Any]] = get("/search", {"query": query, "facets": json.dumps(facets), "index": index, "limit": str(limit)})["hits"]
    return found


def download(url: str) -> bytes:
    """A file from Modrinth's CDN, such as a modpack. Tests replace this function."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            data: bytes = response.read()
            return data
    except OSError as error:
        raise ModrinthUnavailable(f"could not download {url}: {error}") from error
