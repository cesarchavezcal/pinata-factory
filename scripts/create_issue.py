#!/usr/bin/env python3
"""Programmatic GitHub Issue Generator for Pinata Factory.

Enforces 100% adherence to the canonical issue structure established in #219:
- Opening narrative summary
- ## Why (context, findings, affected places, related issues)
- ## Plan (numbered implementation steps)
- ## Done when (checkbox list [ ])
- ## Don't touch (invariants bullet list •)
- ## Open question (explicit questions or None)
- Signature: Requested by César, <Date>, America/Mexico_City.
"""

import argparse
from datetime import datetime
import json
import logging
from pathlib import Path
import re
import subprocess
import sys
from typing import List, Optional
import zoneinfo

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("create_issue")

CANONICAL_TIMEZONE = "America/Mexico_City"


def format_checkbox_list(raw_input: str) -> str:
    """Formats multiline string or lines into standard - [ ] GFM checkboxes."""
    lines = [line.strip() for line in raw_input.strip().splitlines() if line.strip()]
    formatted = []
    for line in lines:
        if line.startswith("- [ ]") or line.startswith("* [ ]"):
            clean = line[5:].strip()
            formatted.append(f"- [ ] {clean}")
        elif line.startswith("[ ]"):
            clean = line[3:].strip()
            formatted.append(f"- [ ] {clean}")
        elif line.startswith("- ") or line.startswith("* ") or line.startswith("• "):
            clean = line[2:].strip()
            formatted.append(f"- [ ] {clean}")
        else:
            formatted.append(f"- [ ] {line}")
    return "\n".join(formatted)


def format_bullet_list(raw_input: str) -> str:
    """Formats multiline string into standard • bullets."""
    lines = [line.strip() for line in raw_input.strip().splitlines() if line.strip()]
    formatted = []
    for line in lines:
        if line.startswith("• "):
            formatted.append(line)
        elif line.startswith("- ") or line.startswith("* "):
            formatted.append(f"• {line[2:].strip()}")
        else:
            formatted.append(f"• {line}")
    return "\n".join(formatted)


def format_numbered_list(raw_input: str) -> str:
    """Formats multiline string into numbered steps."""
    lines = [line.strip() for line in raw_input.strip().splitlines() if line.strip()]
    formatted = []
    for idx, line in enumerate(lines, 1):
        # Remove existing numbering if present
        parts = line.split(".", 1)
        if len(parts) == 2 and parts[0].isdigit():
            clean = parts[1].strip()
            formatted.append(f"{idx}. {clean}")
        else:
            formatted.append(f"{idx}. {line}")
    return "\n".join(formatted)


def build_issue_body(
    summary: str,
    why: str,
    plan: str,
    done_when: str,
    dont_touch: str,
    open_questions: Optional[str] = None,
    now: Optional[datetime] = None,
) -> str:
    """Assembles the canonical #219 issue body with zero deviation."""
    if now is None:
        try:
            tz = zoneinfo.ZoneInfo(CANONICAL_TIMEZONE)
            now = datetime.now(tz)
        except Exception:
            now = datetime.now()

    date_str = f"{now.day} {now.strftime('%b %Y')}" if hasattr(now, "strftime") else str(now)

    formatted_done_when = format_checkbox_list(done_when)
    formatted_dont_touch = format_bullet_list(dont_touch)
    formatted_plan = format_numbered_list(plan)
    open_q = open_questions.strip() if open_questions and open_questions.strip() else "None (all resolved)."

    sections = [
        summary.strip(),
        "",
        "## Why",
        "",
        why.strip(),
        "",
        "## Plan",
        "",
        formatted_plan,
        "",
        "## Done when",
        "",
        formatted_done_when,
        "",
        "## Don't touch",
        "",
        formatted_dont_touch,
        "",
        "## Open question",
        "",
        open_q,
        "",
        f"Requested by César, {date_str}, {CANONICAL_TIMEZONE}.",
    ]
    return "\n".join(sections)


