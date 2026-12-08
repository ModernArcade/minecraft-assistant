"""The jar scan: version rules for each loader, and checking a pack's mods against each other."""

from __future__ import annotations

import io
import json
import zipfile

import pytest

from minecraft_assistant.server import jarscan
from minecraft_assistant.server.jarscan import Mod, Problem


@pytest.mark.parametrize(
    ("version", "predicates", "expected"),
    [
        ("0.16.14", [">=0.15.11"], True),
        ("0.15.0", [">=0.15.11"], False),
        ("1.21.1", [">=1.21- <1.21.2-"], True),
        ("1.21.2", [">=1.21- <1.21.2-"], False),
        ("1.21-rc.1", [">=1.21-"], True),
        ("1.21-rc.1", [">=1.21"], False),
        ("1.21.1", ["1.21", "1.21.1"], True),
        ("1.21.4", ["1.21", "1.21.1"], False),
        ("1.21.4", ["~1.21.1"], True),
        ("1.22.0", ["~1.21.1"], False),
        ("0.15.9", ["^0.15.2"], True),
        ("1.0.0", ["^0.15.2"], False),
        ("1.21.4", ["1.21.x"], True),
        ("1.22", ["1.21.x"], False),
        ("anything", ["*"], True),
        ("0.116.19+1.21.1", [">=0.116"], True),
        ("mc1.21.1-0.15.4-fabric", ["mc1.21.1-0.15.4-fabric"], True),
        ("mc1.21.1-0.15.4-fabric", ["mc1.21.1-0.15.3-fabric"], False),
        ("mc1.21.1-0.15.4-fabric", [">=0.15"], True),  # not comparable: assumed to hold, never guessed
    ],
)
def test_fabric_predicates(version: str, predicates: list[str], expected: bool) -> None:
    assert jarscan.fabric_matches(version, predicates) is expected


@pytest.mark.parametrize(
    ("version", "spec", "expected"),
    [
        ("21.1.77", "[21.1.0,)", True),
        ("21.0.9", "[21.1.0,)", False),
        ("1.21.1", "[1.21.1,1.21.2)", True),
        ("1.21.2", "[1.21.1,1.21.2)", False),
        ("2.0", "(,2.0]", True),
        ("2.0", "(,2.0)", False),
        ("1.5", "[1.0,1.2),[1.4,)", True),
        ("1.3", "[1.0,1.2),[1.4,)", False),
        ("1.0", "[1.0]", True),
        ("1.1", "[1.0]", False),
        ("9.9", "1.0", True),
    ],
)
def test_maven_ranges(version: str, spec: str, expected: bool) -> None:
    assert jarscan.maven_matches(version, spec) is expected


def fabric_jar(meta: dict[str, object], nested: dict[str, bytes] | None = None) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as jar:
        jar.writestr("fabric.mod.json", json.dumps(meta))
        for path, data in (nested or {}).items():
            jar.writestr(path, data)
    return out.getvalue()


def test_reading_a_jar_includes_nested_jars() -> None:
    inner = fabric_jar({"id": "fabric-api-base", "version": "0.4.42"})
    outer = fabric_jar(
        {"id": "fabric-api", "version": "0.116.19", "name": "Fabric API", "provides": ["fabric"],
         "depends": {"minecraft": ">=1.21- <1.21.2-"}, "jars": [{"file": "META-INF/jars/base.jar"}]},
        {"META-INF/jars/base.jar": inner},
    )
    mods = jarscan.read_jar(outer, "fabric-api.jar")
    assert [(m.id, m.jar) for m in mods] == [("fabric-api", "fabric-api.jar"), ("fabric-api-base", "fabric-api.jar")]
    assert mods[0].provides == ["fabric"] and mods[0].depends == {"minecraft": [">=1.21- <1.21.2-"]}


def test_reading_a_neoforge_jar() -> None:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as jar:
        jar.writestr("META-INF/MANIFEST.MF", "Manifest-Version: 1.0\nImplementation-Version: 6.0.4\n")
        jar.writestr("META-INF/neoforge.mods.toml", (
            'modLoader = "javafml"\n[[mods]]\nmodId = "create"\nversion = "${file.jarVersion}"\ndisplayName = "Create"\n'
            '[[dependencies.create]]\nmodId = "neoforge"\ntype = "required"\nversionRange = "[21.1.0,)"\nside = "BOTH"\n'
            '[[dependencies.create]]\nmodId = "optifine"\ntype = "incompatible"\nversionRange = "*"\nside = "CLIENT"\n'
        ))
    [mod] = jarscan.read_jar(out.getvalue(), "create.jar")
    assert (mod.id, mod.version, mod.loader) == ("create", "6.0.4", "neoforge")
    assert mod.depends == {"neoforge": ["[21.1.0,)"]} and mod.breaks == {"optifine@client": ["*"]}


BUILT_IN = {"minecraft": "1.21.1", "java": "21", "fabricloader": "0.16.14"}


def test_a_clean_pack_has_no_problems() -> None:
    mods = [
        Mod("fabric-api", "0.116.19", "Fabric API", "a.jar", provides=["fabric"]),
        Mod("chunky", "1.4.23", "Chunky", "b.jar", depends={"fabric": ["*"], "minecraft": [">=1.21-rc.1"]}),
    ]
    assert jarscan.scan(mods, BUILT_IN, "server") == []


def test_problems_on_each_side() -> None:
    mods = [
        Mod("sodium", "0.8.14", "Sodium", "s.jar", environment="client"),
        Mod("sodium-extra", "0.9.5", "Sodium Extra", "e.jar", environment="client", depends={"sodium": [">=0.8.15"]}),
        Mod("iris", "1.8", "Iris", "i.jar", environment="client", breaks={"sodium": ["<0.9"]}),
        Mod("lithium", "0.15.4", "Lithium", "l.jar", conflicts={"chunky": ["*"]}, depends={"fabric-api": ["*"]}),
        Mod("chunky", "1.4.23", "Chunky", "c.jar"),
    ]
    assert jarscan.scan(mods, BUILT_IN, "client") == [
        Problem("error", "Sodium Extra 0.9.5 needs Sodium >=0.8.15; the pack has 0.8.14"),
        Problem("error", "Iris 1.8 breaks with Sodium 0.8.14"),
        Problem("error", "Lithium 0.15.4 needs fabric-api *; the pack doesn't have it"),
        Problem("warning", "Lithium 0.15.4 may not work with Chunky 1.4.23"),
    ]
    assert [p.text for p in jarscan.scan(mods, BUILT_IN, "server")] == [
        "Lithium 0.15.4 needs fabric-api *; the pack doesn't have it",
        "Lithium 0.15.4 may not work with Chunky 1.4.23",
    ], "client-only mods aren't loaded on the server"


def test_a_side_specific_neoforge_rule_applies_on_that_side_only() -> None:
    mods = [
        Mod("create", "6.0.4", "Create", "c.jar", loader="neoforge", breaks={"optifine@client": ["*"]}),
        Mod("optifine", "1.0", "OptiFine", "o.jar", loader="neoforge"),
    ]
    assert jarscan.scan(mods, {"minecraft": "1.21.1"}, "server") == []
    assert jarscan.scan(mods, {"minecraft": "1.21.1"}, "client") == [Problem("error", "Create 6.0.4 breaks with OptiFine 1.0")]
