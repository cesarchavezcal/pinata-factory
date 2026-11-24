"""Unit tests for fallback skill pinning in scripts/init.sh against supply-chain tampering."""

import json
import re
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
INIT_SCRIPT = ROOT_DIR / "scripts" / "init.sh"
SKILLS_LOCK = ROOT_DIR / "skills-lock.json"
LEGACY_PSTACK_SHA = "0f77cd5dab1e006de02d6ad221d5620de026473a"
CURATED_PSTACK_SHA = "9e278fe4d4ecd8bfe98b1b79bf4be662efb338cc"
LEGACY_PSTACK_SKILLS = ("poteto-mode", "interrogate")
CURATED_PSTACK_SKILLS = (
    "arena",
    "in-your-own-words",
    "reframe",
    "how",
    "architect",
    "blast-radius",
    "unslop",
    "benchmark-checklist",
    "show-me-your-work",
)


class TestInitSkillsPinning(unittest.TestCase):
    def setUp(self):
        self.assertTrue(INIT_SCRIPT.exists(), "scripts/init.sh must exist")
        self.assertTrue(SKILLS_LOCK.exists(), "skills-lock.json must exist")
        with open(SKILLS_LOCK, "r", encoding="utf-8") as f:
            self.lock_data = json.load(f)

    def test_fallback_installation_pins_immutable_commit_shas(self):
        """Verify scripts/init.sh does not use floating branch heads (main) or unpinned repositories in fallback."""
        init_content = INIT_SCRIPT.read_text(encoding="utf-8")

        self.assertNotIn(
            "npx -y skills add mattpocock/skills --skill",
            init_content,
            "scripts/init.sh must not use unpinned mattpocock/skills without commit SHA",
        )
        self.assertNotIn(
            "cursor/plugins/tree/main/pstack",
            init_content,
            "scripts/init.sh must not use floating branch tree/main for cursor/plugins",
        )

        mattpocock_sha = self.lock_data["skills"]["domain-modeling"]["ref"]
        cursor_sha = self.lock_data["skills"]["poteto-mode"]["ref"]
        grill_with_docs_sha = self.lock_data["skills"]["grill-with-docs"]["ref"]

        self.assertTrue(
            re.search(rf"mattpocock/skills/tree/{mattpocock_sha}", init_content),
            f"scripts/init.sh must pin mattpocock/skills to {mattpocock_sha}",
        )
        self.assertTrue(
            re.search(rf"cursor/plugins/tree/{cursor_sha}/pstack", init_content),
            f"scripts/init.sh must pin cursor/plugins to {cursor_sha}",
        )
        self.assertTrue(
            re.search(rf"mattpocock/skills/tree/{grill_with_docs_sha}", init_content),
            f"scripts/init.sh must pin grill-with-docs to {grill_with_docs_sha}",
        )

        curated_line_match = re.search(
            rf"cursor/plugins/tree/{CURATED_PSTACK_SHA}/pstack\s+--skill\s+([^\n]+)",
            init_content,
        )
        self.assertIsNotNone(
            curated_line_match,
            f"scripts/init.sh must pin curated pstack skills to {CURATED_PSTACK_SHA}",
        )
        curated_line = curated_line_match.group(1)
        for skill_name in CURATED_PSTACK_SKILLS:
            self.assertRegex(
                curated_line,
                rf"(?:^|\s){re.escape(skill_name)}(?:\s|$)",
                f"scripts/init.sh curated pstack line must include {skill_name}",
            )

    def test_skills_lock_pins_curated_and_legacy_pstack_shas(self):
        """Verify skills-lock.json preserves legacy pins and locks all 9 curated pstack skills."""
        skills = self.lock_data.get("skills", {})
        for skill_name in LEGACY_PSTACK_SKILLS:
            self.assertIn(skill_name, skills)
            entry = skills[skill_name]
            self.assertEqual(entry.get("source"), "cursor/plugins")
            self.assertEqual(entry.get("ref"), LEGACY_PSTACK_SHA)
            self.assertRegex(entry.get("ref", ""), r"^[0-9a-f]{40}$")

        for skill_name in CURATED_PSTACK_SKILLS:
            self.assertIn(skill_name, skills, f"skills-lock.json missing {skill_name}")
            entry = skills[skill_name]
            self.assertEqual(entry.get("source"), "cursor/plugins")
            self.assertEqual(entry.get("sourceType"), "github")
            self.assertEqual(entry.get("ref"), CURATED_PSTACK_SHA)
            self.assertRegex(entry.get("ref", ""), r"^[0-9a-f]{40}$")
            self.assertEqual(entry.get("skillPath"), f"pstack/skills/{skill_name}/SKILL.md")
            self.assertTrue(entry.get("computedHash"), f"{skill_name} must have computedHash")

        for mattpocock_skill in (
            "domain-modeling",
            "grilling",
            "tdd",
            "to-spec",
            "to-tickets",
            "wayfinder",
            "grill-with-docs",
        ):
            self.assertIn(mattpocock_skill, skills)
            self.assertRegex(skills[mattpocock_skill].get("ref", ""), r"^[0-9a-f]{40}$")

    def test_curated_pstack_skill_files_exist_on_disk(self):
        """Verify all 9 curated pstack SKILL.md files exist under .agents/skills/."""
        for skill_name in CURATED_PSTACK_SKILLS:
            skill_md = ROOT_DIR / ".agents" / "skills" / skill_name / "SKILL.md"
            self.assertTrue(skill_md.is_file(), f"Missing installed skill file: {skill_md}")


if __name__ == "__main__":
    unittest.main()
