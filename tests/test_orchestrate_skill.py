import os
import re
import unittest


class TestOrchestrateSkill(unittest.TestCase):
    def setUp(self):
        self.repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.skill_path = os.path.join(self.repo_root, ".agents", "skills", "orchestrate", "SKILL.md")

    def test_orchestrate_skill_exists(self):
        self.assertTrue(os.path.isfile(self.skill_path), f"Missing {self.skill_path}")

    def test_frontmatter(self):
        with open(self.skill_path, "r", encoding="utf-8") as f:
            content = f.read()

        match = re.match(r"^---\n(.*?)\n---", content, re.DOTALL)
        self.assertIsNotNone(match, "Frontmatter missing or invalid")
        frontmatter = match.group(1)
        self.assertIn("name: orchestrate", frontmatter)
        self.assertIn("description:", frontmatter)

    def test_routing_matrix_subcommands(self):
        with open(self.skill_path, "r", encoding="utf-8") as f:
            content = f.read()

        # Check all four subcommands / modes are present
        self.assertIn("$orchestrate plan", content)
        self.assertIn("$orchestrate bug", content)
        self.assertIn("$orchestrate code", content)
        self.assertIn("$orchestrate <#N", content)

        # Check delegated underlying skill mappings
        self.assertIn("plan-epic", content)
        self.assertIn("fix-bug", content)
        self.assertIn("implement-ticket", content)
        self.assertIn("run-epic", content)

    def test_backward_compatibility_aliases(self):
        with open(self.skill_path, "r", encoding="utf-8") as f:
            content = f.read()

        self.assertIn("Backward Compatibility", content)
        self.assertIn("$plan-epic", content)
        self.assertIn("$fix-bug", content)
        self.assertIn("$implement-ticket", content)
        self.assertIn("$run-epic", content)

    def test_agents_md_documentation(self):
        agents_path = os.path.join(self.repo_root, "AGENTS.md")
        self.assertTrue(os.path.isfile(agents_path))
        with open(agents_path, "r", encoding="utf-8") as f:
            content = f.read()

        self.assertIn("$orchestrate", content)
        self.assertIn(".agents/skills/orchestrate/SKILL.md", content)
        self.assertIn("$orchestrate plan", content)
        self.assertIn("$orchestrate bug", content)
        self.assertIn("$orchestrate code", content)

    def test_readme_md_documentation(self):
        readme_path = os.path.join(self.repo_root, "README.md")
        self.assertTrue(os.path.isfile(readme_path))
        with open(readme_path, "r", encoding="utf-8") as f:
            content = f.read()

        self.assertIn("$orchestrate", content)
        self.assertIn(".agents/skills/orchestrate/SKILL.md", content)

    def test_orchestrate_skill_requires_merge_verdict(self):
        with open(self.skill_path, "r", encoding="utf-8") as f:
            content = f.read()

        self.assertIn("## Final Merge Verdict Requirement", content)
        self.assertIn("AUTO-MERGE", content)
        self.assertIn("WAIT FOR CÉSAR", content)
        self.assertIn("DO NOT MERGE", content)
        self.assertIn("classify_pr_risk.py", content)
        self.assertIn("The builder may NOT mark its own work as reviewed", content)

    def test_plan_mode_persists_context_and_plan_artifacts(self):
        with open(self.skill_path, "r", encoding="utf-8") as f:
            orchestrate_content = f.read()

        plan_section_match = re.search(
            r"### 1\. Plan Mode:.*?### 2\. Defect Mode:",
            orchestrate_content,
            re.DOTALL,
        )
        self.assertIsNotNone(plan_section_match, "Could not locate Plan Mode section in orchestrate/SKILL.md")
        plan_section = plan_section_match.group(0)
        self.assertIn("grill-with-docs", plan_section)
        self.assertIn("to-spec", plan_section)
        self.assertIn("to-tickets", plan_section)
        self.assertIn("artifacts/<id>/context.md", plan_section)
        self.assertIn("artifacts/<id>/plan.md", plan_section)

        plan_epic_path = os.path.join(self.repo_root, ".agents", "skills", "plan-epic", "SKILL.md")
        with open(plan_epic_path, "r", encoding="utf-8") as f:
            plan_epic_content = f.read()

        self.assertIn("artifacts/<id>/context.md", plan_epic_content)
        self.assertIn("artifacts/<id>/plan.md", plan_epic_content)
        self.assertIn("grill-with-docs", plan_epic_content)
        self.assertIn("to-spec", plan_epic_content)
        self.assertIn("to-tickets", plan_epic_content)

    def test_planning_skills_enabled_for_model_invocation(self):
        for skill_name in ("wayfinder", "to-spec", "to-tickets"):
            path = os.path.join(self.repo_root, ".agents", "skills", skill_name, "SKILL.md")
            self.assertTrue(os.path.isfile(path), f"Missing {path}")
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            match = re.match(r"^---\n(.*?)\n---", content, re.DOTALL)
            self.assertIsNotNone(match, f"Frontmatter missing in {skill_name}/SKILL.md")
            self.assertNotIn(
                "disable-model-invocation: true",
                match.group(1),
                f"{skill_name}/SKILL.md must not set disable-model-invocation: true",
            )


if __name__ == "__main__":
    unittest.main()


