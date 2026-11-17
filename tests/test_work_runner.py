import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

class TestWorkRunner(unittest.TestCase):
    def setUp(self):
        self.work_skill_path = ROOT_DIR / ".agents" / "skills" / "work" / "SKILL.md"

    def test_work_skill_exists(self):
        self.assertTrue(self.work_skill_path.is_file(), ".agents/skills/work/SKILL.md must exist")

    def test_work_skill_size_under_5kb(self):
        self.assertTrue(self.work_skill_path.is_file())
        size_bytes = self.work_skill_path.stat().st_size
        self.assertLess(size_bytes, 5120, f"SKILL.md must be under 5 KB, current size: {size_bytes} bytes")

    def test_work_skill_content(self):
        content = self.work_skill_path.read_text(encoding="utf-8")

        # Must declare name: work
        self.assertIn("name: work", content)

        # Must resolve builder role from models.yml without hardcoded models
        self.assertIn("models.yml", content)
        self.assertIn("builder", content)

        # Must consume plan.md handoff file
        self.assertIn("artifacts/", content)
        self.assertIn("plan.md", content)

        # Must pair with tdd skill and targeted poteto-mode loading
        self.assertIn("tdd", content)
        self.assertIn("poteto-mode", content)

        # Must produce test-evidence.txt
        self.assertIn("test-evidence.txt", content)

        # Must enforce never-merge invariant
        self.assertIn("never merge", content.lower())

if __name__ == "__main__":
    unittest.main()
