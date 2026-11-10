#!/usr/bin/env python3
"""Interactive Project Selector and Workspace Boundary Guard.

Provides utilities for:
1. Formatting project options for interactive intake (ask_question / CLI).
2. Parsing user selection and persisting session state in .factory/active_project.json.
3. Detecting workspace boundary crossing (to prevent T3 Code pre-tool hook sandbox denials).
4. Generating t3_thread_launch payloads for interactive skills requiring native project access.
"""

from __future__ import annotations

import argparse
import fcntl
import json
import logging
import os
from pathlib import Path
import sys
from typing import Any, Dict, List, Optional

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.projects_registry import list_projects, load_registry

logger = logging.getLogger("select_project")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

DEFAULT_ACTIVE_PROJECT_PATH = ROOT_DIR / ".factory" / "active_project.json"

FACTORY_HUB_PROJECT: Dict[str, Any] = {
    "id": "factory-hub",
    "name": "Factory Core Hub (subzero-agent-factory)",
    "path": str(ROOT_DIR),
    "repo_slug": "cesarchavezcal/subzero-agent-factory",
    "framework": "custom",
    "verify_command": "python3 -m unittest discover tests",
    "tags": ["core-hub"],
}


def format_project_options(projects: List[Dict[str, Any]]) -> List[str]:
    """Formats project records into human-readable choice strings."""
    options = [
        f"Factory Core Hub (subzero-agent-factory) — Core Engine [{ROOT_DIR}]"
    ]

    for p in projects:
        # Avoid duplicating hub if present in registry
        if Path(p.get("path", "")).resolve() == ROOT_DIR:
            continue

        name = p.get("name", "Unknown")
        framework = p.get("framework", "custom")
        slug = p.get("repo_slug") or name
        path = p.get("path", "")
        options.append(f"{name} ({framework}) — {slug} [{path}]")

    return options


