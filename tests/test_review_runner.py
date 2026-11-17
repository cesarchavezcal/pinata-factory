import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

class TestReviewRunner(unittest.TestCase):
    def setUp(self):
        self.review_skill_path = ROOT_DIR / ".agents" / "skills" / "review" / "SKILL.md"

    def test_review_skill_exists(self):
        self.assertTrue(self.review_skill_path.is_file(), ".agents/skills/review/SKILL.md must exist")

    def test_review_skill_size_under_5kb(self):
        self.assertTrue(self.review_skill_path.is_file())
        size_bytes = self.review_skill_path.stat().st_size
        self.assertLess(size_bytes, 5120, f"SKILL.md must be under 5 KB, current size: {size_bytes} bytes")

    def test_review_skill_content(self):
        content = self.review_skill_path.read_text(encoding="utf-8")

        # Must declare name: review
        self.assertIn("name: review", content)

        # Must resolve auditor role from models.yml without hardcoded models
        self.assertIn("models.yml", content)
        self.assertIn("auditor", content)

        # Must enforce auditor != builder
        self.assertIn("auditor != builder", content)

        # Must check for verify-<app> in target repo
        self.assertIn("verify-<app>", content)

        # Must support UI sub-skills
        ui_skills = ["break-ui", "match", "viewports"]
        for skill in ui_skills:
            self.assertIn(skill, content, f"Review runner must reference UI skill: '{skill}'")

        # Must reference review-pr and interrogate
        self.assertIn("review-pr", content)
        self.assertIn("interrogate", content)

        # Must produce verification and audit artifacts
        self.assertIn("verify.md", content)
        self.assertIn("audit.json", content)

if __name__ == "__main__":
    unittest.main()
