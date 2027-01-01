#!/usr/bin/env python3
"""Check for a matching Unreal Engine 5.4 installation; optionally build the editor target."""
from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
from pathlib import Path
from typing import Callable, Mapping

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROJECT = ROOT / "THE_LAST_SIGNAL.uproject"
MAP_PACKAGE = "/Game/Maps/LVL_RelayStation01"
MAP_OBJECT = MAP_PACKAGE + ".LVL_RelayStation01"
GENERATION_REPORT_NAME = "RelayStation01_Generation.json"
GENERATED_ACTOR_PREFIX = "RS01_AUTO_"
QA_REPORT_NAME = "RelayStation01_QA.json"
REQUIRED_GENERATED_ACTOR_LABELS = {
    "RS01_AUTO_PlayerStart_WestEntrance",
    "RS01_AUTO_NavMeshBounds_RelayStation",
    "RS01_AUTO_TerminalA",
    "RS01_AUTO_TerminalB",
    "RS01_AUTO_PrimaryUplink",
    "RS01_AUTO_BatteryA",
    "RS01_AUTO_BatteryB",
    "RS01_AUTO_Stalker_AI_NoAssignedMesh",
}

REQUIRED_QA_CHECKS = {
    "correct_map_open",
    "all_actors_inspectable",
    "player_start",
    "navmesh_bounds_volume",
    "three_signal_terminals",
    "two_battery_pickups",
    "stalker_ai",
    "required_generated_actors",
    "unique_generated_actor_labels",
    "required_generated_actor_classes",
}


def resolve_engine_root(
    explicit_root: Path | None,
    environ: Mapping[str, str] | None = None,
) -> Path | None:
    if explicit_root is not None:
        return explicit_root.expanduser().resolve()
    environment = os.environ if environ is None else environ
    configured = environment.get("UE54_ROOT") or environment.get("UE_ROOT")
    return Path(configured).expanduser().resolve() if configured else None


def _host_layout(system: str) -> tuple[str, str, str] | None:
    if system == "Windows":
        return (
            "Win64",
            "Engine/Build/BatchFiles/Build.bat",
            "Engine/Binaries/Win64/UnrealEditor.exe",
        )
    if system == "Linux":
        return (
            "Linux",
            "Engine/Build/BatchFiles/Linux/Build.sh",
            "Engine/Binaries/Linux/UnrealEditor",
        )
    if system == "Darwin":
        return (
            "Mac",
            "Engine/Build/BatchFiles/Mac/Build.sh",
            "Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor",
        )
    return None


