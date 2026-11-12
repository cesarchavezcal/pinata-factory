import re
import unittest
from pathlib import Path


class TestProofBackedWorkflow(unittest.TestCase):
    def setUp(self):
        self.repo_root = Path(__file__).resolve().parent.parent
        self.implement_ticket_path = (
            self.repo_root / ".agents" / "skills" / "implement-ticket" / "SKILL.md"
        )
        self.orchestrate_path = (
            self.repo_root / ".agents" / "skills" / "orchestrate" / "SKILL.md"
        )
        self.review_pr_path = (
            self.repo_root / ".agents" / "skills" / "review-pr" / "SKILL.md"
        )
        self.pr_template_path = self.repo_root / ".github" / "PULL_REQUEST_TEMPLATE.md"
        self.pr_skill_path = self.repo_root / ".agents" / "skills" / "pr" / "SKILL.md"

    def test_implement_ticket_has_step_0_and_proof_files(self):
        content = self.implement_ticket_path.read_text(encoding="utf-8")
        self.assertIn("STEP 0", content)
        self.assertIn("poteto-mode", content)
        self.assertRegex(content, r"verify-[<a-zA-Z0-9_\-]+")
        # Must stop and ask if verify-<app> is missing
        self.assertRegex(content, r"(?i)stop and ask.*verify-")
        # Every phase must require proof file paths
        self.assertIn("artifacts/", content)
        self.assertIn("verify.md", content)
        self.assertIn("audit.json", content)

    def test_orchestrate_has_step_0_and_proof_files(self):
        content = self.orchestrate_path.read_text(encoding="utf-8")
        self.assertIn("STEP 0", content)
        self.assertIn("poteto-mode", content)
        self.assertRegex(content, r"verify-[<a-zA-Z0-9_\-]+")
        self.assertRegex(content, r"(?i)stop and ask.*verify-")
        self.assertIn("artifacts/", content)

    def test_pr_template_and_pr_skill_require_proof_files(self):
        pr_tmpl = self.pr_template_path.read_text(encoding="utf-8")
        self.assertIn("artifacts/", pr_tmpl)
        self.assertIn("verify.md", pr_tmpl)
        self.assertIn("audit.json", pr_tmpl)
        self.assertRegex(pr_tmpl, r"(?i)proof file")

        pr_skill = self.pr_skill_path.read_text(encoding="utf-8")
        self.assertIn("artifacts/", pr_skill)
        self.assertIn("verify.md", pr_skill)
        self.assertIn("audit.json", pr_skill)
        self.assertRegex(pr_skill, r"(?i)proof file")

    def test_review_pr_one_auditor_rule_no_gemini_auditor_allowance(self):
        content = self.review_pr_path.read_text(encoding="utf-8")
        self.assertIn("models.yml", content)
        # Should not allow Gemini auditor when models.yml says grok-4.7
        self.assertNotIn("Gemini Preference & Differing Effort", content)
        self.assertRegex(content, r"(?i)`?models\.yml`? is the only.*auditor")


if __name__ == "__main__":
    unittest.main()
