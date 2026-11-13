#!/usr/bin/env python3
"""Automatic post-merge artifact archiving utility (#209).

Moves completed `artifacts/<id>/` directories into `artifacts/archive/<id>/`
inside the target repository once an issue or PR is closed/merged.
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set

ROOT_DIR = Path(__file__).resolve().parent.parent

logger = logging.getLogger("archive_artifacts")


def extract_closed_issues_from_text(text: str) -> List[str]:
    """Extract issue numbers from Closes/Fixes/Resolves #N directives in text."""
    if not text:
        return []
    matches = re.findall(
        r"(?:closes|closed|fixes|fixed|resolves|resolved)\s*:?\s*#(\d+)",
        text,
        re.IGNORECASE,
    )
    return list(dict.fromkeys(matches))


def _resolve_repo_root(repo_root: Optional[Path | str] = None) -> Path:
    if repo_root is not None and str(repo_root).strip():
        return Path(repo_root).resolve()
    try:
        from scripts.factory_runner import resolve_target_repo_root
        return resolve_target_repo_root()
    except Exception:
        return ROOT_DIR.resolve()


def archive_issue_artifacts(
    issue_id: str | int,
    repo_root: Optional[Path | str] = None,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """Move <repo_root>/artifacts/<id>/ into <repo_root>/artifacts/archive/<id>/ idempotently."""
    clean_id = str(issue_id).strip().lstrip("#")
    if not clean_id or clean_id in {".", "..", "archive"} or "/" in clean_id or "\\" in clean_id:
        raise ValueError(f"Invalid issue identifier for archiving: {issue_id!r}")
    root = _resolve_repo_root(repo_root)
    src_dir = root / "artifacts" / clean_id
    dst_dir = root / "artifacts" / "archive" / clean_id

    if not src_dir.is_dir():
        return {
            "issue": clean_id,
            "archived": False,
            "source": str(src_dir),
            "destination": str(dst_dir),
            "reason": "source directory does not exist or already archived",
        }

    if dry_run:
        return {
            "issue": clean_id,
            "archived": True,
            "dry_run": True,
            "source": str(src_dir),
            "destination": str(dst_dir),
        }

    dst_dir.parent.mkdir(parents=True, exist_ok=True)
    if dst_dir.exists():
        for item in src_dir.iterdir():
            target_item = dst_dir / item.name
            if target_item.exists():
                if target_item.is_dir():
                    shutil.rmtree(target_item)
                else:
                    target_item.unlink()
            shutil.move(str(item), str(target_item))
        shutil.rmtree(src_dir, ignore_errors=True)
    else:
        shutil.move(str(src_dir), str(dst_dir))

    return {
        "issue": clean_id,
        "archived": True,
        "source": str(src_dir),
        "destination": str(dst_dir),
    }


def fetch_closed_issue_ids(
    repo_root: Path,
    repo_slug: Optional[str] = None,
) -> Set[str]:
    """Query GitHub for closed issue numbers in the target repository."""
    cmd = ["gh", "issue", "list", "--state", "closed", "--limit", "500", "--json", "number"]
    if repo_slug:
        cmd.extend(["--repo", repo_slug])
    try:
        res = subprocess.run(
            cmd,
            cwd=repo_root,
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode == 0 and res.stdout.strip():
            items = json.loads(res.stdout)
            if isinstance(items, list):
                return {str(item["number"]) for item in items if isinstance(item, dict) and "number" in item}
    except Exception as exc:
        logger.debug("Failed to fetch closed issues via gh: %s", exc)
    return set()


def sweep_closed_artifacts(
    repo_root: Optional[Path | str] = None,
    closed_issue_ids: Optional[Iterable[str | int]] = None,
    repo_slug: Optional[str] = None,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """Sweep top-level <repo_root>/artifacts/<id>/ and archive any closed issues."""
    root = _resolve_repo_root(repo_root)
    artifacts_dir = root / "artifacts"
    if not artifacts_dir.is_dir():
        return {"archived_issues": [], "skipped_issues": []}

    candidate_ids: List[str] = []
    for entry in sorted(artifacts_dir.iterdir(), key=lambda p: p.name):
        if not entry.is_dir() or entry.name == "archive":
            continue
        if entry.name.isdigit():
            candidate_ids.append(entry.name)

    if not candidate_ids:
        return {"archived_issues": [], "skipped_issues": []}

    if closed_issue_ids is not None:
        closed_set = {str(i).strip().lstrip("#") for i in closed_issue_ids}
    else:
        closed_set = fetch_closed_issue_ids(root, repo_slug=repo_slug)

    archived: List[str] = []
    skipped: List[str] = []
    for cid in candidate_ids:
        if cid in closed_set:
            res = archive_issue_artifacts(cid, repo_root=root, dry_run=dry_run)
            if res.get("archived"):
                archived.append(cid)
        else:
            skipped.append(cid)

    return {
        "archived_issues": archived,
        "skipped_issues": skipped,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Archive completed artifacts/<id>/ directories into artifacts/archive/<id>/."
    )
    parser.add_argument(
        "--issue",
        action="append",
        default=[],
        help="Explicit issue number to archive (can be repeated)",
    )
    parser.add_argument(
        "--pr-body",
        default=None,
        help="PR body or commit message text containing Closes/Fixes #N directives",
    )
    parser.add_argument(
        "--sweep-closed",
        action="store_true",
        help="Query closed issues on GitHub and archive all closed top-level artifacts/<id>/ folders",
    )
    parser.add_argument(
        "--repo-root",
        default=None,
        help="Target repository root path",
    )
    parser.add_argument(
        "--repo",
        default=None,
        help="GitHub owner/repo slug for --sweep-closed",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview archiving without moving files",
    )
    args = parser.parse_args(argv)

    root = _resolve_repo_root(args.repo_root)
    explicit_ids: List[str] = [str(i).strip().lstrip("#") for i in args.issue if str(i).strip()]
    if args.pr_body:
        for extracted in extract_closed_issues_from_text(args.pr_body):
            if extracted not in explicit_ids:
                explicit_ids.append(extracted)

    archived_any: List[str] = []
    for iid in explicit_ids:
        res = archive_issue_artifacts(iid, repo_root=root, dry_run=args.dry_run)
        if res.get("archived"):
            archived_any.append(iid)

    if args.sweep_closed:
        sweep_res = sweep_closed_artifacts(
            repo_root=root,
            repo_slug=args.repo,
            dry_run=args.dry_run,
        )
        for iid in sweep_res.get("archived_issues", []):
            if iid not in archived_any:
                archived_any.append(iid)

    if archived_any:
        print(f"Archived artifacts into artifacts/archive/: {', '.join(archived_any)}")
    else:
        print("No active artifacts required archiving.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
