"""Unit tests for Phase 4b Independent Adversarial Interrogate Audit (#195).

Tests:
1. $orchestrate runs $interrogate on the PR diff automatically after poteto-mode build.
2. Reviewer model resolved from models.yml (auditor: grok-4.7) and differs from builder (gemini-3.8-flash-high).
3. Findings saved as proof artifact (command + output per finding, or 'no verified findings').
4. Merge verdict counts audit as RUN only when proof artifact exists.
5. If reviewer agents can't start (T3 thread can't spawn sub-agents, or model unavailable),
   marked NOT RUN with exact reason, never faked.
6. RUN and NOT RUN paths covered.
"""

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

import run_audit
import classify_pr_risk


class TestInterrogateAuditRunner(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.repo_dir = Path(self.temp_dir)
        self.artifacts_dir = self.repo_dir / "artifacts" / "195"
        self.artifacts_dir.mkdir(parents=True, exist_ok=True)

        self.models_path = self.repo_dir / "models.yml"
        self.models_path.write_text(
            "builder: gemini-3.8-flash-high\n"
            "auditor: grok-4.7\n"
            "planner: gemini-3.8-flash-high\n"
            "epic_planner: gemini-3.8-flash-high\n"
            "subagents: cursor-small\n"
            "scorer: gemini-3.8-flash-low\n",
            encoding="utf-8",
        )

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_model_resolution_enforces_auditor_differs_from_builder(self):
        models = run_audit.resolve_audit_models(models_path=self.models_path)
        self.assertEqual(models["auditor"], "grok-4.7")
        self.assertEqual(models["builder"], "gemini-3.8-flash-high")
        self.assertNotEqual(models["auditor"], models["builder"])

    def test_model_resolution_fails_if_auditor_equals_builder(self):
        bad_models = self.repo_dir / "bad_models.yml"
        bad_models.write_text(
            "builder: gemini-3.8-flash-high\n"
            "auditor: gemini-3.8-flash-high\n",
            encoding="utf-8",
        )
        with self.assertRaises(run_audit.AuditConfigurationError):
            run_audit.resolve_audit_models(models_path=bad_models)

    def test_not_run_when_reviewer_agents_cannot_start(self):
        result = run_audit.run_interrogate_audit(
            issue_id=195,
            repo_root=self.repo_dir,
            models_path=self.models_path,
            artifacts_dir=self.artifacts_dir,
            can_spawn_agents=False,
            spawn_error_reason="T3 thread cannot spawn sub-agents: subagent orchestration unavailable",
        )
        self.assertEqual(result["status"], "NOT RUN")
        self.assertIsNone(result["verdict"])
        self.assertIn("cannot spawn sub-agents", result["reason"])
        self.assertIsNone(result["proof_artifact"])
        # Proof artifact must NOT be created when audit is NOT RUN
        artifact_file = self.artifacts_dir / "audit.json"
        self.assertFalse(artifact_file.exists())

    def test_not_run_when_auditor_model_unavailable(self):
        result = run_audit.run_interrogate_audit(
            issue_id=195,
            repo_root=self.repo_dir,
            models_path=self.models_path,
            artifacts_dir=self.artifacts_dir,
            can_spawn_agents=True,
            model_available=False,
            spawn_error_reason="Model grok-4.7 unavailable in current session",
        )
        self.assertEqual(result["status"], "NOT RUN")
        self.assertIsNone(result["verdict"])
        self.assertIn("unavailable", result["reason"])
        self.assertIsNone(result["proof_artifact"])

    def test_run_path_produces_proof_artifact_with_no_findings(self):
        result = run_audit.run_interrogate_audit(
            issue_id=195,
            repo_root=self.repo_dir,
            models_path=self.models_path,
            artifacts_dir=self.artifacts_dir,
            can_spawn_agents=True,
            model_available=True,
            adversary_findings=[],  # 0 findings survive run proof
        )
        self.assertEqual(result["status"], "RUN")
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual(result["summary"], "no verified findings")
        self.assertIsNotNone(result["proof_artifact"])

        artifact_file = Path(result["proof_artifact"])
        self.assertTrue(artifact_file.is_file())

        data = json.loads(artifact_file.read_text(encoding="utf-8"))
        self.assertEqual(data["model"], "grok-4.7")
        self.assertEqual(data["builder"], "gemini-3.8-flash-high")
        self.assertEqual(data["verdict"], "PASS")
        self.assertEqual(data["summary"], "no verified findings")
        self.assertEqual(data["findings"], [])

    def test_run_path_produces_proof_artifact_with_verified_findings(self):
        findings = [
            {
                "title": "Uncaught NoneType on empty diff",
                "command": "python3 -c 'import foo; foo.process(None)'",
                "output": "AttributeError: 'NoneType' object has no attribute 'items'",
                "breaks_intent": "Crashes on null input contrary to ticket requirement",
            }
        ]
        result = run_audit.run_interrogate_audit(
            issue_id=195,
            repo_root=self.repo_dir,
            models_path=self.models_path,
            artifacts_dir=self.artifacts_dir,
            can_spawn_agents=True,
            model_available=True,
            adversary_findings=findings,
        )
        self.assertEqual(result["status"], "RUN")
        self.assertEqual(result["verdict"], "FAIL")
        self.assertIn("1 verified finding", result["summary"])

        artifact_file = Path(result["proof_artifact"])
        self.assertTrue(artifact_file.is_file())

        data = json.loads(artifact_file.read_text(encoding="utf-8"))
        self.assertEqual(data["verdict"], "FAIL")
        self.assertEqual(len(data["findings"]), 1)
        self.assertEqual(data["findings"][0]["command"], findings[0]["command"])
        self.assertEqual(data["findings"][0]["output"], findings[0]["output"])

    def test_merge_verdict_counts_audit_as_run_only_when_artifact_exists(self):
        stats = [{"path": "README.md", "additions": 2, "deletions": 1}]
        missing_artifact = self.artifacts_dir / "nonexistent_audit.json"

        # Case A: Artifact does not exist -> audit cannot count as RUN
        verdict_data = classify_pr_risk.compute_merge_verdict(
            stats=stats,
            ci_passed=True,
            audit_passed=True,  # Caller erroneously claims True
            auditor_model="grok-4.7",
            builder_model="gemini-3.8-flash-high",
            audit_proof_artifact=missing_artifact,
        )
        self.assertEqual(verdict_data["status"], "DO NOT MERGE")
        self.assertIn("missing", verdict_data["reason"].lower())

        # Case B: Artifact exists with PASS and verified findings proof -> counts as RUN
        real_artifact = self.artifacts_dir / "audit.json"
        real_artifact.write_text(
            json.dumps({
                "model": "grok-4.7",
                "builder": "gemini-3.8-flash-high",
                "verdict": "PASS",
                "summary": "no verified findings",
                "findings": [],
            }),
            encoding="utf-8",
        )
        verdict_data = classify_pr_risk.compute_merge_verdict(
            stats=stats,
            ci_passed=True,
            audit_passed=True,
            auditor_model="grok-4.7",
            builder_model="gemini-3.8-flash-high",
            audit_proof_artifact=real_artifact,
        )
        self.assertEqual(verdict_data["status"], "AUTO-MERGE")
        self.assertIn("independent audit passed", verdict_data["verdict_line"].lower())

    def test_cli_run_audit_not_run_path(self):
        env = dict(os.environ)
        env["AUDIT_CAN_SPAWN_AGENTS"] = "0"
        env["AUDIT_SPAWN_ERROR_REASON"] = "T3 thread cannot spawn sub-agents: environment restricted"
        proc = subprocess.run(
            [
                sys.executable,
                str(REPO_ROOT / "scripts" / "run_audit.py"),
                "--issue",
                "195",
                "--repo-root",
                str(self.repo_dir),
                "--models-file",
                str(self.models_path),
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertIn("Audit Status: NOT RUN", proc.stdout)
        self.assertIn("environment restricted", proc.stdout)

    def test_cli_classify_pr_risk_with_audit_proof_file(self):
        real_artifact = self.artifacts_dir / "audit.json"
        real_artifact.write_text(
            json.dumps({
                "model": "grok-4.7",
                "builder": "gemini-3.8-flash-high",
                "verdict": "PASS",
                "summary": "no verified findings",
                "findings": [],
            }),
            encoding="utf-8",
        )
        numstat_input = "\t".join(["5", "2", "README.md"]) + "\n"
        proc = subprocess.run(
            [
                sys.executable,
                str(REPO_ROOT / "scripts" / "classify_pr_risk.py"),
                "--stdin",
                "--verdict",
                "--ci-passed",
                "--builder-model",
                "gemini-3.8-flash-high",
                "--audit-proof-file",
                str(real_artifact),
            ],
            input=numstat_input,
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("AUTO-MERGE", proc.stdout)
        self.assertIn("audit: PASS", proc.stdout)

    def test_gitignore_allows_proof_files_to_be_committed(self):
        # Verification that proof files under artifacts/<id>/ are not ignored (#195)
        proof_files = [
            "artifacts/195/test-evidence.txt",
            "artifacts/195/audit.json",
            "artifacts/195/verify.md",
            "artifacts/195/plan.md",
            "artifacts/195/context.md",
            "artifacts/195/screenshot.png",
        ]
        res = subprocess.run(
            ["git", "check-ignore"] + proof_files,
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        # returncode != 0 means none of the proof files are ignored
        self.assertEqual(res.returncode, 1, f"Proof files unexpectedly ignored: {res.stdout}")
        self.assertEqual(res.stdout.strip(), "")

    def test_gitignore_still_ignores_non_proof_artifacts(self):
        non_proof_files = [
            "artifacts/scratch.bin",
            "artifacts/195/temp.tmp",
            "artifacts/195/debug.log",
        ]
        res = subprocess.run(
            ["git", "check-ignore"] + non_proof_files,
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 0)
        for f in non_proof_files:
            self.assertIn(f, res.stdout)


if __name__ == "__main__":
    unittest.main()


