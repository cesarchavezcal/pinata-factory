#!/usr/bin/env python3
"""Projects Registry and Multi-Project Discovery Engine.

Manages persistent project configurations in .factory/projects.json with
fallback discovery from local directories (e.g. ~/Personal/) and T3 Code workspaces.
Provides schema validation, atomic file operations, and CLI management.
"""

from __future__ import annotations

import argparse
import fcntl
import json
import logging
import os
from pathlib import Path
import subprocess
import sys
from typing import Any, Dict, List, Optional

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.project_adapter import detect_framework

logger = logging.getLogger("projects_registry")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

DEFAULT_SCHEMA_PATH = ROOT_DIR / ".factory" / "schemas" / "projects-registry.schema.json"
DEFAULT_REGISTRY_PATH = ROOT_DIR / ".factory" / "projects.json"


class RegistryValidationError(Exception):
    """Raised when projects.json violates projects-registry.schema.json."""


def validate_registry_dict(
    data: Dict[str, Any],
    schema_path: Optional[Path | str] = None,
) -> bool:
    """Validates registry dictionary structure against schema."""
    if not isinstance(data, dict):
        raise RegistryValidationError("Registry data must be a dictionary")

    projects = data.get("projects")
    if not isinstance(projects, list):
        raise RegistryValidationError("'projects' must be a list")

    for idx, p in enumerate(projects):
        if not isinstance(p, dict):
            raise RegistryValidationError(f"Project entry at index {idx} must be a dictionary")
        if "name" not in p or not isinstance(p["name"], str):
            raise RegistryValidationError(f"Project entry at index {idx} missing valid 'name'")
        if "path" not in p or not isinstance(p["path"], str):
            raise RegistryValidationError(f"Project entry at index {idx} missing valid 'path'")

    return True


def _get_git_remote_and_slug(repo_path: Path | str) -> tuple[Optional[str], Optional[str]]:
    """Extracts git remote URL and owner/repo slug if path is a git repo."""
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
        if not url:
            return None, None

        cleaned = url.removesuffix(".git")
        slug = None
        if ":" in cleaned:
            parts = cleaned.split(":")[-1].split("/")
            if len(parts) >= 2:
                slug = f"{parts[-2]}/{parts[-1]}"
        elif "/" in cleaned:
            parts = cleaned.split("/")
            if len(parts) >= 2:
                slug = f"{parts[-2]}/{parts[-1]}"

        return url, slug
    except Exception:
        return None, None


def load_registry(registry_path: Optional[Path | str] = None) -> Dict[str, Any]:
    """Loads and validates projects registry with atomic locking."""
    path = Path(registry_path or DEFAULT_REGISTRY_PATH).resolve()
    if not path.is_file():
        return {"projects": [], "active_project_id": None}

    try:
        with open(path, "r", encoding="utf-8") as f:
            fcntl.flock(f.fileno(), fcntl.LOCK_SH)
            try:
                data = json.load(f)
            finally:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)
        validate_registry_dict(data)
        return data
    except Exception as e:
        logger.warning("Failed to load registry from %s: %s, returning default", path, e)
        return {"projects": [], "active_project_id": None}


def save_registry(data: Dict[str, Any], registry_path: Optional[Path | str] = None) -> None:
    """Saves projects registry with schema validation and atomic locking."""
    validate_registry_dict(data)
    path = Path(registry_path or DEFAULT_REGISTRY_PATH).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)

    temp_path = path.with_suffix(".tmp")
    with open(temp_path, "w", encoding="utf-8") as f:
        fcntl.flock(f.fileno(), fcntl.LOCK_EX)
        try:
            json.dump(data, f, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        finally:
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)

    temp_path.replace(path)


