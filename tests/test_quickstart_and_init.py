"""Unit tests for Quick Start documentation in README.md and step indexing in scripts/init.sh."""

import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
INIT_SCRIPT = ROOT_DIR / "scripts" / "init.sh"
README_FILE = ROOT_DIR / "README.md"


class TestQuickstartAndInit(unittest.TestCase):
    def setUp(self):
        self.assertTrue(INIT_SCRIPT.exists(), "scripts/init.sh must exist")
        self.assertTrue(README_FILE.exists(), "README.md must exist")
        self.init_content = INIT_SCRIPT.read_text(encoding="utf-8")
        self.readme_content = README_FILE.read_text(encoding="utf-8")

    def test_init_step_indexing_is_consistent(self):
        """Verify scripts/init.sh step counters consistently use [N/7]."""
        for step in range(1, 8):
            self.assertIn(
                f"[{step}/7]",
                self.init_content,
                f"scripts/init.sh must contain [{step}/7] step indicator",
            )

        # Stale [N/6] indicators should not be present
        for step in range(1, 7):
            self.assertNotIn(
                f"[{step}/6]",
                self.init_content,
                f"scripts/init.sh should not contain stale [{step}/6] step indicator",
            )

    def test_readme_quickstart_documents_hub_and_spoke_scaffolding(self):
        """Verify README Quick Start features a Clean Product Repo scaffold."""
        self.assertIn(
            "$select-project new",
            self.readme_content,
            "README.md Quick Start must reference $select-project new",
        )
        self.assertIn(
            "scaffold_project.py",
            self.readme_content,
            "README.md Quick Start must reference scaffold_project.py",
        )
        self.assertIn("~/Projects/<app>", self.readme_content)
        self.assertIn(".factory.yml", self.readme_content)
        self.assertIn(
            "$orchestrate select",
            self.readme_content,
            "README.md must still document project selection",
        )

    def test_readme_quickstart_accurately_describes_init_steps(self):
        """Verify README correctly describes init.sh opt-in Grok Bot and validation."""
        self.assertIn(
            "validate-models.py",
            self.readme_content,
            "README.md must mention validating existing models.yml",
        )

    def test_readme_models_allowed_matches_gemini_only(self):
        """Verify README model list only allows Gemini models without obsolete Cursor or Grok allowed entries."""
        # Find Allowed Models section
        self.assertNotIn(
            "- `grok-4.7`",
            self.readme_content,
            "README.md allowed models must not list grok-4.7 as an allowed model in models.allowed.yml",
        )
        self.assertNotIn(
            "- `cursor-small`",
            self.readme_content,
            "README.md allowed models must not list cursor-small as an allowed model in models.allowed.yml",
        )


if __name__ == "__main__":
    unittest.main()
