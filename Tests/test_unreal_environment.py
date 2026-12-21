import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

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

    def make_editor_automation_fixture(self, root: Path):
        project = root / "THE_LAST_SIGNAL.uproject"
        project.write_text(json.dumps({"EngineAssociation": "5.4"}), encoding="utf-8")
        engine = root / "UE"
        editor_cmd = engine / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
        editor_cmd.parent.mkdir(parents=True)
        editor_cmd.write_text("", encoding="utf-8")
        scripts = root / "Scripts"
        scripts.mkdir()
        map_script = scripts / "create_relay_station_map.py"
        qa_script = scripts / "qa_relay_station.py"
        map_script.write_text("# fixture\\n", encoding="utf-8")
        qa_script.write_text("# fixture\\n", encoding="utf-8")
        saved = root / "Saved"
        map_asset = root / "Content/Maps/LVL_RelayStation01.umap"
        generation_report = saved / MODULE.GENERATION_REPORT_NAME
        qa_report = saved / MODULE.QA_REPORT_NAME
        return project, engine, editor_cmd, map_script, qa_script, map_asset, generation_report, qa_report

    def write_generation_report(self, path: Path, *, map_package: str = MODULE.MAP_PACKAGE):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "passed": True,
            "map": MODULE.MAP_OBJECT,
            "map_package": map_package,
            "generated_actor_labels": sorted(MODULE.REQUIRED_GENERATED_ACTOR_LABELS) + ["RS01_AUTO_Floor"],
        }), encoding="utf-8")

    def write_qa_report(self, path: Path, *, passed: bool = True, checks=None):
        path.parent.mkdir(parents=True, exist_ok=True)
        if checks is None:
            checks = {name: passed for name in MODULE.REQUIRED_QA_CHECKS}
        path.write_text(json.dumps({
            "passed": passed,
            "map": MODULE.MAP_PACKAGE,
            "checks": checks,
        }), encoding="utf-8")

    def test_editor_script_command_keeps_project_and_script_paths_in_single_arguments(self):
        with tempfile.TemporaryDirectory(prefix="project with spaces ") as temporary:
            root = Path(temporary)
            editor_cmd = root / "UE/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
            project = root / "THE_LAST_SIGNAL.uproject"
            script = root / "Scripts/create_relay_station_map.py"
            command = MODULE.editor_script_command(editor_cmd, project, script)
        self.assertEqual(command[0], str(editor_cmd.resolve()))
        self.assertEqual(command[1], str(project.resolve()))
        self.assertEqual(command[2], f'-ExecutePythonScript="{script.resolve()}"')

    def test_editor_map_qa_runs_generation_then_qa_and_checks_fresh_reports(self):
        with tempfile.TemporaryDirectory(prefix="project with spaces ") as temporary:
            project, engine, _cmd, map_script, qa_script, map_asset, generation_report, qa_report = self.make_editor_automation_fixture(Path(temporary))
            calls = []

            def fake_runner(command, check=False):
                calls.append((command, check))
                script_arg = next(arg for arg in command if arg.startswith("-ExecutePythonScript="))
                script_path = script_arg.split("=", 1)[1].strip('"')
                if script_path.endswith("create_relay_station_map.py"):
                    map_asset.parent.mkdir(parents=True, exist_ok=True)
                    map_asset.write_text("fixture map", encoding="utf-8")
                    self.write_generation_report(generation_report)
                else:
                    self.write_qa_report(qa_report)
                return SimpleNamespace(returncode=0)

            result = MODULE.run_editor_map_qa(engine, project, system="Windows", runner=fake_runner)

        self.assertEqual(result, 0)
        self.assertEqual(len(calls), 2)
        self.assertTrue(all(check is False for _command, check in calls))
        self.assertEqual(calls[0][0][2], f'-ExecutePythonScript="{map_script.resolve()}"')
        self.assertEqual(calls[1][0][2], f'-ExecutePythonScript="{qa_script.resolve()}"')

    def test_editor_map_qa_clears_stale_reports_before_each_editor_process(self):
        with tempfile.TemporaryDirectory() as temporary:
            project, engine, _cmd, _map_script, _qa_script, map_asset, generation_report, qa_report = self.make_editor_automation_fixture(Path(temporary))
            generation_report.parent.mkdir(parents=True, exist_ok=True)
            generation_report.write_text('{"passed":true}', encoding="utf-8")
            qa_report.write_text('{"passed":true}', encoding="utf-8")
            calls = []

            def fake_runner(command, check=False):
                calls.append(command)
                script_arg = next(arg for arg in command if arg.startswith("-ExecutePythonScript="))
                script_path = script_arg.split("=", 1)[1].strip('"')
                if script_path.endswith("create_relay_station_map.py"):
                    self.assertFalse(generation_report.exists())
                    self.assertFalse(qa_report.exists())
                    map_asset.parent.mkdir(parents=True, exist_ok=True)
                    map_asset.write_text("fixture map", encoding="utf-8")
                    self.write_generation_report(generation_report)
                else:
                    self.assertFalse(qa_report.exists())
                    self.write_qa_report(qa_report)
                return SimpleNamespace(returncode=0)

            result = MODULE.run_editor_map_qa(engine, project, system="Windows", runner=fake_runner)

        self.assertEqual(result, 0)
        self.assertEqual(len(calls), 2)

    def test_editor_map_qa_stops_when_generation_process_fails(self):
        with tempfile.TemporaryDirectory() as temporary:
            project, engine, _cmd, _map_script, _qa_script, _map_asset, _generation_report, _qa_report = self.make_editor_automation_fixture(Path(temporary))
            calls = []

            def fake_runner(command, check=False):
                calls.append(command)
                return SimpleNamespace(returncode=7)

            result = MODULE.run_editor_map_qa(engine, project, system="Windows", runner=fake_runner)

        self.assertEqual(result, 7)
        self.assertEqual(len(calls), 1)

    def test_editor_map_qa_rejects_missing_generation_marker(self):
        with tempfile.TemporaryDirectory() as temporary:
            project, engine, _cmd, _map_script, _qa_script, map_asset, _generation_report, _qa_report = self.make_editor_automation_fixture(Path(temporary))

            def fake_runner(_command, check=False):
                map_asset.parent.mkdir(parents=True, exist_ok=True)
                map_asset.write_text("fixture map", encoding="utf-8")
                return SimpleNamespace(returncode=0)

            result = MODULE.run_editor_map_qa(engine, project, system="Windows", runner=fake_runner)

        self.assertEqual(result, 4)

    def test_editor_map_qa_rejects_wrong_generation_map_package(self):
        with tempfile.TemporaryDirectory() as temporary:
            project, engine, _cmd, _map_script, _qa_script, map_asset, generation_report, _qa_report = self.make_editor_automation_fixture(Path(temporary))

            def fake_runner(_command, check=False):
                map_asset.parent.mkdir(parents=True, exist_ok=True)
                map_asset.write_text("fixture map", encoding="utf-8")
                self.write_generation_report(generation_report, map_package="/Game/Maps/Unexpected")
                return SimpleNamespace(returncode=0)

            result = MODULE.run_editor_map_qa(engine, project, system="Windows", runner=fake_runner)

        self.assertEqual(result, 4)

    def test_editor_map_qa_rejects_missing_required_generated_actor_label(self):
        with tempfile.TemporaryDirectory() as temporary:
            project, engine, _cmd, _map_script, _qa_script, map_asset, generation_report, _qa_report = self.make_editor_automation_fixture(Path(temporary))

            def fake_runner(_command, check=False):
                map_asset.parent.mkdir(parents=True, exist_ok=True)
                map_asset.write_text("fixture map", encoding="utf-8")
                self.write_generation_report(generation_report)
                report = json.loads(generation_report.read_text(encoding="utf-8"))
                report["generated_actor_labels"].remove(
                    next(iter(MODULE.REQUIRED_GENERATED_ACTOR_LABELS))
                )
                generation_report.write_text(json.dumps(report), encoding="utf-8")
                return SimpleNamespace(returncode=0)

            result = MODULE.run_editor_map_qa(
                engine, project, system="Windows", runner=fake_runner
            )

        self.assertEqual(result, 4)

    def test_editor_map_qa_rejects_duplicate_generated_actor_labels(self):
        with tempfile.TemporaryDirectory() as temporary:
            project, engine, _cmd, _map_script, _qa_script, map_asset, generation_report, _qa_report = self.make_editor_automation_fixture(Path(temporary))

            def fake_runner(_command, check=False):
                map_asset.parent.mkdir(parents=True, exist_ok=True)
                map_asset.write_text("fixture map", encoding="utf-8")
                self.write_generation_report(generation_report)
                report = json.loads(generation_report.read_text(encoding="utf-8"))
                report["generated_actor_labels"].append(
                    report["generated_actor_labels"][0]
                )
                generation_report.write_text(json.dumps(report), encoding="utf-8")
                return SimpleNamespace(returncode=0)

            result = MODULE.run_editor_map_qa(
                engine, project, system="Windows", runner=fake_runner
            )

        self.assertEqual(result, 4)

    def test_editor_map_qa_rejects_non_object_generation_report(self):
        with tempfile.TemporaryDirectory() as temporary:
            project, engine, _cmd, _map_script, _qa_script, map_asset, generation_report, _qa_report = self.make_editor_automation_fixture(Path(temporary))

            def fake_runner(_command, check=False):
                map_asset.parent.mkdir(parents=True, exist_ok=True)
                map_asset.write_text("fixture map", encoding="utf-8")
                generation_report.parent.mkdir(parents=True, exist_ok=True)
                generation_report.write_text("[]", encoding="utf-8")
                return SimpleNamespace(returncode=0)

            result = MODULE.run_editor_map_qa(engine, project, system="Windows", runner=fake_runner)

        self.assertEqual(result, 4)

    def test_editor_map_qa_rejects_non_object_qa_report(self):
        with tempfile.TemporaryDirectory() as temporary:
            project, engine, _cmd, _map_script, _qa_script, map_asset, generation_report, qa_report = self.make_editor_automation_fixture(Path(temporary))
            calls = []

            def fake_runner(command, check=False):
                calls.append(command)
                script_path = next(arg for arg in command if arg.startswith("-ExecutePythonScript=")).split("=", 1)[1].strip('"')
                if script_path.endswith("create_relay_station_map.py"):
                    map_asset.parent.mkdir(parents=True, exist_ok=True)
                    map_asset.write_text("fixture map", encoding="utf-8")
                    self.write_generation_report(generation_report)
                else:
                    qa_report.parent.mkdir(parents=True, exist_ok=True)
                    qa_report.write_text("[]", encoding="utf-8")
                return SimpleNamespace(returncode=0)

            result = MODULE.run_editor_map_qa(engine, project, system="Windows", runner=fake_runner)

        self.assertEqual(result, 5)
        self.assertEqual(len(calls), 2)

    def test_editor_map_qa_rejects_incomplete_qa_check_set(self):
        with tempfile.TemporaryDirectory() as temporary:
            project, engine, _cmd, _map_script, _qa_script, map_asset, generation_report, qa_report = self.make_editor_automation_fixture(Path(temporary))
            calls = []

            def fake_runner(command, check=False):
                calls.append(command)
                script_path = next(
                    arg for arg in command if arg.startswith("-ExecutePythonScript=")
                ).split("=", 1)[1].strip('"')
                if script_path.endswith("create_relay_station_map.py"):
                    map_asset.parent.mkdir(parents=True, exist_ok=True)
                    map_asset.write_text("fixture map", encoding="utf-8")
                    self.write_generation_report(generation_report)
                else:
                    self.write_qa_report(qa_report, checks={"correct_map_open": True})
                return SimpleNamespace(returncode=0)

            result = MODULE.run_editor_map_qa(
                engine, project, system="Windows", runner=fake_runner
            )

        self.assertEqual(result, 5)
        self.assertEqual(len(calls), 2)

    def test_editor_map_qa_rejects_failed_json_even_when_editor_exits_zero(self):
        with tempfile.TemporaryDirectory() as temporary:
            project, engine, _cmd, _map_script, _qa_script, map_asset, generation_report, qa_report = self.make_editor_automation_fixture(Path(temporary))
            calls = []

            def fake_runner(command, check=False):
                calls.append(command)
                script_arg = next(arg for arg in command if arg.startswith("-ExecutePythonScript="))
                script_path = script_arg.split("=", 1)[1].strip('"')
                if script_path.endswith("create_relay_station_map.py"):
                    map_asset.parent.mkdir(parents=True, exist_ok=True)
                    map_asset.write_text("fixture map", encoding="utf-8")
                    self.write_generation_report(generation_report)
                else:
                    self.write_qa_report(qa_report, passed=False)
                return SimpleNamespace(returncode=0)

            result = MODULE.run_editor_map_qa(engine, project, system="Windows", runner=fake_runner)

        self.assertEqual(result, 5)
        self.assertEqual(len(calls), 2)

    def test_editor_map_qa_rejects_missing_editor_cmd_before_launch(self):
        with tempfile.TemporaryDirectory() as temporary:
            project, engine, editor_cmd, _map_script, _qa_script, _map_asset, _generation_report, _qa_report = self.make_editor_automation_fixture(Path(temporary))
            editor_cmd.unlink()
            calls = []
            result = MODULE.run_editor_map_qa(
                engine, project, system="Windows",
                runner=lambda *args, **kwargs: calls.append(args) or SimpleNamespace(returncode=0),
            )
        self.assertEqual(result, 2)
        self.assertEqual(calls, [])

    def test_editor_map_qa_rejects_non_windows_hosts(self):
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(ValueError, "requires Windows"):
                MODULE.run_editor_map_qa(Path(temporary), Path(temporary) / "project.uproject", system="Linux")

    def test_build_and_qa_checks_editor_cmd_before_starting_build(self):
        with tempfile.TemporaryDirectory() as temporary:
            engine = Path(temporary) / "UE"
            (engine / "Engine/Binaries/Win64").mkdir(parents=True)
            with (
                patch.object(MODULE, "inspect_environment", return_value={"ok": True, "errors": [], "project_file": "fixture.uproject", "engine_root": str(engine), "engine_version": "5.4.4"}),
                patch.object(MODULE.platform, "system", return_value="Windows"),
                patch.object(MODULE, "run_editor_build") as build,
            ):
                result = MODULE.main([
                    "--engine-root", str(engine), "--build-and-qa"
                ])
        self.assertEqual(result, 2)
        build.assert_not_called()

    def test_editor_script_command_preserves_paths_with_spaces(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "UE Install With Spaces"
            project = root / "Project Folder" / "THE_LAST_SIGNAL.uproject"
            script = root / "Project Folder" / "Scripts" / "relay station qa.py"
            editor_cmd = root / "Engine" / "Binaries" / "Win64" / "UnrealEditor-Cmd.exe"

            command = MODULE.editor_script_command(editor_cmd, project, script)

        self.assertEqual(command[0], str(editor_cmd.resolve()))
        self.assertEqual(command[1], str(project.resolve()))
        self.assertEqual(
            command[2],
            f'-ExecutePythonScript="{script.resolve()}"',
        )

    def test_build_runner_reports_oserror_when_unrealbuildtool_cannot_launch(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            project = root / "THE_LAST_SIGNAL.uproject"

            def failing_runner(_command, check=False):
                raise OSError("permission denied")

            with patch("builtins.print") as output:
                result = MODULE.run_editor_build(
                    root / "UE", project, system="Linux", runner=failing_runner
                )

        self.assertEqual(result, 6)
        self.assertTrue(any(
            "could not launch UnrealBuildTool" in str(call)
            for call in output.call_args_list
        ))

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
