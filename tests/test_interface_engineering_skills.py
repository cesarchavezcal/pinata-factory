import os
import re
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IE_PATH = os.path.join(REPO_ROOT, ".agents", "skills", "interface-engineering", "SKILL.md")
INIT_PATH = os.path.join(REPO_ROOT, ".agents", "skills", "interface-init", "SKILL.md")

class TestInterfaceEngineeringSkills(unittest.TestCase):
    """Test suite validating interface-engineering orchestrator and interface-init skills."""

    def test_skills_exist_and_bounded_size(self):
        """Verifies both skills exist and are under 5 KB."""
        self.assertTrue(os.path.exists(IE_PATH), f"interface-engineering skill missing at {IE_PATH}")
        self.assertTrue(os.path.exists(INIT_PATH), f"interface-init skill missing at {INIT_PATH}")
        
        ie_size = os.path.getsize(IE_PATH)
        init_size = os.path.getsize(INIT_PATH)
        self.assertLess(ie_size, 5120, f"interface-engineering exceeds 5 KB ({ie_size} bytes)")
        self.assertLess(init_size, 5120, f"interface-init exceeds 5 KB ({init_size} bytes)")

    def test_orchestrator_contracts(self):
        """Verifies interface-engineering selective loading and lifecycle coordination."""
        with open(IE_PATH, "r", encoding="utf-8") as f:
            content = f.read()

        # Token rule / selective loading
        self.assertTrue(re.search(r"only the (specialized )?skills|selects only the skills", content, re.IGNORECASE))
        self.assertTrue(re.search(r"token (rule|efficiency)", content, re.IGNORECASE))
        
        # Sub-skills referenced
        for skill in ["interface-init", "interface-planning", "component-discovery", "interface-composition", "interface-validation", "interface-audit"]:
            self.assertIn(skill, content)
            
        # Methodology linkage
        self.assertIn("docs/interface-engineering/methodology.md", content)

    def test_init_contracts(self):
        """Verifies interface-init greenfield, brownfield, and incremental contracts."""
        with open(INIT_PATH, "r", encoding="utf-8") as f:
            content = f.read()

        # Greenfield & Brownfield support
        self.assertTrue(re.search(r"new project|greenfield", content, re.IGNORECASE))
        self.assertTrue(re.search(r"existing project|brownfield", content, re.IGNORECASE))
        
        # Incremental & non-destructive
        self.assertTrue(re.search(r"incremental", content, re.IGNORECASE))
        self.assertTrue(re.search(r"do not overwrite|preserve existing", content, re.IGNORECASE))
        
        # Fact vs improvement separation
        self.assertTrue(re.search(r"separate(ly)? from (proposed )?improvement|without silently improving", content, re.IGNORECASE))
        
        # Target project folders
        self.assertIn(".factory", content)
        self.assertIn("interface-manifest", content)
        
        # Methodology linkage
        self.assertIn("docs/interface-engineering/methodology.md", content)

    def test_generic_invariants_no_project_tokens(self):
        """Verifies no client project specific tokens exist in hub skills."""
        for path in [IE_PATH, INIT_PATH]:
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    content = f.read()
                self.assertNotIn("pinata_token", content)
                self.assertNotIn("#1a1a1a", content)

if __name__ == "__main__":
    unittest.main()
