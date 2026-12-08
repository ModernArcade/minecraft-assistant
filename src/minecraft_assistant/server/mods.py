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

from dataclasses import dataclass, field

from minecraft_assistant import modrinth
from minecraft_assistant.server.blueprint import Blueprint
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


class ModNotInPack(Exception):
    pass


class StillNeeded(Exception):
    def __init__(self, mod: str, needed_by: list[str]) -> None:
        super().__init__(f"{mod} is still needed by {', '.join(needed_by)}")
        self.mod, self.needed_by = mod, needed_by


@dataclass
class Added:
    added: list[dict[str, str]] = field(default_factory=list)
    already_present: list[dict[str, str | None]] = field(default_factory=list)


@dataclass
class _Planned:
    project: modrinth.Project
    release: modrinth.Release
    side: str
    reason: str
    replaces: InstalledMod | None = None


def default_side(project: modrinth.Project) -> str:
    """Both, unless Modrinth says one side can't run it. Libraries tagged for
    one side can still be needed on the other, so both is the safe default."""
    if project.client_side == "unsupported":
        return "server"
    if project.server_side == "unsupported":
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
        self.already_present: list[dict[str, str | None]] = []

    def report_present(self, project: modrinth.Project, mod: InstalledMod) -> None:
        if any(p["project"] == project.slug for p in self.already_present):
            return
        newest = modrinth.newest_release(project.id, self.loader, self.minecraft)
        newer = newest.version_number if newest.version_id != mod.version_id else None
        version = modrinth.releases([mod.version_id]).get(mod.version_id) if mod.version_id else None
        self.already_present.append(
            {"project": project.slug, "name": project.title,
             "version": version.version_number if version else mod.filename, "newer_available": newer}
        )

    def visit(
        self, project: modrinth.Project, reason: str, chosen_side: str | None,
        exact: str | None = None, release: modrinth.Release | None = None,
    ) -> None:
        """Plan one mod and its dependencies. Passing ``release`` replaces a mod in the pack on purpose."""
        if project.id in self.plan:
            return
        mod = self.present.get(project.id)
        if release is None:
            if mod is not None and (exact is None or exact == mod.version_id):
                self.report_present(project, mod)
                return
            release = modrinth.releases([exact])[exact] if exact else modrinth.newest_release(project.id, self.loader, self.minecraft)
            if mod is not None:
                if not self.update_dependencies:
                    have = modrinth.releases([mod.version_id]) if mod.version_id else {}
                    raise DependencyNeedsUpdate(
                        reason.removeprefix("required by "), project.title,
                        have[mod.version_id].version_number if mod.version_id in have else mod.filename,
                        release.version_number,
                    )
                reason = f"{reason}, updated"
        side = chosen_side or (mod.side if mod else default_side(project))  # a replaced mod keeps its side
        self.plan[project.id] = _Planned(project, release, side, reason, mod)
        for dep_project, dep_version in release.required:
            if dep_project is None and dep_version:
                dep_project = modrinth.releases([dep_version])[dep_version].project_id
            if dep_project:
                self.visit(modrinth.project(dep_project), f"required by {project.slug}", None, dep_version)


def _apply(plan: dict[str, _Planned], packwiz: Packwiz) -> list[_Planned]:
    """Make the planned changes with packwiz, dependencies first; returns them in plan order."""
    for planned in reversed(list(plan.values())):
        if planned.replaces is not None:
            packwiz.remove(planned.replaces.slug)
        packwiz.add_modrinth(planned.project.id, planned.release.version_id)
        mod = next(m for m in installed(packwiz.pack) if m.project_id == planned.project.id)
        set_side(mod, planned.side)
    if plan:
        packwiz.refresh()
    return list(plan.values())


def _entry(planned: _Planned, reason: str) -> dict[str, str]:
    return {
        "project": planned.project.slug, "name": planned.project.title,
        "version": planned.release.version_number, "side": planned.side,
        "source": "modrinth", "reason": reason,
    }


def add_mod(
    blueprint: Blueprint, packwiz: Packwiz, name: str, side: str | None = None, update_dependencies: bool = False
) -> Added:
    loader, loader_version = _loader(blueprint)
    minecraft = blueprint.minecraft.version
    sync_versions(packwiz.pack, minecraft, loader, loader_version)
    present = {m.project_id: m for m in installed(packwiz.pack) if m.project_id}
    if side is not None and side not in SIDES:
        raise ValueError(side)
    planner = _Planner(loader, minecraft, present, update_dependencies)
    planner.visit(modrinth.project(name), "requested", side)
    _check_incompatible(planner.plan, present)
    done = _apply(planner.plan, packwiz)
    return Added([_entry(p, p.reason) for p in done], planner.already_present)


