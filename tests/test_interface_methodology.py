import os
import re
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC_PATH = os.path.join(REPO_ROOT, "docs", "interface-engineering", "methodology.md")

class TestInterfaceMethodologyDoc(unittest.TestCase):
    """Test suite validating the shared interface engineering methodology document contracts."""

    def setUp(self):
        self.assertTrue(os.path.exists(DOC_PATH), f"Methodology document missing at {DOC_PATH}")
        with open(DOC_PATH, "r", encoding="utf-8") as f:
            self.content = f.read()

    def test_decision_order_contract(self):
        """Verifies explicit Reuse -> Compose -> Extend -> Create decision order."""
        self.assertIn("Reuse", self.content)
        self.assertIn("Compose", self.content)
        self.assertIn("Extend", self.content)
        self.assertIn("Create", self.content)
        # Verify order of precedence
        idx_reuse = self.content.find("Reuse")
        idx_compose = self.content.find("Compose", idx_reuse)
        idx_extend = self.content.find("Extend", idx_compose)
        idx_create = self.content.find("Create", idx_extend)
        self.assertTrue(idx_reuse < idx_compose < idx_extend < idx_create)
        # Check rule against unnecessary component creation
        self.assertTrue(re.search(r"when (not|to avoid) (creating|to create) a new component", self.content, re.IGNORECASE))

    def test_composition_vs_specialization(self):
        """Verifies composition vs specialization distinction and concrete examples."""
        self.assertIn("Composition", self.content)
        self.assertIn("Specialization", self.content)
        self.assertIn("DashboardToolbar", self.content)
        self.assertIn("SearchField", self.content)
        self.assertIn("IconButton", self.content)
        self.assertIn("LoadingButton", self.content)
        # BEM must be rejected as structural hierarchy
        self.assertTrue(re.search(r"BEM.*not.*hierarch|reject.*BEM|do not use BEM", self.content, re.IGNORECASE))

    def test_atomic_design_reference(self):
        """Verifies Atomic Design is treated as a flexible reference rather than rigid dogma."""
        self.assertIn("Atomic Design", self.content)
        self.assertTrue(re.search(r"reference only|flexible reference|not a rigid taxonomy", self.content, re.IGNORECASE))

    def test_discovery_vs_improvement_separation(self):
        """Verifies discovery is strictly separated from improvement."""
        self.assertTrue(re.search(r"discovery.*separate.*improvement|document.*current.*before proposing", self.content, re.IGNORECASE))

    def test_governance_and_risk(self):
        """Verifies human approval and high-risk classification for canonical foundation changes."""
        self.assertTrue(re.search(r"human approval|human sign-off", self.content, re.IGNORECASE))
        self.assertTrue(re.search(r"high-risk|high risk", self.content, re.IGNORECASE))
        self.assertTrue(re.search(r"never auto-merge|never auto-merged|Ship never", self.content, re.IGNORECASE))

    def test_milestone_based_promotion(self):
        """Verifies milestone-based component promotion rules."""
        self.assertTrue(re.search(r"milestone-based|milestone promotion", self.content, re.IGNORECASE))
        self.assertTrue(re.search(r"reused before.*registered|reuse.*before.*promotion", self.content, re.IGNORECASE))

    def test_metadata_and_manifest_spec(self):
        """Verifies component metadata fields and project manifest schema."""
        required_fields = ["name", "level", "purpose", "relationships", "variants", "provenance"]
        for field in required_fields:
            self.assertIn(field, self.content)
        self.assertIn("interface-manifest", self.content)

    def test_project_vs_hub_layering(self):
        """Verifies clear repository boundary favoring .factory/ and .agents/ over .ai/."""
        self.assertIn(".factory", self.content)
        self.assertIn(".agents", self.content)
        self.assertTrue(re.search(r"not (a new )?`?\.ai|prefer.*\.factory.*over.*\.ai", self.content, re.IGNORECASE))

    def test_generic_invariant_no_project_tokens(self):
        """Verifies no client project specific design tokens exist in hub doc."""
        self.assertNotIn("pinata-website", self.content)
        self.assertNotIn("pinata_token", self.content)

if __name__ == "__main__":
    unittest.main()
