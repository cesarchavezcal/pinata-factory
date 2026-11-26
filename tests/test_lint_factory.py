import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
LINTER_PATH = ROOT_DIR / "scripts" / "lint_factory.py"


def _run_linter(
    *args: str, cwd: Path = ROOT_DIR
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(LINTER_PATH), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )


def _write_minimal_valid_repo(root: Path) -> None:
    pro_slug = "gemini" + "-4-hydrogen-high"
    flash_slug = "gemini" + "-3.8-flash-high"
    (root / "models.allowed.yml").write_text(
        f"models:\n  - {pro_slug}\n  - {flash_slug}\n",
        encoding="utf-8",
    )
    (root / "models.yml").write_text(
        f"builder: {pro_slug}\n"
        f"auditor: {flash_slug}\n"
        f"planner: {pro_slug}\n"
        f"epic_planner: {pro_slug}\n"
        f"subagents: {flash_slug}\n"
        f"scorer: {flash_slug}\n"
        f"briefer: {flash_slug}\n",
        encoding="utf-8",
    )
    (root / ".factory").mkdir(parents=True, exist_ok=True)
    (root / ".factory" / "config.json").write_text(
        json.dumps(
            {
                "intake": {"maxConcurrency": 1},
                "builder": {"maxConcurrency": 1},
                "gates": {"maxRetries": 1},
                "models": {"rework": {"maxRetries": 1}},
            }
        ),
        encoding="utf-8",
    )
    (root / ".factory" / "work-item.schema.json").write_text(
        json.dumps(
            {
                "properties": {
                    "retryCount": {"type": "integer", "minimum": 0, "maximum": 1}
                }
            }
        ),
        encoding="utf-8",
    )
    agents_dir = root / ".agents" / "agents"
    agents_dir.mkdir(parents=True, exist_ok=True)
    (agents_dir / "work.md").write_text(
        "---\nname: work\nrole: builder\nmodel: pro\n---\n",
        encoding="utf-8",
    )
    (agents_dir / "review.md").write_text(
        "---\nname: review\nrole: auditor\nmodel: flash\n---\n",
        encoding="utf-8",
    )