@dataclass
class Updated:
    updated: list[dict[str, str]] = field(default_factory=list)
    added: list[dict[str, str]] = field(default_factory=list)
    up_to_date: list[dict[str, str]] = field(default_factory=list)


def _find_release(project: modrinth.Project, loader: str, minecraft: str, version: str) -> modrinth.Release:
    """A release by its version number or id, for this mod loader and Minecraft version."""
    for candidate in modrinth.builds(project.id, loader, minecraft):
        if version in (candidate.version_number, candidate.version_id):
            return candidate
    raise modrinth.NoCompatibleVersion(f"{project.slug} {version}", loader, minecraft)


def update_mod(
    blueprint: Blueprint, packwiz: Packwiz, name: str, version: str | None = None, update_dependencies: bool = False
) -> Updated:
    loader, loader_version = _loader(blueprint)
    minecraft = blueprint.minecraft.version
    sync_versions(packwiz.pack, minecraft, loader, loader_version)
    present = {m.project_id: m for m in installed(packwiz.pack) if m.project_id}
    project = modrinth.project(name)
    mod = present.get(project.id)
    if mod is None:
        raise ModNotInPack(name)
    release = _find_release(project, loader, minecraft, version) if version else modrinth.newest_release(project.id, loader, minecraft)
    old = modrinth.releases([v for v in [mod.version_id] if v])
    if release.version_id == mod.version_id:
        return Updated(up_to_date=[{"project": project.slug, "name": project.title, "version": release.version_number}])
    planner = _Planner(loader, minecraft, present, update_dependencies)
    planner.visit(project, "requested", None, release=release)
    _check_incompatible(planner.plan, present)
    before = {pid: p.replaces for pid, p in planner.plan.items()}
    old.update(modrinth.releases([m.version_id for m in before.values() if m and m.version_id and m.version_id not in old]))
    result = Updated()
    for planned in _apply(planner.plan, packwiz):
        replaced = planned.replaces
        if replaced is None:
            result.added.append(_entry(planned, planned.reason))
            continue
        was = old.get(replaced.version_id or "")
        result.updated.append({
            "project": planned.project.slug, "name": planned.project.title,
            "from": was.version_number if was else replaced.filename, "to": planned.release.version_number,
            "side": planned.side, "reason": planned.reason.removesuffix(", updated"),
        })
    return result


def _check_incompatible(plan: dict[str, _Planned], present: dict[str, InstalledMod]) -> None:
    """Refuse mods that Modrinth says can't be used with each other."""
    staying = {pid: mod for pid, mod in present.items() if not any(
        p.replaces is mod for p in plan.values())}
    versions = {pid: mod.version_id for pid, mod in staying.items()}
    versions.update({pid: p.release.version_id for pid, p in plan.items()})
    names = {pid: mod.name for pid, mod in staying.items()}
    names.update({pid: p.project.title for pid, p in plan.items()})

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
                    raise Incompatible(plan[other].project.title, mod.name)


def remove_mod(blueprint: Blueprint, packwiz: Packwiz, name: str) -> dict[str, str]:
    loader, loader_version = _loader(blueprint)
    sync_versions(packwiz.pack, blueprint.minecraft.version, loader, loader_version)
    mods = installed(packwiz.pack)
    target = next((m for m in mods if name in (m.slug, m.project_id, m.name)), None)
    if target is None:
        project = modrinth.project(name)
        target = next((m for m in mods if m.project_id == project.id), None)
    if target is None:
        raise ModNotInPack(name)
    others = [m for m in mods if m is not target and m.version_id]
    known = modrinth.releases([m.version_id for m in others if m.version_id])
    needed_by = [
        m.name for m in others
        if m.version_id in known and any(p == target.project_id for p, _ in known[m.version_id].required)
    ]
    if needed_by:
        raise StillNeeded(target.name, needed_by)
    version = known.get(target.version_id or "") or (
        modrinth.releases([target.version_id]).get(target.version_id) if target.version_id else None
    )
    packwiz.remove(target.slug)
    packwiz.refresh()
    return {"project": target.slug, "name": target.name,
            "version": version.version_number if version else target.filename}
