"""Unit tests for Merge Verdict computation and enforcement (#189 / #182).

Tests the explicit Merge verdict requirement:
- AUTO-MERGE (low-risk + CI green + independent audit passed)
- WAIT FOR CÉSAR (high-risk or normal tier, with the reason)
- DO NOT MERGE (failing or missing checks)
- Enforces: checks run vs NOT RUN (with proof)
- Enforces: merge order for stacked PRs
- Enforces: builder may not mark its own work as reviewed
- Enforces: poteto-mode tests are not a review
"""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import classify_pr_risk


class TestMergeVerdictComputation(unittest.TestCase):
    def test_auto_merge_for_low_risk_green_ci_independent_audit(self):
        stats = [{"path": "README.md", "additions": 5, "deletions": 1}]
        import tempfile
        with tempfile.NamedTemporaryFile("w+", suffix=".json", delete=False) as tf:
            json.dump({
                "status": "RUN",
                "model": "grok-4.7",
                "builder": "gemini-3.8-flash-high",
                "verdict": "PASS",
                "summary": "no verified findings",
                "reviewers": [{
                    "model": "grok-4.7",
                    "thread_id": "thread:audit-valid",
                    "commands": [{"command": "git diff", "output": "ok"}],
                    "findings": [],
                }],
                "findings": [],
            }, tf)
            tf.flush()
            art_path = tf.name

        try:
            verdict_data = classify_pr_risk.compute_merge_verdict(
                stats=stats,
                ci_passed=True,
                audit_passed=True,
                auditor_model="grok-4.7",
                builder_model="gemini-3.8-flash-high",
                checks_run=["python3 -m unittest discover tests: PASS"],
                checks_not_run=[],
                merge_order="direct on main",
                audit_proof_artifact=art_path,
            )
            self.assertEqual(verdict_data["status"], "AUTO-MERGE")
            self.assertTrue(verdict_data["verdict_line"].startswith("AUTO-MERGE"))
            self.assertIn("low-risk", verdict_data["verdict_line"].lower())
            self.assertIn("ci green", verdict_data["verdict_line"].lower())
            self.assertIn("direct on main", verdict_data["merge_order"])
        finally:
            Path(art_path).unlink(missing_ok=True)

    def test_wait_for_cesar_for_high_risk_tier(self):
        stats = [{"path": ".agents/skills/orchestrate/SKILL.md", "additions": 10, "deletions": 2}]
        verdict_data = classify_pr_risk.compute_merge_verdict(
            stats=stats,
            ci_passed=True,
            audit_passed=True,
            auditor_model="grok-4.7",
            builder_model="gemini-3.8-flash-high",
            checks_run=["python3 -m unittest discover tests: PASS"],
            checks_not_run=[],
            merge_order="PR #188 -> PR #189",
        )
        self.assertEqual(verdict_data["status"], "WAIT FOR CÉSAR")
        self.assertTrue(verdict_data["verdict_line"].startswith("WAIT FOR CÉSAR"))
        self.assertIn("high-risk", verdict_data["reason"].lower())
        self.assertEqual(verdict_data["merge_order"], "PR #188 -> PR #189")

    def test_wait_for_cesar_for_normal_risk_tier(self):
        stats = [{"path": "src/calculator.py", "additions": 40, "deletions": 20}]
        verdict_data = classify_pr_risk.compute_merge_verdict(
            stats=stats,
            ci_passed=True,
            audit_passed=True,
            auditor_model="grok-4.7",
            builder_model="gemini-3.8-flash-high",
            reviewer_approved=False,
            checks_run=["python3 -m unittest discover tests: PASS"],
            checks_not_run=[],
            merge_order="direct on main",
        )
        self.assertEqual(verdict_data["status"], "WAIT FOR CÉSAR")
        self.assertTrue(verdict_data["verdict_line"].startswith("WAIT FOR CÉSAR"))
        self.assertIn("normal", verdict_data["reason"].lower())

    def test_do_not_merge_when_ci_fails(self):
        stats = [{"path": "README.md", "additions": 2, "deletions": 1}]
        verdict_data = classify_pr_risk.compute_merge_verdict(
            stats=stats,
            ci_passed=False,
            audit_passed=True,
            auditor_model="grok-4.7",
            builder_model="gemini-3.8-flash-high",
            checks_run=[],
            checks_not_run=["ci"],
        )
        self.assertEqual(verdict_data["status"], "DO NOT MERGE")
        self.assertTrue(verdict_data["verdict_line"].startswith("DO NOT MERGE"))
        self.assertIn("failing or missing checks", verdict_data["verdict_line"].lower())
        self.assertIn("ci", verdict_data["reason"].lower())

    def test_do_not_merge_when_missing_checks(self):
        stats = [{"path": "README.md", "additions": 2, "deletions": 1}]
        verdict_data = classify_pr_risk.compute_merge_verdict(
            stats=stats,
            ci_passed=True,
            audit_passed=False,
            auditor_model=None,
            builder_model="gemini-3.8-flash-high",
            checks_run=[],
            checks_not_run=["audit"],
        )
        self.assertEqual(verdict_data["status"], "DO NOT MERGE")
        self.assertTrue(verdict_data["verdict_line"].startswith("DO NOT MERGE"))

    def test_builder_forbidden_from_marking_own_work_as_reviewed(self):
        stats = [{"path": "README.md", "additions": 2, "deletions": 1}]
        # When builder and auditor are the same model
        verdict_data = classify_pr_risk.compute_merge_verdict(
            stats=stats,
            ci_passed=True,
            audit_passed=True,
            auditor_model="gemini-3.8-flash-high",
            builder_model="gemini-3.8-flash-high",
        )
        self.assertEqual(verdict_data["status"], "DO NOT MERGE")
        self.assertIn("builder may not mark its own work as reviewed", verdict_data["reason"].lower())

    def test_builder_cannot_self_review_as_reviewer(self):
        stats = [{"path": "src/calculator.py", "additions": 60, "deletions": 10}]
        verdict_data = classify_pr_risk.compute_merge_verdict(
            stats=stats,
            ci_passed=True,
            audit_passed=True,
            auditor_model="grok-4.7",
            builder_model="gemini-3.8-flash-high",
            reviewer_approved=True,
            reviewer_model="gemini-3.8-flash-high",
        )
        self.assertEqual(verdict_data["status"], "DO NOT MERGE")
        self.assertIn("builder may not mark its own work as reviewed", verdict_data["reason"].lower())

    def test_poteto_mode_tests_are_not_a_review(self):
        stats = [{"path": "src/calculator.py", "additions": 60, "deletions": 10}]
        # Builder claims tests passed (poteto-mode tests) but has no independent audit/review
        verdict_data = classify_pr_risk.compute_merge_verdict(
            stats=stats,
            ci_passed=True,
            audit_passed=False,
            builder_tests_passed=True,
            reviewer_approved=False,
            auditor_model=None,
            builder_model="gemini-3.8-flash-high",
        )
        # Cannot be auto-merged just because builder tests pass; tests are not a review
        self.assertNotEqual(verdict_data["status"], "AUTO-MERGE")
        self.assertIn(verdict_data["status"], ["DO NOT MERGE", "WAIT FOR CÉSAR"])

    def test_checks_run_vs_not_run_and_merge_order_formatting(self):
        stats = [{"path": ".agents/skills/orchestrate/SKILL.md", "additions": 5, "deletions": 1}]
        verdict_data = classify_pr_risk.compute_merge_verdict(
            stats=stats,
            ci_passed=True,
            audit_passed=False,
            checks_run=["unittest: PASS (tests/test_models.py)"],
            checks_not_run=["audit: NOT RUN (requires multi-thread dispatcher)"],
            merge_order="PR #188 -> PR #189",
        )
        formatted = classify_pr_risk.format_merge_verdict_block(verdict_data)
        self.assertIn("## Merge verdict", formatted)
        self.assertIn("WAIT FOR CÉSAR", formatted)
        self.assertIn("Checks Run", formatted)
        self.assertIn("unittest: PASS", formatted)
        self.assertIn("Checks NOT RUN", formatted)
        self.assertIn("audit: NOT RUN", formatted)
        self.assertIn("Merge Order", formatted)
        self.assertIn("PR #188 -> PR #189", formatted)

    def test_cli_verdict_output(self):
        numstat_input = "\t".join(["5", "2", "README.md"]) + "\n"
        import tempfile
        with tempfile.NamedTemporaryFile("w+", suffix=".json", delete=False) as tf:
            json.dump({
                "status": "RUN",
                "model": "grok-4.7",
                "builder": "gemini-3.8-flash-high",
                "verdict": "PASS",
                "summary": "no verified findings",
                "reviewers": [{
                    "model": "grok-4.7",
                    "thread_id": "thread:audit-valid",
                    "commands": [{"command": "git diff", "output": "ok"}],
                    "findings": [],
                }],
                "findings": [],
            }, tf)
            tf.flush()
            art_path = tf.name

        try:
            proc = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "scripts" / "classify_pr_risk.py"),
                    "--stdin",
                    "--verdict",
                    "--ci-passed",
                    "--audit-passed",
                    "--auditor-model",
                    "grok-4.7",
                    "--builder-model",
                    "gemini-3.8-flash-high",
                    "--audit-proof-file",
                    art_path,
                ],
                input=numstat_input,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn("AUTO-MERGE", proc.stdout)
        finally:
            Path(art_path).unlink(missing_ok=True)

    def test_reviewer_approved_cannot_override_failing_audit(self):
        import tempfile
        stats = [{"path": "README.md", "additions": 2, "deletions": 1}]
        with tempfile.NamedTemporaryFile("w+", suffix=".json", delete=False) as tf:
            json.dump({
                "status": "RUN",
                "model": "grok-4.7",
                "builder": "gemini-3.8-flash-high",
                "verdict": "FAIL",
                "reviewers": [{
                    "model": "grok-4.7",
                    "thread_id": "thread:201",
                    "commands": [{"command": "pytest", "output": "FAILED"}],
                    "findings": [{"title": "Crash", "command": "pytest", "output": "FAILED"}],
                }],
                "findings": [{"title": "Crash", "command": "pytest", "output": "FAILED"}],
            }, tf)
            tf.flush()
            art_path = tf.name

        try:
            verdict_data = classify_pr_risk.compute_merge_verdict(
                stats=stats,
                ci_passed=True,
                audit_passed=True,
                auditor_model="grok-4.7",
                builder_model="gemini-3.8-flash-high",
                reviewer_approved=True,
                reviewer_model="grok-4.7",
                audit_proof_artifact=art_path,
            )
            self.assertEqual(verdict_data["status"], "DO NOT MERGE")
        finally:
            Path(art_path).unlink(missing_ok=True)

    def test_rejects_blank_reviewer_metadata_and_whitespace_command(self):
        import tempfile
        stats = [{"path": "README.md", "additions": 2, "deletions": 1}]
        with tempfile.NamedTemporaryFile("w+", suffix=".json", delete=False) as tf:
            json.dump({
                "status": "RUN",
                "model": "grok-4.7",
                "builder": "gemini-3.8-flash-high",
                "verdict": "PASS",
                "reviewers": [{
                    "model": "",
                    "thread_id": "",
                    "commands": [{"command": "   ", "output": "ok"}],
                    "findings": [],
                }],
                "findings": [],
            }, tf)
            tf.flush()
            art_path = tf.name

        try:
            verdict_data = classify_pr_risk.compute_merge_verdict(
                stats=stats,
                ci_passed=True,
                audit_passed=True,
                auditor_model="grok-4.7",
                builder_model="gemini-3.8-flash-high",
                audit_proof_artifact=art_path,
            )
            self.assertEqual(verdict_data["status"], "DO NOT MERGE")
        finally:
            Path(art_path).unlink(missing_ok=True)

    def test_rejects_self_audit_from_artifact_builder_when_arg_omitted(self):
        import tempfile
        stats = [{"path": "README.md", "additions": 2, "deletions": 1}]
        with tempfile.NamedTemporaryFile("w+", suffix=".json", delete=False) as tf:
            json.dump({
                "status": "RUN",
                "model": "gemini-3.8-flash-high",
                "builder": "gemini-3.8-flash-high",
                "verdict": "PASS",
                "reviewers": [{
                    "model": "gemini-3.8-flash-high",
                    "thread_id": "thread:self",
                    "commands": [{"command": "ls", "output": "ok"}],
                    "findings": [],
                }],
                "findings": [],
            }, tf)
            tf.flush()
            art_path = tf.name

        try:
            verdict_data = classify_pr_risk.compute_merge_verdict(
                stats=stats,
                ci_passed=True,
                audit_passed=True,
                audit_proof_artifact=art_path,
            )
            self.assertEqual(verdict_data["status"], "DO NOT MERGE")
        finally:
            Path(art_path).unlink(missing_ok=True)


