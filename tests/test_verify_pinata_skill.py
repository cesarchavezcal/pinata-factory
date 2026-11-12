import re
import unittest
from pathlib import Path


class TestVerifyPinataSkill(unittest.TestCase):
    def setUp(self):
        self.repo_root = Path(__file__).resolve().parent.parent
        self.verify_pinata_path = (
            self.repo_root / ".agents" / "skills" / "verify-pinata" / "SKILL.md"
        )
        self.verify_app_path = (
            self.repo_root / ".agents" / "skills" / "verify-app" / "SKILL.md"
        )
        self.implement_ticket_path = (
            self.repo_root / ".agents" / "skills" / "implement-ticket" / "SKILL.md"
        )
        self.orchestrate_path = (
            self.repo_root / ".agents" / "skills" / "orchestrate" / "SKILL.md"
        )

    def test_verify_pinata_skill_exists_and_has_frontmatter(self):
        self.assertTrue(self.verify_pinata_path.is_file(), f"Missing {self.verify_pinata_path}")
        content = self.verify_pinata_path.read_text(encoding="utf-8")
        self.assertRegex(content, r"^---\s*\nname:\s*verify-pinata")

    def test_verify_pinata_has_playwright_and_320px_check_and_screenshots(self):
        content = self.verify_pinata_path.read_text(encoding="utf-8")
        self.assertRegex(content, r"(?i)playwright")
        self.assertIn("320", content)
        self.assertRegex(content, r"(?i)screenshot")
        self.assertIn("artifacts/", content)
        self.assertIn("verify.md", content)

    def test_skills_require_each_factory_repo_to_have_its_own_verify_app(self):
        verify_app_content = self.verify_app_path.read_text(encoding="utf-8")
        self.assertRegex(verify_app_content, r"(?i)each.*repo.*verify-<app>")

    def test_final_report_step_checklist_required_in_implement_ticket_and_orchestrate(self):
        impl_content = self.implement_ticket_path.read_text(encoding="utf-8")
        orch_content = self.orchestrate_path.read_text(encoding="utf-8")

        for content in [impl_content, orch_content]:
            self.assertRegex(content, r"(?i)final.*report.*step checklist")
            self.assertIn("Command", content)
            self.assertRegex(content, r"(?i)proof file")


if __name__ == "__main__":
    unittest.main()