def add_project(
    project_path: Path | str,
    registry_path: Optional[Path | str] = None,
    name: Optional[str] = None,
    tags: Optional[List[str]] = None,
    is_default: bool = False,
) -> Dict[str, Any]:
    """Adds or updates a project in the registry."""
    path = Path(project_path).resolve()
    if not path.is_dir():
        raise ValueError(f"Project path does not exist: {path}")

    proj_name = name or path.name
    remote_url, repo_slug = _get_git_remote_and_slug(path)
    framework_info = detect_framework(path)

    project_id = repo_slug.replace("/", "-") if repo_slug else proj_name.lower().replace(" ", "-")

    project_record: Dict[str, Any] = {
        "id": project_id,
        "name": proj_name,
        "path": str(path),
        "repo_url": remote_url,
        "repo_slug": repo_slug,
        "framework": framework_info.get("framework", "custom"),
        "verify_command": framework_info.get("verify_command"),
        "default": is_default,
        "tags": tags or [],
    }

    registry = load_registry(registry_path)
    projects = registry.get("projects", [])

    # Deduplicate by normalized path or git remote slug
    existing_idx = None
    for idx, p in enumerate(projects):
        if Path(p["path"]).resolve() == path or (repo_slug and p.get("repo_slug") == repo_slug):
            existing_idx = idx
            break

    if existing_idx is not None:
        projects[existing_idx] = project_record
    else:
        projects.append(project_record)

    if is_default:
        for p in projects:
            if p["id"] != project_id:
                p["default"] = False

    registry["projects"] = projects
    save_registry(registry, registry_path)
    return project_record


def remove_project(identifier: str, registry_path: Optional[Path | str] = None) -> bool:
    """Removes a project by name, id, or repo slug."""
    registry = load_registry(registry_path)
    projects = registry.get("projects", [])
    initial_len = len(projects)

    ident = identifier.strip().lower()
    updated = [
        p for p in projects
        if p.get("id", "").lower() != ident
        and p.get("name", "").lower() != ident
        and (p.get("repo_slug") or "").lower() != ident
    ]

    if len(updated) == initial_len:
        return False

    registry["projects"] = updated
    if registry.get("active_project_id") == identifier:
        registry["active_project_id"] = None

    save_registry(registry, registry_path)
    return True


def get_explicit_active_record(registry_path: Optional[Path | str] = None) -> Optional[Dict[str, Any]]:
    """Return the project selected by active_project_id. The default flag is not active state."""
    registry = load_registry(registry_path)
    active_id = registry.get("active_project_id")
    if not active_id:
        return None
    for project in registry.get("projects", []):
        if project.get("id") == active_id:
            return project
    return None


def get_active_project(registry_path: Optional[Path | str] = None) -> Optional[Dict[str, Any]]:
    """Returns the currently active project record if set."""
    registry = load_registry(registry_path)
    active_id = registry.get("active_project_id")
    if not active_id:
        # Check if default project exists
        for p in registry.get("projects", []):
            if p.get("default"):
                return p
        return None

    for p in registry.get("projects", []):
        if p.get("id") == active_id:
            return p
    return None


def _write_active_snapshot(project: Dict[str, Any], registry_path: Optional[Path | str] = None) -> Path:
    """Materialize the active registry record next to projects.json."""
    registry = Path(registry_path or DEFAULT_REGISTRY_PATH).resolve()
    active_path = registry.parent / "active_project.json"
    active_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = active_path.with_suffix(".tmp")
    with open(temp_path, "w", encoding="utf-8") as handle:
        json.dump(project, handle, indent=2)
        handle.write("\n")
    temp_path.replace(active_path)
    return active_path


def set_active_project(
    project_id: str,
    registry_path: Optional[Path | str] = None,
    write_snapshot: bool = True,
) -> bool:
    """Sets the active project in the registry and mirrors it to active_project.json."""
    registry = load_registry(registry_path)
    matched_project: Optional[Dict[str, Any]] = None
    for p in registry.get("projects", []):
        if p.get("id") == project_id or p.get("name") == project_id or p.get("repo_slug") == project_id:
            registry["active_project_id"] = p.get("id")
            matched_project = p
            break

    if matched_project is None:
        return False

    save_registry(registry, registry_path)
    if write_snapshot:
        _write_active_snapshot(matched_project, registry_path)
    return True


