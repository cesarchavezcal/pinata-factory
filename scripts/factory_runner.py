#!/usr/bin/env python3
"""External Core Factory Runner & Worktree Manager.

Orchestrates execution of external target projects inside dedicated worktrees
under ~/.factory/worktrees/<repo-slug>/<issue-id>.
Handles creation, isolation, exit cleanup traps, and error recovery.
"""

from __future__ import annotations

import argparse
import atexit
import logging
import os
import re
import shutil
import signal
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional

ROOT_DIR = Path(__file__).resolve().parent.parent

logger = logging.getLogger("factory_runner")


def resolve_target_repo_root(
    repo_root: Optional[Path | str] = None,
    cwd: Optional[Path | str] = None,
    active_project_file: Optional[Path | str] = None,
) -> Path:
    """Resolve the target project repository/worktree root in priority order:
    1. Explicit repo_root argument
    2. Current working directory's git toplevel (when distinct from Factory Hub ROOT_DIR)
    3. Active project path in .factory/active_project.json
    4. Factory Hub ROOT_DIR fallback
    """
    if repo_root is not None and str(repo_root).strip():
        return Path(repo_root).resolve()

    hub_resolved = ROOT_DIR.resolve()
    effective_cwd = Path(cwd).resolve() if cwd is not None else Path.cwd().resolve()
    try:
        res = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=effective_cwd,
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode == 0 and res.stdout.strip():
            git_top = Path(res.stdout.strip()).resolve()
            if git_top != hub_resolved:
                return git_top
    except Exception:
        pass

    proj_file = (
        Path(active_project_file).resolve()
        if active_project_file is not None
        else hub_resolved / ".factory" / "active_project.json"
    )
    if proj_file.is_file():
        try:
            import json
            data = json.loads(proj_file.read_text(encoding="utf-8"))
            proj_path = data.get("path") if isinstance(data, dict) else None
            if proj_path and str(proj_path).strip():
                candidate = Path(str(proj_path).strip()).resolve()
                if candidate.is_dir():
                    return candidate
        except Exception:
            pass

    return hub_resolved


