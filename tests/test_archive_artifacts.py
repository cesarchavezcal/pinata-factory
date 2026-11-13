#!/usr/bin/env python3
"""Unit tests for automatic post-merge artifact archiving (#209)."""

import json
import tempfile
import unittest
from pathlib import Path

from scripts import validate_pr_proof

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestArchiveArtifacts(unittest.TestCase):
    """Verify artifacts/<id>/ moves to artifacts/archive/<id>/ when closed and validate_pr_proof supports archived paths."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.temp_dir.name)
        (self.tmp_path / "models.yml").write_text(
            "builder: gemini-4-hydrogen-high\nauditor: gemini-3.8-flash-high\n",
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_archive_single_issue_moves_to_artifacts_archive(self):
        """archive_issue_artifacts moves artifacts/<id>/ to artifacts/archive/<id>/ idempotently."""
        from scripts import archive_artifacts

        issue_dir = self.tmp_path / "artifacts" / "90"
        issue_dir.mkdir(parents=True)
        (issue_dir / "context.md").write_text("# Context 90\n", encoding="utf-8")
        (issue_dir / "plan.md").write_text("# Plan 90\n", encoding="utf-8")

        res = archive_artifacts.archive_issue_artifacts("90", repo_root=self.tmp_path)
        self.assertTrue(res["archived"])
        self.assertFalse(issue_dir.exists())
        archived_dir = self.tmp_path / "artifacts" / "archive" / "90"
        self.assertTrue((archived_dir / "context.md").is_file())
        self.assertTrue((archived_dir / "plan.md").is_file())

        # Second call is idempotent
        res_again = archive_artifacts.archive_issue_artifacts("90", repo_root=self.tmp_path)
        self.assertFalse(res_again["archived"])
        self.assertTrue((archived_dir / "context.md").is_file())

    def test_sweep_closed_artifacts_moves_only_closed_issues(self):
        """sweep_closed_artifacts moves closed issue folders into artifacts/archive/<id>/ and leaves open issues untouched."""
        from scripts import archive_artifacts

        for iid in ("195", "196", "208"):
            d = self.tmp_path / "artifacts" / iid
            d.mkdir(parents=True)
            (d / "context.md").write_text(f"# Context {iid}\n", encoding="utf-8")

        res = archive_artifacts.sweep_closed_artifacts(
            repo_root=self.tmp_path,
            closed_issue_ids={"195", "196"},
        )
        self.assertEqual(sorted(res["archived_issues"]), ["195", "196"])
        self.assertFalse((self.tmp_path / "artifacts" / "195").exists())
        self.assertFalse((self.tmp_path / "artifacts" / "196").exists())
        self.assertTrue((self.tmp_path / "artifacts" / "archive" / "195" / "context.md").is_file())
        self.assertTrue((self.tmp_path / "artifacts" / "archive" / "196" / "context.md").is_file())
        # Open issue 208 remains in active artifacts/208
        self.assertTrue((self.tmp_path / "artifacts" / "208" / "context.md").is_file())

    def test_extract_closed_issues_from_pr_body(self):
        """extract_closed_issues_from_text parses Closes/Fixes/Resolves #N directives."""
        from scripts import archive_artifacts

        body = "Summary\n\nPart of #207\nCloses #208\nFixes #209\n"
        ids = archive_artifacts.extract_closed_issues_from_text(body)
        self.assertEqual(ids, ["208", "209"])

    def test_validate_pr_proof_resolves_archived_proof_files(self):
        """validate_pr_proof resolves artifacts/<id>/<file> from artifacts/archive/<id>/<file> once archived."""
        arch_dir = self.tmp_path / "artifacts" / "archive" / "196"
        arch_dir.mkdir(parents=True)
        (arch_dir / "context.md").write_text("# Context\n", encoding="utf-8")
        (arch_dir / "plan.md").write_text("# Plan\n", encoding="utf-8")
        (arch_dir / "verify.md").write_text("# Verify\n", encoding="utf-8")

        pr_body = (
            "- Context: [artifacts/196/context.md](artifacts/196/context.md)\n"
            "- Plan: [artifacts/196/plan.md](artifacts/196/plan.md)\n"
            "- Verify: [artifacts/196/verify.md](artifacts/196/verify.md)\n"
            "- Audit Verdict: NOT RUN: quota\n"
            "Closes #196\n"
        )
        res = validate_pr_proof.validate_pr_proof(
            pr_body=pr_body,
            repo_root=self.tmp_path,
            models_path=self.tmp_path / "models.yml",
            artifacts_dir=self.tmp_path / "artifacts",
        )
        self.assertTrue(res["valid"])

    def test_archive_workflow_and_existing_closed_artifacts_archived(self):
        """Verify .github/workflows/archive-artifacts.yml exists and closed issues 195, 196, 198, 201, 203 live in artifacts/archive/."""
        wf = REPO_ROOT / ".github" / "workflows" / "archive-artifacts.yml"
        self.assertTrue(wf.is_file(), "Missing .github/workflows/archive-artifacts.yml")
        wf_text = wf.read_text(encoding="utf-8")
        self.assertIn("archive_artifacts.py", wf_text)

        for closed_id in ("195", "196", "198", "201", "203", "204", "209"):
            self.assertFalse(
                (REPO_ROOT / "artifacts" / closed_id).exists(),
                f"Closed issue artifacts/{closed_id} should be moved to artifacts/archive/{closed_id}",
            )
            self.assertTrue(
                (REPO_ROOT / "artifacts" / "archive" / closed_id).is_dir(),
                f"Expected archived folder artifacts/archive/{closed_id}",
            )


if __name__ == "__main__":
    unittest.main()
