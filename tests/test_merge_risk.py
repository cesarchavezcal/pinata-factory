"""Unit tests for merge-risk scoring skill and runner (#196).

Tests:
1. Category weights and formula calculations:
   - Impact 2x, Verification 2x, Rollback cost 1.5x, Error detection 1x, Alignment 1x
   - ⚠️ = 3, 👀 = 2, ✅ = 1 (N/A = 1)
   - low < 1.5, medium 1.5–<2.25, high >= 2.25
2. Low-risk PR evaluation produces 'low' rating with 5 category verdicts and proof artifact.
3. High-risk PR evaluation produces 'high' rating when touching sensitive paths or lacking verification.
4. If step 2 (audit / test evidence) did not run, verification is marked poor and rating cannot be low.
5. NOT RUN path: records NOT RUN with exact reason and does not fake proof artifact.
6. Skill attribution, MIT license, Denver Technologies copyright, and Matt Pocock credit verification.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import merge_risk


class TestMergeRiskScoringMath(unittest.TestCase):
    def test_all_good_scores_low(self):
        # All ✅ (1.0) -> (2*1 + 2*1 + 1.5*1 + 1*1 + 1*1) / 7.5 = 7.5 / 7.5 = 1.0 -> low
        score, rating = merge_risk.calculate_merge_risk(
            alignment="good",
            impact="small",
            verification="good",
            rollback="low",
            error_detection="good",
        )
        self.assertAlmostEqual(score, 1.0)
        self.assertEqual(rating, "low")

    def test_all_medium_scores_medium(self):
        # All 👀 (2.0) -> (2*2 + 2*2 + 1.5*2 + 1*2 + 1*2) / 7.5 = 15.0 / 7.5 = 2.0 -> medium
        score, rating = merge_risk.calculate_merge_risk(
            alignment="decent",
            impact="medium",
            verification="decent",
            rollback="medium",
            error_detection="decent",
        )
        self.assertAlmostEqual(score, 2.0)
        self.assertEqual(rating, "medium")

    def test_all_poor_scores_high(self):
        # All ⚠️ (3.0) -> (2*3 + 2*3 + 1.5*3 + 1*3 + 1*3) / 7.5 = 22.5 / 7.5 = 3.0 -> high
        score, rating = merge_risk.calculate_merge_risk(
            alignment="poor",
            impact="large",
            verification="poor",
            rollback="high",
            error_detection="poor",
        )
        self.assertAlmostEqual(score, 3.0)
        self.assertEqual(rating, "high")

    def test_error_detection_na_counts_as_good(self):
        # N/A in error detection counts as ✅ (1.0)
        score, rating = merge_risk.calculate_merge_risk(
            alignment="good",
            impact="small",
            verification="good",
            rollback="low",
            error_detection="N/A",
        )
        self.assertAlmostEqual(score, 1.0)
        self.assertEqual(rating, "low")

    def test_threshold_boundaries(self):
        # Just below 1.5 -> low
        # e.g. Impact=2(👀), Verification=1(✅), Rollback=1(✅), ErrorDetection=1(✅), Alignment=1(✅)
        # Score = (2*2 + 2*1 + 1.5*1 + 1 + 1) / 7.5 = 9.5 / 7.5 = 1.2667 -> low
        score1, rating1 = merge_risk.calculate_merge_risk(
            alignment="good",
            impact="medium",
            verification="good",
            rollback="low",
            error_detection="good",
        )
        self.assertTrue(score1 < 1.5)
        self.assertEqual(rating1, "low")

        # 1.5 exactly:
        # (2*Impact + 2*Verification + 1.5*Rollback + Error + Alignment) = 1.5 * 7.5 = 11.25
        # Impact=2(👀), Verification=2(👀), Rollback=1(✅), Error=1(✅), Alignment=1(✅) -> (4+4+1.5+1+1)=11.5 -> 11.5/7.5 = 1.533 -> medium
        score2, rating2 = merge_risk.calculate_merge_risk(
            alignment="good",
            impact="medium",
            verification="decent",
            rollback="low",
            error_detection="good",
        )
        self.assertTrue(1.5 <= score2 < 2.25)
        self.assertEqual(rating2, "medium")

        # High threshold >= 2.25:
        # Impact=3(⚠️), Verification=3(⚠️), Rollback=2(👀), Error=1(✅), Alignment=1(✅)
        # Score = (2*3 + 2*3 + 1.5*2 + 1 + 1) / 7.5 = (6 + 6 + 3 + 1 + 1)/7.5 = 17.0 / 7.5 = 2.2667 -> high
        score3, rating3 = merge_risk.calculate_merge_risk(
            alignment="good",
            impact="large",
            verification="poor",
            rollback="medium",
            error_detection="good",
        )
        self.assertTrue(score3 >= 2.25)
        self.assertEqual(rating3, "high")


class TestMergeRiskEvaluator(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.repo_dir = Path(self.temp_dir)
        self.artifacts_dir = self.repo_dir / "artifacts" / "196"
        self.artifacts_dir.mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def _write_valid_audit(self) -> Path:
        audit_file = self.artifacts_dir / "audit.json"
        audit_file.write_text(
            json.dumps({
                "status": "RUN",
                "model": "gemini-3.8-flash-high",
                "builder": "gemini-4-hydrogen-high",
                "verdict": "PASS",
                "summary": "no verified findings",
                "reviewers": [
                    {
                        "model": "gemini-3.8-flash-high",
                        "thread_id": "thread:test",
                        "commands": [{"command": "git diff", "output": "clean"}],
                        "findings": "no verified findings",
                    }
                ],
                "findings": [],
            }),
            encoding="utf-8",
        )
        return audit_file

    def test_evaluate_low_risk_pr(self):
        # Create passing audit and test evidence proof files
        self._write_valid_audit()
        test_evidence = self.artifacts_dir / "test-evidence.txt"
        test_evidence.write_text("Ran 10 tests in 0.5s\nOK\n", encoding="utf-8")

        stats = [{"path": "docs/readme.md", "additions": 10, "deletions": 2}]

        result = merge_risk.evaluate_merge_risk(
            issue_id=196,
            stats=stats,
            artifacts_dir=self.artifacts_dir,
            title="docs: update readme",
            description="Fix typo and clarify docs",
        )

        self.assertEqual(result["status"], "RUN")
        self.assertEqual(result["rating"], "low")
        self.assertEqual(result["categories"]["impact"]["verdict"], "small")
        self.assertEqual(result["categories"]["verification"]["verdict"], "good")
        self.assertIsNotNone(result["proof_artifact"])

        # Check proof artifact file
        artifact_file = Path(result["proof_artifact"])
        self.assertTrue(artifact_file.is_file())
        saved_data = json.loads(artifact_file.read_text(encoding="utf-8"))
        self.assertEqual(saved_data["rating"], "low")
        self.assertIn("categories", saved_data)
        # Ensure numerical score is NOT in public formatted markdown output
        self.assertNotIn("score", saved_data.get("markdown_block", "").lower())

    def test_evaluate_high_risk_pr_due_to_sensitive_path(self):
        # Touches auth or CI workflow
        stats = [{"path": ".github/workflows/ci.yml", "additions": 5, "deletions": 1}]
        self._write_valid_audit()

        result = merge_risk.evaluate_merge_risk(
            issue_id=196,
            stats=stats,
            artifacts_dir=self.artifacts_dir,
            title="ci: update workflow",
            description="Change CI workflow",
        )

        self.assertEqual(result["status"], "RUN")
        self.assertEqual(result["categories"]["impact"]["verdict"], "large")
        self.assertIn(result["rating"], ["medium", "high"])
        self.assertTrue(any("workflow" in reason.lower() for reason in result["categories"]["impact"]["reasons"]))

    def test_verification_is_poor_if_step2_audit_missing(self):
        # Missing audit.json -> verification must be poor (⚠️)
        stats = [{"path": "src/feature.py", "additions": 15, "deletions": 2}]

        result = merge_risk.evaluate_merge_risk(
            issue_id=196,
            stats=stats,
            artifacts_dir=self.artifacts_dir,
            title="feat: add feature",
            description="Add feature without audit proof",
        )

        self.assertEqual(result["status"], "RUN")
        self.assertEqual(result["categories"]["verification"]["verdict"], "poor")
        self.assertIn("missing", "; ".join(result["categories"]["verification"]["reasons"]).lower())
        # With verification poor (weight 2x), rating cannot be low
        self.assertNotEqual(result["rating"], "low")

    def test_verification_is_poor_if_audit_lacks_reviewer_evidence(self):
        # Unverified stamp without reviewer commands -> verification must be poor (⚠️)
        audit_file = self.artifacts_dir / "audit.json"
        audit_file.write_text(
            json.dumps({"verdict": "PASS", "summary": "no verified findings", "findings": []}),
            encoding="utf-8",
        )
        stats = [{"path": "docs/readme.md", "additions": 5, "deletions": 1}]

        result = merge_risk.evaluate_merge_risk(
            issue_id=196,
            stats=stats,
            artifacts_dir=self.artifacts_dir,
            title="docs: update readme",
            description="Doc tweak",
        )

        self.assertEqual(result["status"], "RUN")
        self.assertEqual(result["categories"]["verification"]["verdict"], "poor")
        self.assertNotEqual(result["rating"], "low")

    def test_not_run_path_does_not_create_proof_artifact(self):
        result = merge_risk.evaluate_merge_risk(
            issue_id=196,
            artifacts_dir=self.artifacts_dir,
            can_run=False,
            not_run_reason="merge-risk disabled in configuration",
        )

        self.assertEqual(result["status"], "NOT RUN")
        self.assertIsNone(result["rating"])
        self.assertIsNone(result["proof_artifact"])
        self.assertIn("disabled", result["reason"])

        # Proof artifact must not exist
        artifact_file = self.artifacts_dir / "merge-risk.json"
        self.assertFalse(artifact_file.exists())


class TestMergeRiskSkillDocumentation(unittest.TestCase):
    def test_skill_file_exists_in_hub(self):
        skill_path = REPO_ROOT / ".agents" / "skills" / "merge-risk" / "SKILL.md"
        self.assertTrue(skill_path.is_file(), "merge-risk/SKILL.md must exist in hub")

    def test_skill_metadata_and_attributions(self):
        skill_path = REPO_ROOT / ".agents" / "skills" / "merge-risk" / "SKILL.md"
        content = skill_path.read_text(encoding="utf-8")

        self.assertIn("MIT", content)
        self.assertIn("Denver Technologies, Inc.", content)
        self.assertIn("Matt Pocock", content)
        self.assertIn("warpdotdev/common-skills", content)

        # 5 categories
        self.assertIn("Alignment", content)
        self.assertIn("Impact", content)
        self.assertIn("Verification", content)
        self.assertIn("Rollback cost", content)
        self.assertIn("Error detection", content)

        # Weights
        self.assertIn("**Impact**: 2x", content)
        self.assertIn("**Verification**: 2x", content)
        self.assertIn("**Rollback cost**: 1.5x", content)
        self.assertIn("**Error detection**: 1x", content)
        self.assertIn("**Alignment**: 1x", content)


class TestMergeRiskIntegrationWithVerdict(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.repo_dir = Path(self.temp_dir)
        self.artifacts_dir = self.repo_dir / "artifacts" / "196"
        self.artifacts_dir.mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def _write_valid_audit(self) -> Path:
        """Audit proof satisfying #195: reviewer != builder, with command + output evidence."""
        audit_file = self.artifacts_dir / "audit.json"
        audit_file.write_text(
            json.dumps({
                "status": "RUN",
                "model": "gemini-4-hydrogen",
                "builder": "gemini-3.8-flash",
                "verdict": "PASS",
                "summary": "no verified findings",
                "reviewers": [
                    {
                        "model": "gemini-4-hydrogen",
                        "thread_id": "thread:test",
                        "commands": [{"command": "git diff", "output": "clean"}],
                        "findings": "no verified findings",
                    }
                ],
                "findings": [],
            }),
            encoding="utf-8",
        )
        return audit_file

    def test_low_risk_proof_artifact_enables_auto_merge(self):
        import classify_pr_risk

        mr_file = self.artifacts_dir / "merge-risk.json"
        mr_file.write_text(
            json.dumps({
                "rating": "low",
                "categories": {
                    "alignment": {"verdict": "good", "emoji": "✅", "reasons": ["matches ticket"]},
                    "impact": {"verdict": "small", "emoji": "✅", "reasons": ["safe path"]},
                    "verification": {"verdict": "good", "emoji": "✅", "reasons": ["verified"]},
                    "rollback": {"verdict": "low", "emoji": "✅", "reasons": ["two-way door"]},
                    "error_detection": {"verdict": "good", "emoji": "✅", "reasons": ["covered"]},
                },
            }),
            encoding="utf-8",
        )

        audit_file = self._write_valid_audit()

        verdict_data = classify_pr_risk.compute_merge_verdict(
            stats=[{"path": "README.md", "additions": 2, "deletions": 1}],
            ci_passed=True,
            audit_passed=True,
            auditor_model="gemini-4-hydrogen",
            builder_model="gemini-3.8-flash",
            audit_proof_artifact=audit_file,
            merge_risk_proof_artifact=mr_file,
        )

        self.assertEqual(verdict_data["status"], "AUTO-MERGE")
        self.assertEqual(verdict_data["merge_risk_rating"], "low")
        self.assertIn("merge-risk: PASS", verdict_data["checks_run"][-1])

        block = classify_pr_risk.format_merge_verdict_block(verdict_data)
        self.assertIn("- **Merge Risk**: low", block)
        self.assertIn("- **Alignment**: good ✅", block)
        self.assertIn("- **Impact**: small ✅", block)
        self.assertIn("- **Verification**: good ✅", block)
        self.assertIn("- **Rollback cost**: low ✅", block)
        self.assertIn("- **Error detection**: good ✅", block)

    def test_high_risk_proof_artifact_halts_with_wait_for_cesar(self):
        import classify_pr_risk

        mr_file = self.artifacts_dir / "merge-risk.json"
        mr_file.write_text(
            json.dumps({
                "rating": "high",
                "categories": {
                    "alignment": {"verdict": "good", "emoji": "✅", "reasons": ["matches ticket"]},
                    "impact": {"verdict": "large", "emoji": "⚠️", "reasons": ["sensitive auth path"]},
                    "verification": {"verdict": "poor", "emoji": "⚠️", "reasons": ["missing e2e proof"]},
                    "rollback": {"verdict": "high", "emoji": "⚠️", "reasons": ["migration"]},
                    "error_detection": {"verdict": "poor", "emoji": "⚠️", "reasons": ["swallowed error"]},
                },
            }),
            encoding="utf-8",
        )

        audit_file = self._write_valid_audit()

        verdict_data = classify_pr_risk.compute_merge_verdict(
            stats=[{"path": "auth/token.py", "additions": 50, "deletions": 10}],
            ci_passed=True,
            audit_passed=True,
            auditor_model="gemini-4-hydrogen",
            builder_model="gemini-3.8-flash",
            audit_proof_artifact=audit_file,
            merge_risk_proof_artifact=mr_file,
        )

        self.assertEqual(verdict_data["status"], "WAIT FOR CÉSAR")
        self.assertIn("high", verdict_data["verdict_line"].lower())

    def test_missing_merge_risk_proof_artifact_marks_not_run_and_blocks_merge(self):
        import classify_pr_risk

        missing_mr_file = self.artifacts_dir / "nonexistent_merge_risk.json"
        verdict_data = classify_pr_risk.compute_merge_verdict(
            stats=[{"path": "README.md", "additions": 2, "deletions": 1}],
            ci_passed=True,
            audit_passed=True,
            auditor_model="gemini-4-hydrogen",
            builder_model="gemini-3.8-flash",
            audit_proof_artifact=self._write_valid_audit(),
            merge_risk_proof_artifact=missing_mr_file,
        )

        self.assertEqual(verdict_data["status"], "DO NOT MERGE")
        self.assertIsNone(verdict_data["merge_risk_rating"])
        self.assertIn("missing merge-risk proof", verdict_data["reason"].lower())
        self.assertTrue(any("missing merge-risk proof" in c.lower() for c in verdict_data["checks_not_run"]))

    def test_cli_execution_with_merge_risk_flags(self):
        mr_file = self.artifacts_dir / "merge-risk.json"
        mr_file.write_text(
            json.dumps({
                "rating": "low",
                "categories": {
                    "alignment": {"verdict": "good", "emoji": "✅", "reasons": ["clean"]},
                    "impact": {"verdict": "small", "emoji": "✅", "reasons": ["isolated"]},
                    "verification": {"verdict": "good", "emoji": "✅", "reasons": ["tested"]},
                    "rollback": {"verdict": "low", "emoji": "✅", "reasons": ["reversible"]},
                    "error_detection": {"verdict": "good", "emoji": "✅", "reasons": ["monitored"]},
                },
            }),
            encoding="utf-8",
        )

        audit_file = self._write_valid_audit()
        numstat_input = "2\t1\tREADME.md\n"
        proc = subprocess.run(
            [
                sys.executable,
                str(REPO_ROOT / "scripts" / "classify_pr_risk.py"),
                "--stdin",
                "--verdict",
                "--ci-passed",
                "--audit-passed",
                "--auditor-model",
                "gemini-4-hydrogen",
                "--builder-model",
                "gemini-3.8-flash",
                "--audit-proof-file",
                str(audit_file),
                "--merge-risk-proof-file",
                str(mr_file),
            ],
            input=numstat_input,
            capture_output=True,
            text=True,
            check=True,
        )

        self.assertIn("AUTO-MERGE", proc.stdout)
        self.assertIn("**Merge Risk**: low", proc.stdout)
        self.assertIn("**Alignment**: good ✅", proc.stdout)
        self.assertIn("merge-risk: PASS", proc.stdout)


if __name__ == "__main__":
    unittest.main()

