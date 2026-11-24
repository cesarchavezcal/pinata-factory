"""Unit tests for Issue #214: $brief Pre-Prompt Phase before $orchestrate."""

import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent

from scripts import validate_models
from scripts import brief
from scripts import run_log


class TestBrieferModelRole(unittest.TestCase):
    def test_briefer_role_required_in_models_yml(self):
        """validate_models requires 'briefer' role in models.yml."""
        self.assertIn("briefer", validate_models.REQUIRED_ROLES)

    def test_models_yml_has_briefer_role(self):
        """Root models.yml contains a valid briefer model from models.allowed.yml."""
        models_data = validate_models.validate_models(
            REPO_ROOT / "models.yml",
            REPO_ROOT / "models.allowed.yml",
        )
        self.assertIn("briefer", models_data)
        allowed = validate_models.get_allowed_models(REPO_ROOT / "models.allowed.yml")
        self.assertIn(models_data["briefer"], allowed)

    def test_validation_rejects_missing_briefer_role(self):
        """validate_models rejects configuration when briefer role is omitted."""
        with tempfile.NamedTemporaryFile("w", suffix=".yml", delete=False) as f:
            yaml.dump(
                {
                    "builder": "gemini-4-hydrogen-high",
                    "auditor": "gemini-3.8-flash-high",
                    "planner": "gemini-4-hydrogen-high",
                    "epic_planner": "gemini-4-hydrogen-high",
                    "subagents": "gemini-3.8-flash-low",
                    "scorer": "gemini-4-hydrogen-low",
                    # missing briefer
                },
                f,
            )
            temp_path = f.name
        try:
            with self.assertRaises(ValueError) as ctx:
                validate_models.validate_models(temp_path, REPO_ROOT / "models.allowed.yml")
            self.assertIn("Missing required role: 'briefer'", str(ctx.exception))
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)


