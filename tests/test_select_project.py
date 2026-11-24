#!/usr/bin/env python3
"""Tests for scripts/select_project.py."""

import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch, MagicMock

import sys
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.select_project import (
    FACTORY_HUB_PROJECT,
    format_project_options,
    parse_selected_option,
    save_active_project,
    load_active_project,
    is_workspace_boundary_crossed,
    generate_thread_launch_payload,
    sync_remote_default_branch,
)



class TestSelectProject(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.active_file = Path(self.test_dir) / "active_project.json"

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_format_project_options(self):
        projects = [
            {
                "id": "pinata-website",
                "name": "pinata-website",
                "path": "/Users/test/pinata-website",
                "repo_slug": "cesarchavezcal/pinata-website",
                "framework": "node",
            },
            {
                "id": "small-vercel-app",
                "name": "small-vercel-app",
                "path": "/Users/test/small-vercel-app",
                "repo_slug": "cesarchavezcal/small-vercel-app",
                "framework": "node",
            },
        ]
        options = format_project_options(projects)
        self.assertTrue(len(options) >= 3)  # Hub + 2 projects
        # Check Hub option is included
        self.assertTrue(any("Factory Core Hub" in opt for opt in options))
        self.assertTrue(any("pinata-website" in opt for opt in options))

    def test_parse_selected_option(self):
        projects = [
            {
                "id": "pinata-website",
                "name": "pinata-website",
                "path": "/Users/test/pinata-website",
                "repo_slug": "cesarchavezcal/pinata-website",
                "framework": "node",
            }
        ]
        options = format_project_options(projects)
        target_opt = next(o for o in options if "pinata-website" in o)
        matched = parse_selected_option(target_opt, projects)
        self.assertIsNotNone(matched)
        self.assertEqual(matched["id"], "pinata-website")

        # Test matching Hub
        hub_opt = next(o for o in options if "Factory Core Hub" in o)
        hub_matched = parse_selected_option(hub_opt, projects)
        self.assertIsNotNone(hub_matched)
        self.assertEqual(hub_matched["id"], "factory-hub")

    def test_save_and_load_active_project(self):
        proj = {
            "id": "test-p",
            "name": "Test Project",
            "path": "/tmp/test-p",
            "framework": "python",
        }
        save_active_project(proj, path=self.active_file)
        self.assertTrue(self.active_file.is_file())

        loaded = load_active_project(path=self.active_file)
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded["id"], "test-p")
        self.assertEqual(loaded["name"], "Test Project")

    def test_is_workspace_boundary_crossed(self):
        hub_dir = Path("/Users/test/Personal/pinata-factory")
        internal_proj = {
            "id": "factory-hub",
            "path": str(hub_dir),
        }
        external_proj = {
            "id": "pinata-website",
            "path": "/Users/test/Personal/pinata-website",
        }

        self.assertFalse(is_workspace_boundary_crossed(internal_proj, current_workspace=hub_dir))
        self.assertTrue(is_workspace_boundary_crossed(external_proj, current_workspace=hub_dir))

    def test_generate_thread_launch_payload(self):
        proj = {
            "id": "pinata-website",
            "name": "pinata-website",
            "path": "/Users/test/Personal/pinata-website",
            "framework": "node",
        }
        payload = generate_thread_launch_payload(proj, initial_prompt="/interface-init")
        self.assertEqual(payload["title"], "pinata-website")
        self.assertEqual(payload["message"], "/interface-init")
        self.assertIn("projectId", payload)


    def test_is_workspace_boundary_crossed_with_staging(self):
        hub_dir = Path("/Users/test/Personal/pinata-factory")
        external_proj = {
            "id": "pinata-website",
            "path": "/Users/test/Personal/pinata-website",
            "staging_path": str(hub_dir / ".factory" / "worktrees" / "pinata-website" / "workspace"),
        }
        # With staging path inside the hub directory, boundary is not crossed
        self.assertFalse(is_workspace_boundary_crossed(external_proj, current_workspace=hub_dir))

    def test_resolve_or_create_staging_worktree(self):
        from scripts.select_project import resolve_or_create_staging_worktree
        # Create a mock repo for testing
        repo_dir = Path(self.test_dir) / "mock_target"
        repo_dir.mkdir(parents=True, exist_ok=True)
        import subprocess
        subprocess.run(["git", "init", "-b", "main"], cwd=repo_dir, check=True, capture_output=True)
        subprocess.run(["git", "config", "user.name", "Test User"], cwd=repo_dir, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo_dir, check=True)
        (repo_dir / "index.js").write_text("console.log('hi');\n", encoding="utf-8")
        subprocess.run(["git", "add", "index.js"], cwd=repo_dir, check=True)
        subprocess.run(["git", "commit", "-m", "Init"], cwd=repo_dir, check=True, capture_output=True)

        proj = {
            "id": "mock-target",
            "name": "mock-target",
            "path": str(repo_dir),
            "repo_slug": "test/mock-target",
        }
        from scripts.factory_runner import WorktreeManager
        staging_dir = Path(self.test_dir) / "worktrees"
        mgr = WorktreeManager(base_dir=staging_dir)
        wt_path = resolve_or_create_staging_worktree(proj, manager=mgr)
        self.assertTrue(wt_path.exists())
        self.assertTrue((wt_path / "index.js").exists())
        mgr.cleanup_worktree(wt_path, repo_path=repo_dir)

    @patch("subprocess.run")
    def test_sync_remote_default_branch_success(self, mock_run):
        repo_dir = Path(self.test_dir) / "git_repo"
        (repo_dir / ".git").mkdir(parents=True, exist_ok=True)
        proj = {"name": "test-repo", "path": str(repo_dir)}

        def side_effect(cmd, cwd=None, capture_output=None, text=None):
            m = MagicMock()
            m.returncode = 0
            if "symbolic-ref" in cmd:
                m.stdout = "refs/remotes/origin/main\n"
            elif "fetch" in cmd:
                m.stdout = ""
            elif "status" in cmd:
                m.stdout = ""  # clean working tree
            elif "rev-parse" in cmd and "--abbrev-ref" in cmd:
                m.stdout = "main\n"  # on main branch
            elif "pull" in cmd:
                m.stdout = "Already up to date.\n"
            elif "rev-parse" in cmd and "--short" in cmd:
                m.stdout = "4d8b12d\n"
            return m

        mock_run.side_effect = side_effect
        result = sync_remote_default_branch(proj)
        self.assertTrue(result)

    @patch("subprocess.run")
    def test_sync_remote_default_branch_dirty_tree(self, mock_run):
        repo_dir = Path(self.test_dir) / "git_repo"
        (repo_dir / ".git").mkdir(parents=True, exist_ok=True)
        proj = {"name": "test-repo", "path": str(repo_dir)}

        def side_effect(cmd, cwd=None, capture_output=None, text=None):
            m = MagicMock()
            m.returncode = 0
            if "symbolic-ref" in cmd:
                m.stdout = "refs/remotes/origin/main\n"
            elif "fetch" in cmd:
                m.stdout = ""
            elif "status" in cmd:
                m.stdout = " M modified_file.txt\n"  # dirty!
            return m

        mock_run.side_effect = side_effect
        result = sync_remote_default_branch(proj)
        self.assertFalse(result)

    def test_sync_remote_default_branch_non_git(self):
        non_git_dir = Path(self.test_dir) / "plain_dir"
        non_git_dir.mkdir(parents=True, exist_ok=True)
        proj = {"name": "plain", "path": str(non_git_dir)}
        result = sync_remote_default_branch(proj)
        self.assertFalse(result)

    @patch("subprocess.run")
    def test_sync_remote_default_branch_mismatched_branch(self, mock_run):
        repo_dir = Path(self.test_dir) / "git_repo"
        (repo_dir / ".git").mkdir(parents=True, exist_ok=True)
        proj = {"name": "test-repo", "path": str(repo_dir)}

        def side_effect(cmd, cwd=None, capture_output=None, text=None):
            m = MagicMock()
            m.returncode = 0
            if "symbolic-ref" in cmd:
                m.stdout = "refs/remotes/origin/main\n"
            elif "fetch" in cmd:
                m.stdout = ""
            elif "status" in cmd:
                m.stdout = ""  # clean
            elif "rev-parse" in cmd and "--abbrev-ref" in cmd:
                m.stdout = "feature/experimental\n"  # not on main!
            return m

        mock_run.side_effect = side_effect
        result = sync_remote_default_branch(proj)
        self.assertFalse(result)

    def test_factory_hub_identity_is_pinata_factory(self):
        self.assertEqual(FACTORY_HUB_PROJECT["name"], "Factory Core Hub (pinata-factory)")
        self.assertEqual(FACTORY_HUB_PROJECT["repo_slug"], "cesarchavezcal/pinata-factory")
        options = format_project_options([])
        option_label = options[0].split(" [", 1)[0]
        self.assertIn("pinata-factory", option_label)
        self.assertNotIn("subzero", option_label.lower())
        matched_from_option = parse_selected_option(options[0], [])
        self.assertIsNotNone(matched_from_option)
        self.assertEqual(matched_from_option["id"], "factory-hub")
        matched_from_slug = parse_selected_option("pinata-factory", [])
        self.assertIsNotNone(matched_from_slug)
        self.assertEqual(matched_from_slug["repo_slug"], "cesarchavezcal/pinata-factory")


if __name__ == "__main__":
    unittest.main()

