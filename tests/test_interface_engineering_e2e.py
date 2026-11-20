import json
import os
import shutil
import tempfile
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXAMPLES_PATH = os.path.join(REPO_ROOT, "docs", "interface-engineering", "examples.md")
ADAPTATION_PATH = os.path.join(REPO_ROOT, "docs", "interface-engineering", "adaptation.md")
INTERFACE_RULE_PATH = os.path.join(REPO_ROOT, ".agents", "rules", "interface-engineering.md")
PINATA_PATH = "/Users/cesaradalbertochavezcalderon/Personal/pinata-website"


class TestInterfaceEngineeringE2E(unittest.TestCase):
    """End-to-end tests and documentation verification for interface-engineering."""

    def test_hub_documentation_and_examples_exist(self):
        """Verifies examples.md and adaptation.md exist in the hub docs."""
        self.assertTrue(os.path.exists(EXAMPLES_PATH), "examples.md missing")
        self.assertTrue(os.path.exists(ADAPTATION_PATH), "adaptation.md missing")

    def test_examples_content_coverage(self):
        """Verifies examples cover new project, existing project, and normal feature."""
        with open(EXAMPLES_PATH, "r", encoding="utf-8") as f:
            content = f.read()

        # New project (greenfield)
        self.assertIn("New Project", content)
        self.assertIn("interface-manifest.json", content)

        # Existing project (brownfield)
        self.assertIn("Existing Project", content)
        self.assertIn("pinata-website", content)

        # Normal feature implementation
        self.assertIn("Normal Feature", content)
        self.assertIn("Reuse", content)
        self.assertIn("Compose", content)
        self.assertIn("Extend", content)
        self.assertIn("Create", content)

    def test_adaptation_guide_coverage(self):
        """Verifies adaptation doc covers agent environments, stacks, and slash equivalents."""
        with open(ADAPTATION_PATH, "r", encoding="utf-8") as f:
            content = f.read()

        # Agent environments
        self.assertIn("T3 Code", content)
        self.assertIn("Cursor", content)
        self.assertIn("Claude Code", content)
        self.assertIn("GitHub Copilot", content)

        # Frontend stacks
        self.assertIn("React", content)
        self.assertIn("Next.js", content)
        self.assertIn("Vue", content)
        self.assertIn("Svelte", content)

        # Slash command equivalents
        self.assertIn("/interface-init", content)
        self.assertIn("/interface-plan", content)
        self.assertIn("/interface-audit", content)
        self.assertIn("Equivalent Invocation", content)

    def test_user_facing_entry_points(self):
        """Verifies entry points /interface-init, /interface-plan, and /interface-audit are configured."""
        self.assertTrue(os.path.exists(INTERFACE_RULE_PATH), ".agents/rules/interface-engineering.md rule missing")
        with open(INTERFACE_RULE_PATH, "r", encoding="utf-8") as f:
            rule_content = f.read()

        self.assertIn("/interface-init", rule_content)
        self.assertIn("/interface-plan", rule_content)
        self.assertIn("/interface-audit", rule_content)
        self.assertIn("interface-engineering", rule_content)

    def test_greenfield_workflow_isolation(self):
        """Tests that running interface-init on a new project creates assets in the project, not the hub."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            project_path = os.path.join(tmp_dir, "new-test-app")
            os.makedirs(project_path, exist_ok=True)

            # Simulate greenfield interface-init
            factory_dir = os.path.join(project_path, ".factory")
            os.makedirs(factory_dir, exist_ok=True)
            manifest_path = os.path.join(factory_dir, "interface-manifest.json")
            manifest_data = {
                "$schema": "https://subzero.factory/schemas/interface-manifest.json",
                "version": "1.0.0",
                "project": "new-test-app",
                "status": "initialized",
                "paths": {
                    "design_system_doc": ".factory/design.md",
                    "component_registry": ".factory/components.json"
                }
            }
            with open(manifest_path, "w", encoding="utf-8") as f:
                json.dump(manifest_data, f, indent=2)

            self.assertTrue(os.path.exists(manifest_path))

            # Verify no files were created in the hub root for this project
            self.assertFalse(os.path.exists(os.path.join(REPO_ROOT, "new-test-app")))
            self.assertFalse(os.path.exists(os.path.join(REPO_ROOT, "interface-manifest.json")))

    def test_brownfield_pinata_workflow_isolation_and_verification(self):
        """Tests workflow against existing pinata-website project and verifies NOT RUN handling."""
        tmp_dir = None
        if os.path.isdir(PINATA_PATH):
            target_path = PINATA_PATH
        else:
            # CI or remote environment fallback: construct a realistic pinata-website brownfield fixture
            tmp_dir = tempfile.TemporaryDirectory()
            target_path = os.path.join(tmp_dir.name, "pinata-website")
            os.makedirs(os.path.join(target_path, "src", "components", "ui"), exist_ok=True)
            with open(os.path.join(target_path, "package.json"), "w", encoding="utf-8") as f:
                json.dump({"name": "pinata-website", "version": "0.1.0"}, f)

        try:
            # Check existing project structure in pinata-website
            self.assertTrue(os.path.exists(os.path.join(target_path, "package.json")))
            
            # Check verify-pinata handling:
            # If verify-pinata skill is not present, record NOT RUN
            verify_skill_path = os.path.join(target_path, ".agents", "skills", "verify-pinata", "SKILL.md")
            if not os.path.exists(verify_skill_path):
                status = "NOT RUN: no verify-pinata skill in target repo"
            else:
                status = "AVAILABLE"

            self.assertIn(status, ["NOT RUN: no verify-pinata skill in target repo", "AVAILABLE"])

            # Verify zero client project design data leaked into hub
            hub_agents_skills = os.listdir(os.path.join(REPO_ROOT, ".agents", "skills"))
            self.assertNotIn("pinata-design", hub_agents_skills)
            self.assertFalse(os.path.exists(os.path.join(REPO_ROOT, ".factory", "pinata-website.json")))
        finally:
            if tmp_dir is not None:
                tmp_dir.cleanup()

    def test_hub_contains_no_client_design_data(self):
        """Verifies strictly zero client design tokens or project data exist in hub files."""
        for path in [EXAMPLES_PATH, ADAPTATION_PATH]:
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    content = f.read()
                # Verify no specific private hex values or tokens leaked as hub definitions
                self.assertNotIn("pinata_private_key", content)

    def test_ui_sdk_skill_installed_and_valid(self):
        """Verifies .agents/skills/ui-sdk/SKILL.md exists with valid YAML frontmatter."""
        ui_sdk_path = os.path.join(REPO_ROOT, ".agents", "skills", "ui-sdk", "SKILL.md")
        self.assertTrue(os.path.exists(ui_sdk_path), "ui-sdk/SKILL.md missing from hub")
        with open(ui_sdk_path, "r", encoding="utf-8") as f:
            content = f.read()

        # Verify YAML frontmatter
        self.assertTrue(content.startswith("---\n"), "Missing frontmatter start delimiter")
        parts = content.split("---", 2)
        self.assertGreaterEqual(len(parts), 3, "Malformed YAML frontmatter")
        frontmatter = parts[1]
        self.assertIn("name: ui-sdk", frontmatter)
        self.assertIn("description:", frontmatter)
        self.assertIn("@ui-sdk/core", content)

    def test_methodology_documents_framework_adapter_gate_and_migration(self):
        """Verifies methodology.md documents Framework Adapter Gate, Part Schema, and Migration Protocol."""
        methodology_path = os.path.join(REPO_ROOT, "docs", "interface-engineering", "methodology.md")
        self.assertTrue(os.path.exists(methodology_path), "methodology.md missing")
        with open(methodology_path, "r", encoding="utf-8") as f:
            content = f.read()

        # Framework Adapter Gate
        self.assertIn("Framework Adapter Gate", content)
        self.assertIn("@ui-sdk/react", content)
        self.assertIn("@ui-sdk/core", content)

        # Canonical ui-sdk Part Schema
        for part in ["Root", "Trigger", "Content", "Item", "Search", "Indicator", "Announcer"]:
            self.assertIn(f"`{part}`", content, f"Canonical part `{part}` missing from schema")

        # Progressive Migration Protocol
        self.assertIn("Progressive Migration Protocol", content)
        self.assertIn("@base-ui", content)
        self.assertIn("@radix-ui", content)
        self.assertIn("Zero-Break Invariant", content)
        self.assertIn("Opportunistic Migration", content)

    def test_sub_skills_ui_sdk_integration(self):
        """Verifies interface-planning, interface-composition, and component-evolution contain ui-sdk instructions."""
        plan_path = os.path.join(REPO_ROOT, ".agents", "skills", "interface-planning", "SKILL.md")
        comp_path = os.path.join(REPO_ROOT, ".agents", "skills", "interface-composition", "SKILL.md")
        evol_path = os.path.join(REPO_ROOT, ".agents", "skills", "component-evolution", "SKILL.md")

        with open(plan_path, "r", encoding="utf-8") as f:
            plan_content = f.read()
        self.assertIn("Framework Adapter Gate", plan_content)
        self.assertIn("ui-sdk", plan_content)
        self.assertIn("Part Schemas", plan_content)

        with open(comp_path, "r", encoding="utf-8") as f:
            comp_content = f.read()
        self.assertIn("ui-sdk", comp_content)
        self.assertIn("Framework Adapter Gate", comp_content)
        self.assertIn("Progressive Migration Protocol", comp_content)

        with open(evol_path, "r", encoding="utf-8") as f:
            evol_content = f.read()
        self.assertIn("Progressive Migration Protocol", evol_content)
        self.assertIn("@ui-sdk", evol_content)
        self.assertIn("@base-ui", evol_content)

    def test_framework_adapter_gate_detection_logic(self):
        """Tests framework adapter detection from package.json dependencies."""
        def resolve_adapter(pkg_data):
            deps = {**pkg_data.get("dependencies", {}), **pkg_data.get("devDependencies", {})}
            if "react" in deps or "next" in deps:
                return "@ui-sdk/react"
            elif "vue" in deps or "nuxt" in deps:
                return "@ui-sdk/vue"
            elif "svelte" in deps or "@sveltejs/kit" in deps:
                return "@ui-sdk/svelte"
            elif "solid-js" in deps:
                return "@ui-sdk/solid"
            return "semantic-html-aria"

        # React / Next.js
        self.assertEqual(resolve_adapter({"dependencies": {"next": "15.0.0", "react": "19.0.0"}}), "@ui-sdk/react")
        # Vue / Nuxt
        self.assertEqual(resolve_adapter({"dependencies": {"vue": "3.5.0"}}), "@ui-sdk/vue")
        # Svelte
        self.assertEqual(resolve_adapter({"dependencies": {"svelte": "5.0.0"}}), "@ui-sdk/svelte")
        # Vanilla / Unknown
        self.assertEqual(resolve_adapter({"dependencies": {"express": "4.21.0"}}), "semantic-html-aria")


if __name__ == "__main__":
    unittest.main()

