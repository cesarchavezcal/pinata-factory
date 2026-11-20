"""Unit tests for Issue #213: Risk-Gated Interrogate Audit, 1 Retry, and models.yml single source."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import classify_pr_risk
import validate_models
import run_log


class TestRiskGatedAuditAndVerdict(unittest.TestCase):
    def test_low_risk_skips_interrogate_and_automerges_with_reviewer_approval(self):
        """Low-risk PR skips Phase 4b interrogate and produces AUTO-MERGE with review-pr + merge-risk low + CI green."""
        stats = [{"path": "README.md", "additions": 5, "deletions": 1}]
        verdict = classify_pr_risk.compute_merge_verdict(
            stats=stats,
            ci_passed=True,
            audit_passed=False,
            auditor_model=None,
            builder_model="gemini-4-hydrogen-high",
            reviewer_approved=True,
            reviewer_model="gemini-3.8-flash-high",
            audit_proof_artifact=None,
            merge_risk_rating="low",
            checks_run=["review-pr: APPROVE (gemini-3.8-flash-high)"],
            checks_not_run=[],
        )
        self.assertEqual(verdict["status"], "AUTO-MERGE")
        self.assertTrue(verdict["verdict_line"].startswith("AUTO-MERGE"))
        self.assertIn("reviewer approved", verdict["reason"].lower())
        # Low risk must NOT require an interrogate proof artifact or flag missing audit proof
        self.assertFalse(any("missing audit proof artifact" in c.lower() for c in verdict["checks_not_run"]))

    def test_high_risk_never_automerges_and_waits_for_cesar(self):
        """High-risk PR never auto-merges, always halting with WAIT FOR CÉSAR."""
        stats = [{"path": ".github/workflows/ci.yml", "additions": 10, "deletions": 2}]
        verdict = classify_pr_risk.compute_merge_verdict(
            stats=stats,
            ci_passed=True,
            audit_passed=True,
            auditor_model="gemini-3.8-flash-high",
            builder_model="gemini-4-hydrogen-high",
            reviewer_approved=True,
            reviewer_model="gemini-3.8-flash-high",
            merge_risk_rating="low",
        )
        self.assertEqual(verdict["status"], "WAIT FOR CÉSAR")
        self.assertIn("high-risk tier", verdict["reason"].lower())

    def test_high_risk_with_passed_interrogate_audit_waits_for_cesar(self):
        """High-risk PR with valid interrogate audit and green CI halts and waits for César."""
        stats = [{"path": ".github/workflows/ci.yml", "additions": 10, "deletions": 2}]
        with tempfile.NamedTemporaryFile("w+", suffix=".json", delete=False) as tf:
            json.dump({
                "status": "RUN",
                "model": "gemini-3.8-flash-high",
                "builder": "gemini-4-hydrogen-high",
                "verdict": "PASS",
                "summary": "no verified findings",
                "reviewers": [{
                    "model": "gemini-3.8-flash-high",
                    "thread_id": "thread:audit-valid",
                    "commands": [{"command": "git diff", "output": "clean"}],
                    "findings": [],
                }],
                "findings": [],
            }, tf)
            tf.flush()
            art_path = tf.name

        try:
            verdict = classify_pr_risk.compute_merge_verdict(
                stats=stats,
                ci_passed=True,
                audit_passed=True,
                auditor_model="gemini-3.8-flash-high",
                builder_model="gemini-4-hydrogen-high",
                audit_proof_artifact=art_path,
                merge_risk_rating="medium",
            )
            self.assertEqual(verdict["status"], "WAIT FOR CÉSAR")
            self.assertIn("high-risk tier", verdict["reason"].lower())
        finally:
            Path(art_path).unlink(missing_ok=True)

    def test_high_risk_rejects_builder_as_auditor(self):
        """High-risk PR with builder == auditor is rejected immediately."""
        stats = [{"path": ".github/workflows/ci.yml", "additions": 10, "deletions": 2}]
        with tempfile.NamedTemporaryFile("w+", suffix=".json", delete=False) as tf:
            json.dump({
                "status": "RUN",
                "model": "gemini-4-hydrogen-high",
                "builder": "gemini-4-hydrogen-high",
                "verdict": "PASS",
                "summary": "self-audited",
                "reviewers": [{
                    "model": "gemini-4-hydrogen-high",
                    "thread_id": "thread:audit-invalid",
                    "commands": [{"command": "git diff", "output": "clean"}],
                    "findings": [],
                }],
                "findings": [],
            }, tf)
            tf.flush()
            art_path = tf.name

        try:
            verdict = classify_pr_risk.compute_merge_verdict(
                stats=stats,
                ci_passed=True,
                audit_passed=True,
                auditor_model="gemini-4-hydrogen-high",
                builder_model="gemini-4-hydrogen-high",
                audit_proof_artifact=art_path,
            )
            self.assertEqual(verdict["status"], "DO NOT MERGE")
            self.assertIn("builder may not mark its own work as reviewed", verdict["reason"].lower())
        finally:
            Path(art_path).unlink(missing_ok=True)


class TestModelsValidationAndSync(unittest.TestCase):
    def test_validate_models_rejects_unauthorized_models(self):
        """Unlisted models in models.yml are rejected by validate_models."""
        for unauthorized_model in ["unauthorized-model-x", "random-custom-slug"]:
            with tempfile.NamedTemporaryFile("w", suffix=".yml", delete=False) as f:
                f.write(
                    f"builder: {unauthorized_model}\n"
                    "auditor: gemini-3.8-flash-high\n"
                    "planner: gemini-4-hydrogen-high\n"
                    "epic_planner: gemini-4-hydrogen-high\n"
                    "subagents: gemini-3.8-flash-low\n"
                    "scorer: gemini-4-hydrogen-low\n"
                    "briefer: gemini-3.8-flash-low\n"
                )
                temp_models = f.name

            try:
                with self.assertRaises(ValueError) as ctx:
                    validate_models.validate_models(temp_models, str(REPO_ROOT / "models.allowed.yml"))
                self.assertIn("unauthorized model", str(ctx.exception).lower())
            finally:
                os.remove(temp_models)

    def test_validate_models_checks_config_json_sync(self):
        """validate_models fails if .factory/config.json models or retries/concurrency drift from models.yml."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            models_file = tmp / "models.yml"
            models_file.write_text(
                "builder: gemini-4-hydrogen-high\n"
                "auditor: gemini-3.8-flash-high\n"
                "planner: gemini-4-hydrogen-high\n"
                "epic_planner: gemini-4-hydrogen-high\n"
                "subagents: cursor-small\n"
                "scorer: gemini-4-hydrogen-low\n",
                encoding="utf-8",
            )
            allowed_file = tmp / "models.allowed.yml"
            shutil.copy(REPO_ROOT / "models.allowed.yml", allowed_file)

            # Case A: config.json with maxRetries 2 or drifted model
            factory_dir = tmp / ".factory"
            factory_dir.mkdir(parents=True)
            bad_config = factory_dir / "config.json"
            bad_config.write_text(json.dumps({
                "intake": {"maxConcurrency": 3},
                "builder": {"maxConcurrency": 3},
                "gates": {"maxRetries": 2},
                "models": {
                    "builderStandard": {"model": "gemini-3.8-flash-high"},
                    "interrogator": {"model": "gemini-3.8-flash-high"},
                    "planner": {"model": "gemini-4-hydrogen-high"},
                    "rework": {"maxRetries": 2},
                }
            }), encoding="utf-8")

            with self.assertRaises(ValueError) as ctx:
                validate_models.validate_config_sync(models_path=models_file, config_path=bad_config)
            err = str(ctx.exception).lower()
            self.assertTrue("drift" in err or "concurrency" in err or "retries" in err or "builder" in err)

    def test_validate_models_checks_poteto_mode_no_hardcoded_slugs(self):
        """validate_models fails if poteto-mode/SKILL.md hardcodes grok-4.7-xhigh-fast or claude-opus-5-5-xhigh."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            bad_poteto = tmp / "SKILL.md"
            bad_poteto.write_text("Defaults grok-4.7-xhigh-fast for code, claude-opus-5-5-xhigh for prose", encoding="utf-8")

            with self.assertRaises(ValueError) as ctx:
                validate_models.validate_poteto_mode_defaults(skill_path=bad_poteto)
            self.assertIn("hardcoded", str(ctx.exception).lower())

    def test_validate_models_checks_agent_files_sync(self):
        """validate_models fails if .agents/agents/* frontmatter models drift from models.yml."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            models_file = tmp / "models.yml"
            models_file.write_text(
                "builder: gemini-4-hydrogen-high\n"
                "auditor: gemini-3.8-flash-high\n"
                "planner: gemini-4-hydrogen-high\n"
                "epic_planner: gemini-4-hydrogen-high\n"
                "subagents: gemini-3.8-flash-low\n"
                "scorer: gemini-4-hydrogen-low\n"
                "briefer: gemini-3.8-flash-low\n",
                encoding="utf-8",
            )
            agents_dir = tmp / ".agents" / "agents"
            agents_dir.mkdir(parents=True)
            drifted_agent = agents_dir / "review.md"
            drifted_agent.write_text("---\nname: review\nrole: auditor\nmodel: pro\n---\n", encoding="utf-8")

            with self.assertRaises(ValueError) as ctx:
                validate_models.validate_agents_sync(models_path=models_file, agents_dir=agents_dir)
            self.assertIn("drift", str(ctx.exception).lower())


class TestRunLogExtendedSchema(unittest.TestCase):
    def test_run_log_accepts_tokens_duration_attempts_stage(self):
        """runs.jsonl schema and client record tokens, duration, attempt_count, and stage."""
        with tempfile.TemporaryDirectory() as tmpdir:
            runs_dir = Path(tmpdir)
            rec = run_log.record_run(
                issue=213,
                pr=214,
                result="merged",
                builder="gemini-4-hydrogen-high",
                auditor="gemini-3.8-flash-high",
                tokens=12500,
                duration=45.2,
                attempt_count=1,
                stage="completed",
                runs_dir=runs_dir,
            )
            self.assertEqual(rec["tokens"], 12500)
            self.assertEqual(rec["duration"], 45.2)
            self.assertEqual(rec["attempt_count"], 1)
            self.assertEqual(rec["stage"], "completed")

            # Also verify NOT RUN tokens string is allowed
            rec2 = run_log.record_run(
                issue=215,
                result="blocked",
                builder="gemini-4-hydrogen-high",
                auditor="gemini-3.8-flash-high",
                tokens="NOT RUN",
                duration=None,
                attempt_count=1,
                stage="blocked",
                runs_dir=runs_dir,
            )
            self.assertEqual(rec2["tokens"], "NOT RUN")

    def test_existing_runs_remain_valid(self):
        """All existing entries in .factory/runs/runs.jsonl remain valid under the updated schema."""
        runs_dir = REPO_ROOT / ".factory" / "runs"
        records = run_log.read_runs(runs_dir)
        self.assertGreater(len(records), 0)
        for r in records:
            run_log.validate_run_record(r)


if __name__ == "__main__":
    unittest.main()
