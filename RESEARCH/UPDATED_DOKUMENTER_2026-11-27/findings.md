# Lua compatibility after copying the updated Steam install

## Supported

- The Dokumenter and Steam copies have the same installed executable (`da606ad07156e6b9`), bootstrapper DLL (`2cb8933d028a97f5`), and `OpenWF/Hotfix.owf` (`2be03ef9b390018c`). The 54 compared OpenWF scripts, patch files, and Lua config files also match. The copied client build is `2026.10.28.09.54`.
- The installed executable has `DependentLoadFlags=0`. The matching stock backup (`dae100202115919c`) passes the registered frame and DE Luau undump checks, and has ENGINE_DAMAGE and ENGINE_PARAM_OVERRIDE registrations in the November 19 bootstrapper source. The first report's hash-based native failures use the patched image hash. Conversely, the stock backup's DLL-search failure applies to that backup and not the patched install.
- The updater extracted 5,481 stock Lua modules from the new install with 0 unreadable. Against the `2026.10.22.13.12` stock corpus, 5,462 match byte for byte, 19 changed, and none were added or removed. The 19-module list is in `artifacts/stock-corpus-comparison.json`. It includes Valkyr's Berserker Scream, Mirage's Light, Nidus's Infest Link, and Sirius/Orion's buff script.
- All six root replacement target hashes still exist in the new cache. The Frost and Octavia package target keys and the Elite Sanctuary addon's target key also exist. This verifies target identity, not execution.

## Refuted or inconclusive

- REFUTED. Full compatibility of the installed Lua package set. The Icebind Solo squad-scaling replacement and the Missions addon hook pointing at `Lotus/Scripts/KuvaPath/KuvaPath` use the old `60841b388246bdd8` key. The current module key is `630aa8b8cde88296`. The remaining 37 of 38 keys for the Missions target addon are present. The Sanctuary Onslaught literal recipes also fail closed because `DarkSectors.lua_B` changed from `e9799664e1cb8d4b` to `dfb4f087c66bbdf2`. Refresh the target and check its hook or literal sites before updating bindings.
- The Frost, Icebind Solo, Missions, and Octavia package files still name `2026.10.22.13.12`. The broader Missions registry also references an older authoring corpus and a different `Packages.bin`, so its reported failures include stale registry and metadata inputs as well as Lua drift.
- INCONCLUSIVE. Live behavior from the copied Dokumenter folder. The latest shared `EE.log` came from the Steam path and copied diagnostics are historical. No game launch or in-game test was performed against the copied install.

## Lua update applied to Dokumenter

- SUPPORTED. The existing updater rebuilt Missions against the `2026.10.28.09.54` Lua and metadata. It passed all 12 reported gates, including 767/767 registry rows, the native and Lua hook plan, full-body bytecode identity, live-literal safeguards, and 12/12 presets. The rebuilt addon includes `KuvaPath` on `630aa8b8cde88296`, and the Sanctuary Onslaught recipes reference the new `DarkSectors` body.
- The updater's older baseline could not find the previous Icebind hash. The targeted staging script used the actual `2026.10.22.13.12` corpus and the existing exact replacement rebaser. All nine stock-to-modified instruction edits mapped to identical instruction sites. The rebaser reparsed the result and verified that untouched prototypes still matched stock. The package member was renamed to match the new content key.
- The combined simulated install audit found zero broken script, package, hook, or missions checks. The stock backup intentionally triggers the proxy-load check because it retains the original Windows loader flag. The actual installed executable had already passed that check. One native hook callback is still outside the static check's filter recognition.
- Applied eight files and retired the obsolete Icebind replacement with Warframe and its launcher closed. Readback SHA-256 matched the stage. The game executable, DLL, Hotfix, Steam copy, and the user's saved Lua switches and values were preserved. Frost and Octavia package labels were updated to the current build.
- The postinstall audit repeated the check against the actual installed LuaScripts tree and the rebased registry. It returned 89 script, 44 content, 125 hook, and 953 mission checks OK, with zero broken results in those areas and one unverified native hook callback. The one overall failure was the intentional stock-backup DLL-search result described above.
- Rollback copies for all overwritten and removed files are in `artifacts/verified-install/rollback`. To roll back while the game is closed, remove the newly added `630aa8b8cde88296 (Icebind Solo squad scaling).lua_B` and restore the recorded files from the rollback tree. The installed hashes and the retired file's hash are in `artifacts/verified-install/install-receipt.json`.

## Reproduction

Run `python -B tools/update_check/renovice_update_check.py --game <Dokumenter Warframe> --bootstrapper-ref d4fa0b4 --out <report directory>` from the Ability Studio repository. Use a second output directory and `--exe <matching stock backup>` to see the native identity checks against the registered stock image. Compare the extracted `stock-14f3d67d0e73d7ea` directory with the old 5,481-module corpus by filename and SHA-256. Both runs were read-only toward the game.

The local audit outputs are under `artifacts/`. The published [Lua update overlay](update/README.md) contains the verified package files, their checksums, and the single retired filename.