class WorktreeManager:
    """Manages isolated git worktree environments for target projects."""

    def __init__(self, base_dir: Optional[Path | str] = None, dry_run: bool = False):
        if base_dir is None:
            env_base = os.environ.get("FACTORY_WORKTREES_DIR")
            self.base_dir = Path(env_base).resolve() if env_base else ROOT_DIR / ".factory" / "worktrees"
        else:
            self.base_dir = Path(base_dir).resolve()

        self.dry_run = dry_run
        self.active_worktrees: Dict[str, str] = {}
        self._trap_registered = False

    def _setup_exit_traps(self) -> None:
        if self._trap_registered:
            return

        atexit.register(self._cleanup_all_active)

        def _signal_handler(signum, frame):
            logger.warning("Received signal %s, cleaning up active worktrees...", signum)
            self._cleanup_all_active()
            sys.exit(128 + signum)

        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                signal.signal(sig, _signal_handler)
            except (ValueError, AttributeError):
                # Signals may not be supported in some thread/test contexts
                pass

        self._trap_registered = True

    def _cleanup_all_active(self) -> None:
        worktrees = list(self.active_worktrees.items())
        for wt_path, repo_path in worktrees:
            try:
                self.cleanup_worktree(wt_path, repo_path, force=True)
            except Exception as e:
                logger.error("Failed to cleanup worktree %s: %s", wt_path, e)

    def register_active_worktree(self, worktree_path: Path | str, repo_path: Path | str) -> None:
        self.active_worktrees[str(Path(worktree_path).resolve())] = str(Path(repo_path).resolve())
        self._setup_exit_traps()

    def unregister_active_worktree(self, worktree_path: Path | str) -> None:
        self.active_worktrees.pop(str(Path(worktree_path).resolve()), None)

    def get_repo_slug(self, repo_path: Path | str) -> str:
        """Derives owner/repo slug from git remote or folder name."""
        path = Path(repo_path).resolve()
        try:
            res = subprocess.run(
                ["git", "config", "--get", "remote.origin.url"],
                cwd=path,
                capture_output=True,
                text=True,
                check=False,
            )
            url = res.stdout.strip()
            if url:
                # Handle git@github.com:owner/repo.git or https://github.com/owner/repo.git
                cleaned = url.removesuffix(".git")
                if ":" in cleaned:
                    parts = cleaned.split(":")[-1].split("/")
                    if len(parts) >= 2:
                        return f"{parts[-2]}/{parts[-1]}"
                elif "/" in cleaned:
                    parts = cleaned.split("/")
                    if len(parts) >= 2:
                        return f"{parts[-2]}/{parts[-1]}"
        except Exception:
            pass
        return path.name

    def get_worktree_path(self, repo_slug: str, issue_id: str | int) -> Path:
        """Constructs target staging path ~/.factory/worktrees/<repo-slug>/<issue-id>."""
        clean_slug = repo_slug.strip().strip("/")
        return self.base_dir / clean_slug / str(issue_id)

    def validate_worktree_remote(
        self,
        worktree_path: Path | str,
        expected_repo_url: Optional[str] = None,
        hub_url: Optional[str] = None,
    ) -> bool:
        """Validates that worktree origin matches expected target and does not point to the hub."""
        wt_p = Path(worktree_path).resolve()
        res = subprocess.run(
            ["git", "config", "--get", "remote.origin.url"],
            cwd=wt_p,
            capture_output=True,
            text=True,
            check=False,
        )
        origin_url = res.stdout.strip()
        if not origin_url:
            return True

        if hub_url and origin_url.removesuffix(".git") == hub_url.strip().removesuffix(".git"):
            raise ValueError(
                f"Worktree remote '{origin_url}' points to Factory Hub; aborting to prevent Hub contamination."
            )

        if expected_repo_url:
            clean_expected = expected_repo_url.strip().removesuffix(".git")
            clean_origin = origin_url.removesuffix(".git")
            if clean_origin != clean_expected:
                raise ValueError(
                    f"Worktree remote '{origin_url}' does not match expected '{expected_repo_url}'"
                )

        return True

    def _sync_planning_artifacts(
        self,
        repo_p: Path,
        target_path: Path,
        issue_id: str | int,
    ) -> None:
        """Copy uncommitted planning artifacts and brief into the issue worktree."""
        src_dir = repo_p / "artifacts" / str(issue_id)
        if src_dir.is_dir() and src_dir.resolve() != (target_path / "artifacts" / str(issue_id)).resolve():
            dst_dir = target_path / "artifacts" / str(issue_id)
            dst_dir.mkdir(parents=True, exist_ok=True)
            for item in src_dir.iterdir():
                if item.is_file():
                    dst_file = dst_dir / item.name
                    if not dst_file.exists():
                        shutil.copy2(item, dst_file)

        src_brief = repo_p / ".factory" / "briefs" / f"{issue_id}.md"
        if src_brief.is_file():
            dst_brief = target_path / ".factory" / "briefs" / f"{issue_id}.md"
            if src_brief.resolve() != dst_brief.resolve():
                dst_brief.parent.mkdir(parents=True, exist_ok=True)
                if not dst_brief.exists():
                    shutil.copy2(src_brief, dst_brief)

    def create_worktree(
        self,
        repo_path: Path | str,
        branch: str,
        issue_id: str | int,
        repo_slug: Optional[str] = None,
        expected_repo_url: Optional[str] = None,
    ) -> Path:
        """Creates an isolated worktree for the given repository and issue."""
        repo_p = Path(repo_path).resolve()
        slug = repo_slug or self.get_repo_slug(repo_p)
        target_path = self.get_worktree_path(slug, issue_id)

        if self.dry_run:
            logger.info("[dry-run] Would create worktree at %s (branch: %s)", target_path, branch)
            return target_path

        try:
            from scripts.archive_artifacts import sweep_closed_artifacts
            sweep_closed_artifacts(repo_root=repo_p, repo_slug=slug, dry_run=self.dry_run)
        except Exception as e:
            logger.debug("Pre-flight artifact sweep skipped: %s", e)

        # If already exists and valid, return it; otherwise prune stale worktree
        if target_path.exists():
            if (target_path / ".git").exists():
                logger.info("Reusing existing worktree at %s", target_path)
                self._sync_planning_artifacts(repo_p, target_path, issue_id)
                self.register_active_worktree(target_path, repo_p)
                if expected_repo_url:
                    self.validate_worktree_remote(target_path, expected_repo_url=expected_repo_url)
                return target_path
            else:
                shutil.rmtree(target_path, ignore_errors=True)

        target_path.parent.mkdir(parents=True, exist_ok=True)

        # Check if branch exists
        branch_check = subprocess.run(
            ["git", "show-ref", "--verify", "--quiet", f"refs/heads/{branch}"],
            cwd=repo_p,
            capture_output=True,
        )
        has_branch = branch_check.returncode == 0

        cmd = ["git", "worktree", "add"]
        if has_branch:
            cmd.extend([str(target_path), branch])
        else:
            cmd.extend(["-b", branch, str(target_path)])

        res = subprocess.run(cmd, cwd=repo_p, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"git worktree add failed: {res.stderr.strip()}")

        self._sync_planning_artifacts(repo_p, target_path, issue_id)
        self.register_active_worktree(target_path, repo_p)
        if expected_repo_url:
            self.validate_worktree_remote(target_path, expected_repo_url=expected_repo_url)
        logger.info("Successfully created worktree at %s on branch %s", target_path, branch)
        return target_path

    def cleanup_worktree(
        self,
        worktree_path: Path | str,
        repo_path: Path | str,
        force: bool = False,
    ) -> None:
        """Removes worktree cleanly and prunes git metadata."""
        wt_p = Path(worktree_path).resolve()
        repo_p = Path(repo_path).resolve()

        if self.dry_run:
            logger.info("[dry-run] Would cleanup worktree at %s", wt_p)
            self.unregister_active_worktree(wt_p)
            return

        if wt_p.exists():
            cmd = ["git", "worktree", "remove", str(wt_p)]
            if force:
                cmd.append("--force")

            res = subprocess.run(cmd, cwd=repo_p, capture_output=True, text=True)
            if res.returncode != 0 and wt_p.exists():
                shutil.rmtree(wt_p, ignore_errors=True)

        subprocess.run(["git", "worktree", "prune"], cwd=repo_p, capture_output=True)
        self.unregister_active_worktree(wt_p)
        logger.info("Cleaned up worktree at %s", wt_p)