def validate_required_inputs(args: argparse.Namespace) -> List[str]:
    """Validates that all 5 mandatory sections are provided and non-empty."""
    missing = []
    if not args.title or not args.title.strip():
        missing.append("--title")
    if not args.summary or not args.summary.strip():
        missing.append("--summary")
    if not args.why or not args.why.strip():
        missing.append("--why")
    if not args.plan or not args.plan.strip():
        missing.append("--plan")
    if not args.done_when or not args.done_when.strip():
        missing.append("--done-when")
    if not args.dont_touch or not args.dont_touch.strip():
        missing.append("--dont-touch")
    return missing


def create_github_issue(
    title: str,
    body: str,
    labels: str = "enhancement,normal",
    repo: Optional[str] = None,
) -> str:
    """Invokes GitHub CLI to provision the issue and returns the issue URL."""
    cmd = ["gh", "issue", "create", "--title", title, "--body", body, "--label", labels]
    if repo:
        cmd.extend(["--repo", repo])

    logger.info("Provisioning issue on GitHub: %s...", title)
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        err = res.stderr.strip()
        logger.error("Failed to create issue via gh: %s", err)
        raise RuntimeError(f"GitHub CLI error: {err}")

    issue_url = res.stdout.strip()
    logger.info("Successfully created issue: %s", issue_url)
    return issue_url


def resolve_target_github_repo(explicit: Optional[str] = None) -> Optional[str]:
    """Use --repo when given, otherwise the slug of resolve_target_repo_root()."""
    if explicit and str(explicit).strip():
        return str(explicit).strip()
    try:
        hub = Path(__file__).resolve().parent.parent
        if str(hub) not in sys.path:
            sys.path.insert(0, str(hub))
        from scripts.factory_runner import WorktreeManager, resolve_target_repo_root
        slug = WorktreeManager().get_repo_slug(resolve_target_repo_root())
    except Exception as exc:
        logger.debug("Could not resolve target GitHub repo: %s", exc)
        return None
    if re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", slug or ""):
        return slug
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Programmatic Issue Generator for Pinata Factory")
    parser.add_argument("--title", required=False, help="Issue title (e.g. feat: ...)")
    parser.add_argument("--summary", required=False, help="One or two paragraph summary")
    parser.add_argument("--why", required=False, help="Context, findings, and related issues")
    parser.add_argument("--plan", required=False, help="Numbered implementation plan")
    parser.add_argument("--done-when", required=False, help="Multiline acceptance criteria for checkboxes")
    parser.add_argument("--dont-touch", required=False, help="Multiline invariants and boundary rules")
    parser.add_argument("--open-questions", default="None (all resolved).", help="Open questions or None")
    parser.add_argument("--labels", default="enhancement,normal", help="Comma-separated labels")
    parser.add_argument("--repo", help="Target GitHub repository (e.g. owner/repo)")
    parser.add_argument("--dry-run", action="store_true", help="Print body to stdout without running gh")

    args = parser.parse_args()

    missing = validate_required_inputs(args)
    if missing:
        print(f"Error: Missing required canonical issue sections: {', '.join(missing)}", file=sys.stderr)
        print("All 5 mandatory sections (Summary, Why, Plan, Done when, Don't touch) must be non-empty.", file=sys.stderr)
        return 1

    body = build_issue_body(
        summary=args.summary,
        why=args.why,
        plan=args.plan,
        done_when=args.done_when,
        dont_touch=args.dont_touch,
        open_questions=args.open_questions,
    )

    if args.dry_run:
        print("=== PROPOSED TITLE ===")
        print(args.title)
        print("\n=== PROPOSED BODY ===")
        print(body)
        return 0

    try:
        url = create_github_issue(
            title=args.title,
            body=body,
            labels=args.labels,
            repo=resolve_target_github_repo(args.repo),
        )
        print(url)
        return 0
    except Exception as e:
        print(f"Error creating issue: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
