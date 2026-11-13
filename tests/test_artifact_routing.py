#!/usr/bin/env python3
"""Unit tests for target-repository artifact routing (#208)."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts import factory_runner, merge_risk, validate_pr_proof

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestArtifactRouting(unittest.TestCase):
    """Verify artifacts/<id>/ resolves to the target project repo/worktree and syncs into worktrees."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def _init_git_repo(self, path: Path, remote_url: str = "https://github.com/test-owner/pinata-website.git") -> Path:
        path.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "init", "-b", "main"], cwd=path, check=True, capture_output=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=path, check=True, capture_output=True)
        subprocess.run(["git", "config", "user.name", "Test User"], cwd=path, check=True, capture_output=True)
        subprocess.run(["git", "remote", "add", "origin", remote_url], cwd=path, check=True, capture_output=True)
        (path / "README.md").write_text("# Target Repo\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=path, check=True, capture_output=True)
        subprocess.run(["git", "commit", "-m", "initial"], cwd=path, check=True, capture_output=True)
        return path

    def test_resolve_target_repo_root_priority(self):
        """resolve_target_repo_root prioritizes explicit repo_root -> CWD git toplevel -> active_project.json -> ROOT_DIR."""
        explicit_repo = self.tmp_path / "explicit-repo"
        explicit_repo.mkdir()

        cwd_repo = self._init_git_repo(self.tmp_path / "cwd-repo")
        active_repo = self.tmp_path / "active-repo"
        active_repo.mkdir()

        active_file = self.tmp_path / "active_project.json"
        active_file.write_text(
            json.dumps({"name": "Pinata Website", "path": str(active_repo), "repo_slug": "cesarchavezcal/pinata-website"}),
            encoding="utf-8",
        )

        # 1. Explicit repo_root wins
        resolved = factory_runner.resolve_target_repo_root(
            repo_root=explicit_repo,
            cwd=cwd_repo,
            active_project_file=active_file,
        )
        self.assertEqual(resolved, explicit_repo.resolve())

        # 2. CWD git toplevel (when distinct from hub ROOT_DIR) wins over active_project.json
        subdir = cwd_repo / "src" / "app"
        subdir.mkdir(parents=True)
        resolved_from_cwd = factory_runner.resolve_target_repo_root(
            repo_root=None,
            cwd=subdir,
            active_project_file=active_file,
        )
        self.assertEqual(resolved_from_cwd, cwd_repo.resolve())

        # 3. When CWD is inside hub ROOT_DIR, active_project.json path wins
        resolved_from_active = factory_runner.resolve_target_repo_root(
            repo_root=None,
            cwd=REPO_ROOT,
            active_project_file=active_file,
        )
        self.assertEqual(resolved_from_active, active_repo.resolve())

        # 4. Fallback to ROOT_DIR when no active project file exists
        missing_active = self.tmp_path / "nonexistent.json"
        resolved_fallback = factory_runner.resolve_target_repo_root(
            repo_root=None,
            cwd=REPO_ROOT,
            active_project_file=missing_active,
        )
        self.assertEqual(resolved_fallback, REPO_ROOT.resolve())

    def test_create_worktree_carries_planning_artifacts(self):
        """WorktreeManager.create_worktree copies <target_repo>/artifacts/<id>/(context|plan).md into the new worktree."""
        target_repo = self._init_git_repo(self.tmp_path / "pinata-website")
        plan_dir = target_repo / "artifacts" / "90"
        plan_dir.mkdir(parents=True)
        (plan_dir / "context.md").write_text("# Context 90\n", encoding="utf-8")
        (plan_dir / "plan.md").write_text("# Plan 90\n", encoding="utf-8")

        wt_base = self.tmp_path / "worktrees"
        manager = factory_runner.WorktreeManager(base_dir=wt_base)
        wt_path = manager.create_worktree(
            repo_path=target_repo,
            branch="feat/90-i18n",
            issue_id=90,
        )
        try:
            self.assertTrue((wt_path / "artifacts" / "90" / "context.md").is_file())
            self.assertTrue((wt_path / "artifacts" / "90" / "plan.md").is_file())
            self.assertEqual(
                (wt_path / "artifacts" / "90" / "context.md").read_text(encoding="utf-8"),
                "# Context 90\n",
            )
            self.assertEqual(
                (wt_path / "artifacts" / "90" / "plan.md").read_text(encoding="utf-8"),
                "# Plan 90\n",
            )
        finally:
            manager.cleanup_worktree(wt_path, target_repo, force=True)

    def test_merge_risk_writes_to_target_repo_root(self):
        """evaluate_merge_risk writes artifacts/<id>/merge-risk.json inside the target repo root."""
        target_repo = self.tmp_path / "pinata-website"
        target_repo.mkdir()
        res = merge_risk.evaluate_merge_risk(
            issue_id=90,
            stats=[{"path": "src/proxy.ts", "additions": 10, "deletions": 2}],
            repo_root=target_repo,
            title="feat(i18n): route by country (#90)",
        )
        expected_file = (target_repo / "artifacts" / "90" / "merge-risk.json").resolve()
        self.assertTrue(expected_file.is_file())
        self.assertEqual(Path(res["proof_artifact"]).resolve(), expected_file)

    def test_skills_specify_target_repo_root_for_artifacts(self):
        """orchestrate, plan-epic, and implement-ticket skills require writing artifacts inside <target_repo_root>/artifacts/<id>/."""
        for rel in (
            ".agents/skills/orchestrate/SKILL.md",
            ".agents/skills/plan-epic/SKILL.md",
            ".agents/skills/implement-ticket/SKILL.md",
        ):
            content = (REPO_ROOT / rel).read_text(encoding="utf-8")
            self.assertIn(
                "<target_repo_root>/artifacts/<id>/",
                content,
                f"{rel} must explicitly specify <target_repo_root>/artifacts/<id>/ so client repo artifacts never land in the hub root",
            )


if __name__ == "__main__":
    unittest.main()
