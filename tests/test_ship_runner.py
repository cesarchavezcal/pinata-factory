import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

class TestShipRunner(unittest.TestCase):
    def setUp(self):
        self.ship_skill_path = ROOT_DIR / ".agents" / "skills" / "ship" / "SKILL.md"

    def test_ship_skill_exists(self):
        self.assertTrue(self.ship_skill_path.is_file(), ".agents/skills/ship/SKILL.md must exist")

    def test_ship_skill_size_under_5kb(self):
        self.assertTrue(self.ship_skill_path.is_file())
        size_bytes = self.ship_skill_path.stat().st_size
        self.assertLess(size_bytes, 5120, f"SKILL.md must be under 5 KB, current size: {size_bytes} bytes")

    def test_ship_skill_content(self):
        content = self.ship_skill_path.read_text(encoding="utf-8")

        # Must declare name: ship
        self.assertIn("name: ship", content)

        # Must resolve scorer role from models.yml without hardcoded models
        self.assertIn("models.yml", content)
        self.assertIn("scorer", content)

        # Must reference merge_risk script or merge-risk skill
        self.assertTrue("merge_risk.py" in content or "merge-risk" in content)

        # Must reference 5 scoring categories
        dimensions = ["Alignment", "Impact", "Verification", "Rollback", "Error Detection"]
        for dim in dimensions:
            self.assertIn(dim, content, f"Ship runner must reference scoring dimension: '{dim}'")

        # Must enforce strict 100% green CI gate for low-risk
        self.assertIn("low-risk", content)
        self.assertTrue("100%" in content or "zero failing" in content)

        # Must emit WAIT FOR CÉSAR on medium or high risk
        self.assertIn("WAIT FOR CÉSAR", content)

        # Must forbid branch deletion
        self.assertTrue("--delete-branch" in content or "Never delete branch" in content)

        # Must produce merge-risk.json
        self.assertIn("merge-risk.json", content)

if __name__ == "__main__":
    unittest.main()
