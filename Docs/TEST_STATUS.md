# Test status

## Implemented in repository source
- [x] UE5 project descriptor and runtime module.
- [x] First-person character, movement, mouse look, and flashlight battery drain.
- [x] E-key interactable base actor and Blueprint-native interaction event.
- [x] Battery pickup actor and R-key inventory use.
- [x] Battery-pack inventory addition uses a shared overflow-safe int64 intermediate and retains the 0..99 cap.
- [x] Battery pickups are consumed only when the inventory count increases; a full inventory leaves the pickup available.
- [x] Standalone native C++ regression cases for ordinary additions, cap behavior, accepted/rejected pickup additions, non-positive amounts, and int32 boundary values.
- [x] GameMode objective counter and configurable target (default 3), normalized through a shared pure C++ progress contract so visible counts stay within `0..target` and registration saturates safely.
- [x] Relay terminal activation uses a shared pure C++ eligibility contract: reject repeat activation, missing/non-player actors, dead players, and interactions after objective completion.
- [x] Native C++ survival HUD source for flashlight, inventory, health, objectives, and reticle.
- [x] Player health rejects non-finite/non-positive damage and already-dead state before the engine damage handler; overkill is clamped to remaining health and `TakeDamage` reports only the health actually removed.
- [x] Dead-player action gating: movement/look, flashlight toggle, battery use/collection, and E-key interaction reject actions after death; the death transition disables movement and controller input. Python source-contract regressions cover this wiring; Unreal runtime verification remains pending.
- [x] Flashlight battery values are normalized to 0..100; invalid drain/time inputs cannot corrupt charge, invalid or ineffective recharge attempts do not consume an inventory pack, and recharge remains correct when the output reference aliases the input value.
- [x] Standalone C++ regression cases cover flashlight battery normalization, drain, depletion, invalid/non-finite inputs, overflow-resistant large drains, accepted/rejected recharge, and aliased input/output behavior (25 cases).
- [x] Standalone C++ regression cases verify actual damage reporting for ordinary, fractional, lethal, overkill, and partially depleted health, plus non-positive, NaN, infinite, and invalid current-health inputs (16 cases).
- [x] Stalker AI source for patrol, sight detection, pursuit, search, and melee attacks.
- [x] Stalker stops movement, cancels pending melee timers, and clears chase/search state when the player is missing/dead or AI possession is lost; source-contract regression added, runtime verification still pending.
- [x] Stalker target-availability decision is a pure C++ contract with four standalone regression cases, including lost possession and no living player.
- [x] Stalker melee timing is calculated by a shared pure C++ contract with safe defaults for missing, negative, or non-finite montage lengths; 21 standalone cases verify boundaries and that impact precedes attack-state expiry. Runtime timing/dodge verification remains pending.
- [x] Melee attack wind-up: impact requires the attack state to remain active and rechecks range and line of sight with a valid AI controller before damage can be applied.
- [x] Standalone C++ regression cases for Stalker melee range boundaries, controller possession, line of sight, invalid geometry, and expired attack-state cancellation (15 cases).
- [x] Visible cube placeholder for the stalker when no skeletal mesh is assigned.
- [x] Player health, damage, death state, and HUD health display.
- [x] Animation instance state and montage hooks for the stalker.
- [x] Configurable enemy audio hooks for footsteps, alert, attack, search, ambient, and chase.
- [x] Runtime greybox builder source for Relay Station 01.
- [x] Unreal Editor Python automation script for persistent level geometry, objectives, pickups, PlayerStart, NavMeshBoundsVolume, stalker AI, and map startup configuration.
- [x] Map-builder preflight resolves required mesh/classes before opening or replacing the existing level.
- [x] Generated-actor cleanup failures are reported and stop regeneration instead of being silently ignored.
- [x] Project startup-map settings are updated only after the level and map asset save calls succeed.
- [x] PythonScriptPlugin and EditorScriptingUtilities enabled in the project descriptor.
- [x] First-area automation guide and repository validator/test coverage.
- [x] Unreal Editor structural QA script for the generated Relay Station map, with a JSON report and explicit pass/fail checks.
- [x] UE 5.4 workstation preflight utility checks the project association, installed engine version, host Build launcher, and Editor executable; fixture-based Python regressions cover matching/mismatched installations and editor-target command construction.
- [x] Windows `--build-and-qa` orchestration builds the editor target, runs map generation and structural QA through `UnrealEditor-Cmd.exe`, and requires fresh generation/QA reports plus the saved `.umap`; fixture tests cover command arguments, process ordering, stale-report removal, and failure paths. A real UE 5.4 execution is still pending.
- [x] Offline unit tests for the Editor QA report logic: passing actor set, missing stalker, wrong map, and missing required generated labels.
- [x] Offline QA regression tests for duplicate generated labels, required labels assigned to unexpected actor classes, and actor class/label inspection failures; all failures are recorded in the JSON report.
- [x] AST-based contract test verifies that the map builder creates exactly the eight QA-required generated actors with their expected Unreal class names.
- [x] Offline map-builder preflight tests verify missing assets/classes abort before level mutation, failed generated-actor deletion is surfaced, and startup settings are written after save calls.
- [x] Offline tests for the map builder INI helper: update existing keys while preserving unrelated settings, create a missing section, and repeat updates idempotently.

