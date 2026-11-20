import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

class TestSharedRulesAndSkillIndex(unittest.TestCase):
    def setUp(self):
        self.shared_rules_path = ROOT_DIR / "docs" / "shared-rules.md"
        self.skill_index_path = ROOT_DIR / "SKILL-INDEX.md"

    def test_shared_rules_exists(self):
        self.assertTrue(self.shared_rules_path.is_file(), "docs/shared-rules.md must exist")

    def test_shared_rules_content(self):
        content = self.shared_rules_path.read_text(encoding="utf-8")
        
        # Check required architectural sections
        required_sections = [
            "Single-Thread Discipline",
            "Model Roles & models.yml Resolution",
            "Merge Policy & Risk Tiers",
            "Verification & Audit Standards",
        ]
        for section in required_sections:
            self.assertIn(section, content, f"docs/shared-rules.md must contain section: '{section}'")

        # Check required roles from models.yml are referenced
        required_roles = ["briefer", "planner", "epic_planner", "builder", "auditor", "scorer", "subagents"]
        for role in required_roles:
            self.assertIn(role, content, f"docs/shared-rules.md must reference role: '{role}'")

        # Invariant: runner rules should not hardcode specific model names as runtime assignments
        self.assertIn("models.yml", content, "docs/shared-rules.md must specify models.yml as single source of truth")

    def test_skill_index_exists(self):
        self.assertTrue(self.skill_index_path.is_file(), "SKILL-INDEX.md must exist at root")

    def test_skill_index_content(self):
        content = self.skill_index_path.read_text(encoding="utf-8")

        # Must define Global Hub Layer and Project Layer
        self.assertIn("Global Hub Layer", content)
        self.assertIn("Project Layer", content)

        # Must index the five runners
        runners = ["brief", "planner", "work", "review", "ship", "orchestrate"]
        for runner in runners:
            self.assertIn(f"`{runner}`", content, f"SKILL-INDEX.md must index runner: '{runner}'")

        # Must index core global planning, build, and review skills
        core_skills = [
            "wayfinder", "grill-with-docs", "to-spec", "to-tickets", "domain-modeling",
            "poteto-mode", "tdd", "review-pr", "interrogate", "merge-risk",
            "interface-engineering", "select-project", "verify-app"
        ]
        for skill in core_skills:
            self.assertIn(f"`{skill}`", content, f"SKILL-INDEX.md must index skill: '{skill}'")

        # Must not index removed skills
        self.assertNotIn("`design-director`", content)
        self.assertNotIn("`impeccable`", content)

        # Must index project-specific skills
        project_skills = [
            "verify-<app>", "copy", "color", "defaults",
            "icons", "emil-design-eng", "animate", "motion",
            "animation-performance", "mobile-native"
        ]
        for pskill in project_skills:
            self.assertIn(f"`{pskill}`", content, f"SKILL-INDEX.md must index project skill: '{pskill}'")

if __name__ == "__main__":
    unittest.main()
