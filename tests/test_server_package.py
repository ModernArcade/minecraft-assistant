from __future__ import annotations

import json
from pathlib import Path

import pytest
from ruamel.yaml import YAML

from minecraft_assistant.server import package, revisions
from minecraft_assistant.server.blueprint import Blueprint

BASE = {
    "schema_version": 1, "id": "family-survival",
    "minecraft": {"edition": "java", "version": "1.21.1"},
    "world": "family-survival",
    "expects": {"memory": "3G", "ports": [{"port": 25565, "protocol": "tcp"}]},
}
WORLD = package.Placement("minecraft-family-survival", Path("/Users/you/minecraft-storage/family-survival"))


def blueprint(**changes: object) -> Blueprint:
    data = json.loads(json.dumps(BASE))
    data.update(changes)
    return Blueprint.model_validate(data)


def modded(folder: Path) -> Blueprint:
    mods = folder / "pack" / "mods"
    mods.mkdir(parents=True)
    (folder / "pack" / "pack.toml").write_text("")
    entries = {
        "fabric-api": ('side = "both"', '[update.modrinth]\nmod-id = "FA"\nversion = "fa2"'),
        "sodium": ('side = "client"', '[update.modrinth]\nmod-id = "SO"\nversion = "so1"'),
        "chunky": ('side = "server"', '[update.modrinth]\nmod-id = "CH"\nversion = "ch1"'),
        "our-mod": ('side = "both"', ""),
    }
    for slug, (side, update) in entries.items():
        (mods / f"{slug}.pw.toml").write_text(
            f'name = "{slug}"\nfilename = "{slug}.jar"\n{side}\n\n[download]\nurl = "https://example.com/{slug}.jar"\n\n[update]\n{update}\n'
        )
    (folder / "pack" / "resourcepacks").mkdir()
    (folder / "pack" / "resourcepacks" / "faithful.pw.toml").write_text(
        'name = "Faithful"\nfilename = "f.zip"\nside = "both"\n\n[download]\nurl = "https://example.com/f.zip"\n\n'
        '[update]\n[update.modrinth]\nmod-id = "FF"\nversion = "ff1"\n'
    )
    return blueprint(minecraft={"edition": "java", "version": "1.21.1", "mod_loader": {"type": "fabric", "version": "0.16.14"}}, pack="pack/")


def load(text: str) -> dict:  # type: ignore[type-arg]
    return YAML(typ="safe").load(text)


def test_a_vanilla_package(tmp_path: Path) -> None:
    text = package.render(
        blueprint(settings={"difficulty": "normal", "pvp": False}, recommends={"memory": "4G"}),
        tmp_path, "20261207T120000Z", WORLD,
    )
    service = load(text)["services"]["minecraft"]
    assert load(text)["name"] == "minecraft-family-survival"
    assert service["image"] == "itzg/minecraft-server:2026.11.1-java21"
    assert service["environment"] == {
        "EULA": "TRUE", "TYPE": "VANILLA", "VERSION": "1.21.1",
        "CUSTOM_SERVER_PROPERTIES": "difficulty=normal\npvp=false", "MEMORY": "4G",
    }
    assert service["volumes"] == ["./config:/config:ro", "./data:/data", f"{WORLD.world_path}:/data/world"]
    assert service["ports"] == ["25565:25565"]
    assert service["x-minecraft-assistant"] == {
        "server": "family-survival", "revision": "20261207T120000Z",
        "expects": {"memory": "3G", "persistent": ["/data"]}, "recommends": {"memory": "4G"},
    }
    assert 'VERSION: "1.21.1"' in text and '- "25565:25565"' in text


def test_a_modded_package_lists_server_mods_only(tmp_path: Path) -> None:
    env = load(package.render(modded(tmp_path), tmp_path, "r", WORLD))["services"]["minecraft"]["environment"]
    assert env["TYPE"] == "FABRIC" and env["FABRIC_LOADER_VERSION"] == "0.16.14"
    assert env["MODRINTH_PROJECTS"] == "CH:ch1\nFA:fa2"
    assert env["MODS"] == "https://example.com/our-mod.jar"
    assert env["MODRINTH_DOWNLOAD_DEPENDENCIES"] == "none" and env["REMOVE_OLD_MODS"] == "TRUE"


