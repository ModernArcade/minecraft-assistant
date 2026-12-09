"""Adding and removing a server's mods, with the checks packwiz doesn't make.

Before anything is added: a release exists for the exact Minecraft version
and mod loader; every required dependency comes along; each mod's side is
decided deliberately. A mod already in the pack is never changed by adding
it again, and a dependency that would need a different version refuses
unless updating it was asked for. Updating a mod keeps its side, and follows
the same rules for its dependencies. A mod still needed by another isn't
removed.
"""

from __future__ import annotations

import hashlib
import io
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from ruamel.yaml import YAML
from ruamel.yaml.scalarstring import DoubleQuotedScalarString

from minecraft_assistant import modrinth
from minecraft_assistant.server import jarscan
from minecraft_assistant.server.blueprint import BLUEPRINT, Blueprint
from minecraft_assistant.world.loadtest import parse_version
from minecraft_assistant.server.pack import InstalledMod, Packwiz, installed, set_side, sync_versions

SIDES = ("both", "server", "client")


class VanillaServer(Exception):
    pass


class DependencyNeedsUpdate(Exception):
    def __init__(self, mod: str, dependency: str, have: str, need: str) -> None:
        super().__init__(f"{mod} needs {dependency} {need}; the pack has {have}")
        self.mod, self.dependency, self.have, self.need = mod, dependency, have, need


class Incompatible(Exception):
    def __init__(self, mod: str, other: str) -> None:
        super().__init__(f"{mod} can't be used with {other}")
        self.mod, self.other = mod, other


class AlreadyAtAnotherVersion(Exception):
    def __init__(self, mod: str, have: str) -> None:
        super().__init__(f"{mod} is already in the pack, at {have}")
        self.mod, self.have = mod, have


class ModNotInPack(Exception):
    pass


Entry = dict[str, str | None]
"""One mod in a result (signed off 2026-12-08): key, name, action, from, to, side, reason.

``key`` is the mod's name in the pack: its packwiz file name, which for a Modrinth
mod is the project's slug.

``action`` is add, change, remove, keep or no_build; ``from`` and ``to`` are
version numbers, null where they don't apply.
"""


def mod_entry(
    key: str, name: str, action: str, before: str | None, after: str | None, side: str, reason: str | None = None,
) -> Entry:
    return {"key": key, "name": name, "action": action, "from": before, "to": after, "side": side, "reason": reason}


@dataclass
class ModChanges:
    mods: list[Entry] = field(default_factory=list)
    upgradable: list[dict[str, str]] = field(default_factory=list)  # {key, name, from, to}, as apt says it

    def of(self, *actions: str) -> list[Entry]:
        return [m for m in self.mods if m["action"] in actions]


class StillNeeded(Exception):
    def __init__(self, mod: str, needed_by: list[str], entry: Entry) -> None:
        super().__init__(f"{mod} is still needed by {', '.join(needed_by)}")
        self.mod, self.needed_by, self.entry = mod, needed_by, entry


@dataclass
class _Planned:
    provider_project: modrinth.Project
    release: modrinth.Release
    side: str
    reason: str
    replaces: InstalledMod | None = None
    requires: list[str] = field(default_factory=list)  # project ids of the mods it requires


def settle_sides(sides: dict[str, str], requires: dict[str, list[str]]) -> dict[str, str]:
    """A required mod goes wherever a mod that requires it goes, whatever Modrinth says about it:
    a library or worldgen mod marked server-only is still needed by a client mod that requires it."""
    changed = True
    while changed:
        changed = False
        for owner, needed in requires.items():
            for dep in needed:
                if owner in sides and dep in sides and sides[dep] not in (sides[owner], "both"):
                    sides[dep] = "both"
                    changed = True
    return sides


def default_side(provider_project: modrinth.Project) -> str:
    """Both, unless Modrinth says one side can't run it. Libraries tagged for
    one side can still be needed on the other, so both is the safe default."""
    if provider_project.client_side == "unsupported":
        return "server"
    if provider_project.server_side == "unsupported":
        return "client"
    return "both"


def _loader(blueprint: Blueprint) -> tuple[str, str]:
    loader = blueprint.minecraft.mod_loader
    if loader is None or blueprint.pack is None:
        raise VanillaServer(blueprint.id)
    return loader.type, loader.version


