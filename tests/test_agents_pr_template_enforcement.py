import os
import unittest


class TestAgentsPRTemplateEnforcement(unittest.TestCase):
    def setUp(self):
        self.repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.agents_path = os.path.join(self.repo_root, "AGENTS.md")
    def test_agents_md_enforces_short_pr_template(self):
        with open(self.agents_path, "r", encoding="utf-8") as f:
            content = f.read()

        # Must mandate 4 sections in section 5
        self.assertIn("## Why", content)
        self.assertIn("## What changed", content)
        self.assertIn("## How it was tested", content)
        self.assertIn("models.yml", content)
        self.assertIn("Closes #", content)


if __name__ == "__main__":
    unittest.main()
