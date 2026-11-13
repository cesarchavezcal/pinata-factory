import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.evaluate_run import evaluate_merged_pr, record_run_outcome
from scripts.run_log import read_runs, validate_run_record


class TestEvaluateRun(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp(prefix="test_eval_run_")
        self.repo_root = Path(self.test_dir)
        self.mem_dir = self.repo_root / ".factory" / "memory"
        self.mem_dir.mkdir(parents=True, exist_ok=True)
        self.runs_dir = self.repo_root / ".factory" / "runs"
        self.runs_dir.mkdir(parents=True, exist_ok=True)

        # Create dummy work-item
        items_dir = self.repo_root / ".factory" / "work-items"
        items_dir.mkdir(parents=True, exist_ok=True)
        work_item = {
            "id": "gh-99",
            "issueNumber": 40,
            "source": "https://github.com/cesarchavezcal/subzero-agent-factory/issues/40",
            "label": "agent",
            "stage": "complete",
            "status": "complete",
            "builder": "poteto-mode",
            "playbook": "autopilot-full",
            "primarySkill": "implement-ticket",
            "planPath": "plans/gh-99.md",
            "ticketIds": [],
            "verifySkill": "verify-app",
            "evidenceDir": "artifacts/gh-99",
            "pendingQuestions": [],
            "blockers": ["Clarified requirements with human"],
            "decisions": [],
            "retryCount": 1,
            "waitingOn": "none",
            "prScore": 9.4,
            "builderModel": "gemini-3.8-flash-high",
            "auditorModel": "grok-4.7",
        }
        with open(items_dir / "gh-99.json", "w", encoding="utf-8") as f:
            json.dump(work_item, f)

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_evaluate_merged_pr_records_lesson_and_run_log(self):
        res = evaluate_merged_pr(
            pr_number=99,
            pr_url="https://github.com/cesarchavezcal/subzero-agent-factory/pull/99",
            mem_dir=self.mem_dir,
            runs_dir=self.runs_dir,
            repo_root=self.repo_root,
        )
        self.assertEqual(res["prNumber"], 99)
        self.assertEqual(res["lessonsRecorded"], 1)
        self.assertEqual(res["lessons"][0]["workItemId"], "gh-99")

        # Verify runLog returned in response
        self.assertIn("runLog", res)
        run_log = res["runLog"]
        self.assertEqual(run_log["issue"], 40)
        self.assertEqual(run_log["pr"], 99)
        self.assertEqual(run_log["result"], "merged")
        self.assertEqual(run_log["builder"], "gemini-3.8-flash-high")
        self.assertEqual(run_log["auditor"], "grok-4.7")
        self.assertEqual(run_log["pr_score"], 9.4)
        self.assertEqual(run_log["human_intervened"], {"occurred": True, "count": 1})

        # Verify run record in runs.jsonl file
        runs = read_runs(self.runs_dir)
        self.assertEqual(len(runs), 1)
        validate_run_record(runs[0])

    def test_record_run_outcome_blocked_and_failed(self):
        # 1. Blocked run
        rec_blocked = record_run_outcome(
            issue=101,
            result="blocked",
            builder="gemini-3.8-flash-high",
            auditor="grok-4.7",
            runs_dir=self.runs_dir,
            repo_root=self.repo_root,
        )
        self.assertEqual(rec_blocked["result"], "blocked")
        self.assertIsNone(rec_blocked["merged_at"])

        # 2. Failed run
        rec_failed = record_run_outcome(
            issue=102,
            result="failed",
            builder="gemini-3.8-flash-high",
            auditor="grok-4.7",
            runs_dir=self.runs_dir,
            repo_root=self.repo_root,
        )
        self.assertEqual(rec_failed["result"], "failed")

        runs = read_runs(self.runs_dir)
        self.assertEqual(len(runs), 2)
        for r in runs:
            validate_run_record(r)

    def test_evaluate_run_cli_help_without_pythonpath(self):
        # Item 5: python3 scripts/evaluate_run.py --help must work without PYTHONPATH=.
        repo_root = Path(__file__).resolve().parent.parent
        clean_env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
        res = subprocess.run(
            [sys.executable, "scripts/evaluate_run.py", "--help"],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            env=clean_env,
        )
        self.assertEqual(res.returncode, 0, f"evaluate_run.py --help failed with stderr:\n{res.stderr}")
        self.assertIn("--pr-number", res.stdout)

    def test_epic_auto_close_when_last_sub_issue_closes(self):
        # Item 6: Epic auto-close when last sub-issue closes, and stays open while any sub-issue is open
        from scripts.evaluate_run import sync_epic_for_sub_issue

        # Setup mock state for an epic with two sub-issues (#101 and #102)
        issues_db = {
            100: {
                "number": 100,
                "title": "epic: Big Initiative",
                "state": "OPEN",
                "body": (
                    "## Requirements\n"
                    "- [ ] #101 First feature\n"
                    "- [ ] #102 Second feature\n"
                    "\n"
                    "## Done when\n"
                    "- [ ] #101 is done\n"
                    "- [ ] #102 is done\n"
                ),
            },
            101: {
                "number": 101,
                "title": "feat: First feature",
                "state": "CLOSED",
                "body": "Part of #100.\nImplement part 1.",
            },
            102: {
                "number": 102,
                "title": "feat: Second feature",
                "state": "OPEN",
                "body": "Part of #100.\nImplement part 2.",
            },
        }

        # Mock runner implementing gh issue view, gh issue edit, gh issue close
        def mock_runner(cmd):
            if cmd[:3] == ["gh", "issue", "view"]:
                num = int(cmd[3])
                if num in issues_db:
                    return json.dumps(issues_db[num])
                raise RuntimeError(f"Issue {num} not found")
            elif cmd[:3] == ["gh", "issue", "edit"]:
                num = int(cmd[3])
                body_idx = cmd.index("--body") + 1
                issues_db[num]["body"] = cmd[body_idx]
                return ""
            elif cmd[:3] == ["gh", "issue", "close"]:
                num = int(cmd[3])
                issues_db[num]["state"] = "CLOSED"
                return ""
            raise RuntimeError(f"Unexpected command: {cmd}")

        # 1. First sub-issue #101 closes. #102 is still OPEN.
        res1 = sync_epic_for_sub_issue(101, runner=mock_runner)
        self.assertEqual(res1["status"], "epic_kept_open")
        self.assertEqual(res1["epic"], 100)
        self.assertIn(102, res1["open_sub_issues"])
        self.assertEqual(issues_db[100]["state"], "OPEN")
        # Ensure #101 was ticked in epic checklist
        self.assertIn("- [x] #101 First feature", issues_db[100]["body"])
        self.assertIn("- [ ] #102 Second feature", issues_db[100]["body"])

        # 2. Now #102 closes.
        issues_db[102]["state"] = "CLOSED"
        res2 = sync_epic_for_sub_issue(102, runner=mock_runner)
        self.assertEqual(res2["status"], "epic_closed")
        self.assertEqual(res2["epic"], 100)
        self.assertEqual(issues_db[100]["state"], "CLOSED")
        self.assertIn("- [x] #102 Second feature", issues_db[100]["body"])


if __name__ == "__main__":
    unittest.main()