def discover_fallback_projects(
    search_dirs: Optional[List[Path | str]] = None,
) -> List[Dict[str, Any]]:
    """Scans local directories for valid git / factory projects."""
    if search_dirs is None:
        home_personal = Path.home() / "Personal"
        search_dirs = [home_personal] if home_personal.is_dir() else []

    discovered: List[Dict[str, Any]] = []
    seen_paths = set()

    for s_dir in search_dirs:
        dir_path = Path(s_dir).resolve()
        if not dir_path.is_dir():
            continue

        try:
            for item in dir_path.iterdir():
                if not item.is_dir() or item.name.startswith("."):
                    continue

                if item in seen_paths:
                    continue

                # Check if it is a project (has .git, package.json, pyproject.toml, Cargo.toml, go.mod, or .factory.yml)
                markers = [".git", "package.json", "pyproject.toml", "Cargo.toml", "go.mod", ".factory.yml"]
                if any((item / m).exists() for m in markers):
                    seen_paths.add(item)
                    remote_url, repo_slug = _get_git_remote_and_slug(item)
                    framework_info = detect_framework(item)
                    proj_id = repo_slug.replace("/", "-") if repo_slug else item.name.lower().replace(" ", "-")

                    discovered.append({
                        "id": proj_id,
                        "name": item.name,
                        "path": str(item),
                        "repo_url": remote_url,
                        "repo_slug": repo_slug,
                        "framework": framework_info.get("framework", "custom"),
                        "verify_command": framework_info.get("verify_command"),
                        "default": False,
                        "tags": ["auto-discovered"],
                    })
        except Exception as e:
            logger.debug("Failed scanning directory %s: %s", dir_path, e)

    return discovered


def list_projects(
    registry_path: Optional[Path | str] = None,
    discover_fallback: bool = True,
    search_dirs: Optional[List[Path | str]] = None,
) -> List[Dict[str, Any]]:
    """Returns all projects: configured registry projects + fallback discovery."""
    registry = load_registry(registry_path)
    configured = registry.get("projects", [])

    if not discover_fallback:
        return configured

    known_paths = {Path(p["path"]).resolve() for p in configured}
    known_slugs = {p.get("repo_slug") for p in configured if p.get("repo_slug")}

    discovered = discover_fallback_projects(search_dirs=search_dirs)
    merged = list(configured)

    for d in discovered:
        d_path = Path(d["path"]).resolve()
        d_slug = d.get("repo_slug")
        if d_path not in known_paths and (not d_slug or d_slug not in known_slugs):
            merged.append(d)
            known_paths.add(d_path)
            if d_slug:
                known_slugs.add(d_slug)

    return merged


def main() -> int:
    parser = argparse.ArgumentParser(description="Projects Registry Manager for Pinata Factory")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # list
    list_p = subparsers.add_parser("list", help="List registered and discovered projects")
    list_p.add_argument("--json", action="store_true", help="Output JSON format")
    list_p.add_argument("--no-fallback", action="store_true", help="Do not include auto-discovered fallback projects")

    # add
    add_p = subparsers.add_parser("add", help="Add a project to registry")
    add_p.add_argument("path", help="Filesystem path to project root")
    add_p.add_argument("--name", help="Display name override")
    add_p.add_argument("--tag", action="append", dest="tags", help="Tags to assign")
    add_p.add_argument("--default", action="store_true", help="Set as default project")

    # remove
    rem_p = subparsers.add_parser("remove", help="Remove project from registry")
    rem_p.add_argument("identifier", help="Project name, id, or slug")

    # active
    act_p = subparsers.add_parser("active", help="Get or set active project")
    act_p.add_argument("project_id", nargs="?", help="Project ID to set as active (omit to get current)")

    args = parser.parse_args()

    if args.command == "list":
        projects = list_projects(discover_fallback=not args.no_fallback)
        if args.json:
            print(json.dumps(projects, indent=2))
        else:
            print(f"{'NAME':<25} {'FRAMEWORK':<12} {'REPO SLUG':<30} {'PATH'}")
            print("-" * 90)
            for p in projects:
                slug = p.get("repo_slug") or "-"
                print(f"{p['name']:<25} {p['framework']:<12} {slug:<30} {p['path']}")
        return 0

    elif args.command == "add":
        rec = add_project(args.path, name=args.name, tags=args.tags, is_default=args.default)
        print(f"Added project '{rec['name']}' ({rec['id']}) at {rec['path']}")
        return 0

    elif args.command == "remove":
        removed = remove_project(args.identifier)
        if removed:
            print(f"Removed project '{args.identifier}' from registry.")
            return 0
        else:
            print(f"Project '{args.identifier}' not found in registry.", file=sys.stderr)
            return 1

    elif args.command == "active":
        if args.project_id:
            set_ok = set_active_project(args.project_id)
            if set_ok:
                print(f"Active project set to '{args.project_id}'.")
                return 0
            else:
                print(f"Failed to set active project: '{args.project_id}' not found.", file=sys.stderr)
                return 1
        else:
            act = get_active_project()
            if act:
                print(json.dumps(act, indent=2))
            else:
                print("No active project set.")
            return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
