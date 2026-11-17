import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

class TestPlanRunner(unittest.TestCase):
    def setUp(self):
        self.plan_skill_path = ROOT_DIR / ".agents" / "skills" / "plan" / "SKILL.md"

    def test_plan_skill_exists(self):
        self.assertTrue(self.plan_skill_path.is_file(), ".agents/skills/plan/SKILL.md must exist")

    def test_plan_skill_size_under_5kb(self):
        self.assertTrue(self.plan_skill_path.is_file())
        size_bytes = self.plan_skill_path.stat().st_size
        self.assertLess(size_bytes, 5120, f"SKILL.md must be under 5 KB, current size: {size_bytes} bytes")

    def test_plan_skill_content(self):
        content = self.plan_skill_path.read_text(encoding="utf-8")

        # Must declare name: plan
        self.assertIn("name: plan", content)

        # Must resolve roles from models.yml without hardcoded models
        self.assertIn("models.yml", content)
        self.assertIn("planner", content)
        self.assertIn("epic_planner", content)

        # Must consume brief handoff file
        self.assertIn(".factory/briefs/", content)

        # Must dynamically load sub-skills
        sub_skills = ["wayfinder", "to-spec", "to-tickets", "interface-engineering"]
        for sub in sub_skills:
            self.assertIn(sub, content, f"Plan runner must reference sub-skill: '{sub}'")

        # Must mandate artifacts output
        self.assertIn("artifacts/", content)
        self.assertIn("context.md", content)
        self.assertIn("plan.md", content)

        # Must enforce pure planning invariant
        self.assertIn("zero", content.lower())

if __name__ == "__main__":
    unittest.main()
