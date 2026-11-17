import os
import re
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IE_PATH = os.path.join(REPO_ROOT, ".agents", "skills", "interface-engineering", "SKILL.md")
INIT_PATH = os.path.join(REPO_ROOT, ".agents", "skills", "interface-init", "SKILL.md")
DISC_PATH = os.path.join(REPO_ROOT, ".agents", "skills", "component-discovery", "SKILL.md")
PLAN_PATH = os.path.join(REPO_ROOT, ".agents", "skills", "interface-planning", "SKILL.md")
COMP_PATH = os.path.join(REPO_ROOT, ".agents", "skills", "interface-composition", "SKILL.md")
EVOL_PATH = os.path.join(REPO_ROOT, ".agents", "skills", "component-evolution", "SKILL.md")
VAL_PATH = os.path.join(REPO_ROOT, ".agents", "skills", "interface-validation", "SKILL.md")
GOV_PATH = os.path.join(REPO_ROOT, ".agents", "skills", "design-system-governance", "SKILL.md")
AUDIT_PATH = os.path.join(REPO_ROOT, ".agents", "skills", "interface-audit", "SKILL.md")

class TestInterfaceEngineeringSkills(unittest.TestCase):
    """Test suite validating interface-engineering orchestrator and specialized skills."""

    def test_skills_exist_and_bounded_size(self):
        """Verifies skills exist and are under 5 KB."""
        skills = [
            ("interface-engineering", IE_PATH),
            ("interface-init", INIT_PATH),
            ("component-discovery", DISC_PATH),
            ("interface-planning", PLAN_PATH),
            ("interface-composition", COMP_PATH),
            ("component-evolution", EVOL_PATH),
            ("interface-validation", VAL_PATH),
            ("design-system-governance", GOV_PATH),
            ("interface-audit", AUDIT_PATH),
        ]
        for name, path in skills:
            self.assertTrue(os.path.exists(path), f"{name} skill missing at {path}")
            size = os.path.getsize(path)
            self.assertLess(size, 5120, f"{name} exceeds 5 KB ({size} bytes)")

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

    def test_component_discovery_contracts(self):
        """Verifies component-discovery inspects registry and codebase, enforces milestone promotion separation, and prevents over-atomization."""
        with open(DISC_PATH, "r", encoding="utf-8") as f:
            content = f.read()

        # Search both registry and codebase
        self.assertTrue(re.search(r"registry", content, re.IGNORECASE))
        self.assertTrue(re.search(r"codebase", content, re.IGNORECASE))

        # Separate promotion from discovery / no auto-promotion
        self.assertTrue(re.search(r"separate.*promotion|promotion.*separate", content, re.IGNORECASE))
        self.assertTrue(re.search(r"do not auto-promote|not auto-promote|never auto-promote", content, re.IGNORECASE))

        # Do not mechanically extract every child element
        self.assertTrue(re.search(r"do not mechanically extract|over-atomiz|not mechanically", content, re.IGNORECASE))

        # Reuse -> Compose -> Extend -> Create
        self.assertTrue(re.search(r"Reuse.*Compose.*Extend.*Create", content))
        self.assertIn("docs/interface-engineering/methodology.md", content)

    def test_interface_planning_contracts(self):
        """Verifies interface-planning translates intent into plans without implementing or approving changes."""
        with open(PLAN_PATH, "r", encoding="utf-8") as f:
            content = f.read()

        # Translate intent, journeys, functional requirements
        self.assertTrue(re.search(r"intent", content, re.IGNORECASE))
        self.assertTrue(re.search(r"journeys|requirements", content, re.IGNORECASE))

        # Actionable interface plan
        self.assertTrue(re.search(r"actionable interface plan|interface plan", content, re.IGNORECASE))

        # Does not implement components or approve registry changes
        self.assertTrue(re.search(r"does not (independently )?implement", content, re.IGNORECASE))
        self.assertTrue(re.search(r"(does not|never) approve registry changes|not approve registry", content, re.IGNORECASE))

        # Flexible Atomic design reference
        self.assertTrue(re.search(r"without forcing Atomic Design|Atomic Design.*reference", content, re.IGNORECASE))

        # Reuse -> Compose -> Extend -> Create
        self.assertTrue(re.search(r"Reuse.*Compose.*Extend.*Create", content))
        self.assertIn("docs/interface-engineering/methodology.md", content)

    def test_interface_composition_contracts(self):
        """Verifies interface-composition assembles screens from existing blocks without over-atomizing."""
        with open(COMP_PATH, "r", encoding="utf-8") as f:
            content = f.read()

        # Composes from existing building blocks
        self.assertTrue(re.search(r"compos(e|ing|ition)", content, re.IGNORECASE))
        self.assertTrue(re.search(r"existing (building blocks|components|primitives)", content, re.IGNORECASE))

        # Does not turn every visual block into an extracted component / avoids over-atomization
        self.assertTrue(re.search(r"not (every|all) visual block|does not (automatically|mechanically) become an extracted|over-atomiz", content, re.IGNORECASE))
        self.assertTrue(re.search(r"do not mechanically (extract|atomize)", content, re.IGNORECASE))

        # Reuse -> Compose -> Extend -> Create
        self.assertTrue(re.search(r"Reuse.*Compose.*Extend.*Create", content))
        self.assertIn("docs/interface-engineering/methodology.md", content)

    def test_component_evolution_contracts(self):
        """Verifies component-evolution governs gaps with precedence, explicit justification, alternatives, and milestone-based promotion."""
        with open(EVOL_PATH, "r", encoding="utf-8") as f:
            content = f.read()

        # Precedence
        self.assertTrue(re.search(r"Reuse.*Compose.*Extend.*Create", content))

        # Search registry and codebase before extend or create
        self.assertTrue(re.search(r"registry", content, re.IGNORECASE))
        self.assertTrue(re.search(r"codebase", content, re.IGNORECASE))

        # Explicit justification required
        self.assertTrue(re.search(r"explicit justification|mandatory justification", content, re.IGNORECASE))

        # Surface uncertainty and alternatives
        self.assertTrue(re.search(r"surface(s)? uncertainty|alternatives", content, re.IGNORECASE))

        # Milestone-based promotion without auto-promotion
        self.assertTrue(re.search(r"milestone-based|milestone promotion", content, re.IGNORECASE))
        self.assertTrue(re.search(r"do not auto-promote|not auto-promote|never auto-promote|without auto-promotion", content, re.IGNORECASE))

        # Methodology linkage
        self.assertIn("docs/interface-engineering/methodology.md", content)

    def test_interface_validation_contracts(self):
        """Verifies interface-validation defines component/interface tiers, uses verify-<app>, and logs NOT RUN."""
        with open(VAL_PATH, "r", encoding="utf-8") as f:
            content = f.read()

        # Component-level validation
        self.assertTrue(re.search(r"component-level", content, re.IGNORECASE))
        self.assertTrue(re.search(r"interaction states|keyboard|accessibility|a11y", content, re.IGNORECASE))

        # Interface-level validation
        self.assertTrue(re.search(r"interface-level", content, re.IGNORECASE))
        self.assertTrue(re.search(r"visual (hierarchy|consistency)|functional flows|responsive", content, re.IGNORECASE))

        # verify-<app> reuse and NOT RUN logging
        self.assertTrue(re.search(r"verify-<app>|verify-pinata", content, re.IGNORECASE))
        self.assertTrue(re.search(r"NOT RUN", content))
        self.assertTrue(re.search(r"do not claim.*passed|never claim.*passed", content, re.IGNORECASE))

        # Methodology linkage
        self.assertIn("docs/interface-engineering/methodology.md", content)

    def test_design_system_governance_contracts(self):
        """Verifies design-system-governance enforces human approval, high-risk status, and proposal/regression workflow."""
        with open(GOV_PATH, "r", encoding="utf-8") as f:
            content = f.read()

        # Human approval for canonical and foundation changes
        self.assertTrue(re.search(r"human approval|human review|human sign-off", content, re.IGNORECASE))
        self.assertTrue(re.search(r"canonical.*(registry|foundation)|foundation.*(registry|changes)", content, re.IGNORECASE))

        # High-risk classification and Ship never auto-merges
        self.assertTrue(re.search(r"high-risk", content, re.IGNORECASE))
        self.assertTrue(re.search(r"never auto-merge|not auto-merge", content, re.IGNORECASE))

        # Structural and behavioral changes proposal & regression workflow
        self.assertTrue(re.search(r"structural|behavioral", content, re.IGNORECASE))
        self.assertTrue(re.search(r"proposal", content, re.IGNORECASE))
        self.assertTrue(re.search(r"regression", content, re.IGNORECASE))

        # Product-specific registry in project repo
        self.assertTrue(re.search(r"product-specific|project repo", content, re.IGNORECASE))

        # Methodology linkage
        self.assertIn("docs/interface-engineering/methodology.md", content)

    def test_interface_audit_contracts(self):
        """Verifies interface-audit evaluates 5 core dimensions and separates observed facts from improvements."""
        with open(AUDIT_PATH, "r", encoding="utf-8") as f:
            content = f.read()

        # 5 core dimensions
        self.assertTrue(re.search(r"duplication", content, re.IGNORECASE))
        self.assertTrue(re.search(r"inconsistenc(y|ies)", content, re.IGNORECASE))
        self.assertTrue(re.search(r"accessibility|a11y", content, re.IGNORECASE))
        self.assertTrue(re.search(r"responsiveness|responsive", content, re.IGNORECASE))
        self.assertTrue(re.search(r"missing abstractions?", content, re.IGNORECASE))

        # Separation of discovery from improvement / document current system first
        self.assertTrue(re.search(r"document (the )?current system first|current system before", content, re.IGNORECASE))
        self.assertTrue(re.search(r"separate.*(findings|improvement)|separat(ed|ion|ely).*(fact|finding|improvement)", content, re.IGNORECASE))
        self.assertTrue(re.search(r"do not present (new )?improvements as (if they were )?part of the original|without presenting improvements", content, re.IGNORECASE))

        # /interface-audit entry point reference
        self.assertTrue(re.search(r"/interface-audit", content))

        # Methodology linkage
        self.assertIn("docs/interface-engineering/methodology.md", content)

    def test_generic_invariants_no_project_tokens(self):
        """Verifies no client project specific tokens exist in hub skills."""
        for path in [IE_PATH, INIT_PATH, DISC_PATH, PLAN_PATH, COMP_PATH, EVOL_PATH, VAL_PATH, GOV_PATH, AUDIT_PATH]:
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    content = f.read()
                self.assertNotIn("pinata_token", content)
                self.assertNotIn("#1a1a1a", content)

if __name__ == "__main__":
    unittest.main()



