"""Check a pack's mod jars against each other, from the jars' own metadata.

A server that starts cleanly proves nothing about mods only players run, so
this reads what every jar declares (``fabric.mod.json``, or NeoForge's
``META-INF/neoforge.mods.toml``), including jars nested inside jars, and checks
it across the whole pack, once for the players' side and once for the
server's. A missing or wrong-version dependency, or a declared break or
incompatibility, is an error; Fabric's ``conflicts`` and NeoForge's
``discouraged`` are warnings. Only this metadata is read (ADR-0017).

Version ranges follow each loader's own syntax: Fabric's predicates
(``>=1.2 <2``, ``~1.21``, ``^0.15``, ``1.21.x``, ``*``, any of a list) and
Maven ranges for NeoForge (``[1.0,2.0)``). Versions that aren't numeric, such
as ``mc1.21.1-0.15.4-fabric``, can only be compared for equality; a range on
one is assumed to hold rather than guessed.
"""

from __future__ import annotations

import io
import json
import re
import tomllib
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

BUILT_IN = ("minecraft", "java", "fabricloader", "neoforge")


@dataclass
class Mod:
    """One mod a jar provides, with what it declares about others."""

    id: str
    version: str
    name: str
    jar: str
    environment: str = "*"  # "*", "client" or "server"
    provides: list[str] = field(default_factory=list)
    depends: dict[str, list[str]] = field(default_factory=dict)  # id: alternatives (any one will do)
    breaks: dict[str, list[str]] = field(default_factory=dict)
    conflicts: dict[str, list[str]] = field(default_factory=dict)
    loader: str = "fabric"


@dataclass(frozen=True)
class Problem:
    level: str  # "error" or "warning"
    text: str


# Versions ---------------------------------------------------------------

_SEMVER = re.compile(r"^(\d+(?:\.(?:\d+|[xX*]))*)(?:-([0-9A-Za-z.-]*))?(?:\+.*)?$")


def _key(version: str) -> tuple[Any, ...] | None:
    """A sort key for a numeric version, or None when it isn't one."""
    match = _SEMVER.match(version.strip())
    if not match or any(part in "xX*" for part in match.group(1).split(".")):
        return None
    core = tuple(int(part) for part in match.group(1).split("."))
    pre = match.group(2)
    if pre is None:
        return (core, 1, ())
    parts = tuple((0, int(p), "") if p.isdigit() else (1, 0, p) for p in pre.split(".") if p)
    return (core, 0, parts)


def _compare(a: str, b: str) -> int | None:
    ka, kb = _key(a), _key(b)
    if ka is None or kb is None:
        return None if a != b else 0
    width = max(len(ka[0]), len(kb[0]))
    ka = (ka[0] + (0,) * (width - len(ka[0])),) + ka[1:]
    kb = (kb[0] + (0,) * (width - len(kb[0])),) + kb[1:]
    return (ka > kb) - (ka < kb)


def _fabric_single(version: str, predicate: str) -> bool:
    predicate = predicate.strip()
    if predicate in ("", "*"):
        return True
    operator = next((op for op in (">=", "<=", ">", "<", "=", "~", "^") if predicate.startswith(op)), "")
    target = predicate[len(operator):].strip()
    if re.search(r"\.[xX*](\.|$)", target):  # 1.21.x: the same leading parts
        fixed = re.split(r"\.[xX*]", target)[0].split(".")
        have = re.split(r"[-+]", version)[0].split(".")
        return _key(version) is not None and have[: len(fixed)] == fixed
    order = _compare(version, target)
    if order is None:
        return operator in ("", "=") and version == target or operator not in ("", "=")
    if operator in ("", "="):
        return order == 0
    if operator == ">=":
        return order >= 0
    if operator == "<=":
        return order <= 0
    if operator == ">":
        return order > 0
    if operator == "<":
        return order < 0
    base = (_key(target) or ((),))[0]
    have = (_key(version) or ((),))[0]
    same = 2 if operator == "~" else 1
    return order >= 0 and have[:same] == base[:same]


def fabric_matches(version: str, alternatives: list[str]) -> bool:
    """Whether a version meets any of Fabric's predicates; spaces join conditions that must all hold."""
    return any(all(_fabric_single(version, part) for part in alt.split()) or not alt.split() for alt in alternatives)


def maven_matches(version: str, spec: str) -> bool:
    """Maven version ranges as NeoForge uses them; a bare version is only a recommendation, so anything matches."""
    spec = spec.strip()
    if not spec or spec == "*" or not spec[0] in "[(":
        return True
    for low_mark, low, high, high_mark in re.findall(r"([\[(])\s*([^,\])]*?)\s*(?:,\s*([^\])]*?)\s*)?([\])])", spec):
        if "," not in spec and low and not high:  # [1.0] means exactly 1.0
            if _compare(version, low) == 0:
                return True
            continue
        ok = True
        if low:
            order = _compare(version, low)
            ok = order is None or (order > 0 or (order == 0 and low_mark == "["))
        if ok and high:
            order = _compare(version, high)
            ok = order is None or (order < 0 or (order == 0 and high_mark == "]"))
        if ok:
            return True
    return False


