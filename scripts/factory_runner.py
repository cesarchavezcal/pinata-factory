#!/usr/bin/env python3
"""External Core Factory Runner & Worktree Manager.

Orchestrates execution of external target projects inside dedicated worktrees
under ~/.pinata-factory/worktrees/<repo-slug>/<issue-id> (never inside a git repo).
Task worktrees persist until an explicit cleanup. Remote URLs and owner/repo slugs
are cached as bare mirrors under ~/.pinata-factory/mirrors/.
"""

from __future__ import annotations

import argparse
import logging
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional

ROOT_DIR = Path(__file__).resolve().parent.parent

logger = logging.getLogger("factory_runner")

STALE_WORKTREE_DAYS = 14
_REMOTE_RE = re.compile(r"^(https?|ssh|git|file)://", re.IGNORECASE)
_SLUG_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


def default_worktrees_dir() -> Path:
    """Worktrees live outside every git repo unless FACTORY_WORKTREES_DIR is set."""
    env_base = os.environ.get("FACTORY_WORKTREES_DIR")
    if env_base and env_base.strip():
        return Path(env_base).expanduser().resolve()
    return Path.home() / ".pinata-factory" / "worktrees"


def default_mirrors_dir() -> Path:
    """Bare clone cache for remote repos. Override with FACTORY_MIRRORS_DIR."""
    env_base = os.environ.get("FACTORY_MIRRORS_DIR")
    if env_base and env_base.strip():
        return Path(env_base).expanduser().resolve()
    return Path.home() / ".pinata-factory" / "mirrors"


def parse_remote_spec(spec: str) -> Optional[str]:
    """Return a clone URL when spec is remote, or None when it is a local path."""
    s = (spec or "").strip()
    if not s:
        return None
    if _REMOTE_RE.match(s) or s.startswith("git@"):
        return s
    try:
        if Path(s).expanduser().exists():
            return None
    except OSError:
        return None
    if _SLUG_RE.match(s):
        return f"https://github.com/{s}.git"
    return None


def slug_from_url(url: str) -> str:
    """Derive owner/repo (or the last two path parts) from a remote URL."""
    cleaned = url.strip().removesuffix(".git")
    if cleaned.startswith("git@"):
        path = cleaned.split(":", 1)[-1]
    elif "://" in cleaned:
        path = cleaned.split("://", 1)[1]
        if not cleaned.lower().startswith("file://"):
            path = path.split("/", 1)[-1]
    else:
        path = cleaned
    parts = [part for part in path.split("/") if part]
    if len(parts) >= 2:
        return f"{parts[-2]}/{parts[-1]}"
    if parts:
        return parts[-1]
    return "repo"


