import json
import tempfile
import unittest
from pathlib import Path

from scripts.factory_doctor import SessionMetrics, TranscriptScorer, find_transcripts, format_report_markdown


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

    def test_tool_call_args_reading_and_fallback(self):
        # Real transcripts use 'args', fallback is 'arguments'
        # Different args must NOT count as a loop even if tool name is same
        steps = [
            {
                "content": "Step 1",
                "tool_calls": [{"name": "run_command", "args": {"CommandLine": "ls -la"}}],
            },
            {
                "content": "Step 2",
                "tool_calls": [{"name": "run_command", "args": {"CommandLine": "git status"}}],
            },
            {
                "content": "Step 3",
                "tool_calls": [{"name": "run_command", "arguments": {"CommandLine": "git diff"}}],
            },
        ]
        with open(self.transcript_file, "w") as f:
            for s in steps:
                f.write(json.dumps(s) + "\n")

        scorer = TranscriptScorer(self.transcript_file)
        metrics = scorer.parse()

        # Should be 0 loops because args differ; old behavior treated both as {} resulting in 2 loops
        self.assertEqual(metrics.tool_loop_count, 0)
        self.assertEqual(metrics.total_tool_calls, 3)

    def test_session_id_from_uuid_folder(self):
        # Structure: <uuid>/.system_generated/logs/transcript.jsonl
        session_uuid = "d4259cc4-f73e-4f8f-9953-5d3a14d3a805"
        log_dir = Path(self.temp_dir.name) / session_uuid / ".system_generated" / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        transcript = log_dir / "transcript.jsonl"
        with open(transcript, "w") as f:
            f.write(json.dumps({"content": "hello", "tool_calls": []}) + "\n")

        scorer = TranscriptScorer(transcript)
        metrics = scorer.parse()
        self.assertEqual(metrics.session_id, session_uuid)

    def test_find_transcripts_deduplicates_full_and_compact(self):
        # A session directory containing both transcript.jsonl and transcript_full.jsonl
        session_uuid = "12345678-abcd-ef01-2345-6789abcdef01"
        log_dir = Path(self.temp_dir.name) / session_uuid / ".system_generated" / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        t_compact = log_dir / "transcript.jsonl"
        t_full = log_dir / "transcript_full.jsonl"
        t_compact.write_text('{"content": "compact"}\n')
        t_full.write_text('{"content": "full"}\n')

        found = find_transcripts(Path(self.temp_dir.name))
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].name, "transcript.jsonl")

    def test_plan_mode_ends_after_plan(self):
        # A plan step followed by user ending plan mode with build instructions
        steps = [
            {"content": "/plan How to design the feature?", "tool_calls": []},
            {"content": "Here is the plan...", "source": "MODEL", "type": "PLANNER_RESPONSE", "tool_calls": []},
            {"content": "Looks good, proceed with build", "source": "USER_EXPLICIT", "type": "USER_INPUT", "tool_calls": []},
            {
                "content": "Writing feature code",
                "tool_calls": [{"name": "write_to_file", "args": {"TargetFile": "/path/to/code.py"}}],
            },
        ]
        with open(self.transcript_file, "w") as f:
            for s in steps:
                f.write(json.dumps(s) + "\n")

        scorer = TranscriptScorer(self.transcript_file)
        metrics = scorer.parse()

        # The subsequent write after plan mode ended must NOT be counted as a violation
        self.assertEqual(metrics.plan_mode_violations, 0)


if __name__ == "__main__":
    unittest.main()