# Reading jars -----------------------------------------------------------


def _as_list(value: Any) -> list[str]:
    return [str(v) for v in value] if isinstance(value, list) else [str(value)]


def _fabric(data: dict[str, Any], jar: str) -> Mod:
    return Mod(
        id=str(data["id"]), version=str(data.get("version", "")), name=str(data.get("name", data["id"])), jar=jar,
        environment=str(data.get("environment", "*")), provides=[str(p) for p in data.get("provides", [])],
        depends={k: _as_list(v) for k, v in (data.get("depends") or {}).items()},
        breaks={k: _as_list(v) for k, v in (data.get("breaks") or {}).items()},
        conflicts={k: _as_list(v) for k, v in (data.get("conflicts") or {}).items()},
    )


def _neoforge(data: dict[str, Any], jar: str, manifest_version: str | None) -> list[Mod]:
    found = []
    for entry in data.get("mods", []):
        mod_id = str(entry["modId"])
        version = str(entry.get("version", ""))
        if "${" in version:
            version = manifest_version or ""
        mod = Mod(mod_id, version, str(entry.get("displayName", mod_id)), jar, loader="neoforge")
        for dep in data.get("dependencies", {}).get(mod_id, []):
            other = str(dep.get("modId", ""))
            kind = str(dep.get("type", "required" if dep.get("mandatory", False) else "optional")).lower()
            side = str(dep.get("side", "BOTH")).lower()
            rng = [str(dep.get("versionRange", "*"))]
            target = {"required": mod.depends, "incompatible": mod.breaks, "discouraged": mod.conflicts}.get(kind)
            if target is not None and other:
                target[other if side == "both" else f"{other}@{side}"] = rng
        found.append(mod)
    return found


def read_jar(data: bytes, name: str) -> list[Mod]:
    """Every mod in one jar, nested jars included."""
    found: list[Mod] = []
    with zipfile.ZipFile(io.BytesIO(data)) as jar:
        names = set(jar.namelist())
        if "fabric.mod.json" in names:
            meta = json.loads(jar.read("fabric.mod.json").decode("utf-8", errors="replace"), strict=False)
            found.append(_fabric(meta, name))
            for nested in meta.get("jars", []):
                path = nested.get("file", "")
                if path in names:
                    found += read_jar(jar.read(path), name)
        for toml in ("META-INF/neoforge.mods.toml", "META-INF/mods.toml"):
            if toml in names:
                manifest = jar.read("META-INF/MANIFEST.MF").decode("utf-8", "replace") if "META-INF/MANIFEST.MF" in names else ""
                implementation = re.search(r"^Implementation-Version:\s*(\S+)", manifest, re.M)
                found += _neoforge(tomllib.loads(jar.read(toml).decode("utf-8", "replace")), name,
                                   implementation.group(1) if implementation else None)
                for nested in (n for n in names if n.startswith("META-INF/jarjar/") and n.endswith(".jar")):
                    found += read_jar(jar.read(nested), name)
                break
    return found


# Checking ---------------------------------------------------------------


def _matches(mod: Mod, version: str, alternatives: list[str]) -> bool:
    if mod.loader == "neoforge":
        return any(maven_matches(version, a) for a in alternatives)
    return fabric_matches(version, alternatives)


def scan(mods: list[Mod], built_in: dict[str, str], side: str) -> list[Problem]:
    """Problems among mods loaded together on one side ("client" or "server")."""
    loaded = [m for m in mods if m.environment in ("*", side)]
    versions: dict[str, tuple[str, str]] = {k: (v, k) for k, v in built_in.items()}
    for mod in loaded:
        versions.setdefault(mod.id, (mod.version, mod.name))
        for alias in mod.provides:
            versions.setdefault(alias, (mod.version, mod.name))
    problems: list[Problem] = []
    seen: set[str] = set()
    for mod in loaded:
        if mod.id in seen:
            continue
        seen.add(mod.id)
        for raw, alternatives in mod.depends.items():
            other, _, only = raw.partition("@")
            if only and only != side:
                continue
            if other not in versions:
                problems.append(Problem("error", f"{mod.name} {mod.version} needs {other} {' or '.join(alternatives)}; the pack doesn't have it"))
            elif not _matches(mod, versions[other][0], alternatives):
                have, name = versions[other]
                problems.append(Problem("error", f"{mod.name} {mod.version} needs {name} {' or '.join(alternatives)}; the pack has {have}"))
        for level, table, verb in (("error", mod.breaks, "breaks with"), ("warning", mod.conflicts, "may not work with")):
            for raw, alternatives in table.items():
                other, _, only = raw.partition("@")
                if only and only != side:
                    continue
                if other in versions and other != mod.id and _matches(mod, versions[other][0], alternatives):
                    have, name = versions[other]
                    problems.append(Problem(level, f"{mod.name} {mod.version} {verb} {name} {have}"))
    return problems


def jar_path(cache: Path, sha: str) -> Path:
    return cache / "jars" / f"{sha}.jar"
