"""Unit tests for Phase 4b Independent Adversarial Interrogate Audit (#195).

Tests:
1. $orchestrate runs $interrogate on the PR diff automatically after poteto-mode build.
2. Reviewer model resolved from models.yml (auditor: gemini-4-neon-high) and differs from builder (gemini-3.8-flash-high).
3. Reviewer execution evidence (model, thread_id, commands, outputs) is strictly required.
4. Missing reviewer evidence produces NOT RUN, never PASS.
5. Findings saved as proof artifact (command + output per finding, or 'no verified findings').
6. Merge verdict counts audit as RUN only when valid proof artifact exists with reviewer commands.
7. If reviewer agents can't start (T3 thread can't spawn sub-agents, or model unavailable),
   marked NOT RUN with exact reason, never faked.
8. Gitignore allows proof artifacts to be tracked while ignoring scratch files.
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
import validate_pr_proof


class TestInterrogateAuditRunner(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.repo_dir = Path(self.temp_dir)
        self.artifacts_dir = self.repo_dir / "artifacts" / "195"
        self.artifacts_dir.mkdir(parents=True, exist_ok=True)

        self.models_path = self.repo_dir / "models.yml"
        self.models_path.write_text(
            "builder: gemini-3.8-flash-high\n"
            "auditor: gemini-4-neon-high\n"
            "planner: gemini-3.8-flash-high\n"
            "epic_planner: gemini-3.8-flash-high\n"
            "subagents: gemini-3.8-flash-low\n"
            "scorer: gemini-3.8-flash-low\n",
            encoding="utf-8",
        )

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_model_resolution_enforces_auditor_differs_from_builder(self):
        models = run_audit.resolve_audit_models(models_path=self.models_path)
        self.assertEqual(models["auditor"], "gemini-4-neon-high")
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
            spawn_error_reason="Model gemini-4-neon-high unavailable in current session",
        )
        self.assertEqual(result["status"], "NOT RUN")
        self.assertIsNone(result["verdict"])
        self.assertIn("unavailable", result["reason"])
        self.assertIsNone(result["proof_artifact"])

    def test_missing_reviewer_evidence_means_not_run_never_pass(self):
        """Invariant: missing reviewer evidence MUST produce NOT RUN and NEVER default to PASS."""
        # 1. No evidence passed at all
        result = run_audit.run_interrogate_audit(
            issue_id=195,
            repo_root=self.repo_dir,
            models_path=self.models_path,
            artifacts_dir=self.artifacts_dir,
            can_spawn_agents=True,
            model_available=True,
            reviewers_evidence=None,
        )
        self.assertEqual(result["status"], "NOT RUN")
        self.assertIsNone(result["verdict"])
        self.assertIn("Missing reviewer evidence", result["reason"])
        self.assertNotEqual(result["verdict"], "PASS")

        # 2. Reviewer passed but has empty commands list
        empty_cmds_evidence = [
            {
                "model": "gemini-4-neon-high",
                "thread_id": "thread:123",
                "commands": [],
                "findings": "no verified findings",
            }
        ]
        result2 = run_audit.run_interrogate_audit(
            issue_id=195,
            repo_root=self.repo_dir,
            models_path=self.models_path,
            artifacts_dir=self.artifacts_dir,
            reviewers_evidence=empty_cmds_evidence,
        )
        self.assertEqual(result2["status"], "NOT RUN")
        self.assertIsNone(result2["verdict"])
        self.assertNotEqual(result2["verdict"], "PASS")

    def test_run_path_produces_proof_artifact_with_no_findings(self):
        reviewer_evidence = [
            {
                "model": "gemini-4-neon-high",
                "thread_id": "thread:delegated-task:audit-195",
                "commands": [
                    {
                        "command": "git diff origin/main...HEAD",
                        "output": "diff --git a/scripts/run_audit.py ...",
                    },
                    {
                        "command": "python3 -m unittest discover tests",
                        "output": "OK",
                    },
                ],
                "findings": "no verified findings",
            }
        ]
        result = run_audit.run_interrogate_audit(
            issue_id=195,
            repo_root=self.repo_dir,
            models_path=self.models_path,
            artifacts_dir=self.artifacts_dir,
            reviewers_evidence=reviewer_evidence,
        )
        self.assertEqual(result["status"], "RUN")
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual(result["summary"], "no verified findings")
        self.assertIsNotNone(result["proof_artifact"])

        artifact_file = Path(result["proof_artifact"])
        self.assertTrue(artifact_file.is_file())

        data = json.loads(artifact_file.read_text(encoding="utf-8"))
        self.assertEqual(data["status"], "RUN")
        self.assertEqual(data["model"], "gemini-4-neon-high")
        self.assertEqual(data["builder"], "gemini-3.8-flash-high")
        self.assertEqual(data["verdict"], "PASS")
        self.assertEqual(data["summary"], "no verified findings")
        self.assertEqual(data["reviewer_thread_id"], "thread:delegated-task:audit-195")
        self.assertEqual(len(data["reviewers"]), 1)
        self.assertEqual(len(data["reviewers"][0]["commands"]), 2)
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
        reviewer_evidence = [
            {
                "model": "gemini-4-neon-high",
                "thread_id": "thread:delegated-task:audit-195",
                "commands": [
                    {
                        "command": "git diff origin/main...HEAD",
                        "output": "diff content",
                    }
                ],
                "findings": findings,
            }
        ]
        result = run_audit.run_interrogate_audit(
            issue_id=195,
            repo_root=self.repo_dir,
            models_path=self.models_path,
            artifacts_dir=self.artifacts_dir,
            reviewers_evidence=reviewer_evidence,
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

    def test_merge_verdict_counts_audit_as_run_only_when_artifact_has_reviewer_commands(self):
        stats = [{"path": "README.md", "additions": 2, "deletions": 1}]
        missing_artifact = self.artifacts_dir / "nonexistent_audit.json"

        # Case A: Missing artifact -> DO NOT MERGE
        verdict_data = classify_pr_risk.compute_merge_verdict(
            stats=stats,
            ci_passed=True,
            audit_passed=True,
            auditor_model="gemini-4-neon-high",
            builder_model="gemini-3.8-flash-high",
            audit_proof_artifact=missing_artifact,
        )
        self.assertEqual(verdict_data["status"], "DO NOT MERGE")
        self.assertIn("missing", verdict_data["reason"].lower())

        # Case B: Artifact without reviewer commands -> NOT RUN / DO NOT MERGE
        fake_artifact = self.artifacts_dir / "fake_audit.json"
        fake_artifact.write_text(
            json.dumps({
                "status": "RUN",
                "model": "gemini-4-neon-high",
                "builder": "gemini-3.8-flash-high",
                "verdict": "PASS",
                "summary": "no verified findings",
                "reviewers": [],
                "findings": [],
            }),
            encoding="utf-8",
        )
        verdict_data = classify_pr_risk.compute_merge_verdict(
            stats=stats,
            ci_passed=True,
            audit_passed=True,
            auditor_model="gemini-4-neon-high",
            builder_model="gemini-3.8-flash-high",
            audit_proof_artifact=fake_artifact,
        )
        self.assertEqual(verdict_data["status"], "DO NOT MERGE")
        self.assertTrue(any("missing reviewer commands" in c.lower() for c in verdict_data["checks_not_run"]))

        # Case C: Real artifact with commands -> AUTO-MERGE
        real_artifact = self.artifacts_dir / "real_audit.json"
        real_artifact.write_text(
            json.dumps({
                "status": "RUN",
                "model": "gemini-4-neon-high",
                "builder": "gemini-3.8-flash-high",
                "verdict": "PASS",
                "summary": "no verified findings",
                "reviewers": [
                    {
                        "model": "gemini-4-neon-high",
                        "thread_id": "thread:1",
                        "commands": [{"command": "git diff", "output": "clean"}],
                        "findings": "no verified findings",
                    }
                ],
                "findings": [],
            }),
            encoding="utf-8",
        )
        verdict_data = classify_pr_risk.compute_merge_verdict(
            stats=stats,
            ci_passed=True,
            audit_passed=True,
            auditor_model="gemini-4-neon-high",
            builder_model="gemini-3.8-flash-high",
            audit_proof_artifact=real_artifact,
        )
        self.assertEqual(verdict_data["status"], "AUTO-MERGE")

    def test_validate_pr_proof_rejects_audit_without_commands(self):
        fake_audit = self.artifacts_dir / "audit.json"
        fake_audit.write_text(
            json.dumps({
                "status": "RUN",
                "model": "gemini-4-neon-high",
                "builder": "gemini-3.8-flash-high",
                "verdict": "PASS",
                "summary": "no verified findings",
                "reviewers": [],
                "findings": [],
            }),
            encoding="utf-8",
        )
        with self.assertRaises(validate_pr_proof.ProofValidationError):
            validate_pr_proof.validate_pr_proof(
                pr_body=f"- [audit.json]({fake_audit})",
                repo_root=self.repo_dir,
                models_path=self.models_path,
                artifacts_dir=self.artifacts_dir,
            )

    def test_non_json_proof_artifact_rejects_auto_merge(self):
        """Proof artifact with corrupt/non-JSON content must NOT be accepted as passed audit."""
        non_json_file = self.artifacts_dir / "corrupt_audit.json"
        non_json_file.write_text("this is not json\nno verified findings\n", encoding="utf-8")
        stats = [{"path": "README.md", "additions": 2, "deletions": 1}]
        verdict_data = classify_pr_risk.compute_merge_verdict(
            stats=stats,
            ci_passed=True,
            audit_passed=True,
            auditor_model="gemini-4-neon-high",
            builder_model="gemini-3.8-flash-high",
            audit_proof_artifact=non_json_file,
        )
        self.assertEqual(verdict_data["status"], "DO NOT MERGE")
        self.assertTrue(any("invalid json" in c.lower() for c in verdict_data["checks_not_run"]))

    def test_pass_verdict_with_breaking_findings_rejects_auto_merge(self):
        """Proof artifact that claims PASS but contains breaking findings must be rejected."""
        inconsistent_file = self.artifacts_dir / "inconsistent_audit.json"
        inconsistent_file.write_text(
            json.dumps({
                "status": "RUN",
                "model": "gemini-4-neon-high",
                "builder": "gemini-3.8-flash-high",
                "verdict": "PASS",
                "summary": "claimed pass",
                "reviewers": [
                    {
                        "model": "gemini-4-neon-high",
                        "thread_id": "thread:1",
                        "commands": [{"command": "git diff", "output": "clean"}],
                    }
                ],
                "findings": [
                    {
                        "title": "Breaking defect",
                        "command": "python3 crash.py",
                        "output": "Crash",
                    }
                ],
            }),
            encoding="utf-8",
        )
        stats = [{"path": "README.md", "additions": 2, "deletions": 1}]
        verdict_data = classify_pr_risk.compute_merge_verdict(
            stats=stats,
            ci_passed=True,
            audit_passed=True,
            auditor_model="gemini-4-neon-high",
            builder_model="gemini-3.8-flash-high",
            audit_proof_artifact=inconsistent_file,
        )
        self.assertEqual(verdict_data["status"], "DO NOT MERGE")
        self.assertTrue(any("breaking finding(s)" in c.lower() for c in verdict_data["checks_not_run"]))

    def test_gitignore_allows_proof_files_to_be_committed(self):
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


    def test_dict_finding_on_reviewer_fails_audit_and_rejects_auto_merge(self):
        ev_data = {
            "model": "gemini-4-neon-high",
            "thread_id": "thread:audit-probe",
            "commands": [{"command": "python3 crash.py", "output": "Traceback: boom"}],
            "findings": {
                "title": "crash",
                "command": "python3 crash.py",
                "output": "Traceback: boom",
                "breaks_intent": "Crashes on the ticket path",
            },
        }
        res = run_audit.run_interrogate_audit(
            issue_id=195,
            repo_root=self.repo_dir,
            models_path=self.models_path,
            artifacts_dir=self.artifacts_dir,
            reviewers_evidence=[ev_data],
        )
        self.assertEqual(res["status"], "RUN")
        self.assertEqual(res["verdict"], "FAIL")
        self.assertEqual(len(res["findings"]), 1)

        art_file = Path(res["proof_artifact"])
        self.assertTrue(art_file.is_file())

        stats = [{"path": "README.md", "additions": 2, "deletions": 1}]
        verdict_data = classify_pr_risk.compute_merge_verdict(
            stats=stats,
            ci_passed=True,
            audit_passed=True,
            auditor_model="gemini-4-neon-high",
            builder_model="gemini-3.8-flash-high",
            audit_proof_artifact=art_file,
        )
        self.assertEqual(verdict_data["status"], "DO NOT MERGE")
        self.assertTrue(any("breaking finding(s)" in c.lower() for c in verdict_data["checks_not_run"]))

    def test_audit_passed_without_proof_file_rejects_auto_merge(self):
        stats = [{"path": "README.md", "additions": 2, "deletions": 1}]
        verdict_data = classify_pr_risk.compute_merge_verdict(
            stats=stats,
            ci_passed=True,
            audit_passed=True,
            auditor_model="gemini-4-neon-high",
            builder_model="gemini-3.8-flash-high",
            audit_proof_artifact=None,
        )
        self.assertEqual(verdict_data["status"], "DO NOT MERGE")
        self.assertTrue(any("missing audit proof artifact" in c.lower() for c in verdict_data["checks_not_run"]))

    def test_launch_t3_reviewer_thread_success_extracts_thread_and_commands(self):
        from unittest.mock import patch, MagicMock

        def fake_run(cmd, *args, **kwargs):
            m = MagicMock()
            m.returncode = 0
            if len(cmd) > 2 and cmd[1] == "thread" and cmd[2] == "start":
                m.stdout = '{"threadId": "thread:auditor-test-abc"}'
            elif len(cmd) > 2 and cmd[1] == "thread" and cmd[2] == "show":
                m.stdout = '{"messages": [{"text": "$ git diff\\ndiff\\nno verified findings"}]}'
            else:
                m.stdout = "{}"
            return m

        with patch.object(run_audit, "find_t3_binary", return_value="/mock/t3"), \
             patch("subprocess.run", side_effect=fake_run):
            rev, err = run_audit.launch_t3_reviewer_thread("gemini-4-neon-high", 195)
            self.assertIsNone(err)
            self.assertIsNotNone(rev)
            self.assertEqual(rev["thread_id"], "thread:auditor-test-abc")
            self.assertEqual(rev["model"], "gemini-4-neon-high")
            self.assertEqual(len(rev["commands"]), 1)
            self.assertEqual(rev["commands"][0]["command"], "git diff")
            self.assertEqual(rev["findings"], "no verified findings")

    def test_unverified_dict_finding_never_passes(self):
        res = run_audit.run_interrogate_audit(
            issue_id=201,
            repo_root=self.repo_dir,
            models_path=self.models_path,
            artifacts_dir=self.artifacts_dir,
            reviewers_evidence=[{
                "model": "gemini-4-neon-high",
                "thread_id": "thread:201",
                "commands": [{"command": "git diff", "output": "diff"}],
                "findings": [{"title": "Auth bypass", "command": "", "output": ""}],
            }],
        )
        self.assertNotEqual(res["verdict"], "PASS")
        self.assertEqual(res["status"], "NOT RUN")
        self.assertIsNone(res["proof_artifact"])

    def test_string_list_finding_never_passes(self):
        res = run_audit.run_interrogate_audit(
            issue_id=201,
            repo_root=self.repo_dir,
            models_path=self.models_path,
            artifacts_dir=self.artifacts_dir,
            reviewers_evidence=[{
                "model": "gemini-4-neon-high",
                "thread_id": "thread:201",
                "commands": [{"command": "git diff", "output": "diff"}],
                "findings": ["CRITICAL: drops all findings"],
            }],
        )
        self.assertNotEqual(res["verdict"], "PASS")
        self.assertEqual(res["status"], "NOT RUN")
        self.assertIsNone(res["proof_artifact"])

    def test_whitespace_command_or_output_produces_not_run(self):
        res = run_audit.run_interrogate_audit(
            issue_id=201,
            repo_root=self.repo_dir,
            models_path=self.models_path,
            artifacts_dir=self.artifacts_dir,
            reviewers_evidence=[{
                "model": "gemini-4-neon-high",
                "thread_id": "thread:201",
                "commands": [{"command": "   ", "output": "   "}],
                "findings": "no verified findings",
            }],
        )
        self.assertEqual(res["status"], "NOT RUN")
        self.assertIsNone(res["verdict"])

    def test_builder_in_reviewers_evidence_rejected(self):
        with self.assertRaises(run_audit.AuditConfigurationError):
            run_audit.run_interrogate_audit(
                issue_id=201,
                repo_root=self.repo_dir,
                models_path=self.models_path,
                artifacts_dir=self.artifacts_dir,
                reviewers_evidence=[
                    {"model": "gemini-4-neon-high", "thread_id": "t1", "commands": [{"command": "git diff", "output": "ok"}], "findings": "no verified findings"},
                    {"model": "gemini-3.8-flash-high", "thread_id": "t2", "commands": [{"command": "ls", "output": "ok"}], "findings": "no verified findings"},
                ],
            )

    def test_launch_t3_reviewer_thread_ignores_prompt_and_negated_phrase(self):
        from unittest.mock import patch, MagicMock

        def fake_run(cmd, *args, **kwargs):
            m = MagicMock()
            m.returncode = 0
            if len(cmd) > 2 and cmd[1] == "thread" and cmd[2] == "start":
                m.stdout = '{"threadId": "thread:t-break"}'
            elif len(cmd) > 2 and cmd[1] == "thread" and cmd[2] == "show":
                m.stdout = json.dumps({"messages": [
                    {"role": "user", "text": "$ git diff origin/main...HEAD\n<diff output>\nConclude with either specific breaking findings or 'no verified findings'."},
                    {"role": "assistant", "text": "$ python3 repro.py\nTraceback: Boom! Definitely NOT no verified findings!"},
                ]})
            else:
                m.stdout = "{}"
            return m

        with patch.object(run_audit, "find_t3_binary", return_value="/mock/t3"), \
             patch("subprocess.run", side_effect=fake_run):
            rev, err = run_audit.launch_t3_reviewer_thread("gemini-4-neon-high", 201)
            self.assertIsNone(err)
            self.assertEqual(len(rev["commands"]), 1)
            self.assertEqual(rev["commands"][0]["command"], "python3 repro.py")
            self.assertIsInstance(rev["findings"], list)
            self.assertEqual(len(rev["findings"]), 1)

    def test_launch_t3_reviewer_thread_captures_fenced_output(self):
        from unittest.mock import patch, MagicMock

        def fake_run(cmd, *args, **kwargs):
            m = MagicMock()
            m.returncode = 0
            if len(cmd) > 2 and cmd[1] == "thread" and cmd[2] == "start":
                m.stdout = '{"threadId": "thread:t-fence"}'
            elif len(cmd) > 2 and cmd[1] == "thread" and cmd[2] == "show":
                m.stdout = json.dumps({"messages": [
                    {"role": "assistant", "text": "$ python3 -m unittest\n```text\nRan 38 tests\nOK\n```\n\nno verified findings"},
                ]})
            else:
                m.stdout = "{}"
            return m

        with patch.object(run_audit, "find_t3_binary", return_value="/mock/t3"), \
             patch("subprocess.run", side_effect=fake_run):
            rev, err = run_audit.launch_t3_reviewer_thread("gemini-4-neon-high", 201)
            self.assertIsNone(err)
            self.assertIn("Ran 38 tests", rev["commands"][0]["output"])
            self.assertEqual(rev["findings"], "no verified findings")

    def test_grok_4_7_and_advisory_extra_review_non_gating(self):
        grok_low = "grok" + "-4.7-low"
        grok_high = "grok" + "-4.7-high"
        gem_med = "gemini" + "-4-neon-medium"
        gem_high = "gemini" + "-4-neon-high"
        grok_two = "grok" + "-2"
        grok_beta = "grok" + "-beta"

        (self.repo_dir / "models.allowed.yml").write_text(
            f"models:\n  - {gem_med}\n  - {gem_high}\n  - {grok_low}\n  - {grok_high}\n",
            encoding="utf-8",
        )
        grok_models = self.repo_dir / "grok_models.yml"
        grok_models.write_text(
            f"builder: {grok_low}\n"
            f"auditor: {grok_high}\n"
            f"planner: {grok_high}\n"
            f"scorer: {grok_low}\n",
            encoding="utf-8",
        )
        resolved = run_audit.resolve_audit_models(models_path=grok_models, repo_root=self.repo_dir)
        self.assertEqual(resolved["builder"], grok_low)
        self.assertEqual(resolved["auditor"], grok_high)
        self.assertNotIn("extra_review", resolved)

        hybrid_models = self.repo_dir / "hybrid_models.yml"
        hybrid_models.write_text(
            f"builder: {gem_med}\n"
            f"auditor: {gem_high}\n"
            f"planner: {gem_high}\n"
            f"scorer: {grok_low}\n"
            f"extra_review: {grok_high}\n",
            encoding="utf-8",
        )
        resolved_hybrid = run_audit.resolve_audit_models(models_path=hybrid_models, repo_root=self.repo_dir)
        self.assertEqual(resolved_hybrid["extra_review"], grok_high)

        bad_extra_same = self.repo_dir / "bad_extra_same.yml"
        bad_extra_same.write_text(
            f"builder: {gem_med}\nauditor: {gem_high}\nextra_review: {gem_med.upper()}\n",
            encoding="utf-8",
        )
        with self.assertRaises(run_audit.AuditConfigurationError):
            run_audit.resolve_audit_models(models_path=bad_extra_same, repo_root=self.repo_dir)

        for legacy in (grok_two, grok_beta):
            bad_legacy = self.repo_dir / "bad_legacy.yml"
            bad_legacy.write_text(f"builder: {legacy}\nauditor: {gem_high}\n", encoding="utf-8")
            with self.assertRaises(run_audit.AuditConfigurationError):
                run_audit.resolve_audit_models(models_path=bad_legacy, repo_root=self.repo_dir)

        advisory = [{"title": "Consider helper extraction", "severity": "advisory"}]
        audit_res = run_audit.run_interrogate_audit(
            issue_id=296,
            repo_root=self.repo_dir,
            models_path=hybrid_models,
            artifacts_dir=self.artifacts_dir,
            can_spawn_agents=True,
            model_available=True,
            reviewers_evidence=[
                {
                    "model": gem_high,
                    "thread_id": "thread:audit-296",
                    "commands": [{"command": "python3 -m unittest discover tests", "output": "OK"}],
                    "findings": "no verified findings",
                }
            ],
            advisory_findings=advisory,
        )
        self.assertEqual(audit_res["status"], "RUN")
        self.assertEqual(audit_res["verdict"], "PASS")
        self.assertEqual(audit_res["extra_review_model"], grok_high)
        self.assertEqual(audit_res["advisory_findings"], advisory)
        self.assertEqual(audit_res["findings"], [])
        self.assertEqual(len(audit_res["reviewers"]), 1)

        art_path = Path(audit_res["proof_artifact"])
        art_data = json.loads(art_path.read_text(encoding="utf-8"))
        self.assertEqual(art_data["verdict"], "PASS")
        self.assertEqual(art_data["extra_review_model"], grok_high)
        self.assertEqual(art_data["advisory_findings"], advisory)
        self.assertEqual(art_data["findings"], [])

        merge_verdict = classify_pr_risk.compute_merge_verdict(
            stats=[{"path": "README.md", "additions": 2, "deletions": 1}],
            ci_passed=True,
            audit_passed=True,
            auditor_model=gem_high,
            builder_model=gem_med,
            audit_proof_artifact=art_path,
        )
        self.assertEqual(merge_verdict["status"], "AUTO-MERGE")

        proof_res = validate_pr_proof.validate_pr_proof(
            pr_body=f"- [audit.json]({art_path})",
            repo_root=self.repo_dir,
            models_path=hybrid_models,
            artifacts_dir=self.artifacts_dir,
        )
        self.assertEqual(proof_res["auditor_model"], gem_high)


if __name__ == "__main__":
    unittest.main()