def test_an_update_changes_only_the_lane(tmp_path: Path) -> None:
    text = package.render(blueprint(settings={"difficulty": "normal"}), tmp_path, "r1", WORLD)
    edited = (
        text.replace("    restart: unless-stopped\n", "    restart: always  # chosen by the infrastructure\n")
        .replace("      MEMORY: 3G\n", "      MEMORY: 6G\n      TZ: Europe/London\n")
    )
    updated = package.update(edited, blueprint(settings={"view-distance": 12}), tmp_path, "r2")
    assert "restart: always  # chosen by the infrastructure" in updated
    env = load(updated)["services"]["minecraft"]["environment"]
    assert env["MEMORY"] == "6G" and env["TZ"] == "Europe/London"
    assert env["CUSTOM_SERVER_PROPERTIES"] == "view-distance=12"
    assert load(updated)["services"]["minecraft"]["x-minecraft-assistant"]["revision"] == "r2"


def test_a_lane_key_no_longer_wanted_is_removed(tmp_path: Path) -> None:
    text = package.render(blueprint(settings={"difficulty": "normal"}), tmp_path, "r1", WORLD)
    env = load(package.update(text, blueprint(), tmp_path, "r2"))["services"]["minecraft"]["environment"]
    assert "CUSTOM_SERVER_PROPERTIES" not in env


def test_the_image_changes_only_when_java_must(tmp_path: Path) -> None:
    text = package.render(blueprint(), tmp_path, "r1", WORLD).replace(
        "itzg/minecraft-server:2026.11.1-java21", "itzg/minecraft-server:2026.10.2-java21"
    )
    same_java = package.update(text, blueprint(minecraft={"edition": "java", "version": "1.21.4"}), tmp_path, "r2")
    assert load(same_java)["services"]["minecraft"]["image"] == "itzg/minecraft-server:2026.10.2-java21"
    new_java = package.update(text, blueprint(minecraft={"edition": "java", "version": "26.1"}), tmp_path, "r2")
    assert load(new_java)["services"]["minecraft"]["image"] == "itzg/minecraft-server:2026.11.1-java25"


def test_our_service_is_found_whatever_it_is_called(tmp_path: Path) -> None:
    text = package.render(blueprint(), tmp_path, "r1", WORLD).replace("  minecraft:\n", "  survival:\n", 1)
    text = text.replace("services:\n", "services:\n  proxy:\n    image: nginx\n", 1)
    assert package.lane(text)["revision"] == "r1"
    with pytest.raises(package.NotOurPackage):
        package.lane("services:\n  proxy:\n    image: nginx\n")


def test_a_revision_freezes_what_it_was_made_of(tmp_path: Path) -> None:
    bp = modded(tmp_path)
    (tmp_path / "blueprint.yaml").write_text("schema_version: 1\n")
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "mod.toml").write_text("x = 1\n")
    rev = revisions.Revision(
        "family-survival", "First deploy", "0.3.0", "localhost",
        {"image": "itzg/minecraft-server:2026.11.1-java21", "image_digest": "sha256:abc"},
        snapshot_skipped="new_world",
    )
    target = revisions.write_revision(tmp_path, bp, "20261207T120000Z", rev)
    assert (target / "contents" / "blueprint.yaml").is_file()
    assert (target / "contents" / "pack" / "mods" / "chunky.pw.toml").is_file()
    assert (target / "contents" / "config" / "mod.toml").read_text() == "x = 1\n"
    assert list(revisions.read_revision(tmp_path, "20261207T120000Z")) == [
        "schema_version", "server", "description", "assistant_version", "driver", "snapshot_skipped", "lock",
    ]