class TestBriefGenerationAndNormalization(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="test_brief_")
        self.repo_root = Path(self.tmpdir)
        # Create minimal models.yml and models.allowed.yml
        (self.repo_root / "models.allowed.yml").write_text(
            (REPO_ROOT / "models.allowed.yml").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        (self.repo_root / "models.yml").write_text(
            "builder: gemini-4-hydrogen-high\n"
            "auditor: gemini-3.8-flash-high\n"
            "planner: gemini-4-hydrogen-high\n"
            "epic_planner: gemini-4-hydrogen-high\n"
            "subagents: gemini-3.8-flash-low\n"
            "scorer: gemini-4-hydrogen-low\n"
            "briefer: gemini-3.8-flash-low\n",
            encoding="utf-8",
        )

    def tearDown(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_complete_issue_normalizes_without_questions(self):
        """A complete issue (Goal, Done when, Don't touch) skips questions and writes normalized task card."""
        issue_data = {
            "number": 214,
            "title": "Add a cheap $brief pre-prompt phase before $orchestrate",
            "body": (
                "## Goal\n"
                "Add a cheap $brief pre-prompt phase before $orchestrate.\n\n"
                "## Done when\n"
                "- $brief skill exists in the hub\n"
                "- models.yml has briefer role\n"
                "- tests cover complete and incomplete issues\n\n"
                "## Don't touch\n"
                "- Model choices for builder/auditor\n"
                "- Merge rules\n"
            ),
            "labels": [{"name": "enhancement"}, {"name": "high-risk"}],
            "url": "https://github.com/cesarchavezcal/pinata-factory/issues/214",
        }

        brief_content, has_unanswered, questions = brief.generate_brief(
            issue_data=issue_data,
            repo_root=self.repo_root,
        )

        self.assertFalse(has_unanswered)
        self.assertEqual(len(questions), 0)
        self.assertIn("## Goal", brief_content)
        self.assertIn("## Done when (testable)", brief_content)
        self.assertIn("## Don't touch", brief_content)
        self.assertIn("## Edge cases", brief_content)
        self.assertIn("## Test plan", brief_content)
        self.assertIn("## Risk & Open questions", brief_content)
        self.assertIn("Risk**: high", brief_content)
        self.assertIn("None (all resolved)", brief_content)

        brief_path = brief.save_brief(214, brief_content, repo_root=self.repo_root)
        self.assertTrue(brief_path.is_file())
        self.assertEqual(brief_path, self.repo_root / ".factory" / "briefs" / "214.md")

    def test_incomplete_issue_asks_questions_and_stops(self):
        """An incomplete issue formulates 3-4 clarifying questions and halts without guessing."""
        issue_data = {
            "number": 999,
            "title": "Make checkout faster",
            "body": "Checkout takes too long sometimes. Please optimize it.",
            "labels": [{"name": "enhancement"}],
            "url": "https://github.com/cesarchavezcal/pinata-factory/issues/999",
        }

        brief_content, has_unanswered, questions = brief.generate_brief(
            issue_data=issue_data,
            repo_root=self.repo_root,
        )

        self.assertTrue(has_unanswered)
        self.assertGreaterEqual(len(questions), 3)
        self.assertLessEqual(len(questions), 4)
        self.assertIn("Awaiting César's response", brief_content)
        for q in questions:
            self.assertIn(q, brief_content)

        brief_path = brief.save_brief(999, brief_content, repo_root=self.repo_root)
        self.assertTrue(brief_path.is_file())

        # Brief has unanswered questions
        self.assertTrue(brief.has_unanswered_questions(brief_content))

    def test_incorporate_answers_resolves_incomplete_brief(self):
        """Providing answers to clarifying questions updates the brief to Complete and clears unanswered status."""
        issue_data = {
            "number": 999,
            "title": "Make checkout faster",
            "body": "Checkout takes too long sometimes. Please optimize it.",
            "labels": [{"name": "enhancement"}],
            "url": "https://github.com/cesarchavezcal/pinata-factory/issues/999",
        }

        answers = {
            "What is the target latency or metric?": "P95 under 200ms",
            "Which checkout subsystem or file?": "api/checkout.py payment intent cache",
            "What must not be touched?": "Stripe webhook handling",
        }

        brief_content, has_unanswered, questions = brief.generate_brief(
            issue_data=issue_data,
            answers=answers,
            repo_root=self.repo_root,
        )

        self.assertFalse(has_unanswered)
        self.assertEqual(len(questions), 0)
        self.assertIn("P95 under 200ms", brief_content)
        self.assertIn("api/checkout.py payment intent cache", brief_content)
        self.assertIn("Stripe webhook handling", brief_content)
        self.assertFalse(brief.has_unanswered_questions(brief_content))

    def test_omitted_url_defaults_to_pinata_factory_issue_url(self):
        issue_data = {
            "number": 282,
            "title": "Rename project to pinata-factory",
            "body": (
                "## Goal\nRename active references.\n\n"
                "## Done when\n- Suite passes\n\n"
                "## Don't touch\n- Historical ADRs\n"
            ),
            "labels": [{"name": "enhancement"}],
        }
        brief_content, has_unanswered, _ = brief.generate_brief(
            issue_data=issue_data,
            repo_root=self.repo_root,
        )
        self.assertFalse(has_unanswered)
        self.assertIn("https://github.com/cesarchavezcal/pinata-factory/issues/282", brief_content)


class TestOrchestrateBriefHandoff(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="test_orch_brief_")
        self.repo_root = Path(self.tmpdir)
        (self.repo_root / ".factory" / "briefs").mkdir(parents=True)
        (self.repo_root / "models.allowed.yml").write_text(
            (REPO_ROOT / "models.allowed.yml").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        (self.repo_root / "models.yml").write_text(
            "builder: gemini-4-hydrogen-high\n"
            "auditor: gemini-3.8-flash-high\n"
            "planner: gemini-4-hydrogen-high\n"
            "epic_planner: gemini-4-hydrogen-high\n"
            "subagents: gemini-3.8-flash-low\n"
            "scorer: gemini-4-hydrogen-low\n"
            "briefer: gemini-3.8-flash-low\n",
            encoding="utf-8",
        )

    def tearDown(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_orchestrate_reads_existing_complete_brief(self):
        """$orchestrate successfully reads an existing complete brief file as its input prompt."""
        brief_file = self.repo_root / ".factory" / "briefs" / "101.md"
        brief_file.write_text(
            "# Brief: Issue #101\n\n"
            "**Status**: Complete\n\n"
            "## Goal\nImplement user profile endpoint\n\n"
            "## Done when (testable)\nEndpoint returns 200 with user JSON\n\n"
            "## Don't touch\nAuth middleware\n\n"
            "## Edge cases\nMissing user returns 404\n\n"
            "## Test plan\nUnit test in tests/test_profile.py\n\n"
            "## Risk & Open questions\n- **Risk**: low\n- **Open questions**: None (all resolved)\n",
            encoding="utf-8",
        )

        content = brief.validate_brief_for_orchestrate(101, repo_root=self.repo_root)
        self.assertIn("Implement user profile endpoint", content)

    def test_orchestrate_fails_clearly_if_brief_has_unanswered_questions(self):
        """$orchestrate fails clearly if the brief contains unanswered questions."""
        brief_file = self.repo_root / ".factory" / "briefs" / "102.md"
        brief_file.write_text(
            "# Brief: Issue #102\n\n"
            "**Status**: Awaiting César's response\n\n"
            "## Goal\nVague feature\n\n"
            "## Done when (testable)\nTBD\n\n"
            "## Don't touch\nTBD\n\n"
            "## Edge cases\nTBD\n\n"
            "## Test plan\nTBD\n\n"
            "## Risk & Open questions\n- **Risk**: high\n- **Open questions**:\n  1. What is the expected behavior?\n",
            encoding="utf-8",
        )

        with self.assertRaises(ValueError) as ctx:
            brief.validate_brief_for_orchestrate(102, repo_root=self.repo_root)
        self.assertIn("unanswered questions", str(ctx.exception).lower())
        self.assertIn("102", str(ctx.exception))

    def test_orchestrate_fails_clearly_if_brief_missing_and_no_issue_data(self):
        """$orchestrate reports missing brief error when file does not exist."""
        with self.assertRaises(FileNotFoundError) as ctx:
            brief.validate_brief_for_orchestrate(999, repo_root=self.repo_root)
        self.assertIn("Brief file not found", str(ctx.exception))


class TestBriefLogging(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="test_brief_log_")
        self.repo_root = Path(self.tmpdir)
        self.runs_dir = self.repo_root / ".factory" / "runs"
        self.runs_dir.mkdir(parents=True)
        (self.repo_root / "models.allowed.yml").write_text(
            (REPO_ROOT / "models.allowed.yml").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        (self.repo_root / "models.yml").write_text(
            "builder: gemini-4-hydrogen-high\n"
            "auditor: gemini-3.8-flash-high\n"
            "planner: gemini-4-hydrogen-high\n"
            "epic_planner: gemini-4-hydrogen-high\n"
            "subagents: gemini-3.8-flash-low\n"
            "scorer: gemini-4-hydrogen-low\n"
            "briefer: gemini-3.8-flash-low\n",
            encoding="utf-8",
        )

    def tearDown(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_brief_logs_tokens_and_duration(self):
        """Brief execution logs tokens and duration to runs.jsonl with stage='brief'."""
        rec = brief.log_brief_run(
            issue_id=214,
            tokens=340,
            duration=1.25,
            has_unanswered=False,
            runs_dir=self.runs_dir,
            models_path=self.repo_root / "models.yml",
        )

        self.assertEqual(rec["issue"], 214)
        self.assertEqual(rec["stage"], "brief")
        self.assertEqual(rec["tokens"], 340)
        self.assertEqual(rec["duration"], 1.25)
        self.assertEqual(rec["result"], "merged")
        self.assertEqual(rec["builder"], "gemini-3.8-flash-low")

        records = run_log.read_runs(self.runs_dir)
        self.assertEqual(len(records), 1)
        run_log.validate_run_record(records[0])


class TestBriefSkillAndDocs(unittest.TestCase):
    def test_brief_skill_exists_in_hub(self):
        """The $brief skill definition exists under .agents/skills/brief/SKILL.md."""
        skill_file = REPO_ROOT / ".agents" / "skills" / "brief" / "SKILL.md"
        self.assertTrue(skill_file.is_file(), "Generic hub skill .agents/skills/brief/SKILL.md must exist")
        content = skill_file.read_text(encoding="utf-8")
        self.assertIn("name: brief", content)
        self.assertIn("Goal", content)
        self.assertIn("Done when", content)
        self.assertIn("Don't touch", content)
        self.assertIn("Edge cases", content)
        self.assertIn("Test plan", content)

    def test_brief_documented_in_agents_md(self):
        """AGENTS.md documents $brief and the briefer role in a few lines."""
        content = (REPO_ROOT / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("$brief", content)
        self.assertIn("briefer", content)


class TestBriefIssueAnchor(unittest.TestCase):
    def test_parse_issue_identifier_valid(self):
        self.assertEqual(brief.parse_issue_identifier(260), 260)
        self.assertEqual(brief.parse_issue_identifier("260"), 260)
        self.assertEqual(brief.parse_issue_identifier("#260"), 260)
        self.assertEqual(brief.parse_issue_identifier("issue/260"), 260)

    def test_parse_issue_identifier_invalid(self):
        self.assertIsNone(brief.parse_issue_identifier(None))
        self.assertIsNone(brief.parse_issue_identifier(""))
        self.assertIsNone(brief.parse_issue_identifier("the brief"))
        self.assertIsNone(brief.parse_issue_identifier("add feature without issue"))

    def test_cli_unanchored_issue_fails_rule_0(self):
        import subprocess
        res = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts" / "brief.py"), "--issue", "freeform idea"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 1)
        self.assertIn("Rule 0 Violation", res.stderr)
        self.assertIn("scripts/create_issue.py", res.stderr)


class TestBriefGlossaryCheck(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="test_brief_glossary_")
        self.repo_root = Path(self.tmpdir)
        (self.repo_root / "models.allowed.yml").write_text(
            (REPO_ROOT / "models.allowed.yml").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        (self.repo_root / "models.yml").write_text(
            (REPO_ROOT / "models.yml").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        (self.repo_root / "CONTEXT.md").write_text(
            "# CONTEXT.md\n\n"
            "#### Stage Agent\n"
            "An isolated lifecycle executor (`brief`, `planner`, `work`, `review`, `ship`). "
            "_Avoid_: calling `review` 'the interrogator'.\n\n"
            "#### HITL Delivery Gate\n"
            "All pull requests modifying `.agents/skills/`, `.agents/agents/`, or `AGENTS.md` require human review and explicit manual merge.\n",
            encoding="utf-8",
        )

    def tearDown(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_brief_halts_on_direct_context_contradiction(self):
        issue_data = {
            "number": 301,
            "title": "Auto-merge .agents/agents/ edits",
            "body": (
                "## Goal\n"
                "Allow auto-merge for pull requests touching .agents/agents/ when CI passes.\n\n"
                "## Done when\n"
                "- PRs modifying .agents/agents/ auto-merge cleanly\n\n"
                "## Don't touch\n"
                "- Unrelated scripts\n"
            ),
            "labels": [{"name": "enhancement"}],
        }
        brief_content, has_unanswered, questions = brief.generate_brief(
            issue_data=issue_data,
            repo_root=self.repo_root,
        )
        self.assertTrue(has_unanswered)
        self.assertTrue(any("HITL Delivery Gate" in q or "CONTEXT.md" in q for q in questions))
        self.assertIn("Awaiting César's response", brief_content)

    def test_brief_flags_avoid_alias_as_note_without_blocking_complete_card(self):
        issue_data = {
            "number": 302,
            "title": "Update review timeout",
            "body": (
                "## Goal\n"
                "Update the interrogator timeout when running verification checks.\n\n"
                "## Done when\n"
                "- Timeout updated in review config\n\n"
                "## Don't touch\n"
                "- models.yml\n"
            ),
            "labels": [{"name": "enhancement"}],
        }
        context_before = (self.repo_root / "CONTEXT.md").read_text(encoding="utf-8")
        brief_content, has_unanswered, _ = brief.generate_brief(
            issue_data=issue_data,
            repo_root=self.repo_root,
        )
        self.assertFalse(has_unanswered)
        self.assertIn("Domain glossary note", brief_content)
        self.assertEqual((self.repo_root / "CONTEXT.md").read_text(encoding="utf-8"), context_before)

    def test_brief_agent_has_readonly_glossary_check(self):
        agent_file = REPO_ROOT / ".agents" / "agents" / "brief.md"
        self.assertTrue(agent_file.is_file(), ".agents/agents/brief.md must exist")
        text = agent_file.read_text(encoding="utf-8")
        self.assertIn("CONTEXT.md", text)
        self.assertIn("read-only", text.lower())


if __name__ == "__main__":
    unittest.main()

