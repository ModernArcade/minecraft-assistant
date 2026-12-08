"""A driver program for tests: speaks protocol 1, keeping its "remote" server as files in a folder.

Its machine settings name the folder (``root``). Starting the server writes a world if there is none and
a ready log with Fabric's mod list (from ``mods`` in the machine settings); snapshots are copies of the
world folder. ``skip`` in the machine settings leaves steps out of describe; ``flaws`` makes it break
the protocol's rules on purpose, so driver test can be shown to catch each: ``snapshot_twice``,
``restore_unconfirmed``, ``path_escape``, ``leaks_secret``.
"""

from __future__ import annotations

import base64
import json
import shutil
import sys
from pathlib import Path

STEPS = ["describe", "placement", "status", "stop", "start", "console", "logs", "read_package",
         "deploy_package", "snapshot", "restore", "read_world_file"]


def main() -> None:
    step = sys.argv[1]
    request = json.load(sys.stdin)
    settings = request["machine_settings"]
    root = Path(settings["root"])
    world = root / "world"
    calls = root / "calls.jsonl"
    root.mkdir(parents=True, exist_ok=True)
    with calls.open("a") as log:
        log.write(json.dumps({"step": step, "operation": request["operation"], "confirmed": request["confirmed"]}) + "\n")

    def answer(**result: object) -> None:
        json.dump({"ok": True, **result}, sys.stdout)

    offered = [s for s in STEPS if s not in settings.get("skip", [])]
    flaws = settings.get("flaws", [])
    if step not in offered:
        json.dump({"ok": False, "error": {"kind": "not_supported", "message": f"no {step}"}}, sys.stdout)
    elif step == "describe":
        answer(protocol=1, name="fake", version="1.0", steps=[{"step": s} for s in offered])
    elif step == "placement":
        answer(compose_project_name=f"mc-{request['server']}", world_path="/srv/fake/world",
               **({"note": "password: hunter2hunter2"} if "leaks_secret" in flaws else {}))
    elif step == "status":
        answer(running=(root / "running").exists())
    elif step == "stop":
        (root / "running").unlink(missing_ok=True)
        answer()
    elif step == "start":
        (root / "running").touch()
        if not (world / "level.dat").exists():
            sys.path.insert(0, settings["tests"])
            from worldgen import make_java_world

            make_java_world(world, name="New World", seed=99)
        answer()
    elif step == "console":
        print(f"console: {request['command']}", file=sys.stderr)
        answer(reply="There are 0 of a max of 20 players online: " if request["command"] == "list" else "")
    elif step == "logs":
        mods = "".join(f"\t- {mod} 1.0\n" for mod in settings.get("mods", []))
        files = "".join(
            f'[main/INFO] [net.neoforged.fml.loading.moddiscovery.ModDiscoverer/SCAN]: Found mod file "{name}" '
            "[locator: {mods folder locator at /data/mods}, reader: mod manifest]\n" for name in settings.get("neoforge_files", []))
        answer(log=f"{files}[main/INFO]: Loading {len(settings.get('mods', []))} mods:\n{mods}"
                   '[Server thread/INFO]: Done (1.0s)! For help, type "help"\n')
    elif step == "read_package":
        compose = root / "compose.yaml"
        answer(compose=compose.read_text() if compose.exists() else None)
    elif step == "deploy_package":
        (root / "compose.yaml").write_text(request["compose"])
        if "config" in request:
            shutil.rmtree(root / "config", ignore_errors=True)
            shutil.copytree(request["config"], root / "config")
        answer()
    elif step == "snapshot":
        name = request["operation"] + (f"-{len(list((root / 'snapshots').glob('*')))}" if "snapshot_twice" in flaws and (root / "snapshots").exists() else "")
        target = root / "snapshots" / name
        if not target.exists():
            shutil.copytree(world, target)
        answer(snapshot=name)
    elif step == "restore":
        if not request["confirmed"] and "restore_unconfirmed" not in flaws:
            json.dump({"ok": False, "error": {"kind": "refused", "message": "not confirmed"}}, sys.stdout)
            return
        shutil.rmtree(world)
        shutil.copytree(root / "snapshots" / request["snapshot"], world)
        answer()
    elif step == "read_world_file":
        if ".." in Path(request["path"]).parts and "path_escape" not in flaws:
            json.dump({"ok": False, "error": {"kind": "refused", "message": "outside the world"}}, sys.stdout)
            return
        path = world / request["path"]
        answer(content=base64.b64encode(path.read_bytes()).decode() if path.is_file() else None)


if __name__ == "__main__":
    main()