class TestLintFactory(unittest.TestCase):
    def test_list_rules_includes_subzero001_through_009(self) -> None:
        result = _run_linter("--list-rules")
        self.assertEqual(result.returncode, 0, result.stderr)
        for idx in range(1, 10):
            self.assertIn(f"SUBZERO00{idx}", result.stdout)

    def test_subzero001_006_008_detect_historical_model_path_and_drift_bugs(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            _write_minimal_valid_repo(tmp)

            bad_script = tmp / "scripts" / "bad.py"
            bad_script.parent.mkdir(parents=True, exist_ok=True)
            bad_slug = "claude" + "-3-5-sonnet"
            bad_user_path = "/User" + "s/alice/.t3/bin/t3"
            bad_script.write_text(
                f'MODEL = "{bad_slug}"\nBIN = "{bad_user_path}"\n',
                encoding="utf-8",
            )

            bad_skill = tmp / ".agents" / "skills" / "demo" / "SKILL.md"
            bad_skill.parent.mkdir(parents=True, exist_ok=True)
            bad_skill.write_text(
                "---\nname: demo\ndescription: demo\n---\nSee [missing](../ghost-skill/SKILL.md).\n",
                encoding="utf-8",
            )

            (tmp / ".factory" / "work-item.schema.json").write_text(
                json.dumps(
                    {
                        "properties": {
                            "retryCount": {"type": "integer", "minimum": 0, "maximum": 2}
                        }
                    }
                ),
                encoding="utf-8",
            )

            res = _run_linter(
                "--root",
                str(tmp),
                "--rules",
                "SUBZERO001,SUBZERO006,SUBZERO008",
                "--json",
            )
            self.assertNotEqual(res.returncode, 0, "Expected lint failure on injected violations")
            payload = json.loads(res.stdout)
            rule_ids = {item["rule_id"] for item in payload["violations"]}
            self.assertEqual(rule_ids, {"SUBZERO001", "SUBZERO006", "SUBZERO008"})
            for item in payload["violations"]:
                self.assertIn("Fix:", item["formatted"])
                self.assertRegex(item["formatted"], r"^[^:]+:\d+: ")

    def test_subzero002_003_009_detect_gh_bypass_shared_state_writes_and_workflow_injection(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            _write_minimal_valid_repo(tmp)

            gh_caller = tmp / "scripts" / "rogue_gh.py"
            gh_caller.parent.mkdir(parents=True, exist_ok=True)
            gh_caller.write_text(
                'import subprocess\nsubprocess.run(["gh", "pr", "review", "1", "--approve"])\n',
                encoding="utf-8",
            )

            gateway = tmp / "scripts" / "gh_gateway.py"
            gateway.write_text(
                'import subprocess\nsubprocess.run(["gh", "pr", "view", "1"])\n',
                encoding="utf-8",
            )

            state_writer = tmp / "scripts" / "rogue_state.py"
            state_writer.write_text(
                'from pathlib import Path\nPath(".factory/memory/patterns.json").write_text("{}")\n',
                encoding="utf-8",
            )

            wf_dir = tmp / ".github" / "workflows"
            wf_dir.mkdir(parents=True, exist_ok=True)
            (wf_dir / "bad.yml").write_text(
                "name: bad\n"
                "jobs:\n"
                "  check:\n"
                "    runs-on: ubuntu-latest\n"
                "    steps:\n"
                "      - name: unsafe\n"
                "        run: |\n"
                '          echo "${{ github.event.pull_request.title }}"\n'
                "      - name: safe\n"
                "        env:\n"
                "          PR_TITLE: ${{ github.event.pull_request.title }}\n"
                "        run: |\n"
                '          echo "$PR_TITLE"\n',
                encoding="utf-8",
            )

            token_prefix = "ghp" + "_"
            fake_secret = token_prefix + ("A" * 24)
            (tmp / "scripts" / "leaked.py").write_text(
                f'TOKEN = "{fake_secret}"\n',
                encoding="utf-8",
            )

            res = _run_linter(
                "--root",
                str(tmp),
                "--rules",
                "SUBZERO002,SUBZERO003,SUBZERO009",
                "--json",
            )
            self.assertNotEqual(res.returncode, 0, "Expected lint failure on SUBZERO002/003/009 violations")
            payload = json.loads(res.stdout)
            violations = payload["violations"]
            rule_ids = {item["rule_id"] for item in violations}
            self.assertEqual(rule_ids, {"SUBZERO002", "SUBZERO003", "SUBZERO009"})
            paths = {item["path"] for item in violations}
            self.assertIn("scripts/rogue_gh.py", paths)
            self.assertNotIn("scripts/gh_gateway.py", paths)
            self.assertIn("scripts/rogue_state.py", paths)
            self.assertIn(".github/workflows/bad.yml", paths)
            self.assertIn("scripts/leaked.py", paths)
            wf_lines = [item["line"] for item in violations if item["path"] == ".github/workflows/bad.yml"]
            self.assertEqual(wf_lines, [8])

    def test_subzero004_005_007_detect_noise_comments_swallowed_errors_and_prose_pinning(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            _write_minimal_valid_repo(tmp)

            noisy_py = tmp / "scripts" / "noisy.py"
            noisy_py.parent.mkdir(parents=True, exist_ok=True)
            exit_zero = "exit" + ": 0"
            noisy_py.write_text(
                "def run(flag: bool) -> str:\n"
                "    # 1. Compute result\n"
                '    tag = "# 2. Not a comment inside string"\n'
                "    # return old_value\n"
                "    try:\n"
                "        return tag if flag else ''\n"
                "    except Exception:\n"
                "        pass\n"
                f'    return "" or "{exit_zero}"\n',
                encoding="utf-8",
            )

            noisy_js = tmp / "docs" / "metrics.js"
            noisy_js.parent.mkdir(parents=True, exist_ok=True)
            noisy_js.write_text(
                "// Phase 1: Render chart\nconst x = 1;\n",
                encoding="utf-8",
            )

            pinning_test = tmp / "tests" / "test_docs_pin.py"
            pinning_test.parent.mkdir(parents=True, exist_ok=True)
            pinning_test.write_text(
                "import unittest\n"
                "from pathlib import Path\n"
                "class TestDocs(unittest.TestCase):\n"
                "    def test_pins_heading(self) -> None:\n"
                '        doc = Path("AGENTS.md").read_text(encoding="utf-8")\n'
                '        self.assertIn("Exact Heading", doc)\n'
                "    def test_preserves_mit_license_and_secrets(self) -> None:\n"
                '        doc = Path("AGENTS.md").read_text(encoding="utf-8")\n'
                '        self.assertIn("MIT", doc)\n'
                '        self.assertIn("Denver Technologies", doc)\n'
                '        self.assertNotIn("ghp_", doc)\n',
                encoding="utf-8",
            )

            res = _run_linter(
                "--root",
                str(tmp),
                "--rules",
                "SUBZERO004,SUBZERO005,SUBZERO007",
                "--json",
            )
            self.assertNotEqual(res.returncode, 0, "Expected lint failure on SUBZERO004/005/007")
            payload = json.loads(res.stdout)
            violations = payload["violations"]
            rule_ids = {item["rule_id"] for item in violations}
            self.assertEqual(rule_ids, {"SUBZERO004", "SUBZERO005", "SUBZERO007"})

            py_comment_lines = [
                item["line"]
                for item in violations
                if item["rule_id"] == "SUBZERO004" and item["path"] == "scripts/noisy.py"
            ]
            self.assertEqual(py_comment_lines, [2, 4])

            pin_lines = [
                item["line"]
                for item in violations
                if item["rule_id"] == "SUBZERO007"
            ]
            self.assertEqual(pin_lines, [6])

    def test_default_pr1_ci_profile_passes_on_clean_repo(self) -> None:
        res = _run_linter("--json")
        self.assertEqual(res.returncode, 0, f"PR-1 CI profile failed:\n{res.stdout}\n{res.stderr}")
        payload = json.loads(res.stdout)
        self.assertTrue(payload["passed"])
        self.assertEqual(payload["violations"], [])

    def test_skills_catalog_and_index_pass_subzero006(self) -> None:
        res = _run_linter("--rules", "SUBZERO006", "--json", "SKILLS.md", "SKILL-INDEX.md")
        self.assertEqual(
            res.returncode,
            0,
            f"SUBZERO006 failed on SKILLS.md / SKILL-INDEX.md:\n{res.stdout}\n{res.stderr}",
        )
        payload = json.loads(res.stdout)
        self.assertTrue(payload["passed"])
        self.assertEqual(payload["violations"], [])

    def test_ci_workflow_wires_linter_typing_and_formal_verify(self) -> None:
        ci_text = (ROOT_DIR / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("formal-verify:", ci_text)
        self.assertIn("lint_factory.py", ci_text)
        self.assertIn("test -x scripts/lint_factory.py", ci_text)
        self.assertIn("mypy --strict", ci_text)
        self.assertIn("ruff check", ci_text)
        self.assertIn("tla2tools.jar", ci_text)
        self.assertIn("playwright", ci_text)

    def test_subzero001_and_008_support_grok_4_7_templates_and_catch_legacy_or_extra_review_drift(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            _write_minimal_valid_repo(tmp)

            gem_med = "gemini" + "-4-neon-medium"
            gem_high = "gemini" + "-4-neon-high"
            gem_xhigh = "gemini" + "-4-neon-xhigh"
            gem_low = "gemini" + "-4-neon-low"
            gem_h_low = "gemini" + "-4-hydrogen-low"
            grok_low = "grok" + "-4.7-low"
            grok_high = "grok" + "-4.7-high"

            (tmp / "models.allowed.yml").write_text(
                f"models:\n  - {gem_med}\n  - {gem_high}\n  - {gem_xhigh}\n  - {gem_low}\n  - {gem_h_low}\n  - {grok_low}\n  - {grok_high}\n",
                encoding="utf-8",
            )
            (tmp / "models.yml").write_text(
                f"builder: {gem_med}\n"
                f"auditor: {gem_high}\n"
                f"planner: {gem_xhigh}\n"
                f"epic_planner: {gem_xhigh}\n"
                f"subagents: {grok_low}\n"
                f"scorer: {grok_low}\n"
                f"briefer: {grok_low}\n"
                f"extra_review: {grok_high}\n",
                encoding="utf-8",
            )
            (tmp / "models.templates.yml").write_text(
                "default_template: gemini\n"
                "templates:\n"
                "  gemini:\n"
                "    description: Gemini\n"
                "    roles:\n"
                f"      builder: {gem_med}\n"
                f"      auditor: {gem_high}\n"
                f"      planner: {gem_xhigh}\n"
                f"      epic_planner: {gem_xhigh}\n"
                f"      subagents: {gem_low}\n"
                f"      scorer: {gem_h_low}\n"
                f"      briefer: {gem_low}\n"
                "  grok:\n"
                "    description: Grok\n"
                "    roles:\n"
                f"      builder: {grok_low}\n"
                f"      auditor: {grok_high}\n"
                f"      planner: {grok_high}\n"
                f"      epic_planner: {grok_high}\n"
                f"      subagents: {grok_low}\n"
                f"      scorer: {grok_low}\n"
                f"      briefer: {grok_low}\n"
                "  gemini-grok:\n"
                "    description: Hybrid\n"
                "    roles:\n"
                f"      builder: {gem_med}\n"
                f"      auditor: {gem_high}\n"
                f"      planner: {gem_xhigh}\n"
                f"      epic_planner: {gem_xhigh}\n"
                f"      subagents: {grok_low}\n"
                f"      scorer: {grok_low}\n"
                f"      briefer: {grok_low}\n"
                f"      extra_review: {grok_high}\n",
                encoding="utf-8",
            )
            (tmp / ".factory" / "config.json").write_text(
                json.dumps(
                    {
                        "intake": {"maxConcurrency": 1},
                        "builder": {"maxConcurrency": 1},
                        "gates": {"maxRetries": 1},
                        "models": {
                            "rework": {"maxRetries": 1},
                            "builderStandard": {"model": gem_med},
                            "interrogator": {"model": gem_high},
                            "planner": {"model": gem_xhigh},
                            "extraReview": {"model": grok_high},
                        },
                    }
                ),
                encoding="utf-8",
            )
            agents_dir = tmp / ".agents" / "agents"
            (agents_dir / "work.md").write_text("---\nname: work\nrole: builder\nmodel: pro\n---\n", encoding="utf-8")
            (agents_dir / "review.md").write_text("---\nname: review\nrole: auditor\nmodel: pro\n---\n", encoding="utf-8")

            clean_res = _run_linter("--root", str(tmp), "--rules", "SUBZERO001,SUBZERO008", "--json")
            self.assertEqual(clean_res.returncode, 0, f"Expected clean lint, got:\n{clean_res.stdout}\n{clean_res.stderr}")

            (tmp / "models.yml").write_text(
                f"builder: {gem_med}\n"
                f"auditor: {gem_high}\n"
                f"planner: {gem_xhigh}\n"
                f"epic_planner: {gem_xhigh}\n"
                f"subagents: {gem_low}\n"
                f"scorer: {gem_h_low}\n"
                f"briefer: {gem_low}\n",
                encoding="utf-8",
            )
            stale_res = _run_linter("--root", str(tmp), "--rules", "SUBZERO008", "--json")
            self.assertNotEqual(stale_res.returncode, 0)
            stale_payload = json.loads(stale_res.stdout)
            self.assertTrue(
                any("extraReview" in v["error"] for v in stale_payload["violations"]),
                f"Expected stale extraReview violation, got: {stale_payload}",
            )

            bad_tpl_text = (tmp / "models.templates.yml").read_text(encoding="utf-8").replace(
                f"      extra_review: {grok_high}",
                f"      extra_review: {gem_med}",
            )
            (tmp / "models.templates.yml").write_text(bad_tpl_text, encoding="utf-8")
            tpl_err_res = _run_linter("--root", str(tmp), "--rules", "SUBZERO008", "--json")
            self.assertNotEqual(tpl_err_res.returncode, 0)
            tpl_err_payload = json.loads(tpl_err_res.stdout)
            self.assertTrue(
                any("extra_review matches builder" in v["error"] for v in tpl_err_payload["violations"]),
                f"Expected extra_review matches builder violation, got: {tpl_err_payload}",
            )

            (tmp / "models.allowed.yml").write_text(
                f"models:\n  - {gem_med}\n  - {gem_high}\n  - {gem_xhigh}\n  - {gem_low}\n  - {gem_h_low}\n  - {grok_low}\n  - {grok_high}\n  - {'grok' + '-2'}\n  - {'grok' + '-beta'}\n",
                encoding="utf-8",
            )
            (tmp / "scripts").mkdir(parents=True, exist_ok=True)
            (tmp / "scripts" / "hardcoded_grok.py").write_text(f'MODEL = "{grok_low}"\n', encoding="utf-8")
            legacy_res = _run_linter("--root", str(tmp), "--rules", "SUBZERO001", "--json")
            self.assertNotEqual(legacy_res.returncode, 0)
            legacy_payload = json.loads(legacy_res.stdout)
            legacy_paths = {v["path"] for v in legacy_payload["violations"]}
            self.assertIn("models.allowed.yml", legacy_paths)
            self.assertIn("scripts/hardcoded_grok.py", legacy_paths)
            self.assertNotIn("models.templates.yml", legacy_paths)

    def test_lint_factory_is_executable(self) -> None:
        import os
        self.assertTrue(os.access(LINTER_PATH, os.X_OK), "scripts/lint_factory.py must have executable bit set")


if __name__ == "__main__":
    unittest.main()