def test_the_history_tracks_current_and_interrupted_revisions(tmp_path: Path) -> None:
    revisions.append(tmp_path, "deploying", "r1", description="First deploy")
    revisions.append(tmp_path, "step", "r1", step="start")
    revisions.append(tmp_path, "deployed", "r1")
    revisions.append(tmp_path, "deploying", "r2", description="Add Chunky")
    revisions.append(tmp_path, "step", "r2", step="stop")
    history = revisions.read(tmp_path)
    assert history.current() == "r1"
    assert history.interrupted() == ("r2", "stop")
    assert history.warnings == []


def test_unknown_events_and_an_unfinished_line_are_skipped(tmp_path: Path) -> None:
    revisions.append(tmp_path, "deployed", "r1")
    with (tmp_path / revisions.HISTORY).open("a") as handle:
        handle.write('{"at":"2026-12-08T00:00:00Z","event":"moved","revision":"r1"}\n')
        handle.write('{"at":"2026-12-08T00:00:01Z","event":"depl')
    history = revisions.read(tmp_path)
    assert [e["event"] for e in history.events] == ["deployed"]
    assert history.warnings == [
        "history.jsonl line 2: skipped an event this version doesn't know (moved)",
        "history.jsonl line 3: skipped an unfinished last line",
    ]


def test_pruning_keeps_the_newest_and_the_current(tmp_path: Path) -> None:
    for n in range(12):
        (tmp_path / "revisions" / f"2026120{n:02d}").mkdir(parents=True)
    removed = revisions.prune(tmp_path, keep_current="202612000", kept=10)
    assert removed == ["202612001"]
    assert sorted(p.name for p in (tmp_path / "revisions").iterdir())[0] == "202612000"


def test_history_files_are_union_merged(tmp_path: Path) -> None:
    (tmp_path / ".gitattributes").write_text("*.schem binary")
    assert revisions.ensure_union_merge(tmp_path) is True
    assert revisions.ensure_union_merge(tmp_path) is False
    assert (tmp_path / ".gitattributes").read_text() == "*.schem binary\nservers/*/history.jsonl merge=union\n"


def test_revision_ids_stay_unique_within_a_second(tmp_path: Path) -> None:
    from datetime import UTC, datetime

    moment = datetime(2026, 12, 7, 12, 0, 0, tzinfo=UTC)
    (tmp_path / "revisions" / "20261207T120000Z").mkdir(parents=True)
    revisions.append(tmp_path, "deploying", "20261207T120001Z")
    assert revisions.unique_revision_id(tmp_path, moment) == "20261207T120002Z"


@pytest.mark.parametrize(
    ("image", "java"),
    [("itzg/minecraft-server:2026.11.1-java21", 21), ("itzg/minecraft-server:java21", 21),
     ("itzg/minecraft-server:java25-graalvm", 25), ("itzg/minecraft-server:latest", None), ("itzg/minecraft-server", None)],
)
def test_the_java_an_image_tag_names(image: str, java: int | None) -> None:
    assert package.image_java(image) == java


def test_an_image_tagged_just_by_java_is_kept(tmp_path: Path) -> None:
    text = package.render(blueprint(), tmp_path, "r1", WORLD).replace(
        "itzg/minecraft-server:2026.11.1-java21", "itzg/minecraft-server:java21")
    updated = package.update(text, blueprint(minecraft={"edition": "java", "version": "1.21.4"}), tmp_path, "r2")
    assert load(updated)["services"]["minecraft"]["image"] == "itzg/minecraft-server:java21"


def test_an_update_keeps_the_infrastructures_quoting(tmp_path: Path) -> None:
    text = package.render(blueprint(), tmp_path, "r1", WORLD).replace(
        "      MEMORY: 3G\n", "      MEMORY: \"3G\"\n      TZ: 'Europe/London'\n      SERVER_PORT: \"25580\"\n")
    updated = package.update(text, blueprint(settings={"view-distance": 12}), tmp_path, "r2")
    assert 'MEMORY: "3G"' in updated and "TZ: 'Europe/London'" in updated and 'SERVER_PORT: "25580"' in updated
    assert '- "25565:25565"' in updated, "ports stay quoted"
