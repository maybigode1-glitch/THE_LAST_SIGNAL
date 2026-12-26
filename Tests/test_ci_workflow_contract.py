"""Regression checks for cross-platform native-test CI configuration."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = (ROOT / ".github" / "workflows" / "validation.yml").read_text(encoding="utf-8")
CMAKE = (ROOT / "Tests" / "CMakeLists.txt").read_text(encoding="utf-8")


class CiWorkflowContractTests(unittest.TestCase):
    def test_native_suite_runs_on_linux_and_windows(self):
        self.assertIn("runs-on: ${{ matrix.os }}", WORKFLOW)
        self.assertRegex(
            WORKFLOW,
            r"(?m)^\s+os:\s*\[ubuntu-latest,\s*windows-latest\]\s*$",
        )

    def test_multiconfiguration_build_and_ctest_select_debug(self):
        self.assertIn(
            "cmake --build build/native-tests --config Debug --parallel 2",
            WORKFLOW,
        )
        self.assertIn(
            "ctest --test-dir build/native-tests --build-config Debug --output-on-failure",
            WORKFLOW,
        )

    def test_undefined_behavior_sanitizer_remains_enabled_for_gcc_and_clang(self):
        self.assertIn("-DTLS_ENABLE_UBSAN=ON", WORKFLOW)
        self.assertIn('CMAKE_CXX_COMPILER_ID MATCHES "GNU|Clang"', CMAKE)

    def test_msvc_keeps_warnings_as_errors(self):
        self.assertIn("if(MSVC)", CMAKE)
        self.assertIn("/W4 /WX /permissive-", CMAKE)


if __name__ == "__main__":
    unittest.main()
