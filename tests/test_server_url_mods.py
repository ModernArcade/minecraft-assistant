"""server add-mod --url: mods from a direct download link, checked and pinned by their hash."""

from __future__ import annotations

import hashlib
import io
import json
import zipfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from minecraft_assistant import modrinth
from minecraft_assistant.cli import run
from minecraft_assistant.cli.output import EXIT_CANNOT_RUN, EXIT_OK
from minecraft_assistant.server import create as create_module
from minecraft_assistant.server import mods
from minecraft_assistant.server.create import create
from minecraft_assistant.server.pack import installed
from test_server_mods import VERSIONS, FakePackwiz, fake_get

URL = "https://example.com/files/custom-tweaks-1.0.jar"


def fabric_jar(mod_id: str = "customtweaks", environment: str = "*", depends: dict[str, str] | None = None) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as jar:
        jar.writestr("fabric.mod.json", json.dumps({
            "id": mod_id, "version": "1.0", "name": "Custom Tweaks", "environment": environment,
            "depends": {"fabricloader": ">=0.16", "minecraft": "1.21.1", **(depends or {})},
        }))
    return out.getvalue()


def neoforge_jar() -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as jar:
        jar.writestr("META-INF/neoforge.mods.toml", '[[mods]]\nmodId = "examplelib"\nversion = "2.0.1"\ndisplayName = "Example Lib"\n')
    return out.getvalue()


class UrlPackwiz(FakePackwiz):
    def add_url(self, slug: str, name: str, url: str) -> None:
        (self.pack / "mods").mkdir(exist_ok=True)
        (self.pack / "mods" / f"{slug}.pw.toml").write_text(
            f'name = "{name}"\nfilename = "{slug}.jar"\nside = "both"\n\n'
            f'[download]\nurl = "{url}"\nhash-format = "sha256"\nhash = "abc"\n', encoding="utf-8")
        FakePackwiz.calls.append(("url", slug, url))


served: dict[str, bytes] = {}
on_modrinth: dict[str, dict[str, Any]] = {}


