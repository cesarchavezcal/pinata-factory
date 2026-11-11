import tempfile
import unittest
from pathlib import Path

from scripts.record_retro import RetroStore


class TestRecordRetro(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.store = RetroStore(memory_dir=Path(self.temp_dir.name))

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_record_single_lesson(self):
        lesson = self.store.record_lesson(
            failure_class="procedure_violation",
            target_skill="orchestrate",
            summary="Agent executed commit during plan mode",
            session_id="test-session-1",
        )
        self.assertTrue(lesson.id.startswith("lesson-"))
        lessons = self.store.list_lessons()
        self.assertEqual(len(lessons), 1)
        self.assertEqual(lessons[0].failure_class, "procedure_violation")

        patterns = self.store.list_patterns()
        self.assertIn("procedure_violation::orchestrate", patterns)
        self.assertEqual(patterns["procedure_violation::orchestrate"]["count"], 1)
        self.assertFalse(patterns["procedure_violation::orchestrate"]["threshold_met"])

    def test_pattern_repetition_threshold(self):
        # Record 3 occurrences to trigger threshold
        for i in range(3):
            self.store.record_lesson(
                failure_class="template_inertia",
                target_skill="impeccable",
                summary=f"Kept legacy cards attempt {i}",
            )

        patterns = self.store.list_patterns()
        self.assertEqual(patterns["template_inertia::impeccable"]["count"], 3)
        self.assertTrue(patterns["template_inertia::impeccable"]["threshold_met"])

        graduated = self.store.check_thresholds(threshold=3)
        self.assertEqual(len(graduated), 1)
        self.assertEqual(graduated[0]["pattern_key"], "template_inertia::impeccable")


if __name__ == "__main__":
    unittest.main()
