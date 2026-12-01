import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

SCRIPT = Path(__file__).resolve().parents[1] / "Scripts" / "validate_unreal_environment.py"
SPEC = importlib.util.spec_from_file_location("validate_unreal_environment", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class UnrealEnvironmentTests(unittest.TestCase):
    def make_installation(self, root: Path, *, major: int = 5, minor: int = 4) -> tuple[Path, Path]:
        project = root / "THE_LAST_SIGNAL.uproject"
        project.write_text(json.dumps({"EngineAssociation": "5.4"}), encoding="utf-8")
        engine = root / "UE"
        (engine / "Engine/Build/BatchFiles/Linux").mkdir(parents=True)
        (engine / "Engine/Binaries/Linux").mkdir(parents=True)
        (engine / "Engine/Build/Build.version").write_text(
            json.dumps({"MajorVersion": major, "MinorVersion": minor, "PatchVersion": 4}),
            encoding="utf-8",
        )
        (engine / "Engine/Build/BatchFiles/Linux/Build.sh").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        (engine / "Engine/Binaries/Linux/UnrealEditor").write_text("", encoding="utf-8")
        return project, engine

    def test_matching_ue54_installation_passes_preflight(self):
        with tempfile.TemporaryDirectory() as temporary:
            project, engine = self.make_installation(Path(temporary))
            report = MODULE.inspect_environment(project, engine, system="Linux")
        self.assertTrue(report["ok"], report["errors"])
        self.assertEqual(report["engine_version"], "5.4.4")
        self.assertEqual(report["target_platform"], "Linux")

    def test_engine_version_mismatch_fails_preflight(self):
        with tempfile.TemporaryDirectory() as temporary:
            project, engine = self.make_installation(Path(temporary), minor=5)
            report = MODULE.inspect_environment(project, engine, system="Linux")
        self.assertFalse(report["ok"])
        self.assertTrue(any("Expected Unreal Engine 5.4" in error for error in report["errors"]))

    def test_missing_build_launcher_and_editor_are_reported(self):
        with tempfile.TemporaryDirectory() as temporary:
            project, engine = self.make_installation(Path(temporary))
            (engine / "Engine/Build/BatchFiles/Linux/Build.sh").unlink()
            (engine / "Engine/Binaries/Linux/UnrealEditor").unlink()
            report = MODULE.inspect_environment(project, engine, system="Linux")
        self.assertFalse(report["ok"])
        self.assertTrue(any("UnrealBuildTool launcher not found" in error for error in report["errors"]))
        self.assertTrue(any("Unreal Editor executable not found" in error for error in report["errors"]))

    def test_explicit_engine_root_precedes_environment_and_ue_root_is_fallback(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            explicit = root / "explicit"
            fallback = root / "fallback"
            self.assertEqual(
                MODULE.resolve_engine_root(explicit, {"UE54_ROOT": str(fallback)}),
                explicit.resolve(),
            )
            self.assertEqual(
                MODULE.resolve_engine_root(None, {"UE_ROOT": str(fallback)}),
                fallback.resolve(),
            )

    def test_build_command_targets_editor_and_host_platform(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            project = root / "THE_LAST_SIGNAL.uproject"
            command = MODULE.build_command(root / "UE", project, system="Linux")
        self.assertTrue(Path(command[0]).as_posix().endswith("Engine/Build/BatchFiles/Linux/Build.sh"))
        self.assertEqual(command[1], "TheLastSignalEditor")
        self.assertEqual(command[2], "Linux")
        self.assertIn(f"-Project={project.resolve()}", command)
        self.assertIn("-WaitMutex", command)

    def test_windows_build_command_uses_build_bat_and_win64(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            project = root / "THE_LAST_SIGNAL.uproject"
            command = MODULE.build_command(root / "UE", project, system="Windows")
        self.assertEqual(command[:3], [
            "cmd.exe", "/c", str(root / "UE/Engine/Build/BatchFiles/Build.bat")
        ])
        self.assertIn("TheLastSignalEditor", command)
        self.assertIn("Win64", command)

    def test_macos_build_command_uses_macos_build_sh(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            command = MODULE.build_command(root / "UE", root / "THE_LAST_SIGNAL.uproject", system="Darwin")
        self.assertTrue(Path(command[0]).as_posix().endswith("Engine/Build/BatchFiles/Mac/Build.sh"))
        self.assertEqual(command[1:3], ["TheLastSignalEditor", "Mac"])

    def test_unknown_host_cannot_construct_build_command(self):
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaises(ValueError):
                MODULE.build_command(Path(temporary), Path(temporary) / "project.uproject", system="Plan9")

    def test_build_runner_returns_unrealbuildtool_exit_code(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            project = root / "THE_LAST_SIGNAL.uproject"
            calls = []

            def fake_runner(command, check=False):
                calls.append((command, check))
                return SimpleNamespace(returncode=7)

            result = MODULE.run_editor_build(
                root / "UE", project, system="Linux", runner=fake_runner
            )
        self.assertEqual(result, 7)
        self.assertEqual(len(calls), 1)
        self.assertFalse(calls[0][1])


if __name__ == "__main__":
    unittest.main()
