import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


class TestValidatePrProof(unittest.TestCase):
    def setUp(self):
        self.repo_root = Path(__file__).resolve().parent.parent

    def test_passes_when_valid_proof_files_exist(self):
        from scripts.validate_pr_proof import validate_pr_proof

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            models_file = tmp / "models.yml"
            models_file.write_text("builder: gemini-3.8-flash-high\nauditor: grok-4.7\n", encoding="utf-8")

            artifacts_dir = tmp / "artifacts" / "184"
            artifacts_dir.mkdir(parents=True)
            verify_file = artifacts_dir / "verify.md"
            verify_file.write_text("# Verification\nScreenshots and tests passed.\n", encoding="utf-8")
            audit_file = artifacts_dir / "audit.json"
            audit_file.write_text(
                json.dumps({
                    "status": "RUN",
                    "model": "grok-4.7",
                    "builder": "gemini-3.8-flash-high",
                    "verdict": "PASS",
                    "reviewers": [{
                        "model": "grok-4.7",
                        "thread_id": "thread:audit-184",
                        "commands": [{"command": "git diff", "output": "clean"}],
                        "findings": "no verified findings",
                    }],
                    "findings": [],
                }),
                encoding="utf-8",
            )

            body = (
                "## Why\nTest\n\n## What changed\nTest\n\n## How it was tested\n"
                f"- [verify.md]({verify_file})\n- [audit.json]({audit_file})\n\nCloses #184"
            )

            res = validate_pr_proof(pr_body=body, repo_root=tmp, models_path=models_file)
            self.assertTrue(res["valid"])
            self.assertEqual(res["auditor_model"], "grok-4.7")

    def test_fails_when_audit_json_lists_same_model_as_builder(self):
        from scripts.validate_pr_proof import ProofValidationError, validate_pr_proof

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            models_file = tmp / "models.yml"
            models_file.write_text("builder: gemini-3.8-flash-high\nauditor: grok-4.7\n", encoding="utf-8")

            artifacts_dir = tmp / "artifacts" / "184"
            artifacts_dir.mkdir(parents=True)
            verify_file = artifacts_dir / "verify.md"
            verify_file.write_text("# Verification\n", encoding="utf-8")
            audit_file = artifacts_dir / "audit.json"
            audit_file.write_text(json.dumps({"model": "gemini-3.8-flash-high", "verdict": "PASS"}), encoding="utf-8")

            body = f"- [verify.md]({verify_file})\n- [audit.json]({audit_file})"

            with self.assertRaises(ProofValidationError) as ctx:
                validate_pr_proof(pr_body=body, repo_root=tmp, models_path=models_file)
            self.assertIn("same model as the builder", str(ctx.exception))

    def test_fails_when_gemini_audits_gemini(self):
        from scripts.validate_pr_proof import ProofValidationError, validate_pr_proof

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            models_file = tmp / "models.yml"
            models_file.write_text("builder: gemini-3.8-flash-high\nauditor: grok-4.7\n", encoding="utf-8")

            artifacts_dir = tmp / "artifacts" / "184"
            artifacts_dir.mkdir(parents=True)
            audit_file = artifacts_dir / "audit.json"
            audit_file.write_text(json.dumps({"model": "gemini-3.8-flash-medium", "verdict": "PASS"}), encoding="utf-8")

            body = f"- [audit.json]({audit_file})"

            with self.assertRaises(ProofValidationError) as ctx:
                validate_pr_proof(pr_body=body, repo_root=tmp, models_path=models_file)
            self.assertIn("Gemini builder thread cannot be treated as its own auditor", str(ctx.exception))

    def test_fails_when_audit_json_omits_skill_and_reviewers(self):
        from scripts.validate_pr_proof import ProofValidationError, validate_pr_proof

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            models_file = tmp / "models.yml"
            models_file.write_text("builder: gemini-3.8-flash-high\nauditor: grok-4.7\n", encoding="utf-8")

            artifacts_dir = tmp / "artifacts" / "201"
            artifacts_dir.mkdir(parents=True)
            audit_file = artifacts_dir / "audit.json"
            audit_file.write_text(json.dumps({"model": "grok-4.7", "verdict": "PASS"}), encoding="utf-8")

            body = f"- Audit Verdict: [audit.json]({audit_file})\n\nCloses #201"
            with self.assertRaises(ProofValidationError):
                validate_pr_proof(pr_body=body, repo_root=tmp, models_path=models_file, artifacts_dir=tmp / "artifacts")

    def test_fails_when_pr_body_claims_audit_pass_without_audit_file(self):
        from scripts.validate_pr_proof import ProofValidationError, validate_pr_proof

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            models_file = tmp / "models.yml"
            models_file.write_text("builder: gemini-3.8-flash-high\nauditor: grok-4.7\n", encoding="utf-8")
            (tmp / "artifacts").mkdir()

            body = "## How it was tested\n- Audit: PASS\n\nCloses #201"
            with self.assertRaises(ProofValidationError):
                validate_pr_proof(pr_body=body, repo_root=tmp, models_path=models_file, artifacts_dir=tmp / "artifacts")

    def test_fails_when_audit_json_has_not_run_status_and_pass_verdict(self):
        from scripts.validate_pr_proof import ProofValidationError, validate_pr_proof

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            models_file = tmp / "models.yml"
            models_file.write_text("builder: gemini-3.8-flash-high\nauditor: grok-4.7\n", encoding="utf-8")

            artifacts_dir = tmp / "artifacts" / "201"
            artifacts_dir.mkdir(parents=True)
            audit_file = artifacts_dir / "audit.json"
            audit_file.write_text(
                json.dumps({
                    "status": "NOT RUN",
                    "model": "grok-4.7",
                    "verdict": "PASS",
                    "reviewers": [{
                        "model": "grok-4.7",
                        "thread_id": "thread:201",
                        "commands": [{"command": "git diff", "output": "ok"}],
                    }],
                }),
                encoding="utf-8",
            )
            with self.assertRaises(ProofValidationError):
                validate_pr_proof(
                    pr_body=f"- [audit.json]({audit_file})",
                    repo_root=tmp,
                    models_path=models_file,
                    artifacts_dir=tmp / "artifacts",
                )

    def test_fails_when_reviewer_entry_has_blank_thread_id_or_gemini_on_gemini(self):
        from scripts.validate_pr_proof import ProofValidationError, validate_pr_proof

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            models_file = tmp / "models.yml"
            models_file.write_text("builder: gemini-3.8-flash-high\nauditor: grok-4.7\n", encoding="utf-8")

            artifacts_dir = tmp / "artifacts" / "201"
            artifacts_dir.mkdir(parents=True)
            audit_file = artifacts_dir / "audit.json"
            audit_file.write_text(
                json.dumps({
                    "status": "RUN",
                    "model": "grok-4.7",
                    "verdict": "PASS",
                    "reviewers": [{
                        "model": "gemini-3.8-flash-medium",
                        "thread_id": "",
                        "commands": [{"command": "git diff", "output": "ok"}],
                    }],
                }),
                encoding="utf-8",
            )
            with self.assertRaises(ProofValidationError):
                validate_pr_proof(
                    pr_body=f"- [audit.json]({audit_file})",
                    repo_root=tmp,
                    models_path=models_file,
                    artifacts_dir=tmp / "artifacts",
                )

    def test_fails_when_referenced_proof_file_is_missing(self):
        from scripts.validate_pr_proof import ProofValidationError, validate_pr_proof

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            models_file = tmp / "models.yml"
            models_file.write_text("builder: gemini-3.8-flash-high\nauditor: grok-4.7\n", encoding="utf-8")

            body = "- Runtime Proof: [verify.md](artifacts/184/verify.md)\n- Audit: [audit.json](artifacts/184/audit.json)"

            with self.assertRaises(ProofValidationError) as ctx:
                validate_pr_proof(pr_body=body, repo_root=tmp, models_path=models_file)
            self.assertIn("Missing required proof file", str(ctx.exception))

    def test_passes_when_audit_marked_not_run(self):
        from scripts.validate_pr_proof import validate_pr_proof

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            models_file = tmp / "models.yml"
            models_file.write_text("builder: gemini-3.8-flash-high\nauditor: grok-4.7\n", encoding="utf-8")

            body = (
                "## How it was tested\n"
                "- Runtime Proof: pasted test output\n"
                "- Audit Verdict: NOT RUN: no auditor launch path yet\n"
            )
            res = validate_pr_proof(pr_body=body, repo_root=tmp, models_path=models_file)
            self.assertTrue(res["valid"])
            self.assertTrue(res["audit_not_run"])

    def test_passes_when_audit_marked_not_run_even_if_other_audit_json_in_artifacts(self):
        from scripts.validate_pr_proof import validate_pr_proof

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            models_file = tmp / "models.yml"
            models_file.write_text("builder: gemini-4-hydrogen-high\nauditor: gemini-3.8-flash-high\n", encoding="utf-8")

            # Historical artifacts from a previous issue
            old_artifacts_dir = tmp / "artifacts" / "195"
            old_artifacts_dir.mkdir(parents=True)
            old_audit_file = old_artifacts_dir / "audit.json"
            # Old audit used gemini-4-hydrogen which is now the builder, so checking it would fail if discovered
            old_audit_file.write_text(json.dumps({"model": "gemini-4-hydrogen", "verdict": "PASS"}), encoding="utf-8")

            body = (
                "## How it was tested\n"
                "- Runtime Proof: pasted test output\n"
                "- Audit Verdict: NOT RUN: Grok models removed\n\n"
                "Closes #198"
            )
            res = validate_pr_proof(pr_body=body, repo_root=tmp, models_path=models_file, artifacts_dir=tmp / "artifacts")
            self.assertTrue(res["valid"])
            self.assertTrue(res["audit_not_run"])
            self.assertEqual(res["audit_files"], [])

    def test_ci_workflow_has_proof_gate(self):
        ci_path = self.repo_root / ".github" / "workflows" / "ci.yml"
        ci_content = ci_path.read_text(encoding="utf-8")
        self.assertIn("validate_pr_proof.py", ci_content)

    def test_orchestrate_and_implement_ticket_skills_specify_separate_audit_thread(self):
        impl_skill = (self.repo_root / ".agents" / "skills" / "implement-ticket" / "SKILL.md").read_text(encoding="utf-8")
        orch_skill = (self.repo_root / ".agents" / "skills" / "orchestrate" / "SKILL.md").read_text(encoding="utf-8")

        for content in [impl_skill, orch_skill]:
            self.assertIn("interrogator", content)
            self.assertRegex(content, r"(?i)separate.*(t3 thread|read-only)")
            self.assertRegex(content, r"(?i)auditor.*(from.*models\.yml|models\.yml)")
            self.assertRegex(content, r"(?i)auditor.*!=.*builder")


    def test_ignores_directory_references_without_file_extension(self):
        from scripts.validate_pr_proof import extract_proof_file_paths, validate_pr_proof

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            models_file = tmp / "models.yml"
            models_file.write_text("builder: gemini-4-hydrogen-high\nauditor: gemini-3.8-flash-high\n", encoding="utf-8")

            body = (
                "## Summary\n"
                "- Archive `artifacts/204` and `artifacts/209` into `artifacts/archive/`\n"
                "- Runtime Proof: NOT RUN: docs change\n"
                "- Audit Verdict: NOT RUN: chore\n"
            )
            extracted = extract_proof_file_paths(body)
            self.assertEqual(extracted, [])

            res = validate_pr_proof(pr_body=body, repo_root=tmp, models_path=models_file)
            self.assertTrue(res["valid"])


if __name__ == "__main__":
    unittest.main()
