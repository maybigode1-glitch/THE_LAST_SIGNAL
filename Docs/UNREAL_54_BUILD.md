# Unreal Engine 5.4 workstation build and validation

This checklist turns the repository's offline validation into a reproducible local Unreal step. It does not claim that the project has already compiled or that the map/runtime has been tested.

## Requirements

- An installed Unreal Engine **5.4.x** source or launcher build compatible with the project.
- A supported host toolchain. On Windows, install the Visual Studio 2022 C++ game-development workload and a Windows 10/11 SDK supported by that UE installation.
- The project checkout and its .uproject file.
- For map generation and structural QA, the Editor build must include the enabled `PythonScriptPlugin` and `EditorScriptingUtilities` plugins.

## 1. Point to the engine installation

Set `UE54_ROOT` to the engine root directory: the folder that contains `Engine/Build/Build.version` (not the `Engine` subfolder).

PowerShell example:

~~~powershell
$env:UE54_ROOT = "C:\Program Files\Epic Games\UE_5.4"
py .\Scripts\validate_unreal_environment.py --json
~~~

Linux example:

~~~bash
export UE54_ROOT=/opt/UnrealEngine
python3 Scripts/validate_unreal_environment.py --json
~~~

The preflight checks the .uproject association (`5.4`), the installed engine's `Build.version` major/minor, and the host's UnrealBuildTool launcher and Editor executable. It exits non-zero and names missing/mismatched components. `--engine-root PATH` can be used instead of the environment variable.

## 2. Compile the Unreal Editor target

On Windows:

~~~powershell
py .\Scripts\validate_unreal_environment.py --build
~~~

On Linux:

~~~bash
python3 Scripts/validate_unreal_environment.py --build
~~~

The script invokes the installed engine's Build launcher for `TheLastSignalEditor` in `Development` configuration (`Win64` on Windows, `Linux` on Linux) and returns UnrealBuildTool's exit code. Use `--configuration DebugGame` if that configuration is needed.

A successful preflight alone is **not** a build. Only a successful `--build` invocation proves that this target compiled in that specific local environment. This utility does not launch the Editor, generate project files, execute Python inside Unreal, create a .umap, run Play-in-Editor, or package the game.

## 3. Run map generation and structural QA from the Windows command line

Run this on a Windows UE 5.4 workstation to compile the editor target and then execute both Editor scripts:

~~~powershell
py Scripts\validate_unreal_environment.py --build-and-qa
~~~

This mode launches `Engine/Binaries/Win64/UnrealEditor-Cmd.exe` twice with the UE 5.4 `-ExecutePythonScript` option: first for `Scripts/create_relay_station_map.py`, then for `Scripts/qa_relay_station.py`. The first run updates the startup-map setting and writes `Saved/RelayStation01_Generation.json` only after the `.umap` and project settings have been saved. Before reporting success, the generator enumerates the current Editor-world actors and reads every actual `RS01_AUTO_` label, including generated floor, perimeter, partition, and cover geometry. It fails on inspection errors, missing required gameplay-actor labels, or duplicate generated labels; additional generated geometry labels are valid and remain in the report. The report therefore records observed actors without incorrectly requiring the entire generated set to equal only the eight gameplay-actor labels. The host script removes stale reports before each stage, verifies the generated `.umap` and generation marker, then requires a fresh `Saved/RelayStation01_QA.json` containing all ten required checks (`correct_map_open`, `all_actors_inspectable`, `player_start`, `navmesh_bounds_volume`, `three_signal_terminals`, `two_battery_pickups`, `stalker_ai`, `required_generated_actors`, `unique_generated_actor_labels`, and `required_generated_actor_classes`) with every value exactly `true`. A report that omits a check is rejected even if its own `passed` field is true.

Epic documents this command-line Editor scripting mode for UE 5.4 and notes that the Python Editor Script and Editor Scripting Utilities plugins must be enabled; both are enabled in this project: [Scripting the Unreal Editor Using Python — UE 5.4](https://dev.epicgames.com/documentation/en-us/unreal-engine/scripting-the-unreal-editor-using-python?application_version=5.4).

Before starting the potentially expensive UnrealBuildTool compile, `--build-and-qa` now also checks that `Engine/Binaries/Win64/UnrealEditor-Cmd.exe` exists. If it is absent, the command exits with code 2 without starting the build. This avoids compiling successfully only to discover that the command-line Editor required for generation/QA is missing.

This orchestration currently supports Windows only. It proves that the Editor scripts ran and the structural report passed; it does not prove NavMesh quality, collision behavior, gameplay, or packaging. Inspect the Editor logs and both JSON reports if it fails.

## 4. Generate and structurally inspect Relay Station 01 manually

After the Editor target compiles:

1. Open `THE_LAST_SIGNAL.uproject` in Unreal Engine 5.4 and allow any first-time project setup to finish.
2. In **Tools > Execute Python Script**, run `Scripts/create_relay_station_map.py`.
3. Confirm the Output Log reports the saved `/Game/Maps/LVL_RelayStation01` asset.
4. Run `Scripts/qa_relay_station.py` through the same Editor menu.
5. Preserve and inspect `Saved/RelayStation01_QA.json`; all structural checks must pass.
6. Press **P** and inspect the NavMesh coverage. If necessary, use **Build > Build Paths** and inspect again.

The Python API-double tests in repository CI do not execute any of these Editor operations.

## 5. Runtime and packaging gate

Before calling the vertical slice playable, perform and record an actual Play-in-Editor pass:

- PlayerStart and GameMode/HUD selection are correct.
- The player can traverse the full route and reach all three terminals.
- Each terminal increments progress once; repeat interaction does not increment it again.
- Both battery pickups work, including the full-inventory case.
- The Stalker can navigate around partitions, detect/search the player, and attack with and without an assigned montage.
- A missed melee wind-up causes no damage; a valid hit damages once.
- Player death stops controls and the Stalker without stale movement/attack timers.
- No blocking Output Log errors, missing collision, or broken asset references remain.

Only after the Editor/runtime gate passes should a Windows package be produced and launched on a clean Windows test machine. Record the engine version, build log, QA JSON, playtest result, and package result; do not infer them from repository CI.

## What this automation does not do

- It does not download, install, or license Unreal Engine.
- It does not compile Unreal on GitHub-hosted Ubuntu.
- It does not build the Windows package or create missing art assets.
- It does not replace Editor structural QA or a real gameplay playtest.