def verify_push_destination(
    worktree_path: Path | str,
    expected_repo_url: Optional[str] = None,
    hub_slug: str = "cesarchavezcal/subzero-agent-factory",
) -> bool:
    """Verifies that the push destination remote matches target repo and cannot push to Hub."""
    wt_p = Path(worktree_path).resolve()
    res = subprocess.run(
        ["git", "config", "--get", "remote.origin.url"],
        cwd=wt_p,
        capture_output=True,
        text=True,
        check=False,
    )
    origin_url = res.stdout.strip()
    if not origin_url:
        raise ValueError(f"Worktree at {wt_p} has no origin remote configured; push rejected.")

    if hub_slug in origin_url:
        raise ValueError(f"Push destination '{origin_url}' targets Factory Hub ({hub_slug}); push rejected.")

    if expected_repo_url:
        clean_expected = expected_repo_url.strip().removesuffix(".git")
        clean_origin = origin_url.removesuffix(".git")
        if clean_origin != clean_expected:
            raise ValueError(f"Push destination '{origin_url}' does not match expected '{expected_repo_url}'")

    return True


def record_target_changelog(
    worktree_path: Path | str,
    summary: str,
    issue_id: Optional[str | int] = None,
    pr_number: Optional[str | int] = None,
    type_name: str = "feat",
    repo_slug: Optional[str] = None,
) -> bool:
    """Records a standardized changelog entry in the target repository's CHANGELOG.md."""
    from scripts.update_changelog import map_type_to_category, update_changelog_file

    wt_p = Path(worktree_path).resolve()
    changelog_file = wt_p / "CHANGELOG.md"

    if not changelog_file.exists():
        header = (
            "# Changelog\n\n"
            "All notable changes to this project will be documented in this file.\n\n"
            "The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),\n"
            "and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).\n\n"
            "## [Unreleased]\n\n"
        )
        changelog_file.write_text(header, encoding="utf-8")

    category = map_type_to_category(type_name)
    slug = repo_slug
    if not slug:
        try:
            res = subprocess.run(
                ["git", "config", "--get", "remote.origin.url"],
                cwd=wt_p,
                capture_output=True,
                text=True,
                check=False,
            )
            url = res.stdout.strip()
            if url:
                cleaned = url.removesuffix(".git")
                if ":" in cleaned:
                    parts = cleaned.split(":")[-1].split("/")
                    if len(parts) >= 2:
                        slug = f"{parts[-2]}/{parts[-1]}"
                elif "/" in cleaned:
                    parts = cleaned.split("/")
                    if len(parts) >= 2:
                        slug = f"{parts[-2]}/{parts[-1]}"
        except Exception:
            pass

    return update_changelog_file(
        changelog_path=changelog_file,
        summary=summary,
        category=category,
        repo_slug=slug,
        issue=issue_id,
        pr=pr_number,
    )


ALLOWED_PLAN_PREFIXES = (
    "artifacts/",
    ".factory/",
)


