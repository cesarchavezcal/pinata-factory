#!/usr/bin/env python3
"""Tests for scripts/create_issue.py."""

from datetime import datetime
import unittest
from unittest.mock import patch, MagicMock

import sys
from pathlib import Path
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.create_issue import (
    format_checkbox_list,
    format_bullet_list,
    format_numbered_list,
    build_issue_body,
    validate_required_inputs,
    create_github_issue,
)


class TestCreateIssue(unittest.TestCase):
    def test_format_checkbox_list(self):
        raw = """
        First criterion
        - [ ] Already checked style
        * Unchecked bullet
        [ ] Raw bracket
        """
        formatted = format_checkbox_list(raw)
        lines = formatted.splitlines()
        self.assertEqual(len(lines), 4)
        for line in lines:
            self.assertTrue(line.startswith("- [ ] "), f"Line does not start with '- [ ] ': {line}")

    def test_format_bullet_list(self):
        raw = """
        • Already bulleted
        - Dash bullet
        * Star bullet
        Plain text
        """
        formatted = format_bullet_list(raw)
        lines = formatted.splitlines()
        self.assertEqual(len(lines), 4)
        for line in lines:
            self.assertTrue(line.startswith("• "), f"Line does not start with '• ': {line}")

    def test_format_numbered_list(self):
        raw = """
        First step
        2. Second step
        Third step
        """
        formatted = format_numbered_list(raw)
        lines = formatted.splitlines()
        self.assertEqual(lines[0], "1. First step")
        self.assertEqual(lines[1], "2. Second step")
        self.assertEqual(lines[2], "3. Third step")

    def test_build_issue_body_sections_and_signature(self):
        fixed_date = datetime(2026, 11, 18, 12, 0, 0)
        body = build_issue_body(
            summary="A short summary paragraph.",
            why="Because of findings in main.",
            plan="First step\nSecond step",
            done_when="Criteria 1\nCriteria 2",
            dont_touch="Invariant 1\nInvariant 2",
            open_questions="None.",
            now=fixed_date,
        )

        # Check required canonical sections matching #219
        self.assertTrue(body.startswith("A short summary paragraph."))
        self.assertIn("## Why", body)
        self.assertIn("## Plan", body)
        self.assertIn("1. First step", body)
        self.assertIn("2. Second step", body)
        self.assertIn("## Done when", body)
        self.assertIn("- [ ] Criteria 1", body)
        self.assertIn("## Don't touch", body)
        self.assertIn("• Invariant 1", body)
        self.assertIn("## Open question", body)
        self.assertIn("None.", body)
        self.assertIn("Requested by César, 18 Nov 2026, America/Mexico_City.", body)

    def test_validate_required_inputs_missing(self):
        class DummyArgs:
            title = "Test"
            summary = ""
            why = ""
            plan = ""
            done_when = ""
            dont_touch = ""

        missing = validate_required_inputs(DummyArgs())
        self.assertIn("--summary", missing)
        self.assertIn("--why", missing)
        self.assertIn("--plan", missing)
        self.assertIn("--done-when", missing)
        self.assertIn("--dont-touch", missing)

    @patch("subprocess.run")
    def test_create_github_issue_success(self, mock_run):
        mock_proc = MagicMock()
        mock_proc.returncode = 0
        mock_proc.stdout = "https://github.com/cesarchavezcal/subzero-agent-factory/issues/999\n"
        mock_run.return_value = mock_proc

        url = create_github_issue(title="feat: test", body="body", labels="enhancement")
        self.assertEqual(url, "https://github.com/cesarchavezcal/subzero-agent-factory/issues/999")
        mock_run.assert_called_once()

    def test_cli_missing_required_sections_exits_code_1(self):
        """CLI invocation with missing required arguments exits code 1 with explicit error."""
        import subprocess
        res = subprocess.run(
            [sys.executable, str(ROOT_DIR / "scripts" / "create_issue.py"), "--title", "feat: test"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 1)
        self.assertIn("Error: Missing required canonical issue sections", res.stderr)
        self.assertIn("--why", res.stderr)
        self.assertIn("--plan", res.stderr)
        self.assertIn("--done-when", res.stderr)
        self.assertIn("--dont-touch", res.stderr)

    def test_cli_dry_run_success(self):
        """CLI dry-run prints title and formatted body and exits code 0."""
        import subprocess
        res = subprocess.run(
            [
                sys.executable,
                str(ROOT_DIR / "scripts" / "create_issue.py"),
                "--title", "feat: test dry run",
                "--summary", "Summary paragraph",
                "--why", "Context and why",
                "--plan", "1. Step one\n2. Step two",
                "--done-when", "- [ ] Done 1\n- [ ] Done 2",
                "--dont-touch", "• Keep this safe",
                "--dry-run",
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 0)
        self.assertIn("=== PROPOSED TITLE ===", res.stdout)
        self.assertIn("feat: test dry run", res.stdout)
        self.assertIn("## Why", res.stdout)
        self.assertIn("## Plan", res.stdout)
        self.assertIn("## Done when", res.stdout)
        self.assertIn("## Don't touch", res.stdout)
        self.assertIn("Requested by César,", res.stdout)


if __name__ == "__main__":
    unittest.main()

