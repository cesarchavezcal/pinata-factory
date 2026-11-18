import os
import re
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

class TestOrchestrateThinHarness(unittest.TestCase):
    def setUp(self):
        self.orchestrate_skill_path = ROOT_DIR / ".agents" / "skills" / "orchestrate" / "SKILL.md"
        self.run_epic_skill_path = ROOT_DIR / ".agents" / "skills" / "run-epic" / "SKILL.md"

    def test_orchestrate_skill_exists(self):
        self.assertTrue(self.orchestrate_skill_path.is_file(), ".agents/skills/orchestrate/SKILL.md must exist")

    def test_orchestrate_skill_size_under_6kb(self):
        self.assertTrue(self.orchestrate_skill_path.is_file())
        size_bytes = self.orchestrate_skill_path.stat().st_size
        self.assertLess(size_bytes, 6144, f"orchestrate/SKILL.md must be under 6 KB, current size: {size_bytes} bytes")

    def test_frontmatter(self):
        content = self.orchestrate_skill_path.read_text(encoding="utf-8")
        match = re.match(r"^---\n(.*?)\n---", content, re.DOTALL)
        self.assertIsNotNone(match, "Frontmatter missing or invalid")
        frontmatter = match.group(1)
        self.assertIn("name: orchestrate", frontmatter)
        self.assertIn("description:", frontmatter)

    def test_five_runners_pipeline_coordination(self):
        content = self.orchestrate_skill_path.read_text(encoding="utf-8")

        # Must coordinate the five runner skills in order
        runners = ["brief", "planner", "work", "review", "ship"]
        indices = []
        for r in runners:
            idx = content.find(f"${r}")
            if idx == -1:
                idx = content.find(f"`{r}`")
            self.assertNotEqual(idx, -1, f"Orchestrator must reference runner '{r}'")
            indices.append(idx)

        # Confirm sequential ordering: brief < planner < work < review < ship
        self.assertEqual(indices, sorted(indices), "Runners must be ordered sequentially: brief -> planner -> work -> review -> ship")

    def test_standalone_runner_invocability(self):
        content = self.orchestrate_skill_path.read_text(encoding="utf-8")
        self.assertTrue("standalone" in content.lower() or "individually" in content.lower())

    def test_file_based_handoff_contracts(self):
        content = self.orchestrate_skill_path.read_text(encoding="utf-8")
        handoff_files = [
            ".factory/briefs/",
            "plan.md",
            "test-evidence.txt",
            "verify.md",
            "audit.json",
            "merge-risk.json",
        ]
        for hf in handoff_files:
            self.assertIn(hf, content, f"Orchestrator must document file handoff: '{hf}'")

    def test_merge_verdict_requirements(self):
        content = self.orchestrate_skill_path.read_text(encoding="utf-8")
        self.assertIn("Merge verdict", content)
        self.assertIn("AUTO-MERGE", content)
        self.assertIn("WAIT FOR CÉSAR", content)
        self.assertIn("DO NOT MERGE", content)

    def test_run_epic_skill_removed(self):
        self.assertFalse(self.run_epic_skill_path.is_file(), "Legacy run-epic/SKILL.md must be removed")

    def test_planning_skills_enabled_for_model_invocation(self):
        for skill_name in ("wayfinder", "to-spec", "to-tickets"):
            path = ROOT_DIR / ".agents" / "skills" / skill_name / "SKILL.md"
            self.assertTrue(path.is_file(), f"Missing {path}")
            content = path.read_text(encoding="utf-8")
            match = re.match(r"^---\n(.*?)\n---", content, re.DOTALL)
            self.assertIsNotNone(match, f"Frontmatter missing in {skill_name}/SKILL.md")
            self.assertNotIn(
                "disable-model-invocation: true",
                match.group(1),
                f"{skill_name}/SKILL.md must not set disable-model-invocation: true",
            )

if __name__ == "__main__":
    unittest.main()