def parse_issue_identifier(arg: str | int | None) -> Optional[int]:
    """Extracts numeric issue identifier from string, or returns None if un-anchored."""
    if arg is None:
        return None
    if isinstance(arg, int):
        return arg
    cleaned = str(arg).strip()
    match = re.match(r"^(?:#|issue/)?(\d+)$", cleaned, re.IGNORECASE)
    if match:
        return int(match.group(1))
    return None


def check_plan_stage_purity(repo_or_worktree_path: Path | str, issue_id: Optional[str | int] = None) -> List[str]:
    """Inspects git status in repo_or_worktree_path.
    In 'plan' / 'planner' stage, ONLY artifacts/<id>/* and .factory/briefs/* are allowed.
    Returns list of violating modified or untracked files.
    """
    path = Path(repo_or_worktree_path).resolve()
    res = subprocess.run(
        ["git", "status", "--porcelain", "-uall"],
        cwd=path,
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        return []

    violating_files = []
    for line in res.stdout.splitlines():
        if not line.strip():
            continue
        line_content = line[3:].strip()
        file_path = line_content.split(" -> ")[-1].strip()
        if not any(file_path.startswith(prefix) for prefix in ALLOWED_PLAN_PREFIXES):
            violating_files.append(file_path)

    return violating_files


def enforce_stage_invariants(
    target_path: Path | str,
    stage: Optional[str],
    issue_id: Optional[str | int] = None,
) -> None:
    """Enforces strict stage boundary rules.
    If stage in ('plan', 'planner'): strictly verifies zero application code modifications.
    Raises RuntimeError if violations are detected.
    """
    if not stage:
        return
    stage_normalized = stage.strip().lower()
    if stage_normalized in ("plan", "planner"):
        violations = check_plan_stage_purity(target_path, issue_id=issue_id)
        if violations:
            msg = (
                f"Rule 0 / Stage Boundary Violation: Stage is '{stage}', but non-planning application files "
                f"were modified or created in {target_path}:\n"
                + "\n".join(f"  - {f}" for f in violations)
                + "\n$plan is strictly read-only for application code. All edits must wait for $work."
            )
            logger.error(msg)
            raise RuntimeError(msg)


def parse_args(args: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="External Core Factory Runner Engine")
    parser.add_argument("--repo", default=None, help="Target project repository path or slug (falls back to active project)")
    parser.add_argument("--issue", required=True, help="Target issue number or identifier")
    parser.add_argument("--branch", required=False, default="main", help="Feature branch to checkout or create")
    parser.add_argument("--stage", choices=["brief", "plan", "planner", "work", "review", "ship"], default=None, help="Lifecycle stage to enforce boundary guards")
    parser.add_argument("--verify-stage", action="store_true", help="Explicitly verify stage boundary invariants")
    parser.add_argument("--dry-run", action="store_true", help="Simulate execution without modifying files")
    parser.add_argument("--base-dir", default=None, help="Custom staging directory for worktrees")
    return parser.parse_args(args)


def run_cli(args: Optional[List[str]] = None) -> int:
    parsed = parse_args(args)
    parsed_id = parse_issue_identifier(parsed.issue)
    if parsed_id is None:
        logger.error("Rule 0: Every runner invocation must be bound to an explicit issue identifier (#<N> or <N>), got: %r", parsed.issue)
        return 1

    repo_target = parsed.repo
    if not repo_target:
        try:
            from scripts.select_project import load_active_project
            active = load_active_project()
            if active:
                repo_target = active.get("path") or active.get("repo_slug")
                logger.info("Using active project from session state: %s (%s)", active.get("name"), repo_target)
        except Exception as e:
            logger.debug("Failed loading active project: %s", e)

    if not repo_target:
        logger.error("No --repo specified and no active project found in .factory/active_project.json")
        return 1

    if parsed.verify_stage:
        try:
            enforce_stage_invariants(repo_target, parsed.stage, issue_id=parsed_id)
            print(f"✓ Stage '{parsed.stage}' boundary check passed cleanly.")
            return 0
        except Exception as e:
            print(f"✗ Stage check failed: {e}", file=sys.stderr)
            return 1

    manager = WorktreeManager(base_dir=parsed.base_dir, dry_run=parsed.dry_run)
    try:
        wt_path = manager.create_worktree(
            repo_path=repo_target,
            branch=parsed.branch,
            issue_id=str(parsed_id),
        )
        if parsed.stage:
            enforce_stage_invariants(wt_path, parsed.stage, issue_id=parsed_id)
        print(f"Worktree ready at: {wt_path}")
        return 0
    except Exception as e:
        logger.error("Runner execution failed: %s", e)
        return 1


if __name__ == "__main__":
    sys.exit(run_cli())