def parse_selected_option(
    selected_str: str,
    projects: List[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    """Resolves a user-selected string back to its project record."""
    s = selected_str.strip()

    if "Factory Core Hub" in s or "subzero-agent-factory" in s:
        return dict(FACTORY_HUB_PROJECT)

    # 1. Exact match on formatted string
    for p in projects:
        name = p.get("name", "")
        slug = p.get("repo_slug", "")
        path = p.get("path", "")
        p_id = p.get("id", "")

        if path and f"[{path}]" in s:
            return p
        if slug and f"— {slug} " in s:
            return p
        if name and s.startswith(name):
            return p
        if p_id and p_id in s:
            return p

    # 2. Fuzzy / fallback match
    s_lower = s.lower()
    for p in projects:
        if p.get("name", "").lower() in s_lower or (p.get("repo_slug") or "").lower() in s_lower:
            return p

    return None


def save_active_project(
    project: Dict[str, Any],
    path: Optional[Path | str] = None,
) -> Path:
    """Persists selected project to .factory/active_project.json with atomic locking."""
    target_path = Path(path or DEFAULT_ACTIVE_PROJECT_PATH).resolve()
    target_path.parent.mkdir(parents=True, exist_ok=True)

    temp_path = target_path.with_suffix(".tmp")
    with open(temp_path, "w", encoding="utf-8") as f:
        fcntl.flock(f.fileno(), fcntl.LOCK_EX)
        try:
            json.dump(project, f, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        finally:
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)

    temp_path.replace(target_path)
    return target_path


def load_active_project(path: Optional[Path | str] = None) -> Optional[Dict[str, Any]]:
    """Loads active project from .factory/active_project.json with shared locking."""
    target_path = Path(path or DEFAULT_ACTIVE_PROJECT_PATH).resolve()
    if not target_path.is_file():
        return None

    try:
        with open(target_path, "r", encoding="utf-8") as f:
            fcntl.flock(f.fileno(), fcntl.LOCK_SH)
            try:
                data = json.load(f)
            finally:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)
        return data
    except Exception as e:
        logger.warning("Failed to load active project from %s: %s", target_path, e)
        return None


def is_workspace_boundary_crossed(
    project: Dict[str, Any],
    current_workspace: Optional[Path | str] = None,
) -> bool:
    """Determines whether project path is outside the current thread's active workspace."""
    ws_path = Path(current_workspace or ROOT_DIR).resolve()

    # If an in-workspace staging worktree is attached, boundary is safe
    staging = project.get("staging_path") or project.get("worktree_path")
    if staging:
        staging_p = Path(staging).resolve()
        try:
            staging_p.relative_to(ws_path)
            return False
        except ValueError:
            pass

    proj_path = Path(project.get("path", "")).resolve()

    if proj_path == ws_path:
        return False

    try:
        proj_path.relative_to(ws_path)
        return False
    except ValueError:
        return True


def resolve_or_create_staging_worktree(
    project: Dict[str, Any],
    branch: Optional[str] = None,
    issue_id: str | int = "workspace",
    base_dir: Optional[Path | str] = None,
    manager: Optional[Any] = None,
) -> Path:
    """Creates or attaches an in-workspace staging worktree for target project."""
    from scripts.factory_runner import WorktreeManager

    mgr = manager or WorktreeManager(base_dir=base_dir)
    repo_path = project.get("path")
    if not repo_path:
        raise ValueError(f"Project '{project.get('name')}' has no path configured")

    target_branch = branch or "staging/workspace"
    slug = project.get("repo_slug") or project.get("name") or "target"
    wt_path = mgr.create_worktree(
        repo_path=repo_path,
        branch=target_branch,
        issue_id=issue_id,
        repo_slug=slug,
        expected_repo_url=project.get("repo_url"),
    )
    return wt_path


def generate_thread_launch_payload(
    project: Dict[str, Any],
    initial_prompt: Optional[str] = None,
) -> Dict[str, Any]:
    """Constructs t3_thread_launch parameters for opening a dedicated project thread."""
    return {
        "projectId": project.get("id") or project.get("name"),
        "title": project.get("name") or "Project Session",
        "message": initial_prompt or f"Starting session in {project.get('name')}",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Interactive Project Selector")
    parser.add_argument("--list", action="store_true", help="Print formatted project choices")
    parser.add_argument("--json", action="store_true", help="Print JSON output")
    parser.add_argument("--select", help="Project identifier to set as active session project")
    parser.add_argument("--staging", action="store_true", help="Create in-workspace staging worktree for selected project")
    parser.add_argument("--branch", default="staging/workspace", help="Branch for in-workspace staging worktree")
    parser.add_argument("--show", action="store_true", help="Show currently active session project")
    parser.add_argument("--check-boundary", help="Check if project path violates current workspace")

    args = parser.parse_args()

    if args.list:
        projects = list_projects(discover_fallback=True)
        options = format_project_options(projects)
        if args.json:
            print(json.dumps(options, indent=2))
        else:
            for idx, opt in enumerate(options, 1):
                print(f"{idx}. {opt}")
        return 0

    elif args.show:
        active = load_active_project()
        if active:
            if args.json:
                print(json.dumps(active, indent=2))
            else:
                print(f"Active Project: {active.get('name')} ({active.get('id')}) at {active.get('path')}")
        else:
            print("No active project currently set in session.")
        return 0

    elif args.select:
        projects = list_projects(discover_fallback=True)
        matched = parse_selected_option(args.select, projects)
        if not matched:
            # Check by direct id or slug
            for p in projects:
                if p.get("id") == args.select or p.get("name") == args.select or p.get("repo_slug") == args.select:
                    matched = p
                    break

        if matched:
            if args.staging:
                wt_path = resolve_or_create_staging_worktree(matched, branch=args.branch)
                matched["staging_path"] = str(wt_path)
                print(f"Prepared in-workspace staging worktree at: {wt_path}")
            save_active_project(matched)
            print(f"Active session project set to '{matched.get('name')}' [{matched.get('path')}].")
            return 0
        else:
            print(f"Could not resolve project '{args.select}'.", file=sys.stderr)
            return 1

    elif args.check_boundary:
        proj = {"path": args.check_boundary}
        crossed = is_workspace_boundary_crossed(proj)
        print("OUTSIDE_WORKSPACE" if crossed else "INSIDE_WORKSPACE")
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
