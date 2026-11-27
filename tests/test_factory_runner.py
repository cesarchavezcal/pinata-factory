"""Unit and integration tests for External Core Factory WorktreeManager & factory_runner.py."""

import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from scripts.factory_runner import WorktreeManager, parse_args, run_cli


class TestWorktreeManager(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.base_dir = Path(self.temp_dir.name) / "factory_worktrees"
        self.manager = WorktreeManager(base_dir=self.base_dir)

        # Create a mock git repository for testing
        self.repo_dir = Path(self.temp_dir.name) / "mock_repo"
        self.repo_dir.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "init", "-b", "main"], cwd=self.repo_dir, check=True, capture_output=True)
        subprocess.run(["git", "config", "user.name", "Test User"], cwd=self.repo_dir, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=self.repo_dir, check=True)
        (self.repo_dir / "README.md").write_text("# Test Repo\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=self.repo_dir, check=True)
        subprocess.run(["git", "commit", "-m", "Initial commit"], cwd=self.repo_dir, check=True, capture_output=True)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_worktree_path_resolution(self):
        """Resolves target path under ~/.factory/worktrees/<repo-slug>/<issue-id>."""
        path = self.manager.get_worktree_path(repo_slug="owner/project", issue_id=105)
        expected = self.base_dir.resolve() / "owner/project" / "105"
        self.assertEqual(path, expected)

    def test_create_and_cleanup_worktree(self):
        """Creates an isolated git worktree and cleans it up cleanly."""
        repo_slug = "test-owner/mock-repo"
        issue_id = 105
        branch = "feat/105-test"

        wt_path = self.manager.create_worktree(
            repo_path=self.repo_dir,
            branch=branch,
            issue_id=issue_id,
            repo_slug=repo_slug,
        )

        self.assertTrue(wt_path.exists())
        self.assertTrue((wt_path / "README.md").exists())
        self.assertTrue((wt_path / ".git").exists())

        # Cleanup
        self.manager.cleanup_worktree(wt_path, repo_path=self.repo_dir)
        self.assertFalse(wt_path.exists())

    def test_dry_run_does_not_modify_filesystem(self):
        """Dry-run mode prints intent without creating worktree directory."""
        dry_manager = WorktreeManager(base_dir=self.base_dir, dry_run=True)
        wt_path = dry_manager.create_worktree(
            repo_path=self.repo_dir,
            branch="feat/dry-run",
            issue_id=999,
            repo_slug="test-owner/dry-repo",
        )
        self.assertFalse(wt_path.exists())

    def test_cli_argument_parsing(self):
        """Validates CLI flags: --repo, --issue, --branch, --dry-run."""
        args = parse_args(["--repo", "owner/repo", "--issue", "105", "--branch", "feat/105-worktree", "--dry-run"])
        self.assertEqual(args.repo, "owner/repo")
        self.assertEqual(args.issue, "105")
        self.assertEqual(args.branch, "feat/105-worktree")
        self.assertTrue(args.dry_run)

    def test_cli_repo_fallback_to_active_project(self):
        """Validates that omitting --repo falls back to active project session."""
        mock_active = {
            "id": "mock-app",
            "name": "Mock App",
            "path": str(self.repo_dir),
            "repo_slug": "owner/mock-app",
        }
        with patch("scripts.select_project.load_active_project", return_value=mock_active):
            with patch("scripts.factory_runner.WorktreeManager.create_worktree") as mock_create:
                res = run_cli(["--issue", "42", "--branch", "feat/42-test"])
                self.assertEqual(res, 0)
                mock_create.assert_called_once()
                self.assertEqual(mock_create.call_args.kwargs["repo_path"], str(self.repo_dir))


    def test_default_base_dir_outside_any_git_repo(self):
        """Default base_dir is ~/.pinata-factory/worktrees unless FACTORY_WORKTREES_DIR is set."""
        env = os.environ.copy()
        env.pop("FACTORY_WORKTREES_DIR", None)
        with patch.dict(os.environ, env, clear=True):
            manager = WorktreeManager()
            self.assertEqual(manager.base_dir, Path.home() / ".pinata-factory" / "worktrees")
        custom = self.base_dir / "override"
        with patch.dict(os.environ, {"FACTORY_WORKTREES_DIR": str(custom)}):
            overridden = WorktreeManager()
            self.assertEqual(overridden.base_dir, custom.resolve())

    def test_gitignore_contains_factory_worktrees(self):
        """Verifies that .gitignore ignores .factory/worktrees/."""
        gitignore_path = Path(__file__).resolve().parent.parent / ".gitignore"
        content = gitignore_path.read_text(encoding="utf-8")
        self.assertIn(".factory/worktrees/", content)

    def test_worktree_remote_isolation_and_hub_rejection(self):
        """Verifies remote isolation matches target repo and rejects pointing to hub."""
        subprocess.run(["git", "remote", "add", "origin", "https://github.com/test-owner/mock-repo.git"], cwd=self.repo_dir, check=True)
        wt_path = self.manager.create_worktree(
            repo_path=self.repo_dir,
            branch="feat/remote-test",
            issue_id=200,
            repo_slug="test-owner/mock-repo",
            expected_repo_url="https://github.com/test-owner/mock-repo.git",
        )
        self.assertTrue(self.manager.validate_worktree_remote(wt_path, expected_repo_url="https://github.com/test-owner/mock-repo.git"))

        # Rejection when remote points to Hub
        with self.assertRaises(ValueError):
            self.manager.validate_worktree_remote(
                wt_path,
                hub_url="https://github.com/test-owner/mock-repo.git"
            )

        self.manager.cleanup_worktree(wt_path, repo_path=self.repo_dir)

    def test_verify_push_destination_success_and_rejection(self):
        """Tests that push destination verifies expected target and rejects Hub remote."""
        from scripts.factory_runner import verify_push_destination
        subprocess.run(["git", "remote", "add", "origin", "https://github.com/test-owner/target-app.git"], cwd=self.repo_dir, check=True)
        wt_path = self.manager.create_worktree(
            repo_path=self.repo_dir,
            branch="feat/push-check",
            issue_id=300,
            repo_slug="test-owner/target-app",
        )

        # Successful verification
        self.assertTrue(verify_push_destination(wt_path, expected_repo_url="https://github.com/test-owner/target-app.git"))

        # Fails when remote does not match expected
        with self.assertRaises(ValueError):
            verify_push_destination(wt_path, expected_repo_url="https://github.com/other-owner/target-app.git")

        # Fails when remote points to Hub
        subprocess.run(["git", "remote", "set-url", "origin", "https://github.com/cesarchavezcal/pinata-factory.git"], cwd=wt_path, check=True)
        with self.assertRaises(ValueError):
            verify_push_destination(wt_path)

        self.manager.cleanup_worktree(wt_path, repo_path=self.repo_dir)

    def test_record_target_changelog(self):
        """Tests recording changelog entries into an external target worktree."""
        from scripts.factory_runner import record_target_changelog
        wt_path = self.manager.create_worktree(
            repo_path=self.repo_dir,
            branch="feat/changelog-check",
            issue_id=301,
            repo_slug="test-owner/target-app",
        )
        success = record_target_changelog(
            worktree_path=wt_path,
            summary="New target feature implemented",
            issue_id=157,
            repo_slug="test-owner/target-app",
            type_name="feat",
        )
        self.assertTrue(success)
        changelog_file = wt_path / "CHANGELOG.md"
        self.assertTrue(changelog_file.exists())
        content = changelog_file.read_text(encoding="utf-8")
        self.assertIn("## [Unreleased]", content)
        self.assertIn("### Added", content)
        self.assertIn("New target feature implemented", content)
        self.assertIn("https://github.com/test-owner/target-app/issues/157", content)

        self.manager.cleanup_worktree(wt_path, repo_path=self.repo_dir)

    def test_cli_worktree_persists_and_stays_clean(self):
        """CLI create leaves the worktree on disk with overlay paths excluded."""
        with patch("atexit.register") as registered:
            code = run_cli([
                "--repo", str(self.repo_dir),
                "--issue", "105",
                "--branch", "feat/105-persist",
                "--base-dir", str(self.base_dir),
            ])
        self.assertEqual(code, 0)
        registered.assert_not_called()
        wt = self.base_dir / self.repo_dir.name / "105"
        self.assertTrue((wt / "README.md").is_file())
        status = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=wt,
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(status.stdout.strip(), "")
        exclude_res = subprocess.run(
            ["git", "rev-parse", "--git-path", "info/exclude"],
            cwd=wt,
            capture_output=True,
            text=True,
            check=True,
        )
        exclude_path = Path(exclude_res.stdout.strip())
        if not exclude_path.is_absolute():
            exclude_path = (wt / exclude_path).resolve()
        self.assertIn("# pinata-factory overlay", exclude_path.read_text(encoding="utf-8"))
        email = subprocess.run(
            ["git", "config", "--local", "user.email"],
            cwd=wt,
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(email.stdout.strip(), "cesarchavezcal@gmail.com")

    def test_cleanup_refuses_unmerged_without_force(self):
        wt = self.manager.create_worktree(
            repo_path=self.repo_dir,
            branch="feat/open",
            issue_id=77,
        )
        (wt / "extra.txt").write_text("unmerged\n", encoding="utf-8")
        subprocess.run(["git", "add", "extra.txt"], cwd=wt, check=True)
        subprocess.run(["git", "commit", "-m", "open work"], cwd=wt, check=True, capture_output=True)
        refused = run_cli([
            "--repo", str(self.repo_dir),
            "--issue", "77",
            "--cleanup",
            "--base-dir", str(self.base_dir),
        ])
        self.assertEqual(refused, 2)
        self.assertTrue(wt.exists())
        forced = run_cli([
            "--repo", str(self.repo_dir),
            "--issue", "77",
            "--cleanup",
            "--force",
            "--base-dir", str(self.base_dir),
        ])
        self.assertEqual(forced, 0)
        self.assertFalse(wt.exists())

    def test_stale_cleanup_skips_unmerged_worktrees(self):
        merged = self.manager.create_worktree(
            repo_path=self.repo_dir,
            branch="feat/already-in-main",
            issue_id=11,
        )
        unmerged = self.manager.create_worktree(
            repo_path=self.repo_dir,
            branch="feat/still-open",
            issue_id=12,
        )
        (unmerged / "open.txt").write_text("keep\n", encoding="utf-8")
        subprocess.run(["git", "add", "open.txt"], cwd=unmerged, check=True)
        subprocess.run(["git", "commit", "-m", "keep me"], cwd=unmerged, check=True, capture_output=True)
        old = time.time() - (15 * 86400)
        os.utime(merged, (old, old))
        os.utime(unmerged, (old, old))
        removed = self.manager.cleanup_stale_worktrees(older_than_days=14)
        self.assertIn(merged.resolve(), [path.resolve() for path in removed])
        self.assertFalse(merged.exists())
        self.assertTrue(unmerged.exists())

    def test_remote_url_uses_bare_mirror_cache(self):
        from scripts.factory_runner import ensure_local_repo, parse_remote_spec, slug_from_url

        self.assertEqual(parse_remote_spec("acme/widget"), "https://github.com/acme/widget.git")
        self.assertEqual(slug_from_url("https://github.com/acme/widget.git"), "acme/widget")
        self.assertEqual(slug_from_url("git@github.com:acme/widget.git"), "acme/widget")
        self.assertIsNone(parse_remote_spec(str(self.repo_dir)))

        mirrors = Path(self.temp_dir.name) / "mirrors"
        url = self.repo_dir.as_uri()
        first = ensure_local_repo(url, mirrors_dir=mirrors)
        second = ensure_local_repo(url, mirrors_dir=mirrors)
        self.assertEqual(first, second)
        self.assertTrue((first / "HEAD").is_file())
        with patch.dict(os.environ, {"FACTORY_MIRRORS_DIR": str(mirrors)}):
            code = run_cli([
                "--repo", url,
                "--issue", "8",
                "--branch", "feat/8-remote",
                "--base-dir", str(self.base_dir),
            ])
        self.assertEqual(code, 0)
        created = list(self.base_dir.rglob("README.md"))
        self.assertTrue(any(path.parent.name == "8" for path in created))


class TestStageGuards(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.repo_dir = Path(self.temp_dir.name) / "mock_repo"
        self.repo_dir.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "init", "-b", "main"], cwd=self.repo_dir, check=True, capture_output=True)
        subprocess.run(["git", "config", "user.name", "Test User"], cwd=self.repo_dir, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=self.repo_dir, check=True)
        (self.repo_dir / "README.md").write_text("# Test\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=self.repo_dir, check=True)
        subprocess.run(["git", "commit", "-m", "Initial commit"], cwd=self.repo_dir, check=True, capture_output=True)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_check_plan_stage_purity_with_only_artifacts(self):
        from scripts.factory_runner import check_plan_stage_purity
        # Create allowed planning files
        artifacts_dir = self.repo_dir / "artifacts" / "260"
        artifacts_dir.mkdir(parents=True, exist_ok=True)
        (artifacts_dir / "plan.md").write_text("# Plan\n", encoding="utf-8")
        (artifacts_dir / "context.md").write_text("# Context\n", encoding="utf-8")
        brief_dir = self.repo_dir / ".factory" / "briefs"
        brief_dir.mkdir(parents=True, exist_ok=True)
        (brief_dir / "260.md").write_text("# Brief\n", encoding="utf-8")

        violations = check_plan_stage_purity(self.repo_dir, issue_id=260)
        self.assertEqual(violations, [])

    def test_check_plan_stage_purity_detects_application_edits(self):
        from scripts.factory_runner import check_plan_stage_purity
        # Modify application file
        (self.repo_dir / "app.py").write_text("print('hello')\n", encoding="utf-8")
        violations = check_plan_stage_purity(self.repo_dir, issue_id=260)
        self.assertIn("app.py", violations)

    def test_enforce_stage_invariants_raises_on_plan_violations(self):
        from scripts.factory_runner import enforce_stage_invariants
        (self.repo_dir / "src").mkdir()
        (self.repo_dir / "src" / "index.js").write_text("console.log(1);", encoding="utf-8")

        with self.assertRaises(RuntimeError) as ctx:
            enforce_stage_invariants(self.repo_dir, stage="plan", issue_id=260)
        self.assertIn("Rule 0 / Stage Boundary Violation", str(ctx.exception))
        self.assertIn("src/index.js", str(ctx.exception))

    def test_enforce_stage_invariants_allows_work_stage(self):
        from scripts.factory_runner import enforce_stage_invariants
        (self.repo_dir / "app.py").write_text("code", encoding="utf-8")
        # In work stage, edits are permitted
        enforce_stage_invariants(self.repo_dir, stage="work", issue_id=260)

    def test_run_cli_rejects_unanchored_issue(self):
        res = run_cli(["--issue", "unanchored-text", "--branch", "main", "--repo", str(self.repo_dir)])
        self.assertEqual(res, 1)


if __name__ == "__main__":
    unittest.main()

