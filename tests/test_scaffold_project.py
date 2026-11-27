"""Tests for scripts/scaffold_project.py project scaffolding engine."""

from __future__ import annotations

import json
from pathlib import Path
import unittest
from unittest.mock import MagicMock, patch

from scripts.project_adapter import validate_adapter_config
from scripts.scaffold_project import (
    FRAMEWORK_TEMPLATES,
    ROOT_DIR,
    generate_factory_config,
    install_project_skills,
    scaffold_framework_project,
)

CLEAN_PRODUCT_AGENTS = """# AGENTS.md

This repository is a Clean Product Repo. Pinata Factory runs from the Global Factory, not from files copied into this repo.

Domain language belongs in `CONTEXT.md`. Design intent belongs in `design.md`.
"""


class TestScaffoldProject(unittest.TestCase):
    def test_framework_templates_defined(self):
        """Verify supported frameworks have defined commands."""
        self.assertIn("nextjs", FRAMEWORK_TEMPLATES)
        self.assertIn("expo", FRAMEWORK_TEMPLATES)
        self.assertIn("vite", FRAMEWORK_TEMPLATES)
        self.assertIn("python", FRAMEWORK_TEMPLATES)
        self.assertIn("rust", FRAMEWORK_TEMPLATES)
        self.assertIn("go", FRAMEWORK_TEMPLATES)

    def test_generate_factory_config(self):
        """Verify generated .factory.yml config dictionary matches schema."""
        cfg = generate_factory_config(
            project_name="verce-mvp",
            framework="nextjs",
            verify_command="npm test",
            package_manager="npm",
            build_command="npm run build",
            exclude_skills=["apple-design"],
        )

        self.assertEqual(cfg["name"], "verce-mvp")
        self.assertEqual(cfg["framework"], "node")
        self.assertEqual(cfg["verify_command"], "npm test")
        self.assertEqual(cfg["build_command"], "npm run build")
        self.assertEqual(cfg["package_manager"], "npm")
        self.assertEqual(cfg["exclude_skills"], ["apple-design"])

        # Validate against actual schema
        self.assertTrue(validate_adapter_config(cfg))

    @patch("subprocess.run")
    def test_install_project_skills_success(self, mock_run):
        """Verify install_project_skills executes npx skills add in target dir."""
        import tempfile
        with tempfile.TemporaryDirectory() as tmp_dir:
            target_dir = Path(tmp_dir) / "test-project"
            target_dir.mkdir()

            mock_run.return_value = MagicMock(returncode=0, stdout="Success", stderr="")

            res = install_project_skills(target_dir, dry_run=False)

            self.assertTrue(res["success"])
            self.assertIn("find-skills", res["installed"])
            mock_run.assert_called_once()
            call_args = mock_run.call_args[0][0]
            self.assertIn("npx", call_args)
            self.assertIn("skills", call_args)
            self.assertIn("find-skills", call_args)

    @patch("subprocess.run")
    def test_install_project_skills_dry_run(self, mock_run):
        """Verify dry_run skips execution."""
        import tempfile
        with tempfile.TemporaryDirectory() as tmp_dir:
            target_dir = Path(tmp_dir) / "test-project"
            target_dir.mkdir()

            res = install_project_skills(target_dir, dry_run=True)

            self.assertTrue(res["success"])
            mock_run.assert_not_called()

    @patch("subprocess.run")
    def test_scaffold_framework_project_runs_cli(self, mock_run):
        """Verify scaffold_framework_project invokes the CLI command and writes .factory.yml."""
        import tempfile
        with tempfile.TemporaryDirectory() as tmp_dir:
            out_dir = Path(tmp_dir) / "projects"
            out_dir.mkdir()

            mock_run.return_value = MagicMock(returncode=0, stdout="Created", stderr="")
            registry_path = out_dir / "projects.json"

            result = scaffold_framework_project(
                project_name="my-app",
                framework="nextjs",
                destination_parent=out_dir,
                registry_path=registry_path,
                dry_run=False,
            )

            self.assertTrue(result["success"])
            self.assertEqual(result["project_name"], "my-app")
            project_path = Path(result["project_path"])
            self.assertTrue(project_path.exists())
            self.assertTrue((project_path / ".factory.yml").is_file())
            self.assertEqual((project_path / "AGENTS.md").read_text(encoding="utf-8"), CLEAN_PRODUCT_AGENTS)
            self.assertFalse((project_path / ".github").exists())
            for call in mock_run.call_args_list:
                cmd = call.args[0] if call.args else call.kwargs.get("args", [])
                if cmd and cmd[0] == "npx":
                    self.assertNotIn("skills", cmd)

    @patch("scripts.scaffold_project.Path.home")
    def test_omitted_destination_parent_resolves_under_projects(self, mock_home):
        """An omitted parent lands the repo under ~/Projects, not the factory cwd."""
        import tempfile
        with tempfile.TemporaryDirectory() as tmp_dir:
            fake_home = Path(tmp_dir) / "home"
            fake_home.mkdir()
            mock_home.return_value = fake_home
            registry_path = fake_home / "registry.json"

            result = scaffold_framework_project(
                project_name="my-app",
                framework="python",
                registry_path=registry_path,
                dry_run=False,
            )

            project_path = Path(result["project_path"])
            self.assertEqual(project_path, (fake_home / "Projects" / "my-app").resolve())
            self.assertTrue((project_path / ".factory.yml").is_file())

    def test_scaffold_inside_factory_root_raises_before_writing(self):
        """A scaffold aimed at the hub must not nest a product checkout in the factory tree."""
        nested = ROOT_DIR / "nested-product-295"
        self.assertFalse(nested.exists())
        with self.assertRaises(ValueError):
            scaffold_framework_project(
                project_name="nested-product-295",
                framework="python",
                destination_parent=ROOT_DIR,
                dry_run=False,
            )
        self.assertFalse(nested.exists())

    @patch("scripts.scaffold_project.Path.home")
    def test_scaffold_registers_project_and_dry_run_skips_files(self, mock_home):
        """A real scaffold writes the temp registry; dry_run writes neither repo files nor the home registry."""
        import tempfile
        with tempfile.TemporaryDirectory() as tmp_dir:
            fake_home = Path(tmp_dir) / "home"
            projects = fake_home / "Projects"
            projects.mkdir(parents=True)
            mock_home.return_value = fake_home
            registry_path = Path(tmp_dir) / "projects.json"

            result = scaffold_framework_project(
                project_name="my-app",
                framework="python",
                destination_parent=projects,
                registry_path=registry_path,
                dry_run=False,
            )

            data = json.loads(registry_path.read_text(encoding="utf-8"))
            recorded = data["projects"][0]
            self.assertEqual(recorded["name"], "my-app")
            self.assertEqual(recorded["path"], str(Path(result["project_path"]).resolve()))

            dry = scaffold_framework_project(
                project_name="skipped-app",
                framework="python",
                dry_run=True,
            )
            self.assertFalse((fake_home / ".pinata-factory" / "projects.json").exists())
            self.assertFalse(Path(dry["project_path"]).exists())

    def test_sync_project_templates_copies_all(self):
        """Verify sync_project_templates copies issue templates and PR template."""
        import tempfile
        from scripts.scaffold_project import sync_project_templates
        with tempfile.TemporaryDirectory() as tmp_dir:
            target_dir = Path(tmp_dir) / "test-repo"
            target_dir.mkdir()

            res = sync_project_templates(target_dir, dry_run=False)
            self.assertTrue(res["success"])
            self.assertTrue(res["synced"])
            self.assertTrue((target_dir / ".github" / "ISSUE_TEMPLATE" / "task-card.yml").is_file())
            self.assertTrue((target_dir / ".github" / "ISSUE_TEMPLATE" / "bug.yml").is_file())
            self.assertTrue((target_dir / ".github" / "PULL_REQUEST_TEMPLATE.md").is_file())

    def test_sync_project_templates_dry_run(self):
        """Verify sync_project_templates dry run does not write files."""
        import tempfile
        from scripts.scaffold_project import sync_project_templates
        with tempfile.TemporaryDirectory() as tmp_dir:
            target_dir = Path(tmp_dir) / "test-repo"
            target_dir.mkdir()

            res = sync_project_templates(target_dir, dry_run=True)
            self.assertTrue(res["success"])
            self.assertFalse((target_dir / ".github").exists())


if __name__ == "__main__":
    unittest.main()
