import os
import tempfile
import unittest
from pathlib import Path

# TDD: will import find_target_verify_skill from scripts.skills_resolver
from scripts.skills_resolver import find_target_verify_skill


class TestVerifyPinataSkill(unittest.TestCase):
    def setUp(self):
        self.repo_root = Path(__file__).resolve().parent.parent
        self.verify_pinata_path = (
            self.repo_root / ".agents" / "skills" / "verify-pinata" / "SKILL.md"
        )
        self.verify_app_path = (
            self.repo_root / ".agents" / "skills" / "verify-app" / "SKILL.md"
        )
        self.implement_ticket_path = (
            self.repo_root / ".agents" / "skills" / "implement-ticket" / "SKILL.md"
        )
        self.orchestrate_path = (
            self.repo_root / ".agents" / "skills" / "orchestrate" / "SKILL.md"
        )
        self.agents_md_path = self.repo_root / "AGENTS.md"

    def test_verify_pinata_skill_deleted_from_hub(self):
        """verify-pinata is project-specific and must not exist in the factory hub."""
        hub_verify_pinata_dir = self.repo_root / ".agents" / "skills" / "verify-pinata"
        self.assertFalse(
            hub_verify_pinata_dir.exists(),
            f"Project-specific skill verify-pinata must be deleted from hub: {hub_verify_pinata_dir}",
        )

    def test_verify_app_stays_generic_template(self):
        """verify-app is a generic template instructing users to copy it into target repo."""
        self.assertTrue(self.verify_app_path.is_file(), f"Missing template {self.verify_app_path}")
        content = self.verify_app_path.read_text(encoding="utf-8")
        self.assertRegex(content, r"^---\s*\nname:\s*verify-app")
        self.assertRegex(content, r"(?i)template")
        self.assertRegex(content, r"(?i)copy to \.agents/skills/verify-<app>")

    def test_target_repo_verify_app_lookup_found(self):
        """Phase 4a lookup finds verify-<app> when present in target repo worktree."""
        with tempfile.TemporaryDirectory() as tmpdir:
            worktree = Path(tmpdir)
            target_skills_dir = worktree / ".agents" / "skills"
            pinata_skill_dir = target_skills_dir / "verify-pinata"
            pinata_skill_dir.mkdir(parents=True)
            skill_file = pinata_skill_dir / "SKILL.md"
            skill_file.write_text("---\nname: verify-pinata\n---\n# Pinata Verify", encoding="utf-8")

            skill_path, reason = find_target_verify_skill(worktree, app_name="pinata")
            self.assertIsNotNone(skill_path)
            self.assertEqual(skill_path, skill_file)
            self.assertEqual(reason, "OK")

    def test_target_repo_verify_app_lookup_missing_not_run(self):
        """Phase 4a lookup marks verify NOT RUN when missing in target repo; never falls back to hub."""
        with tempfile.TemporaryDirectory() as tmpdir:
            worktree = Path(tmpdir)
            target_skills_dir = worktree / ".agents" / "skills"
            target_skills_dir.mkdir(parents=True)

            skill_path, reason = find_target_verify_skill(worktree, app_name="pinata")
            self.assertIsNone(skill_path)
            self.assertEqual(reason, "NOT RUN: no verify-<app> skill in target repo")

    def test_target_repo_verify_app_lookup_ignores_hub_symlink(self):
        """Lookup never falls back to hub copy or template symlink."""
        with tempfile.TemporaryDirectory() as tmpdir:
            worktree = Path(tmpdir)
            target_skills_dir = worktree / ".agents" / "skills"
            target_skills_dir.mkdir(parents=True)

            # Create symlink pointing to hub's verify-app template
            symlink_path = target_skills_dir / "verify-app"
            symlink_path.symlink_to(self.verify_app_path.parent, target_is_directory=True)

            skill_path, reason = find_target_verify_skill(worktree, app_name="unknown-app")
            self.assertIsNone(skill_path)
            self.assertEqual(reason, "NOT RUN: no verify-<app> skill in target repo")

    def test_orchestrate_and_implement_ticket_phase_4a_requirement(self):
        """orchestrate and implement-ticket Phase 4a specify target repo lookup and NOT RUN fallback."""
        impl_content = self.implement_ticket_path.read_text(encoding="utf-8")
        orch_content = self.orchestrate_path.read_text(encoding="utf-8")

        for content in [impl_content, orch_content]:
            self.assertRegex(content, r"NOT RUN:\s*no verify-<app> skill in target repo")
            self.assertRegex(content, r"(?i)never fall back to a hub copy")

    def test_skill_placement_rule_in_agents_md_and_guidance(self):
        """Rule: before adding or creating any skill, ask César 'Is this skill generic or project-specific?'"""
        agents_content = self.agents_md_path.read_text(encoding="utf-8")
        orch_content = self.orchestrate_path.read_text(encoding="utf-8")

        for content in [agents_content, orch_content]:
            self.assertRegex(content, r"(?i)Is this skill generic or project-specific\?")
            self.assertRegex(content, r"(?i)generic.*hub")
            self.assertRegex(content, r"(?i)project-specific.*repo")


if __name__ == "__main__":
    unittest.main()
