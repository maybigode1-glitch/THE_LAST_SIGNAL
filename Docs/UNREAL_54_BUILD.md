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

## 3. Generate and structurally inspect Relay Station 01

After the Editor target compiles:

1. Open `THE_LAST_SIGNAL.uproject` in Unreal Engine 5.4 and allow any first-time project setup to finish.
2. In **Tools > Execute Python Script**, run `Scripts/create_relay_station_map.py`.
3. Confirm the Output Log reports the saved `/Game/Maps/LVL_RelayStation01` asset.
4. Run `Scripts/qa_relay_station.py` through the same Editor menu.
5. Preserve and inspect `Saved/RelayStation01_QA.json`; all structural checks must pass.
6. Press **P** and inspect the NavMesh coverage. If necessary, use **Build > Build Paths** and inspect again.

The Python API-double tests in repository CI do not execute any of these Editor operations.

## 4. Runtime and packaging gate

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
