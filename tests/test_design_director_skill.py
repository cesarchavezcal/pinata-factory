import os
import re
import unittest


class TestDesignDirectorSkill(unittest.TestCase):
    def setUp(self):
        self.repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.skill_dir = os.path.join(self.repo_root, ".agents", "skills", "design-director")
        self.skill_path = os.path.join(self.skill_dir, "SKILL.md")
        self.ref_dir = os.path.join(self.skill_dir, "references")

    def test_skill_structure_and_frontmatter(self):
        self.assertTrue(os.path.isdir(self.skill_dir), f"Missing {self.skill_dir}")
        self.assertTrue(os.path.isfile(self.skill_path), f"Missing {self.skill_path}")

        with open(self.skill_path, "r", encoding="utf-8") as f:
            content = f.read()

        match = re.match(r"^---\n(.*?)\n---", content, re.DOTALL)
        self.assertIsNotNone(match, "Frontmatter missing or invalid in SKILL.md")
        frontmatter = match.group(1)
        self.assertIn("name: design-director", frontmatter)
        self.assertIn("description:", frontmatter)

    def test_references_exist(self):
        expected_refs = [
            "track-non-designer.md",
            "track-designer.md",
            "slop-taxonomy.md",
            "prompt-template.md",
        ]
        for ref in expected_refs:
            ref_path = os.path.join(self.ref_dir, ref)
            self.assertTrue(os.path.isfile(ref_path), f"Missing reference file: {ref_path}")

    def test_skill_covers_key_architectural_decisions(self):
        with open(self.skill_path, "r", encoding="utf-8") as f:
            content = f.read()

        # Scope detection (global vs surface)
        self.assertIn("Global Scope", content)
        self.assertIn("Surface Scope", content)

        # Persona routing (Track A vs Track B)
        self.assertIn("Guided mode", content)
        self.assertIn("Direct mode", content)

        # Autonomous domain mining from CONTEXT.md / PRODUCT.md
        self.assertIn("CONTEXT.md", content)

        # Direct execution gate
        self.assertIn("Ready to execute", content)
        self.assertIn("$impeccable", content)

    def test_context_md_contains_definitions(self):
        context_path = os.path.join(self.repo_root, "CONTEXT.md")
        self.assertTrue(os.path.isfile(context_path))
        with open(context_path, "r", encoding="utf-8") as f:
            content = f.read()

        self.assertIn("#### Design Director", content)
        self.assertIn("#### Master Prompt Block", content)

    def test_adr_0003_exists(self):
        adr_path = os.path.join(self.repo_root, "docs", "adr", "0003-design-director-meta-skill.md")
        self.assertTrue(os.path.isfile(adr_path), f"Missing ADR 0003 at {adr_path}")
        with open(adr_path, "r", encoding="utf-8") as f:
            content = f.read()

        self.assertIn("Dual-Track Design Director Meta-Skill", content)
        self.assertIn("Accepted", content)


if __name__ == "__main__":
    unittest.main()
