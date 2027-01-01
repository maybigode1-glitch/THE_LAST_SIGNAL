# Development and test environment

## Repository CI lane

GitHub Actions uses Ubuntu/GCC and Windows/MSVC runners with Python 3.12 and CMake for checks that do not require Unreal Engine.

## What CI verifies

- `Scripts/validate_project.py` checks the project descriptor, required repository files, and basic Unreal project metadata.
- `Scripts/validate_unreal_environment.py` checks a configured local Unreal Engine 5.4 installation (version metadata, Build launcher, and Editor executable); fixture tests cover detection, build-command construction, and the Windows command-line map-generation/QA orchestration without claiming a real engine run.
- `python -m unittest discover -s Tests -v` runs the complete Python regression suite. It includes project metadata checks, INI-helper behavior, mocked Unreal Editor QA behavior, map-builder/QA actor contracts, map-builder preflight/cleanup contracts, source-contract regressions, and UE 5.4 preflight fixtures. These tests do not execute Unreal Editor.
- CMake builds eight standalone C++17 regression executables from the exact pure helper headers used by the game source. CTest runs all eight executables.
- Every native target uses `-Wall -Wextra -Werror -pedantic` with GCC/Clang, or `/W4 /WX /permissive-` with MSVC. UndefinedBehaviorSanitizer is enabled by default for GCC/Clang and omitted for MSVC.

The native tests cover battery inventory (16 cases), Stalker melee eligibility (15), survival health/damage accounting (16), flashlight battery math (25), objective progress (22), terminal interaction eligibility (12), Stalker target availability (4), and Stalker attack timing (21).

These standalone C++ tests validate isolated pure-helper contracts only. They do not compile the Unreal module or exercise Unreal reflection, gameplay, or Blueprint integration.

## What CI does not verify

- Unreal Editor or UnrealBuildTool availability, startup, or project-file generation.
- Compilation of the Unreal C++ module against Unreal Engine 5.4.
- Loading or saving the generated `.umap`, map geometry, collision, navigation generation, or asset references.
- Rendering, input, audio, interaction, AI pathfinding, combat timing, or other runtime gameplay.
- Windows packaging, performance, or a playable build.

Do not describe repository CI as an Unreal Engine build or as proof that the vertical slice runs.

## Local commands

Run the repository checks from the project root:

```bash
python Scripts/validate_project.py
python -m unittest discover -s Tests -v
```

Build and run all standalone C++ regressions through CMake/CTest:

```bash
cmake -S Tests -B build/native-tests -DCMAKE_BUILD_TYPE=Debug -DTLS_ENABLE_UBSAN=ON
cmake --build build/native-tests --parallel
ctest --test-dir build/native-tests --output-on-failure
```

The CMake project has no Unreal Engine dependency. On MSVC, the same targets use the MSVC warning policy and UBSan is not enabled. Set `-DTLS_ENABLE_UBSAN=OFF` when using a compiler that does not support GCC/Clang's UndefinedBehaviorSanitizer.

## Unreal Engine 5.4 workstation preflight

Set `UE54_ROOT` to the Unreal Engine installation directory (the directory that contains `Engine/Build/Build.version`). Then follow [the UE 5.4 build and Editor checklist](UNREAL_54_BUILD.md).

The optional `--build` mode invokes the host platform's UnrealBuildTool launcher for the `TheLastSignalEditor` target. On Windows, `--build-and-qa` additionally invokes `UnrealEditor-Cmd.exe` to generate Relay Station 01 and verify a fresh structural-QA JSON report. These commands require a real UE 5.4 installation; the fixture tests do not execute either Unreal process. The Editor QA mode does not test navigation quality, gameplay, or packaging.

## Future Unreal validation

The Ubuntu repository CI does not invoke the preflight `--build` mode because it has no licensed Unreal Engine installation. A genuine Unreal validation lane requires an authorized Unreal Engine 5.4 installation and a runner/workstation with compatible OS, memory, storage, and (for editor/rendering tests) GPU support. Do not put Epic credentials or license secrets in repository files. A generic Linux runner is not a substitute for a compatible Unreal workstation.
