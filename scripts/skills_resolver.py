#!/usr/bin/env python3
"""Layered Skills Resolver and Worktree Overlay Engine.

Dynamically overlays Global Core Skills from the factory repository into the
target worktree's .agents/skills/ directory. Preserves project-local skills on
name collision and applies .factory.yml exclusion filters.
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger("skills_resolver")

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_GLOBAL_SKILLS_DIR = ROOT_DIR / ".agents" / "skills"
DEFAULT_GLOBAL_AGENTS_DIR = ROOT_DIR / ".agents" / "agents"
DEFAULT_GLOBAL_RULES_DIR = ROOT_DIR / ".agents" / "rules"


def _overlay_entries(
    global_dir: Path,
    target_dir: Path,
    dirs_only: bool,
    exclude_names: Optional[List[str]] = None,
) -> Dict[str, str]:
    """Symlink entries from global_dir into target_dir, preserving local non-symlinks."""
    target_dir.mkdir(parents=True, exist_ok=True)
    excluded_set = set(exclude_names or [])
    summary: Dict[str, str] = {}

    if not global_dir.is_dir():
        logger.warning("Global directory not found at %s", global_dir)
        return summary

    for entry in sorted(global_dir.iterdir()):
        if entry.name.startswith("."):
            continue
        if dirs_only and not entry.is_dir():
            continue
        if not dirs_only and (not entry.is_file() or entry.suffix != ".md"):
            continue

        name = entry.name
        if name in excluded_set:
            summary[name] = "excluded"
            continue

        target_path = target_dir / name
        if target_path.exists() or target_path.is_symlink():
            if not target_path.is_symlink():
                summary[name] = "local_preserved"
                continue
            try:
                target_path.unlink()
            except OSError:
                pass

        try:
            target_path.symlink_to(entry.resolve(), target_is_directory=dirs_only)
            summary[name] = "global_symlink"
        except Exception as e:
            logger.error("Failed to symlink %s: %s", name, e)
            summary[name] = f"error: {e}"

    return summary


def _clean_overlay_dir(target_dir: Path) -> int:
    """Remove symlinks inside target_dir while leaving local files/dirs intact."""
    if not target_dir.is_dir():
        return 0
    removed = 0
    for entry in target_dir.iterdir():
        if entry.is_symlink():
            try:
                entry.unlink()
                removed += 1
            except OSError as e:
                logger.error("Failed to remove symlink %s: %s", entry, e)
    return removed


def resolve_skills_overlay(
    target_worktree: Path | str,
    global_skills_dir: Optional[Path | str] = None,
    exclude_skills: Optional[List[str]] = None,
) -> Dict[str, str]:
    """Overlays global core skills into worktree .agents/skills via symlinks."""
    g_dir = Path(global_skills_dir or DEFAULT_GLOBAL_SKILLS_DIR).resolve()
    target_skills_dir = Path(target_worktree).resolve() / ".agents" / "skills"
    return _overlay_entries(g_dir, target_skills_dir, dirs_only=True, exclude_names=exclude_skills)


def resolve_agents_overlay(
    target_worktree: Path | str,
    global_agents_dir: Optional[Path | str] = None,
    exclude_agents: Optional[List[str]] = None,
) -> Dict[str, str]:
    """Overlays global Stage Agents into worktree .agents/agents via symlinks."""
    g_dir = Path(global_agents_dir or DEFAULT_GLOBAL_AGENTS_DIR).resolve()
    target_agents_dir = Path(target_worktree).resolve() / ".agents" / "agents"
    return _overlay_entries(g_dir, target_agents_dir, dirs_only=False, exclude_names=exclude_agents)


def resolve_rules_overlay(
    target_worktree: Path | str,
    global_rules_dir: Optional[Path | str] = None,
    exclude_rules: Optional[List[str]] = None,
) -> Dict[str, str]:
    """Overlays global rules into worktree .agents/rules via symlinks."""
    g_dir = Path(global_rules_dir or DEFAULT_GLOBAL_RULES_DIR).resolve()
    target_rules_dir = Path(target_worktree).resolve() / ".agents" / "rules"
    return _overlay_entries(g_dir, target_rules_dir, dirs_only=False, exclude_names=exclude_rules)


def clean_skills_overlay(target_worktree: Path | str) -> int:
    """Removes all symlinked global skills from worktree, preserving project-local skills."""
    return _clean_overlay_dir(Path(target_worktree).resolve() / ".agents" / "skills")


def clean_agents_overlay(target_worktree: Path | str) -> int:
    """Removes all symlinked global agents from worktree, preserving project-local agents."""
    return _clean_overlay_dir(Path(target_worktree).resolve() / ".agents" / "agents")


def clean_rules_overlay(target_worktree: Path | str) -> int:
    """Removes all symlinked global rules from worktree, preserving project-local rules."""
    return _clean_overlay_dir(Path(target_worktree).resolve() / ".agents" / "rules")


def append_git_exclude(worktree: Path | str, patterns: List[str]) -> None:
    """Record overlay paths in the worktree git exclude file so status stays clean."""
    import subprocess

    wt = Path(worktree).resolve()
    res = subprocess.run(
        ["git", "rev-parse", "--git-path", "info/exclude"],
        cwd=wt,
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0 or not res.stdout.strip():
        logger.warning("Cannot locate git exclude in %s", wt)
        return
    exclude = Path(res.stdout.strip())
    if not exclude.is_absolute():
        exclude = (wt / exclude).resolve()
    exclude.parent.mkdir(parents=True, exist_ok=True)
    existing = exclude.read_text(encoding="utf-8") if exclude.exists() else ""
    existing_lines = set(existing.splitlines())
    pending: List[str] = []
    for pattern in patterns:
        token = pattern.strip()
        if token and token not in existing_lines and token not in pending:
            pending.append(token)
    if not pending:
        return
    with exclude.open("a", encoding="utf-8") as handle:
        if existing and not existing.endswith("\n"):
            handle.write("\n")
        if "# pinata-factory overlay" not in existing_lines:
            handle.write("# pinata-factory overlay\n")
        for token in pending:
            handle.write(token + "\n")


def find_target_verify_skill(
    target_worktree: Path | str,
    app_name: Optional[str] = None,
    hub_skills_dir: Optional[Path | str] = None,
) -> Tuple[Optional[Path], str]:
    """Looks for .agents/skills/verify-<app>/SKILL.md in target repo worktree.

    Returns (path_to_skill, 'OK') if found in target repo worktree.
    If missing, returns (None, 'NOT RUN: no verify-<app> skill in target repo').
    Never falls back to a hub copy.
    """
    wt_dir = Path(target_worktree).resolve()
    target_skills_dir = wt_dir / ".agents" / "skills"
    missing_reason = "NOT RUN: no verify-<app> skill in target repo"

    if not target_skills_dir.is_dir():
        return None, missing_reason

    g_dir = Path(hub_skills_dir or DEFAULT_GLOBAL_SKILLS_DIR).resolve()

    def is_hub_fallback(p: Path) -> bool:
        if not p.is_symlink():
            return False
        try:
            resolved = p.resolve()
            return g_dir in resolved.parents or resolved == g_dir or resolved.name == "verify-app"
        except OSError:
            return False

    candidate_names: List[str] = []
    if app_name:
        clean = app_name.strip()
        if clean.startswith("verify-"):
            clean = clean[len("verify-"):]
        candidate_names.extend([
            f"verify-{clean}",
            f"verify-{app_name.strip()}",
            f"verify-{clean.replace('_', '-')}",
            f"verify-{clean.split('-')[0]}",
        ])

    # Check explicit candidates first (excluding generic template verify-app)
    for cand in candidate_names:
        if cand == "verify-app":
            continue
        cand_dir = target_skills_dir / cand
        if cand_dir.is_dir() and not is_hub_fallback(cand_dir):
            skill_file = cand_dir / "SKILL.md"
            if skill_file.is_file():
                return skill_file, "OK"

    # Scan for any project-specific verify-* skill in target skills dir
    try:
        for entry in sorted(target_skills_dir.iterdir()):
            if not entry.is_dir() or entry.name.startswith("."):
                continue
            if entry.name == "verify-app":
                continue
            if entry.name.startswith("verify-"):
                if is_hub_fallback(entry):
                    continue
                skill_file = entry / "SKILL.md"
                if skill_file.is_file():
                    return skill_file, "OK"
    except OSError:
        pass

    return None, missing_reason


def main(args: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="External Factory Layered Skills Resolver")
    parser.add_argument("--worktree", required=True, help="Target project worktree directory")
    parser.add_argument("--global-skills", default=None, help="Global core skills directory")
    parser.add_argument("--global-agents", default=None, help="Global stage agents directory")
    parser.add_argument("--global-rules", default=None, help="Global rules directory")
    parser.add_argument("--exclude", nargs="*", default=[], help="Skills to exclude")
    parser.add_argument("--clean", action="store_true", help="Remove all overlay symlinks")

    parsed = parser.parse_args(args)

    if parsed.clean:
        count = clean_skills_overlay(parsed.worktree) + clean_agents_overlay(parsed.worktree) + clean_rules_overlay(parsed.worktree)
        print(f"Removed {count} overlay symlinks from {parsed.worktree}")
        return 0

    summary = resolve_skills_overlay(
        target_worktree=parsed.worktree,
        global_skills_dir=parsed.global_skills,
        exclude_skills=parsed.exclude,
    )
    agents_dir = Path(parsed.global_agents or DEFAULT_GLOBAL_AGENTS_DIR)
    if agents_dir.is_dir():
        agent_summary = resolve_agents_overlay(
            target_worktree=parsed.worktree,
            global_agents_dir=agents_dir,
        )
        for name, status in agent_summary.items():
            summary[f"agents/{name}"] = status
    rules_dir = Path(parsed.global_rules or DEFAULT_GLOBAL_RULES_DIR)
    if rules_dir.is_dir():
        rules_summary = resolve_rules_overlay(
            target_worktree=parsed.worktree,
            global_rules_dir=rules_dir,
        )
        for name, status in rules_summary.items():
            summary[f"rules/{name}"] = status
    for name, status in sorted(summary.items()):
        print(f"  {name}: {status}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