class TestSkillsAndPRTemplateEnforceMergeVerdict(unittest.TestCase):
    def test_orchestrate_skill_requires_merge_verdict(self):
        path = REPO_ROOT / ".agents" / "skills" / "orchestrate" / "SKILL.md"
        content = path.read_text(encoding="utf-8")
        self.assertIn("Merge verdict", content)
        self.assertIn("AUTO-MERGE", content)
        self.assertIn("WAIT FOR CÉSAR", content)
        self.assertIn("DO NOT MERGE", content)

    def test_implement_ticket_skill_requires_merge_verdict(self):
        path = REPO_ROOT / ".agents" / "skills" / "implement-ticket" / "SKILL.md"
        content = path.read_text(encoding="utf-8")
        self.assertIn("Merge verdict", content)
        self.assertIn("AUTO-MERGE", content)
        self.assertIn("WAIT FOR CÉSAR", content)
        self.assertIn("DO NOT MERGE", content)

    def test_fix_bug_skill_requires_merge_verdict(self):
        path = REPO_ROOT / ".agents" / "skills" / "fix-bug" / "SKILL.md"
        content = path.read_text(encoding="utf-8")
        self.assertIn("Merge verdict", content)
        self.assertIn("AUTO-MERGE", content)
        self.assertIn("WAIT FOR CÉSAR", content)
        self.assertIn("DO NOT MERGE", content)

    def test_pr_template_requires_merge_verdict(self):
        path = REPO_ROOT / ".github" / "PULL_REQUEST_TEMPLATE.md"
        content = path.read_text(encoding="utf-8")
        self.assertIn("Merge verdict", content)
        self.assertIn("AUTO-MERGE", content)
        self.assertIn("WAIT FOR CÉSAR", content)
        self.assertIn("DO NOT MERGE", content)

    def test_pr_skill_requires_merge_verdict(self):
        path = REPO_ROOT / ".agents" / "skills" / "pr" / "SKILL.md"
        content = path.read_text(encoding="utf-8")
        self.assertIn("Merge verdict", content)
        self.assertIn("AUTO-MERGE", content)
        self.assertIn("WAIT FOR CÉSAR", content)
        self.assertIn("DO NOT MERGE", content)


if __name__ == "__main__":
    unittest.main()