class _Planner:
    """Works out what to add or replace, following required dependencies, before anything changes."""

    def __init__(self, loader: str, minecraft: str, present: dict[str, InstalledMod], update_dependencies: bool) -> None:
        self.loader, self.minecraft = loader, minecraft
        self.present, self.update_dependencies = present, update_dependencies
        self.plan: dict[str, _Planned] = {}
        self.kept: list[Entry] = []
        self.upgradable: list[dict[str, str]] = []

    def report_present(self, provider_project: modrinth.Project, mod: InstalledMod) -> None:
        if any(p["key"] == provider_project.slug for p in self.kept):
            return
        newest = modrinth.newest_release(provider_project.id, self.loader, self.minecraft)
        version = modrinth.releases([mod.version_id]).get(mod.version_id) if mod.version_id else None
        number = version.version_number if version else mod.filename
        self.kept.append(mod_entry(provider_project.slug, provider_project.title, "keep", number, number, mod.side, "already in the pack"))
        if newest.version_id != mod.version_id:
            self.upgradable.append({"key": provider_project.slug, "name": provider_project.title, "from": number, "to": newest.version_number})

    def visit(
        self, provider_project: modrinth.Project, reason: str, chosen_side: str | None,
        exact: str | None = None, release: modrinth.Release | None = None,
    ) -> None:
        """Plan one mod and its dependencies. Passing ``release`` replaces a mod in the pack on purpose."""
        if provider_project.id in self.plan:
            return
        mod = self.present.get(provider_project.id)
        if release is None:
            if mod is not None and (exact is None or exact == mod.version_id):
                self.report_present(provider_project, mod)
                return
            release = modrinth.releases([exact])[exact] if exact else modrinth.newest_release(provider_project.id, self.loader, self.minecraft)
            if mod is not None:
                if not self.update_dependencies:
                    have = modrinth.releases([mod.version_id]) if mod.version_id else {}
                    raise DependencyNeedsUpdate(
                        reason.removeprefix("required by "), provider_project.title,
                        have[mod.version_id].version_number if mod.version_id in have else mod.filename,
                        release.version_number,
                    )
                reason = f"{reason}, updated"
        side = chosen_side or (mod.side if mod else default_side(provider_project))  # a replaced mod keeps its side
        self.plan[provider_project.id] = _Planned(provider_project, release, side, reason, mod)
        for dep_provider_project_id, dep_version in release.required:
            if dep_provider_project_id is None and dep_version:
                dep_provider_project_id = modrinth.releases([dep_version])[dep_version].project_id
            if dep_provider_project_id:
                self.plan[provider_project.id].requires.append(dep_provider_project_id)
                self.visit(modrinth.project(dep_provider_project_id), f"required by {provider_project.slug}", None, dep_version)


def _apply(plan: dict[str, _Planned], packwiz: Packwiz) -> list[_Planned]:
    """Make the planned changes with packwiz, dependencies first; returns them in plan order."""
    for planned in reversed(list(plan.values())):
        if planned.replaces is not None:
            packwiz.remove(planned.replaces.slug)
        packwiz.add_modrinth(planned.provider_project.id, planned.release.version_id)
        mod = next(m for m in installed(packwiz.pack) if m.provider_project_id == planned.provider_project.id)
        set_side(mod, planned.side)
    if plan:
        packwiz.refresh()
    return list(plan.values())


def _planned_entries(plan: dict[str, _Planned]) -> list[Entry]:
    """An add for each new mod, a change for each replaced one, in plan order. Sides are settled first."""
    settled = settle_sides({k: p.side for k, p in plan.items()}, {k: p.requires for k, p in plan.items()})
    for key, side in settled.items():
        plan[key].side = side
    old = modrinth.releases([p.replaces.version_id for p in plan.values() if p.replaces and p.replaces.version_id])
    found = []
    for planned in plan.values():
        replaced = planned.replaces
        before = None
        if replaced is not None:
            known = old.get(replaced.version_id or "")
            before = known.version_number if known else replaced.filename
        found.append(mod_entry(
            planned.provider_project.slug, planned.provider_project.title, "add" if replaced is None else "change",
            before, planned.release.version_number, planned.side, planned.reason.removesuffix(", updated"),
        ))
    return found


class NotAModJar(Exception):
    pass


class WrongLoader(Exception):
    def __init__(self, mod: str, jar_loader: str, server_loader: str) -> None:
        super().__init__(f"{mod} is a {jar_loader} mod; this server runs {server_loader}")


class ModrinthLink(Exception):
    pass


class AlreadyInPack(Exception):
    pass


class DownloadFailed(Exception):
    pass