@pytest.fixture(autouse=True)
def offline(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(modrinth, "get", fake_get)
    monkeypatch.setattr(modrinth, "post", lambda path, body: {h: on_modrinth[h] for h in body["hashes"] if h in on_modrinth})
    monkeypatch.setattr(mods, "download", lambda url: served[url])  # the network edge
    monkeypatch.setattr(create_module, "Packwiz", UrlPackwiz)
    monkeypatch.setattr("minecraft_assistant.cli.server.Packwiz", UrlPackwiz)
    FakePackwiz.calls = []
    served.clear()
    on_modrinth.clear()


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


def add(capsys: pytest.CaptureFixture[str], repo: Path, *extra: str) -> tuple[int, str, str]:
    return invoke(capsys, "server", "add-mod", "family-survival", "custom-tweaks", "--url", URL, "--worlds", str(repo), *extra)


def test_a_mod_from_a_link_is_pinned(capsys: pytest.CaptureFixture[str], repo: Path) -> None:
    served[URL] = fabric_jar(environment="server", depends={"fabric-api": "*", "some-lib": ">=2"})
    code, out, err = add(capsys, repo)
    assert (code, out) == (EXIT_OK, "")
    assert err.splitlines() == [
        "Mods added",
        "  added Custom Tweaks 1.0 (server, from its URL)",
        "  It says it requires: fabric-api, some-lib. Make sure they're in the pack; a test run checks.",
        "  Added from its link: nothing can update it, so replacing it means remove-mod, then add-mod --url.",
        "  The server changes when it's deployed.",
    ]
    pack = repo / "servers" / "family-survival" / "pack"
    entry = next(m for m in installed(pack) if m.slug == "custom-tweaks")
    assert (entry.url, entry.side) == (URL, "server"), "the side the jar declares"
    assert ("url", "custom-tweaks", URL) in FakePackwiz.calls and ("refresh",) in FakePackwiz.calls


def test_requirements_already_in_the_pack_go_unmentioned(capsys: pytest.CaptureFixture[str], repo: Path) -> None:
    served[URL] = fabric_jar(depends={"fabric-api": "*", "some_lib": "*"})
    pack = repo / "servers" / "family-survival" / "pack"
    (pack / "mods").mkdir()
    (pack / "mods" / "fabric-api.pw.toml").write_text('name = "Fabric API"\nfilename = "fa.jar"\nside = "both"\n')
    code, out, err = add(capsys, repo)
    assert "  It says it requires: some_lib. Make sure they're in the pack; a test run checks." in err.splitlines()


def test_json_is_add_mods_shape(capsys: pytest.CaptureFixture[str], repo: Path) -> None:
    served[URL] = fabric_jar()
    code, out, err = add(capsys, repo, "--side", "both", "--json")
    assert (code, err) == (EXIT_OK, "")
    assert json.loads(out) == {"server": "family-survival", "upgradable": [], "mods": [{
        "key": "custom-tweaks", "name": "Custom Tweaks", "action": "add", "from": None, "to": "1.0",
        "side": "both", "reason": "from its URL",
    }]}
    assert list(json.loads(out)) == ["server", "mods", "upgradable"]


def test_a_file_that_is_on_modrinth_comes_from_modrinth(capsys: pytest.CaptureFixture[str], repo: Path) -> None:
    served[URL] = b"the fabric api jar"
    on_modrinth[hashlib.sha1(served[URL]).hexdigest()] = next(v for v in VERSIONS["FA"] if v["id"] == "fa1")
    code, out, err = add(capsys, repo, "--json")
    assert code == EXIT_OK
    assert json.loads(out)["mods"] == [{
        "key": "fabric-api", "name": "Fabric API", "action": "add", "from": None, "to": "0.116.0",
        "side": "both", "reason": "from its URL, found on Modrinth",
    }]
    assert not any(c[0] == "url" for c in FakePackwiz.calls), "pinned to the exact Modrinth release, not the link"


@pytest.mark.parametrize(("setup", "lines"), [
    (lambda: served.update({URL: b"not a zip"}), ["That isn't a mod", f"  {URL} has no Fabric or NeoForge mod metadata"]),
    (lambda: served.update({URL: neoforge_jar()}), ["That mod is for another loader", "  Example Lib is a neoforge mod; this server runs fabric"]),
])
def test_refusals(capsys: pytest.CaptureFixture[str], repo: Path, setup: Callable[[], None], lines: list[str]) -> None:
    setup()
    code, out, err = add(capsys, repo)
    assert (code, out, err.splitlines()) == (EXIT_CANNOT_RUN, "", lines)
    assert not any(c[0] == "url" for c in FakePackwiz.calls)


def test_a_modrinth_link_is_refused(capsys: pytest.CaptureFixture[str], repo: Path) -> None:
    link = "https://cdn.modrinth.com/data/AANobbMI/versions/x/sodium.jar"
    code, out, err = invoke(capsys, "server", "add-mod", "family-survival", "sodium", "--url", link, "--worlds", str(repo))
    assert (code, out) == (EXIT_CANNOT_RUN, "")
    assert err.splitlines() == [
        "That's a Modrinth link", f"  {link}",
        "Add Modrinth mods from Modrinth, with their dependencies and updates:",
        "  minecraft-assistant server add-mod family-survival <mod>",
    ]


def test_a_name_already_in_the_pack_is_refused(capsys: pytest.CaptureFixture[str], repo: Path) -> None:
    served[URL] = fabric_jar()
    assert add(capsys, repo)[0] == EXIT_OK
    code, out, err = add(capsys, repo)
    assert (code, err.splitlines()) == (EXIT_CANNOT_RUN, [
        "That name is already in the pack", "  custom-tweaks", "Choose another name, or remove that mod first.",
    ])


def test_url_and_version_together_are_refused(capsys: pytest.CaptureFixture[str], repo: Path) -> None:
    code, out, err = add(capsys, repo, "--version", "1.0")
    assert (code, err.splitlines()) == (EXIT_CANNOT_RUN, ["--url and --version can't be used together", "  the link names the file"])
