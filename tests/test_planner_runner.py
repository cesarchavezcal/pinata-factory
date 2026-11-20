import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

class TestPlannerRunner(unittest.TestCase):
    def setUp(self):
        self.planner_skill_path = ROOT_DIR / ".agents" / "skills" / "planner" / "SKILL.md"
        self.old_plan_skill_path = ROOT_DIR / ".agents" / "skills" / "plan" / "SKILL.md"

    def test_planner_skill_exists_and_old_plan_removed(self):
        self.assertTrue(self.planner_skill_path.is_file(), ".agents/skills/planner/SKILL.md must exist")
        self.assertFalse(self.old_plan_skill_path.exists(), "Old .agents/skills/plan/ directory must be removed")

    def test_planner_skill_size_under_5kb(self):
        self.assertTrue(self.planner_skill_path.is_file())
        size_bytes = self.planner_skill_path.stat().st_size
        self.assertLess(size_bytes, 5120, f"SKILL.md must be under 5 KB, current size: {size_bytes} bytes")

    def test_planner_skill_content(self):
        content = self.planner_skill_path.read_text(encoding="utf-8")

        # Must declare name: planner
        self.assertIn("name: planner", content)

        # Must resolve roles from models.yml without hardcoded models
        self.assertIn("models.yml", content)
        self.assertIn("planner", content)
        self.assertIn("epic_planner", content)

        # Must consume brief handoff file
        self.assertIn(".factory/briefs/", content)

        # Must dynamically load sub-skills
        sub_skills = ["wayfinder", "to-spec", "to-tickets", "interface-engineering"]
        for sub in sub_skills:
            self.assertIn(sub, content, f"Planner runner must reference sub-skill: '{sub}'")

        # Must mandate artifacts output
        self.assertIn("artifacts/", content)
        self.assertIn("context.md", content)
        self.assertIn("plan.md", content)

        # Must enforce pure planning invariant
        self.assertIn("zero", content.lower())

        # Must integrate grill-with-docs (gated) and reference .agents/agents/planner.md
        self.assertIn("grill-with-docs", content)
        self.assertIn(".agents/agents/planner.md", content)

    def test_planner_agent_integrates_gated_grill_with_docs(self):
        agent_path = ROOT_DIR / ".agents" / "agents" / "planner.md"
        self.assertTrue(agent_path.is_file(), ".agents/agents/planner.md must exist")
        content = agent_path.read_text(encoding="utf-8")
        self.assertIn("grill-with-docs", content)
        self.assertIn("CONTEXT.md", content)
        self.assertIn("epic_planner", content)

if __name__ == "__main__":
    unittest.main()