def download(url: str) -> bytes:
    """One file from a direct link. Tests replace this function."""
    request = urllib.request.Request(url, headers={"User-Agent": modrinth.USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            data: bytes = response.read()
            return data
    except (OSError, urllib.error.URLError) as error:
        raise DownloadFailed(f"could not download {url}: {error}") from error


@dataclass
class UrlMod:
    changes: ModChanges
    needs: list[str]  # the mod ids it says it requires, for people to check


def add_url_mod(blueprint: Blueprint, packwiz: Packwiz, slug: str, url: str, side: str | None = None) -> UrlMod:
    """Add a mod from a direct download link: checked to be a mod for this server's loader, pinned by
    packwiz with the file's hash. Nothing follows its dependencies, and nothing can update it."""
    loader, loader_version = _loader(blueprint)
    host = (urllib.parse.urlparse(url).hostname or "").lower()
    if host == "modrinth.com" or host.endswith(".modrinth.com"):
        raise ModrinthLink(url)
    if any(m.slug == slug for m in installed(packwiz.pack)):
        raise AlreadyInPack(slug)
    if side is not None and side not in SIDES:
        raise ValueError(side)
    data = download(url)
    on_modrinth = modrinth.releases_by_file([hashlib.sha1(data).hexdigest()])
    if on_modrinth:  # the same file is on Modrinth: take it from there, with its dependencies and updates
        release = next(iter(on_modrinth.values()))
        changes = add_mod(blueprint, packwiz, release.project_id, side, version=release.version_id)
        for entry in changes.mods:
            if entry["reason"] == "requested":
                entry["reason"] = "from its URL, found on Modrinth"
        return UrlMod(changes, [])
    try:
        found = jarscan.read_jar(data, slug)
    except (zipfile.BadZipFile, OSError, ValueError, KeyError) as error:  # not a zip, or unreadable metadata
        raise NotAModJar(url) from error
    if not found:
        raise NotAModJar(url)
    mod = found[0]
    if mod.loader != loader:
        raise WrongLoader(mod.name, mod.loader, loader)
    chosen = side or {"server": "server", "client": "client"}.get(mod.environment, "both")
    sync_versions(packwiz.pack, blueprint.minecraft.version, loader, loader_version)
    packwiz.add_url(slug, mod.name, url)
    added = next(m for m in installed(packwiz.pack) if m.slug == slug)
    set_side(added, chosen)
    packwiz.refresh()
    builtin = {"minecraft", "java", "neoforge", "forge", "fabricloader", "fabric-loader", mod.id}
    in_pack = {m.slug.replace("-", "") for m in installed(packwiz.pack)}  # mod ids rarely match slugs exactly
    needs = sorted(n for n in {k.split("@")[0] for k in mod.depends} - builtin
                   if n.replace("-", "").replace("_", "") not in in_pack)
    return UrlMod(ModChanges([mod_entry(slug, mod.name, "add", None, mod.version or None, chosen, "from its URL")]), needs)


def add_mod(
    blueprint: Blueprint, packwiz: Packwiz, name: str, side: str | None = None, update_dependencies: bool = False,
    version: str | None = None,
) -> ModChanges:
    """Add a mod: the newest release, or the build ``version`` names (betas included). A mod already in
    the pack is never changed here: at another version, it's refused, and update-mod is the way."""
    loader, loader_version = _loader(blueprint)
    minecraft = blueprint.minecraft.version
    sync_versions(packwiz.pack, minecraft, loader, loader_version)
    present = {m.provider_project_id: m for m in installed(packwiz.pack) if m.provider_project_id}
    if side is not None and side not in SIDES:
        raise ValueError(side)
    planner = _Planner(loader, minecraft, present, update_dependencies)
    provider_project = modrinth.project(name)
    if version is None:
        try:
            planner.visit(provider_project, "requested", side)
        except modrinth.NoCompatibleVersion as error:
            if error.project != provider_project.id:
                raise
            raise modrinth.NoCompatibleVersion(provider_project.slug, loader, minecraft) from error
    else:
        release = _find_release(provider_project, loader, minecraft, version)
        mod = present.get(provider_project.id)
        if mod is not None and mod.version_id != release.version_id:
            have = modrinth.releases([mod.version_id]).get(mod.version_id) if mod.version_id else None
            raise AlreadyAtAnotherVersion(provider_project.title, have.version_number if have else mod.filename)
        if mod is not None:
            planner.report_present(provider_project, mod)
        else:
            planner.visit(provider_project, "requested", side, release=release)
    _check_incompatible(planner.plan, present)
    entries = _planned_entries(planner.plan)
    _apply(planner.plan, packwiz)
    return ModChanges(entries + planner.kept, planner.upgradable)


def _find_release(provider_project: modrinth.Project, loader: str, minecraft: str, version: str) -> modrinth.Release:
    """A release by its version number or id, for this mod loader and Minecraft version."""
    for candidate in modrinth.builds(provider_project.id, loader, minecraft):
        if version in (candidate.version_number, candidate.version_id):
            return candidate
    raise modrinth.NoCompatibleVersion(f"{provider_project.slug} {version}", loader, minecraft)


def update_mod(
    blueprint: Blueprint, packwiz: Packwiz, name: str, version: str | None = None, update_dependencies: bool = False
) -> ModChanges:
    loader, loader_version = _loader(blueprint)
    minecraft = blueprint.minecraft.version
    sync_versions(packwiz.pack, minecraft, loader, loader_version)
    present = {m.provider_project_id: m for m in installed(packwiz.pack) if m.provider_project_id}
    provider_project = modrinth.project(name)
    mod = present.get(provider_project.id)
    if mod is None:
        raise ModNotInPack(name)
    release = _find_release(provider_project, loader, minecraft, version) if version else modrinth.newest_release(provider_project.id, loader, minecraft)
    if release.version_id == mod.version_id:
        why = "already the version asked for" if version else "already the newest release"
        return ModChanges([mod_entry(provider_project.slug, provider_project.title, "keep", release.version_number, release.version_number, mod.side, why)])
    planner = _Planner(loader, minecraft, present, update_dependencies)
    planner.visit(provider_project, "requested", None, release=release)
    _check_incompatible(planner.plan, present)
    entries = _planned_entries(planner.plan)
    _apply(planner.plan, packwiz)
    return ModChanges(entries)


def _check_incompatible(plan: dict[str, _Planned], present: dict[str, InstalledMod]) -> None:
    """Refuse mods that Modrinth says can't be used with each other."""
    staying = {pid: mod for pid, mod in present.items() if not any(
        p.replaces is mod for p in plan.values())}
    versions = {pid: mod.version_id for pid, mod in staying.items()}
    versions.update({pid: p.release.version_id for pid, p in plan.items()})
    names = {pid: mod.name for pid, mod in staying.items()}
    names.update({pid: p.provider_project.title for pid, p in plan.items()})

    def clash(release: modrinth.Release, owner: str) -> None:
        for other, exact in release.incompatible:
            if other in versions and other != owner and (exact is None or exact == versions[other]):
                raise Incompatible(names[owner], names[other])

    for pid, planned in plan.items():
        clash(planned.release, pid)
    known = modrinth.releases([v for pid, v in versions.items() if pid in staying and v])
    for pid, mod in staying.items():
        if mod.version_id in known:
            for other, exact in known[mod.version_id].incompatible:
                if other in plan and (exact is None or exact == plan[other].release.version_id):
                    raise Incompatible(plan[other].provider_project.title, mod.name)


def remove_mod(blueprint: Blueprint, packwiz: Packwiz, name: str) -> ModChanges:
    loader, loader_version = _loader(blueprint)
    sync_versions(packwiz.pack, blueprint.minecraft.version, loader, loader_version)
    mods = installed(packwiz.pack)
    target = next((m for m in mods if name in (m.slug, m.provider_project_id, m.name)), None)
    if target is None:
        provider_project = modrinth.project(name)
        target = next((m for m in mods if m.provider_project_id == provider_project.id), None)
    if target is None:
        raise ModNotInPack(name)
    others = [m for m in mods if m is not target and m.version_id]
    known = modrinth.releases([m.version_id for m in others if m.version_id])
    needed_by = [
        m.name for m in others
        if m.version_id in known and any(p == target.provider_project_id for p, _ in known[m.version_id].required)
    ]
    version = known.get(target.version_id or "") or (
        modrinth.releases([target.version_id]).get(target.version_id) if target.version_id else None
    )
    number = version.version_number if version else target.filename
    if needed_by:
        raise StillNeeded(target.name, needed_by, mod_entry(
            target.slug, target.name, "keep", number, number, target.side, f"needed by {', '.join(needed_by)}"))
    packwiz.remove(target.slug)
    packwiz.refresh()
    return ModChanges([mod_entry(target.slug, target.name, "remove", number, None, target.side, "requested")])


class NotAnUpgrade(Exception):
    def __init__(self, current: str, target: str) -> None:
        super().__init__(f"{target} isn't newer than {current}")
        self.current, self.target = current, target


@dataclass
class Upgraded:
    minecraft: dict[str, str]
    mod_loader: dict[str, str] | None
    dry_run: bool
    mods: list[Entry] = field(default_factory=list)

    def of(self, *actions: str) -> list[Entry]:
        return [m for m in self.mods if m["action"] in actions]


def newest_loader(minecraft: str, loader: str, packwiz_program: Path | None = None) -> str:
    """The newest mod loader build for a Minecraft version, as packwiz finds it, in a throwaway pack."""
    with tempfile.TemporaryDirectory(prefix="minecraft-assistant-loader-") as scratch:
        return Packwiz(Path(scratch) / "pack", packwiz_program).init("probe", minecraft, loader, None)


def upgrade(
    blueprint: Blueprint, folder: Path, packwiz: Packwiz | None, target: str, loader_version: str | None = None,
    dry_run: bool = False, find_loader: Callable[[str, str], str] | None = None,
) -> Upgraded:
    """Move a server's blueprint and every mod to another Minecraft version. Nothing is written when
    a mod has no build for it, or on a dry run."""
    current = blueprint.minecraft.version
    if parse_version(target) <= parse_version(current):
        raise NotAnUpgrade(current, target)
    loader = blueprint.minecraft.mod_loader
    if loader_version and loader is None:
        raise VanillaServer(blueprint.id)
    new_loader = (loader_version or (find_loader or newest_loader)(target, loader.type)) if loader else None
    result = Upgraded(
        {"from": current, "to": target},
        {"type": loader.type, "from": loader.version, "to": new_loader} if loader and new_loader else None,
        dry_run,
    )
    planner = None
    present: dict[str, InstalledMod] = {}
    if loader and packwiz is not None:
        everything = installed(packwiz.pack)
        present = {m.provider_project_id: m for m in everything if m.provider_project_id}
        known = modrinth.releases([m.version_id for m in everything if m.version_id])
        planner = _Planner(loader.type, target, present, update_dependencies=True)

        def number(mod: InstalledMod) -> str:
            found = known.get(mod.version_id or "")
            return found.version_number if found else mod.filename

        kept: list[Entry] = []
        blocked: list[Entry] = []
        for mod in everything:
            if mod.file.parent.name != "mods":
                kept.append(mod_entry(mod.slug, mod.name, "keep", number(mod), number(mod), mod.side, "not a mod: left as it is"))
                continue
            if not mod.provider_project_id:
                blocked.append(mod_entry(mod.slug, mod.name, "no_build", number(mod), None, mod.side,
                                         "not from Modrinth, so no build can be found"))
                continue
            provider_project = modrinth.project(mod.provider_project_id)
            try:
                release = modrinth.newest_release(provider_project.id, loader.type, target)
            except modrinth.NoCompatibleVersion:
                blocked.append(mod_entry(provider_project.slug, provider_project.title, "no_build", number(mod), None, mod.side, f"no build for {target}"))
                continue
            if release.version_id == mod.version_id:
                kept.append(mod_entry(provider_project.slug, provider_project.title, "keep", number(mod), number(mod), mod.side, f"already supports {target}"))
                continue
            planner.visit(provider_project, "requested", None, release=release)
        if blocked:
            result.mods = blocked + kept
            return result
        _check_incompatible(planner.plan, present)
        changing = {p.provider_project.slug for p in planner.plan.values()}
        moved = [{**m, "reason": f"for {target}"} if m["reason"] == "requested" else m for m in _planned_entries(planner.plan)]
        result.mods = moved + [k for k in kept if k["key"] not in changing]
    if dry_run:
        return result
    _set_versions(folder / BLUEPRINT, target, new_loader)
    if loader and packwiz is not None and new_loader and planner is not None:
        sync_versions(packwiz.pack, target, loader.type, new_loader)
        _apply(planner.plan, packwiz)
        if not planner.plan:
            packwiz.refresh()
    return result


def _set_versions(path: Path, minecraft: str, loader_version: str | None) -> None:
    """Change the blueprint's versions in place, keeping everything else as written."""
    yaml = YAML()
    yaml.width = 4096
    data = yaml.load(path.read_text(encoding="utf-8"))
    data["minecraft"]["version"] = DoubleQuotedScalarString(minecraft)
    if loader_version and data["minecraft"].get("mod_loader"):
        data["minecraft"]["mod_loader"]["version"] = DoubleQuotedScalarString(loader_version)
    out = io.StringIO()
    yaml.dump(data, out)
    path.write_text(out.getvalue(), encoding="utf-8")