def inspect_environment(
    project_file: Path = DEFAULT_PROJECT,
    engine_root: Path | None = None,
    *,
    system: str | None = None,
) -> dict[str, object]:
    host = platform.system() if system is None else system
    errors: list[str] = []
    project_file = project_file.expanduser().resolve()
    if not project_file.is_file():
        errors.append(f"Project descriptor not found: {project_file}")
    else:
        try:
            descriptor = json.loads(project_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            descriptor = {}
            errors.append(f"Cannot read project descriptor: {exc}")
        association = descriptor.get("EngineAssociation") if isinstance(descriptor, dict) else None
        if str(association) != "5.4":
            errors.append(f"Project EngineAssociation must be '5.4'; found {association!r}")

    layout = _host_layout(host)
    if layout is None:
        errors.append(f"Unsupported host platform for automatic UBT invocation: {host}")
        target_platform = build_script = editor_executable = None
    else:
        target_platform, build_script_relative, editor_relative = layout
        build_script = None
        editor_executable = None

    resolved_root = engine_root.expanduser().resolve() if engine_root is not None else None
    version: str | None = None
    if resolved_root is None:
        errors.append("Unreal Engine root is not configured; pass --engine-root or set UE54_ROOT to the UE 5.4 installation directory")
    else:
        version_file = resolved_root / "Engine/Build/Build.version"
        if not version_file.is_file():
            errors.append(f"Unreal Build.version not found: {version_file}")
        else:
            try:
                version_data = json.loads(version_file.read_text(encoding="utf-8"))
                major = int(version_data["MajorVersion"])
                minor = int(version_data["MinorVersion"])
                patch = int(version_data.get("PatchVersion", 0))
                version = f"{major}.{minor}.{patch}"
                if (major, minor) != (5, 4):
                    errors.append(f"Expected Unreal Engine 5.4; installation reports {version}")
            except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
                errors.append(f"Cannot parse Unreal Build.version: {exc}")

        if layout is not None:
            build_script = resolved_root / build_script_relative
            editor_executable = resolved_root / editor_relative
            if not build_script.is_file():
                errors.append(f"UnrealBuildTool launcher not found: {build_script}")
            if not editor_executable.is_file():
                errors.append(f"Unreal Editor executable not found: {editor_executable}")

    return {
        "ok": not errors,
        "host_platform": host,
        "target_platform": target_platform,
        "project_file": str(project_file),
        "engine_root": str(resolved_root) if resolved_root else None,
        "engine_version": version,
        "build_script": str(build_script) if build_script else None,
        "editor_executable": str(editor_executable) if editor_executable else None,
        "errors": errors,
    }


def build_command(
    engine_root: Path,
    project_file: Path,
    *,
    system: str | None = None,
    configuration: str = "Development",
) -> list[str]:
    host = platform.system() if system is None else system
    layout = _host_layout(host)
    if layout is None:
        raise ValueError(f"Unsupported host platform: {host}")
    target_platform, build_script_relative, _ = layout
    build_script = engine_root / build_script_relative
    arguments = [
        "TheLastSignalEditor",
        target_platform,
        configuration,
        f"-Project={project_file.resolve()}",
        "-WaitMutex",
    ]
    if host == "Windows":
        return ["cmd.exe", "/c", str(build_script), *arguments]
    return [str(build_script), *arguments]


def run_editor_build(
    engine_root: Path,
    project_file: Path,
    *,
    configuration: str = "Development",
    system: str | None = None,
    runner: Callable[..., subprocess.CompletedProcess] = subprocess.run,
) -> int:
    command = build_command(
        engine_root, project_file, system=system, configuration=configuration
    )
    print("Running UnrealBuildTool editor target:")
    print(subprocess.list2cmdline(command))
    try:
        result = runner(command, check=False)
    except OSError as exc:
        print(f"ERROR: could not launch UnrealBuildTool: {exc}")
        return 6
    return int(result.returncode)



def editor_script_command(editor_cmd: Path, project_file: Path, script_file: Path) -> list[str]:
    """Build a safe argv for UnrealEditor's documented ExecutePythonScript option."""
    return [
        str(editor_cmd.expanduser().resolve()),
        str(project_file.expanduser().resolve()),
        f'-ExecutePythonScript="{script_file.expanduser().resolve()}"',
    ]


def run_editor_map_qa(
    engine_root: Path,
    project_file: Path,
    *,
    system: str | None = None,
    runner: Callable[..., subprocess.CompletedProcess] = subprocess.run,
) -> int:
    """Generate Relay Station 01 and run structural QA through UnrealEditor-Cmd.

    The command-line Editor loads the configured startup map before executing each
    script. The generator updates that map setting and writes a fresh generation
    marker; a second Editor process then runs QA against the saved level.
    """
    host = platform.system() if system is None else system
    if host != "Windows":
        raise ValueError("--build-and-qa currently requires Windows and UnrealEditor-Cmd.exe")

    project = project_file.expanduser().resolve()
    engine = engine_root.expanduser().resolve()
    editor_cmd = engine / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
    scripts_dir = project.parent / "Scripts"
    map_script = scripts_dir / "create_relay_station_map.py"
    qa_script = scripts_dir / "qa_relay_station.py"
    map_asset = project.parent / "Content/Maps/LVL_RelayStation01.umap"
    saved_dir = project.parent / "Saved"
    generation_report = saved_dir / GENERATION_REPORT_NAME
    qa_report = saved_dir / QA_REPORT_NAME

    for required_path, description in (
        (project, "project descriptor"),
        (editor_cmd, "UnrealEditor-Cmd.exe"),
        (map_script, "Relay Station map-generation script"),
        (qa_script, "Relay Station structural-QA script"),
    ):
        if not required_path.is_file():
            print(f"ERROR: {description} not found: {required_path}")
            return 2

    try:
        saved_dir.mkdir(parents=True, exist_ok=True)
        generation_report.unlink(missing_ok=True)
        qa_report.unlink(missing_ok=True)
    except OSError as exc:
        print(f"ERROR: cannot clear stale Editor reports: {exc}")
        return 2

    generation_command = editor_script_command(editor_cmd, project, map_script)
    print("Running Unreal Editor Relay Station map generation:")
    print(subprocess.list2cmdline(generation_command))
    try:
        generation_result = runner(generation_command, check=False)
    except OSError as exc:
        print(f"ERROR: could not launch UnrealEditor-Cmd for map generation: {exc}")
        return 6
    generation_exit = int(generation_result.returncode)
    if generation_exit != 0:
        print(f"ERROR: map-generation Editor process exited with {generation_exit}")
        return generation_exit

    if not map_asset.is_file():
        print(f"ERROR: generated map asset was not saved: {map_asset}")
        return 3
    try:
        generated = json.loads(generation_report.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: fresh map-generation report is missing or invalid: {exc}")
        return 4
    if not isinstance(generated, dict):
        print("ERROR: map-generation report must be a JSON object")
        return 4
    generated_labels = generated.get("generated_actor_labels")
    if (
        generated.get("passed") is not True
        or generated.get("map") != MAP_OBJECT
        or generated.get("map_package") != MAP_PACKAGE
        or not isinstance(generated_labels, list)
        or any(not isinstance(label, str) for label in generated_labels)
        or len(generated_labels) != len(set(generated_labels))
        or any(not label.startswith(GENERATED_ACTOR_PREFIX) for label in generated_labels)
        or not REQUIRED_GENERATED_ACTOR_LABELS.issubset(set(generated_labels))
    ):
        print("ERROR: map-generation report does not match the expected saved map/actor contract")
        return 4

    try:
        qa_report.unlink(missing_ok=True)
    except OSError as exc:
        print(f"ERROR: cannot clear stale structural-QA report: {exc}")
        return 2

    qa_command = editor_script_command(editor_cmd, project, qa_script)
    print("Running Unreal Editor Relay Station structural QA:")
    print(subprocess.list2cmdline(qa_command))
    try:
        qa_result = runner(qa_command, check=False)
    except OSError as exc:
        print(f"ERROR: could not launch UnrealEditor-Cmd for structural QA: {exc}")
        return 6
    qa_exit = int(qa_result.returncode)
    if qa_exit != 0:
        print(f"ERROR: structural-QA Editor process exited with {qa_exit}")
        return qa_exit

    try:
        qa = json.loads(qa_report.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: fresh structural-QA report is missing or invalid: {exc}")
        return 5
    if not isinstance(qa, dict):
        print("ERROR: structural-QA report must be a JSON object")
        return 5
    checks = qa.get("checks")
    if qa.get("passed") is not True or qa.get("map") != MAP_PACKAGE or not isinstance(checks, dict):
        print("ERROR: Relay Station structural QA did not pass; inspect Saved/RelayStation01_QA.json")
        return 5

    missing_checks = sorted(REQUIRED_QA_CHECKS.difference(checks))
    if missing_checks:
        print("ERROR: structural-QA report is missing required checks: " + ", ".join(missing_checks))
        return 5
    if not all(value is True for value in checks.values()):
        print("ERROR: structural-QA report contains failed or non-boolean checks")
        return 5

    print(f"EDITOR QA PASSED: {MAP_OBJECT}")
    print(f"Generation report: {generation_report}")
    print(f"Structural QA report: {qa_report}")
    print("Scope: saved map and Editor-world structure only; no NavMesh/runtime/package test was performed.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=DEFAULT_PROJECT)
    parser.add_argument("--engine-root", type=Path, help="UE 5.4 installation root (contains Engine/Build/Build.version)")
    build_group = parser.add_mutually_exclusive_group()
    build_group.add_argument("--build", action="store_true", help="run UnrealBuildTool for TheLastSignalEditor after preflight succeeds")
    build_group.add_argument("--build-and-qa", action="store_true", help="build the editor target, generate Relay Station 01, and verify structural QA (Windows only)")
    parser.add_argument("--configuration", choices=("Development", "DebugGame"), default="Development")
    parser.add_argument("--json", action="store_true", help="print the preflight report as JSON")
    args = parser.parse_args(argv)

    engine_root = resolve_engine_root(args.engine_root)
    report = inspect_environment(args.project, engine_root)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print("UNREAL ENGINE 5.4 PREFLIGHT")
        print(f"Project: {report['project_file']}")
        print(f"Engine:  {report['engine_root'] or 'not configured'}")
        print(f"Version: {report['engine_version'] or 'unknown'}")
        for error in report["errors"]:
            print(f"ERROR: {error}")

    if not report["ok"]:
        if not args.json:
            print("Set UE54_ROOT to the UE 5.4 installation directory and rerun this check.")
        return 2

    if args.build:
        assert engine_root is not None
        return run_editor_build(engine_root, args.project, configuration=args.configuration)

    if args.build_and_qa:
        assert engine_root is not None
        if platform.system() != "Windows":
            print("ERROR: --build-and-qa currently requires Windows and UnrealEditor-Cmd.exe")
            return 2
        editor_cmd = engine_root / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
        if not editor_cmd.is_file():
            print(f"ERROR: UnrealEditor-Cmd.exe not found: {editor_cmd}")
            print("The editor build was not started; install/repair the UE 5.4 command-line Editor binaries.")
            return 2
        build_exit = run_editor_build(engine_root, args.project, configuration=args.configuration)
        if build_exit != 0:
            return build_exit
        return run_editor_map_qa(engine_root, args.project)

    if not args.json:
        print("Preflight passed. No Unreal build or Editor launch was performed; use --build to compile the editor target.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