## Automated validation
- [x] GitHub Actions validates project metadata and runs the complete Python unit-test suite, including the nine UE 5.4 environment-preflight tests.
- [x] `Tests/CMakeLists.txt` defines eight standalone C++17 regression executables and registers them with CTest. GCC/Clang builds use warnings-as-errors and UndefinedBehaviorSanitizer; MSVC builds use its strict warning policy without UBSan.
- [x] Native regression coverage: battery inventory (16 cases), Stalker melee rules (15), survival health (16), flashlight battery (25), objective progress (22), terminal interaction (12), Stalker target availability (4), and Stalker attack timing (21).
- [x] CMake/CTest integration validation: [GitHub Actions #226](https://github.com/maybigode1-glitch/THE_LAST_SIGNAL/actions/runs/46387151678) passed metadata validation, Python tests, CMake configuration, native C++ compilation, and all eight CTest executions.
- [x] Cross-platform native CI: [GitHub Actions #230](https://github.com/maybigode1-glitch/THE_LAST_SIGNAL/actions/runs/46605077983) passed on Ubuntu/GCC and Windows/MSVC; each job passed all 60 Python tests and all eight CTest executables. Linux retained UBSan and Windows used `/W4 /WX /permissive-`. Run #229 first exposed two path-separator assumptions in simulated Linux/macOS preflight tests on Windows; `Path.as_posix()` normalization fixed them before #230.
- [x] Latest cross-platform validation before this documentation update: [GitHub Actions #275](https://github.com/maybigode1-glitch/THE_LAST_SIGNAL/actions/runs/51921474400) completed successfully on 2026-12-26 for PR head `38a81cd03d6df96c837ed6f669a4d92b75dbe41f`. Both `windows-latest` and `ubuntu-latest` passed metadata validation, the Python unit-test suite, CMake configuration, standalone C++ compilation, and CTest. This confirms repository/helper CI only; it does not invoke UnrealBuildTool or Unreal Editor. A documentation-only follow-up commit will trigger a new CI run.

## Validation still pending
- [ ] On a Windows UE 5.4 workstation, run `py Scripts/validate_unreal_environment.py --build-and-qa`; preserve the actual UnrealBuildTool/Editor logs, `Saved/RelayStation01_Generation.json`, and `Saved/RelayStation01_QA.json`.
- [ ] Run `Scripts/qa_relay_station.py` inside Unreal Editor after generating the map; inspect `Saved/RelayStation01_QA.json`.
- [ ] Generate project files and compile with UnrealBuildTool on UE 5.4.
- [ ] Run `Scripts/create_relay_station_map.py` inside Unreal Editor and verify that the `.umap` is saved.
- [ ] Verify PlayerStart spawn and GameMode/HUD selection.
- [ ] Verify NavMesh generation (press P; use Build > Build Paths if needed).
- [ ] Verify collision, interaction reach, three terminals, two pickups, and stalker pathfinding in runtime.
- [ ] Verify the stalker wind-up/impact timing and confirm the player can dodge a missed melee strike.
- [ ] Assign skeletal mesh, Animation Blueprint, attack montage, and audio assets; test in runtime.
- [ ] Produce Windows packaged build and perform gameplay QA.

The offline Editor-QA unit tests use a small Unreal Python API double to test the script's report/pass/fail behavior; they do not execute Unreal Editor. The map-builder preflight tests use the same limited approach to check failure ordering and cleanup error handling, not actual level operations. The eight standalone C++ tests compile and execute pure helper headers used by the game source, but do not compile the Unreal module. The INI-helper tests use standard-library temporary files and do not execute Unreal Editor. Repository checks do not prove Unreal compilation, editor startup, map generation, runtime behavior, or packaging.
