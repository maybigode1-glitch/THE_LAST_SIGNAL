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
    result = runner(command, check=False)
    return int(result.returncode)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=DEFAULT_PROJECT)
    parser.add_argument("--engine-root", type=Path, help="UE 5.4 installation root (contains Engine/Build/Build.version)")
    parser.add_argument("--build", action="store_true", help="run UnrealBuildTool for TheLastSignalEditor after preflight succeeds")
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

    if not args.json:
        print("Preflight passed. No Unreal build or Editor launch was performed; use --build to compile the editor target.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
