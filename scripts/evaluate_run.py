#!/usr/bin/env python3
"""Post-merge evaluation runner for Grok Bot Agent Factory.

Inspects merged pull requests, extracts diff and work-item evidence,
records lessons into the Memory Store, writes run logs to .factory/runs/runs.jsonl,
and checks for threshold readiness.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.evaluator import evaluate_work_item
from scripts.memory_store import get_ready_patterns, resolve_memory_dir
from scripts.run_log import read_runs, record_run, resolve_runs_dir


def load_models_config(root: Optional[Path] = None) -> Dict[str, str]:
    """Loads configured models from models.yml if present."""
    base = root or Path.cwd()
    models_file = base / "models.yml"
    if models_file.exists():
        try:
            import yaml
            with open(models_file, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
                if isinstance(data, dict):
                    return data
        except Exception:
            pass
    return {
        "builder": "gemini-4-hydrogen-high",
        "auditor": "gemini-3.8-flash-high",
        "planner": "gemini-4-hydrogen-high",
        "epic_planner": "gemini-4-hydrogen-high",
        "subagents": "gemini-3.8-flash-low",
        "scorer": "gemini-4-hydrogen-low",
    }


def record_run_outcome(
    *,
    issue: Any,
    result: str,
    pr: Optional[Any] = None,
    work_item: Optional[Dict[str, Any]] = None,
    builder: Optional[str] = None,
    auditor: Optional[str] = None,
    pr_score: Optional[float] = None,
    runs_dir: Optional[Path] = None,
    repo_root: Optional[Path] = None,
) -> Dict[str, Any]:
    """Records an agent run outcome (merged, blocked, or failed) to .factory/runs/runs.jsonl."""
    root = repo_root or Path.cwd()
    models = load_models_config(root)
    wi = work_item or {}

    builder_model = builder or wi.get("builderModel") or models.get("builder", "gemini-4-hydrogen-high")
    auditor_model = auditor or wi.get("auditorModel") or models.get("auditor", "gemini-3.8-flash-high")

    now_iso = datetime.now(timezone.utc).isoformat()
    kickoff = wi.get("startedAt") or wi.get("createdAt") or now_iso
    pr_opened = wi.get("prOpenedAt") or None
    first_review = wi.get("firstReviewAt") or None
    merged = now_iso if result == "merged" else wi.get("mergedAt") or None

    blockers = wi.get("blockers", [])
    interventions = wi.get("humanInterventions", [])
    hi_count = len(blockers) + len(interventions)
    hi_occurred = hi_count > 0 or bool(wi.get("humanIntervened", False))

    target_runs_dir = runs_dir or resolve_runs_dir(root)

    return record_run(
        issue=issue,
        pr=pr,
        kickoff_at=kickoff,
        pr_opened_at=pr_opened,
        first_review_at=first_review,
        merged_at=merged,
        human_intervened={"occurred": hi_occurred, "count": hi_count},
        result=result,
        builder=builder_model,
        auditor=auditor_model,
        pr_score=pr_score if pr_score is not None else wi.get("prScore"),
        review_result=wi.get("reviewResult") or wi.get("review_result"),
        review_rounds=wi.get("reviewRounds") or wi.get("review_rounds"),
        reviewer_model=wi.get("reviewerModel") or wi.get("reviewer_model"),
        tokens=wi.get("tokens") or "NOT RUN",
        duration=wi.get("duration"),
        attempt_count=wi.get("attemptCount") or wi.get("attempts") or wi.get("retryCount", 0),
        stage=wi.get("stage") or ("completed" if result == "merged" else result),
        runs_dir=target_runs_dir,
    )


def sync_epic_for_sub_issue(
    sub_issue_number: int,
    repo_root: Optional[Path] = None,
    runner: Optional[Any] = None,
) -> Dict[str, Any]:
    """Ticks sub-issue in parent epic's checklist and auto-closes epic if all sub-issues are closed.

    Sub-issues specify 'Part of #N' in their body.
    Never closes an epic while any sub-issue remains open.
    """
    cmd_runner = runner
    if cmd_runner is None:
        def _exec(cmd: List[str]) -> str:
            res = subprocess.run(cmd, capture_output=True, text=True, check=True)
            return res.stdout
        cmd_runner = _exec

    # 1. Fetch sub-issue details
    try:
        raw_sub = cmd_runner(["gh", "issue", "view", str(sub_issue_number), "--json", "number,body,state,title"])
        sub_data = json.loads(raw_sub)
    except Exception as e:
        return {"status": "error", "error": f"Failed to fetch sub-issue #{sub_issue_number}: {e}"}

    sub_body = sub_data.get("body") or ""
    match = re.search(r"Part of #(\d+)", sub_body, re.IGNORECASE)
    if not match:
        return {"status": "no_epic", "sub_issue": sub_issue_number}

    epic_num = int(match.group(1))

    # 2. Fetch parent epic details
    try:
        raw_epic = cmd_runner(["gh", "issue", "view", str(epic_num), "--json", "number,body,state,title"])
        epic_data = json.loads(raw_epic)
    except Exception as e:
        return {"status": "error", "error": f"Failed to fetch epic #{epic_num}: {e}"}

    epic_body = epic_data.get("body") or ""
    epic_state = epic_data.get("state") or "OPEN"

    if epic_state == "CLOSED":
        return {"status": "already_closed", "epic": epic_num}

    # 3. Tick sub-issue in epic's checklist if not already ticked
    pattern = rf"^(\s*[-*]\s+)\[ \](\s+.*#{sub_issue_number}\b.*)$"
    new_epic_body = re.sub(pattern, r"\g<1>[x]\g<2>", epic_body, flags=re.MULTILINE)
    if new_epic_body != epic_body:
        try:
            cmd_runner(["gh", "issue", "edit", str(epic_num), "--body", new_epic_body])
            epic_body = new_epic_body
        except Exception as e:
            return {"status": "error", "error": f"Failed to update epic #{epic_num} body: {e}"}

    # 4. Check whether every sub-issue in its checklist is closed
    checklist_matches = re.findall(r"^\s*[-*]\s+\[([ xX])\]\s+.*#(\d+)\b", epic_body, flags=re.MULTILINE)
    if not checklist_matches:
        return {"status": "no_sub_issues_in_checklist", "epic": epic_num}

    sub_issues_in_checklist = {int(num_str) for _, num_str in checklist_matches}
    open_sub_issues = set()

    for state_char, num_str in checklist_matches:
        num = int(num_str)
        if state_char == " ":
            open_sub_issues.add(num)

    # Also verify GitHub state for all sub-issues in checklist
    for num in sub_issues_in_checklist:
        if num == sub_issue_number and sub_data.get("state") == "CLOSED":
            continue
        try:
            raw_check = cmd_runner(["gh", "issue", "view", str(num), "--json", "state"])
            check_data = json.loads(raw_check)
            if check_data.get("state") != "CLOSED":
                open_sub_issues.add(num)
        except Exception:
            open_sub_issues.add(num)

    # 5. Never close an epic that still has an open sub-issue
    if open_sub_issues:
        return {
            "status": "epic_kept_open",
            "epic": epic_num,
            "open_sub_issues": sorted(open_sub_issues),
        }

    # 6. All sub-issues in checklist are closed -> close epic
    try:
        cmd_runner(["gh", "issue", "close", str(epic_num), "--reason", "completed"])
    except Exception as e:
        return {"status": "error", "error": f"Failed to close epic #{epic_num}: {e}"}

    return {
        "status": "epic_closed",
        "epic": epic_num,
    }


def evaluate_merged_pr(
    *,
    pr_number: int,
    pr_url: Optional[str] = None,
    mem_dir: Optional[Path] = None,
    runs_dir: Optional[Path] = None,
    repo_root: Optional[Path] = None,
    tier: Optional[str] = None,
    runner: Optional[Any] = None,
) -> Dict[str, Any]:
    """Evaluates a merged PR against factory rubrics, updates memory store, and records run log."""
    root = repo_root or Path.cwd()

    if tier is None:
        try:
            from scripts.project_adapter import load_project_adapter
            adapter = load_project_adapter(root)
            tier = adapter.memory_tier
        except Exception:
            tier = "global"

    memory_path = mem_dir or resolve_memory_dir(root, tier=tier)
    runs_path = runs_dir or resolve_runs_dir(root)

    # 1. Obtain merge diff if git is available
    diff_text = ""
    try:
        diff_text = subprocess.check_output(
            ["git", "diff", "HEAD~1", "HEAD"],
            cwd=root,
            text=True,
            stderr=subprocess.DEVNULL,
        )
    except Exception:
        pass

    # 2. Locate associated work-item JSON if present
    work_item_id = f"gh-{pr_number}"
    work_item_file = root / ".factory" / "work-items" / f"{work_item_id}.json"
    if work_item_file.exists():
        with open(work_item_file, "r", encoding="utf-8") as f:
            work_item = json.load(f)
    else:
        work_item = {
            "id": work_item_id,
            "prUrl": pr_url,
            "primarySkill": "implement-ticket",
            "retryCount": 0,
            "blockers": [],
        }

    # 3. Read audit log if present
    audit_file = root / "artifacts" / work_item_id / "audit.log"
    audit_log = None
    if audit_file.exists():
        with open(audit_file, "r", encoding="utf-8") as af:
            audit_log = af.read()

    # 4. Evaluate memory lessons
    lessons = evaluate_work_item(
        work_item,
        audit_log=audit_log,
        diff_text=diff_text,
        mem_dir=memory_path,
    )

    ready_patterns = get_ready_patterns(memory_path)

    # 5. Record run outcome to .factory/runs/runs.jsonl
    issue_id = work_item.get("issueNumber") or work_item.get("issue") or pr_number
    run_log_entry = record_run_outcome(
        issue=issue_id,
        result="merged",
        pr=pr_number,
        work_item=work_item,
        runs_dir=runs_path,
        repo_root=root,
    )

    # 6. Auto-sync parent epic if this issue is a sub-issue of an epic
    epic_sync = None
    try:
        epic_sync = sync_epic_for_sub_issue(int(issue_id), repo_root=root, runner=runner)
    except Exception:
        pass

    return {
        "prNumber": pr_number,
        "lessonsRecorded": len(lessons),
        "lessons": [l["lesson"] for l in lessons],
        "readyPatterns": ready_patterns,
        "runLog": run_log_entry,
        "epicSync": epic_sync,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate merged PR, update factory memory, and record run log.")
    parser.add_argument("--pr-number", type=int, required=True, help="Merged PR number")
    parser.add_argument("--pr-url", type=str, default=None, help="PR HTML URL")
    args = parser.parse_args()

    result = evaluate_merged_pr(pr_number=args.pr_number, pr_url=args.pr_url)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