def ensure_local_repo(spec: str, mirrors_dir: Optional[Path | str] = None) -> Path:
    """Return a local git dir. Remote specs are cloned bare into the mirror cache."""
    remote = parse_remote_spec(spec)
    if remote is None:
        return Path(spec).expanduser().resolve()

    slug = slug_from_url(remote)
    root = Path(mirrors_dir).expanduser().resolve() if mirrors_dir else default_mirrors_dir()
    mirror = root / f"{slug}.git"
    mirror.parent.mkdir(parents=True, exist_ok=True)
    if not (mirror / "HEAD").is_file():
        res = subprocess.run(
            ["git", "clone", "--bare", remote, str(mirror)],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode != 0:
            raise RuntimeError(f"git clone --bare failed for {remote}: {res.stderr.strip()}")
    else:
        subprocess.run(
            ["git", "fetch", "--prune", "origin"],
            cwd=mirror,
            capture_output=True,
            text=True,
            check=False,
        )
    return mirror


def repo_root_for_worktree(worktree_path: Path | str) -> Path:
    """Resolve the main repository (or bare mirror) that owns a linked worktree."""
    wt = Path(worktree_path).resolve()
    res = subprocess.run(
        ["git", "rev-parse", "--git-common-dir"],
        cwd=wt,
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0 or not res.stdout.strip():
        raise RuntimeError(f"Cannot resolve git common dir for {wt}")
    common = Path(res.stdout.strip())
    if not common.is_absolute():
        common = (wt / common).resolve()
    else:
        common = common.resolve()
    if common.name == ".git":
        return common.parent
    return common


def _explicit_active_project(registry_path: Optional[Path] = None) -> Optional[dict]:
    """Return the registry project selected by active_project_id, ignoring the default flag."""
    try:
        from scripts.projects_registry import get_explicit_active_record
    except Exception:
        return None
    if registry_path is not None:
        return get_explicit_active_record(registry_path)
    return get_explicit_active_record()


def _project_path_from_registry(proj_file: Path) -> Optional[Path]:
    registry = proj_file.parent / "projects.json"
    if registry.is_file():
        active = _explicit_active_project(registry)
    elif proj_file == (ROOT_DIR / ".factory" / "active_project.json"):
        active = _explicit_active_project()
    else:
        return None
    if not isinstance(active, dict):
        return None
    proj_path = active.get("path")
    if not proj_path or not str(proj_path).strip():
        return None
    candidate = Path(str(proj_path).strip()).expanduser()
    try:
        if candidate.is_dir():
            return candidate.resolve()
    except OSError:
        return None
    return None


def prepare_worktree(worktree_path: Path | str) -> None:
    """Overlay skills, keep git status clean, and set local git identity."""
    wt = Path(worktree_path).resolve()
    if not wt.is_dir():
        return
    from scripts.git_identity import GitIdentityManager
    from scripts.project_adapter import load_project_adapter
    from scripts.skills_resolver import (
        append_git_exclude,
        resolve_agents_overlay,
        resolve_rules_overlay,
        resolve_skills_overlay,
    )

    adapter = None
    try:
        adapter = load_project_adapter(wt)
    except Exception as exc:
        logger.debug("Project adapter load skipped: %s", exc)

    exclude = list(getattr(adapter, "exclude_skills", []) or [])
    summaries = (
        (".agents/skills", resolve_skills_overlay(wt, exclude_skills=exclude)),
        (".agents/agents", resolve_agents_overlay(wt)),
        (".agents/rules", resolve_rules_overlay(wt)),
    )
    patterns: List[str] = []
    for prefix, summary in summaries:
        for name, status in summary.items():
            if status == "global_symlink":
                patterns.append(f"{prefix}/{name}")
    if patterns:
        append_git_exclude(wt, patterns)

    identity = GitIdentityManager()
    user, email = identity.resolve_identity(adapter)
    identity.configure_worktree_identity(wt, user, email)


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

    from_registry = _project_path_from_registry(proj_file)
    if from_registry is not None:
        return from_registry

    return hub_resolved


class WorktreeManager:
    """Manages isolated git worktree environments for target projects."""

    def __init__(self, base_dir: Optional[Path | str] = None, dry_run: bool = False):
        if base_dir is None:
            self.base_dir = default_worktrees_dir()
        else:
            self.base_dir = Path(base_dir).expanduser().resolve()

        self.dry_run = dry_run
        self.active_worktrees: Dict[str, str] = {}

    def register_active_worktree(self, worktree_path: Path | str, repo_path: Path | str) -> None:
        """Track a live worktree. Persistence is intentional: nothing is deleted on exit."""
        self.active_worktrees[str(Path(worktree_path).resolve())] = str(Path(repo_path).resolve())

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
        """Constructs ~/.pinata-factory/worktrees/<repo-slug>/<issue-id> under base_dir."""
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
                prepare_worktree(target_path)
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
        prepare_worktree(target_path)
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

    def worktree_is_merged(self, worktree_path: Path | str) -> bool:
        """True only when the worktree is clean and HEAD is already in a base branch."""
        wt = Path(worktree_path).resolve()
        status = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=wt,
            capture_output=True,
            text=True,
            check=False,
        )
        if status.returncode != 0 or status.stdout.strip():
            return False
        for base in ("main", "master", "origin/main", "origin/master"):
            show = subprocess.run(
                ["git", "rev-parse", "--verify", "--quiet", base],
                cwd=wt,
                capture_output=True,
            )
            if show.returncode != 0:
                continue
            ancestor = subprocess.run(
                ["git", "merge-base", "--is-ancestor", "HEAD", base],
                cwd=wt,
                capture_output=True,
            )
            if ancestor.returncode == 0:
                return True
        return False

    def discard_worktree(
        self,
        worktree_path: Path | str,
        repo_path: Path | str,
        force: bool = False,
    ) -> None:
        """Delete a worktree. Unmerged trees require explicit force consent."""
        wt = Path(worktree_path).resolve()
        if not force and not self.worktree_is_merged(wt):
            raise PermissionError(
                f"Refusing to delete unmerged worktree at {wt} without explicit --force consent."
            )
        self.cleanup_worktree(wt, repo_path, force=True)

    def iter_worktrees(self) -> List[Path]:
        if not self.base_dir.is_dir():
            return []
        found: List[Path] = []
        for git_entry in self.base_dir.rglob(".git"):
            if git_entry.name == ".git":
                found.append(git_entry.parent)
        return found

    def list_stale_worktrees(self, older_than_days: int = STALE_WORKTREE_DAYS, now: Optional[float] = None) -> List[dict]:
        """Flag worktrees older than older_than_days. Does not delete anything."""
        current = time.time() if now is None else now
        stale: List[dict] = []
        for wt in self.iter_worktrees():
            try:
                age_days = (current - wt.stat().st_mtime) / 86400
            except OSError:
                continue
            if age_days <= older_than_days:
                continue
            try:
                merged = self.worktree_is_merged(wt)
            except Exception:
                merged = False
            stale.append({"path": wt, "age_days": age_days, "merged": merged})
        return stale

    def cleanup_stale_worktrees(self, older_than_days: int = STALE_WORKTREE_DAYS) -> List[Path]:
        """Remove only merged stale worktrees. Unmerged trees are left in place."""
        removed: List[Path] = []
        for item in self.list_stale_worktrees(older_than_days=older_than_days):
            if not item["merged"]:
                logger.info("Skipping unmerged stale worktree %s", item["path"])
                continue
            try:
                repo = repo_root_for_worktree(item["path"])
                self.cleanup_worktree(item["path"], repo, force=True)
                removed.append(item["path"])
            except Exception as exc:
                logger.error("Failed to cleanup stale worktree %s: %s", item["path"], exc)
        return removed


def verify_push_destination(
    worktree_path: Path | str,
    expected_repo_url: Optional[str] = None,
    hub_slug: str = "cesarchavezcal/pinata-factory",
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
    parser.add_argument("--repo", default=None, help="Target project repository path, URL, or owner/repo slug (falls back to active project)")
    parser.add_argument("--issue", required=False, default=None, help="Target issue number or identifier")
    parser.add_argument("--branch", required=False, default="main", help="Feature branch to checkout or create")
    parser.add_argument("--stage", choices=["brief", "plan", "planner", "work", "review", "ship"], default=None, help="Lifecycle stage to enforce boundary guards")
    parser.add_argument("--verify-stage", action="store_true", help="Explicitly verify stage boundary invariants")
    parser.add_argument("--dry-run", action="store_true", help="Simulate execution without modifying files")
    parser.add_argument("--base-dir", default=None, help="Custom staging directory for worktrees")
    parser.add_argument("--cleanup", action="store_true", help="Discard the issue worktree (refuses unmerged trees unless --force)")
    parser.add_argument("--force", action="store_true", help="Explicit consent to delete an unmerged worktree")
    parser.add_argument("--list-stale", action="store_true", help="List worktrees older than 14 days")
    parser.add_argument("--cleanup-stale", action="store_true", help="Delete only merged worktrees older than 14 days")
    return parser.parse_args(args)


def _resolve_repo_target(parsed: argparse.Namespace) -> Optional[str]:
    repo_target = parsed.repo
    if repo_target:
        return str(repo_target)
    try:
        from scripts.select_project import load_active_project
        active = load_active_project()
        if active:
            repo_target = active.get("path") or active.get("repo_slug")
            logger.info("Using active project from session state: %s (%s)", active.get("name"), repo_target)
    except Exception as exc:
        logger.debug("Failed loading active project: %s", exc)
    return str(repo_target) if repo_target else None


def run_cli(args: Optional[List[str]] = None) -> int:
    parsed = parse_args(args)
    manager = WorktreeManager(base_dir=parsed.base_dir, dry_run=parsed.dry_run)

    if parsed.list_stale or parsed.cleanup_stale:
        if parsed.cleanup_stale and not parsed.dry_run:
            removed = manager.cleanup_stale_worktrees()
            print(f"Removed {len(removed)} merged stale worktree(s).")
            for path in removed:
                print(path)
        else:
            stale = manager.list_stale_worktrees()
            if not stale:
                print("No stale worktrees.")
            for item in stale:
                state = "merged" if item["merged"] else "unmerged"
                print(f"{item['path']} age_days={item['age_days']:.1f} {state}")
        return 0

    parsed_id = parse_issue_identifier(parsed.issue)
    if parsed_id is None:
        logger.error("Rule 0: Every runner invocation must be bound to an explicit issue identifier (#<N> or <N>), got: %r", parsed.issue)
        return 1

    repo_target = _resolve_repo_target(parsed)
    if not repo_target:
        logger.error("No --repo specified and no active project found in .factory/active_project.json")
        return 1

    local_repo: Path | str = repo_target
    if not parsed.dry_run and parse_remote_spec(repo_target) is not None:
        try:
            local_repo = ensure_local_repo(repo_target)
        except Exception as exc:
            logger.error("Runner execution failed: %s", exc)
            return 1

    if parsed.verify_stage:
        try:
            enforce_stage_invariants(local_repo, parsed.stage, issue_id=parsed_id)
            print(f"✓ Stage '{parsed.stage}' boundary check passed cleanly.")
            return 0
        except Exception as exc:
            print(f"✗ Stage check failed: {exc}", file=sys.stderr)
            return 1

    try:
        if parsed.cleanup:
            if parsed.dry_run:
                print(f"[dry-run] Would cleanup worktree for issue {parsed_id}")
                return 0
            slug = manager.get_repo_slug(local_repo)
            wt_path = manager.get_worktree_path(slug, parsed_id)
            if not wt_path.exists():
                logger.error("No worktree at %s", wt_path)
                return 1
            try:
                manager.discard_worktree(wt_path, local_repo, force=parsed.force)
            except PermissionError as exc:
                print(str(exc), file=sys.stderr)
                return 2
            print(f"Removed worktree at: {wt_path}")
            return 0

        wt_path = manager.create_worktree(
            repo_path=local_repo,
            branch=parsed.branch,
            issue_id=str(parsed_id),
        )
        if parsed.stage and not parsed.dry_run:
            enforce_stage_invariants(wt_path, parsed.stage, issue_id=parsed_id)
        print(f"Worktree ready at: {wt_path}")
        return 0
    except Exception as exc:
        logger.error("Runner execution failed: %s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(run_cli())

