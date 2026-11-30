"""Exact project versions from Modrinth, for pinning server-side mods.

Only release builds are used. Network access is required.
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from dataclasses import dataclass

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


def release_for(project: str, loader: str, minecraft_version: str) -> ProjectVersion:
    query = urllib.parse.urlencode(
        {"loaders": json.dumps([loader]), "game_versions": json.dumps([minecraft_version])}
    )
    request = urllib.request.Request(
        f"{API}/project/{project}/version?{query}", headers={"User-Agent": USER_AGENT}
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            versions = json.load(response)
    except OSError as error:
        raise ModrinthUnavailable(f"could not reach Modrinth: {error}") from error
    releases = [v for v in versions if v.get("version_type") == "release"]
    if not releases:
        raise NoCompatibleVersion(project, loader, minecraft_version)
    newest = releases[0]
    return ProjectVersion(project, newest["version_number"], newest["id"])
