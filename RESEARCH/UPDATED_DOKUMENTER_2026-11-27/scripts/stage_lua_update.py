"""Combine the gated Missions rebuild and the exact IcebindSolo replacement rebase."""

import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

RESEARCH = Path(__file__).resolve().parents[1]
EDITOR = RESEARCH.parents[1]
WORKSPACE = EDITOR.parents[2]
ARTIFACTS = RESEARCH / "artifacts"
GAME = WORKSPACE.parent / "Warframe"
TARGET = Path("OpenWF/LuaScripts")
OLD_KEY = "60841b388246bdd8"
NEW_KEY = "630aa8b8cde88296"
MODULE = "Lotus_Scripts_KuvaPath_KuvaPath.lua_B"

sys.path.insert(0, str(EDITOR / "tools/update_check"))
import uc_artifacts as artifacts
import uc_bytecode as bytecode
import uc_rebuild as rebuild
import uc_remap as remap


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def json_bytes(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def stage_update():
    generated = ARTIFACTS / "lua-rebase"
    report = read_json(generated / "UPDATE_REPORT.json")
    if not all(gate["pass"] for gate in report["gates"] if gate["blocking"]):
        raise RuntimeError("The generator's blocking gates did not all pass.")

    stage = rebuild.Staging(ARTIFACTS / "verified-install", GAME / TARGET)
    if stage.migrating or (stage.root / "manifest.json").exists():
        raise RuntimeError("Expected a fresh stage for the installed V2 layout.")

    for file in report["files"]:
        install = Path(file["install"])
        rel = install.relative_to(TARGET)
        if rel.parts[0] != "Packages" or not (GAME / install).is_file():
            raise RuntimeError(f"Unexpected generated install destination: {install}")
        data = (generated / "install" / install).read_bytes()
        if digest(data) != file["sha256"] or digest((GAME / install).read_bytes()) != file["replaces"]:
            raise RuntimeError(f"Generated or installed input changed: {install}")
        if rel.parts[1] != "IcebindSolo":
            stage.put(rel.as_posix(), data, file["why"])

    package = Path("Packages/IcebindSolo")
    suffix = " (Icebind Solo squad scaling).lua_B"
    previous = package / (OLD_KEY + suffix)
    current = package / (NEW_KEY + suffix)
    package_rel = package / "package.json"
    tools = WORKSPACE / "repos/toolchains/de-luau-toolchain"
    old_path = tools / "work/failure-clusters-2026-11-02/stock-2026.10.22.13.12" / MODULE
    new_path = WORKSPACE / "work/temp/update-check/stock-14f3d67d0e73d7ea" / MODULE
    opmap = bytecode.load_opcode_profile((tools / "src/de_opcode_profile.h").read_text())
    a, b, installed = (bytecode.Module(path.read_bytes(), opmap)
                       for path in (old_path, new_path, GAME / TARGET / previous))
    if (a.key, b.key) != (OLD_KEY, NEW_KEY):
        raise RuntimeError("Unexpected stock module identities.")
    result = artifacts.rebase_replacement(a, installed, b, remap.ModuleMap(a, b, MODULE))
    if result["action"] != "auto" or result["confidence"] != "exact" or result["new_key"] != NEW_KEY:
        raise RuntimeError(f"Icebind Solo could not be mapped exactly: {result.get('reason')}")

    description = read_json(generated / "install" / TARGET / package_rel)
    description["members"] = {
        current.name if name == previous.name else name: member
        for name, member in description["members"].items()
    }
    if current.name not in description["members"]:
        raise RuntimeError("Icebind Solo package did not declare the replacement.")
    stage.put(current.as_posix(), result.pop("bytes"), "Exact Icebind Solo bytecode rebase")
    stage.put(package_rel.as_posix(), json_bytes(description), "Use the rebased IcebindSolo member")
    stage.remove(previous.as_posix(), "Obsolete stock content key")

    state, errors = stage.layout.read_states()
    if errors:
        raise RuntimeError(f"ScriptStates could not be read: {errors}")
    switches = state.get("scripts", {})
    for key, value in switches.items():
        if key.lower().endswith("/" + previous.name.lower()):
            new_switch = key[:-len(previous.name)] + current.name.lower()
            if new_switch in switches:
                raise RuntimeError("The renamed replacement already has a separate switch.")
            stage.states(scripts={key: None, new_switch: value}, why="Preserve Icebind Solo member switch")
    if stage.finish():
        raise RuntimeError("Could not stage settings.")

    sim = stage.root / "simulated" / "LuaScripts"
    if sim.exists():
        raise RuntimeError("Expected an empty simulation destination.")
    rebuild.simulate(stage.custom, stage, sim)
    removed = stage.install_path(previous.as_posix())
    manifest = {
        "game": str(GAME),
        "client_sha256": report["exe_sha256"],
        "files": stage.files,
        "remove": [{"path": removed, "sha256": digest((stage.rollback / removed).read_bytes())}],
        "icebind_rebase": result,
    }
    (stage.root / "manifest.json").write_bytes(json_bytes(manifest))
    print(f"Staged {len(stage.files)} files and one retirement. Simulated install: {sim}")


def atomic_write(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
    try:
        temp.write_bytes(data)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def install_update():
    stage = ARTIFACTS / "verified-install"
    audit = read_json(stage / "preinstall-check/update_check_report.json")
    if Path(audit["meta"]["custom_scripts"]).resolve() != (stage / "simulated/LuaScripts").resolve():
        raise RuntimeError("Audit inputs do not match the staged simulation.")
    if any(item["status"] == "BROKEN" and item["area"] in {"scripts", "content", "hooks", "missions"}
           for item in audit["items"]):
        raise RuntimeError("The staged update failed its Lua compatibility audit.")
    manifest = read_json(stage / "manifest.json")
    game = GAME.resolve()
    if game != Path(manifest["game"]).resolve():
        raise RuntimeError("The destination is not the Dokumenter install.")
    if digest((game / "Warframe.x64.exe").read_bytes()) != manifest["client_sha256"]:
        raise RuntimeError("The installed game build changed after staging.")
    receipt = stage / "install-receipt.json"
    if receipt.exists():
        raise RuntimeError("An install receipt is already present.")

    changes = []
    for row in manifest["files"] + manifest["remove"]:
        install = "install" in row
        rel = Path(row["install"] if install else row["path"])
        package_path = rel.relative_to(TARGET)
        if not (package_path.parts[0] == "Packages" or package_path == Path("Config/ScriptStates.json")):
            raise RuntimeError(f"Out-of-scope path: {rel}")
        dst = game / rel
        if dst.resolve() != dst or not dst.is_relative_to(game):
            raise RuntimeError(f"Resolved install path differs: {dst}")
        expected_old = row["replaces"] if install else row["sha256"]
        original = dst.read_bytes() if dst.is_file() else None
        if (digest(original) if original is not None else None) != expected_old:
            raise RuntimeError(f"Installed file changed after staging: {rel}")
        if original is not None and (stage / "rollback" / rel).read_bytes() != original:
            raise RuntimeError(f"Rollback file does not match the installed copy: {rel}")
        data = (stage / "install" / rel).read_bytes() if install else None
        if data is not None and digest(data) != row["sha256"]:
            raise RuntimeError(f"Staged file changed: {rel}")
        simulated = stage / "simulated/LuaScripts" / package_path
        if simulated.exists() != install or (install and simulated.read_bytes() != data):
            raise RuntimeError(f"The install bytes differ from the audited simulation: {rel}")
        changes.append((dst, data, original))

    applied = []
    try:
        for dst, data, original in changes:
            if data is None:
                dst.unlink()
            else:
                atomic_write(dst, data)
            applied.append((dst, original))
        for dst, data, _ in changes:
            if dst.exists() != (data is not None) or (data is not None and dst.read_bytes() != data):
                raise RuntimeError(f"Installed bytes did not verify: {dst}")
        receipt.write_bytes(json_bytes({"game": str(game), "manifest": manifest, "verified": True}))
    except Exception:
        for dst, original in reversed(applied):
            if original is None:
                dst.unlink()
            else:
                atomic_write(dst, original)
        raise
    print(f"Verified {len(manifest['files'])} installed files and one removed obsolete replacement.")


if __name__ == "__main__":
    if sys.argv[1:] == ["--install"]:
        install_update()
    elif not sys.argv[1:]:
        stage_update()
    else:
        raise SystemExit("Usage: stage_lua_update.py [--install]")
