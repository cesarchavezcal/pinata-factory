import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
FORMAL_DIR = ROOT_DIR / "formal"


def _find_working_java() -> str:
    candidates: list[str] = []
    if env_java := os.environ.get("JAVA_BIN"):
        candidates.append(env_java)
    if path_java := shutil.which("java"):
        candidates.append(path_java)
    candidates.extend(
        [
            "/opt/homebrew/opt/openjdk@17/bin/java",
            "/opt/homebrew/opt/openjdk/bin/java",
            "/usr/local/opt/openjdk@17/bin/java",
        ]
    )
    for candidate in candidates:
        if not Path(candidate).exists():
            continue
        probe = subprocess.run(
            [candidate, "-version"],
            capture_output=True,
            text=True,
            check=False,
        )
        if probe.returncode == 0:
            return candidate
    raise RuntimeError(
        "Working Java 17+ runtime not found. Install openjdk@17 or set JAVA_BIN."
    )


def _find_tla2tools_jar() -> Path:
    candidates: list[Path] = []
    if env_jar := os.environ.get("TLA2TOOLS_JAR"):
        candidates.append(Path(env_jar))
    candidates.extend(
        [
            Path("/tmp/tla2tools.jar"),
            Path.home() / ".cache" / "tlaplus" / "tla2tools.jar",
        ]
    )
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(
        "tla2tools.jar not found. Set TLA2TOOLS_JAR or download v1.7.4 to ~/.cache/tlaplus/tla2tools.jar."
    )


def run_tlc(spec_path: Path, cfg_path: Path) -> subprocess.CompletedProcess[str]:
    java_bin = _find_working_java()
    jar_path = _find_tla2tools_jar()
    with tempfile.TemporaryDirectory() as metadir:
        return subprocess.run(
            [
                java_bin,
                "-XX:+UseParallelGC",
                "-cp",
                str(jar_path),
                "tlc2.TLC",
                "-cleanup",
                "-workers",
                "1",
                "-metadir",
                metadir,
                "-config",
                str(cfg_path),
                str(spec_path),
            ],
            cwd=spec_path.parent,
            capture_output=True,
            text=True,
            check=False,
        )


def _extract_ci_tlc_runner() -> str:
    ci_text = (ROOT_DIR / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    match = re.search(r"python3 -c '\n(.*?)\n\s*'\n", ci_text, flags=re.DOTALL)
    if match is None:
        raise AssertionError("Missing inline Python TLC runner in .github/workflows/ci.yml")
    return textwrap.dedent(match.group(1))


class TestFormalSmoke(unittest.TestCase):
    def test_smoke_files_exist(self) -> None:
        self.assertTrue((FORMAL_DIR / "SmokeExample.tla").is_file(), "formal/SmokeExample.tla missing")
        self.assertTrue((FORMAL_DIR / "SmokeExample.cfg").is_file(), "formal/SmokeExample.cfg missing")
        self.assertTrue((FORMAL_DIR / "SmokeBugReplay.cfg").is_file(), "formal/SmokeBugReplay.cfg missing")

    def test_smoke_bug_replay_fails_with_invariant_violation(self) -> None:
        spec = FORMAL_DIR / "SmokeExample.tla"
        bug_cfg = FORMAL_DIR / "SmokeBugReplay.cfg"
        self.assertTrue(spec.is_file(), f"Missing spec: {spec}")
        self.assertTrue(bug_cfg.is_file(), f"Missing bug-replay config: {bug_cfg}")

        result = run_tlc(spec, bug_cfg)
        combined = result.stdout + "\n" + result.stderr
        self.assertNotEqual(result.returncode, 0, f"Expected bug replay to fail TLC:\n{combined}")
        self.assertIn("Invariant", combined, f"Expected invariant violation in TLC output:\n{combined}")
        self.assertIn("violated", combined.lower(), f"Expected 'violated' in TLC output:\n{combined}")

    def test_smoke_main_spec_passes(self) -> None:
        spec = FORMAL_DIR / "SmokeExample.tla"
        main_cfg = FORMAL_DIR / "SmokeExample.cfg"
        self.assertTrue(spec.is_file(), f"Missing spec: {spec}")
        self.assertTrue(main_cfg.is_file(), f"Missing main config: {main_cfg}")

        result = run_tlc(spec, main_cfg)
        combined = result.stdout + "\n" + result.stderr
        self.assertEqual(result.returncode, 0, f"Expected main spec to pass TLC:\n{combined}")
        self.assertIn("No error has been found", combined, f"Expected clean TLC pass:\n{combined}")

    def test_ci_formal_verify_runner_executes_against_relative_formal_dir(self) -> None:
        runner_code = _extract_ci_tlc_runner()
        env = os.environ.copy()
        env["TLA2TOOLS_JAR"] = str(_find_tla2tools_jar())
        java_dir = str(Path(_find_working_java()).parent)
        env["PATH"] = f"{java_dir}{os.pathsep}{env.get('PATH', '')}"

        result = subprocess.run(
            [sys.executable, "-c", runner_code],
            cwd=ROOT_DIR,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        combined = result.stdout + "\n" + result.stderr
        self.assertEqual(result.returncode, 0, f"CI formal-verify runner failed:\n{combined}")
        self.assertIn("OK (expected invariant violation caught): formal/SmokeBugReplay.cfg", result.stdout)
        self.assertIn("OK (passed TLC): formal/SmokeExample.cfg", result.stdout)


if __name__ == "__main__":
    unittest.main()
