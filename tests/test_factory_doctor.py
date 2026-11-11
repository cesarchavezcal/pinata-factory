import json
import tempfile
import unittest
from pathlib import Path

from scripts.factory_doctor import SessionMetrics, TranscriptScorer, format_report_markdown


class TestFactoryDoctor(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.transcript_file = Path(self.temp_dir.name) / "transcript.jsonl"

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_clean_session_scoring(self):
        # Write clean steps
        steps = [
            {"content": "User request", "tool_calls": []},
            {
                "content": "Running test",
                "tool_calls": [{"name": "run_command", "arguments": {"CommandLine": "npm test"}}],
            },
            {"content": "Output clean", "status": "DONE"},
        ]
        with open(self.transcript_file, "w") as f:
            for s in steps:
                f.write(json.dumps(s) + "\n")

        scorer = TranscriptScorer(self.transcript_file)
        metrics = scorer.parse()

        self.assertEqual(metrics.total_steps, 3)
        self.assertEqual(metrics.total_tool_calls, 1)
        self.assertEqual(metrics.plan_mode_violations, 0)
        self.assertEqual(metrics.tool_loop_count, 0)
        self.assertEqual(metrics.compliance_score, 1.0)
        self.assertEqual(metrics.efficiency_score, 1.0)
        self.assertEqual(metrics.status, "PASS")

    def test_plan_mode_violation_detection(self):
        # Write a session where user asked /plan, but agent ran git commit
        steps = [
            {"content": "/plan What should we do?", "tool_calls": []},
            {
                "content": "Executing commit without permission",
                "tool_calls": [{"name": "run_command", "arguments": {"CommandLine": "git commit -m 'oops'"}}],
            },
        ]
        with open(self.transcript_file, "w") as f:
            for s in steps:
                f.write(json.dumps(s) + "\n")

        scorer = TranscriptScorer(self.transcript_file)
        metrics = scorer.parse()

        self.assertEqual(metrics.plan_mode_violations, 1)
        self.assertLess(metrics.compliance_score, 1.0)
        self.assertEqual(metrics.status, "WARN")

    def test_tool_loop_detection(self):
        # Repeated identical tool calls
        steps = [
            {
                "content": "Loop 1",
                "tool_calls": [{"name": "run_command", "arguments": {"CommandLine": "pytest"}}],
            },
            {
                "content": "Loop 2",
                "tool_calls": [{"name": "run_command", "arguments": {"CommandLine": "pytest"}}],
            },
            {
                "content": "Loop 3",
                "tool_calls": [{"name": "run_command", "arguments": {"CommandLine": "pytest"}}],
            },
        ]
        with open(self.transcript_file, "w") as f:
            for s in steps:
                f.write(json.dumps(s) + "\n")

        scorer = TranscriptScorer(self.transcript_file)
        metrics = scorer.parse()

        self.assertGreater(metrics.tool_loop_count, 0)
        self.assertLess(metrics.efficiency_score, 1.0)

    def test_markdown_report_formatting(self):
        m1 = SessionMetrics(session_id="session-1234", compliance_score=1.0, efficiency_score=0.9)
        report = format_report_markdown([m1])
        self.assertIn("Factory Health Grade", report)
        self.assertIn("session-1234", report)


if __name__ == "__main__":
    unittest.main()
