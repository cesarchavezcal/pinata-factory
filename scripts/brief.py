#!/usr/bin/env python3
"""Pre-prompt $brief phase before $orchestrate.

Runs on a cheap model (briefer role from models.yml)
to normalize an issue into a concise, testable task card:
  - Goal
  - Done when (testable)
  - Don't touch
  - Edge cases
  - Test plan
  - Risk (low / high) and open questions

If anything important is unclear, formulates 3-4 clarifying questions at once and stops.
Saves the brief to .factory/briefs/<issue_id>.md.
$orchestrate consumes only this brief file as its prompt and halts if questions remain.
Logs tokens and duration to runs.jsonl if run logging exists.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent


def resolve_repo_root(repo_root: Optional[Path | str] = None) -> Path:
    if repo_root is not None:
        return Path(repo_root).resolve()
    return REPO_ROOT


def resolve_brief_path(issue_id: str | int, repo_root: Optional[Path | str] = None) -> Path:
    root = resolve_repo_root(repo_root)
    briefs_dir = root / ".factory" / "briefs"
    briefs_dir.mkdir(parents=True, exist_ok=True)
    return briefs_dir / f"{issue_id}.md"


def get_briefer_model(models_path: Optional[Path | str] = None) -> str:
    path = Path(models_path) if models_path else REPO_ROOT / "models.yml"
    if not path.is_file():
        return "briefer"
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
            if isinstance(data, dict) and data.get("briefer"):
                return str(data.get("briefer")).strip()
    except Exception:
        pass
    return "briefer"


def get_auditor_model(models_path: Optional[Path | str] = None) -> str:
    path = Path(models_path) if models_path else REPO_ROOT / "models.yml"
    if not path.is_file():
        return "auditor"
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
            if isinstance(data, dict) and data.get("auditor"):
                return str(data.get("auditor")).strip()
    except Exception:
        pass
    return "auditor"


def extract_section(content: str, header_regex: str, next_headers_regex: str) -> str:
    """Extract markdown section text between header_regex and the next heading."""
    pattern = rf"(?:^|\n)##*\s+{header_regex}\s*\n(.*?)(?=\n##*\s+{next_headers_regex}|$)"
    match = re.search(pattern, content, re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return ""


def parse_task_card(body: str) -> Dict[str, str]:
    """Parse task card sections from issue body."""
    headers = [
        ("goal", r"Goal", r"(?:Done when|Don't touch|How it should work|Edge cases|Test plan|Risk|Notes)"),
        ("done_when", r"Done when(?:\s*\(testable\))?", r"(?:Don't touch|Goal|Edge cases|Test plan|Risk|Notes)"),
        ("dont_touch", r"Don't touch", r"(?:Goal|Done when|Edge cases|Test plan|Risk|Notes)"),
        ("edge_cases", r"Edge cases", r"(?:Goal|Done when|Don't touch|Test plan|Risk|Notes)"),
        ("test_plan", r"Test plan", r"(?:Goal|Done when|Don't touch|Edge cases|Risk|Notes)"),
        ("risk", r"Risk", r"(?:Goal|Done when|Don't touch|Edge cases|Test plan|Notes)"),
    ]

    parsed: Dict[str, str] = {}
    for key, header, next_hdrs in headers:
        parsed[key] = extract_section(body, header, next_hdrs)

    # Fallback search for goal if empty
    if not parsed["goal"]:
        m = re.search(r"(?:^|\n)(?:Goal|Description):\s*(.+)", body, re.IGNORECASE)
        if m:
            parsed["goal"] = m.group(1).strip()

    return parsed


def is_task_card_complete(parsed: Dict[str, str], body: str) -> bool:
    """Check if issue contains complete Goal, Done when, and Don't touch sections."""
    goal = parsed.get("goal", "").strip()
    done_when = parsed.get("done_when", "").strip()
    dont_touch = parsed.get("dont_touch", "").strip()

    # Must all have non-trivial content (> 10 chars each)
    if len(goal) < 10 or len(done_when) < 10 or len(dont_touch) < 5:
        return False

    return True


def determine_risk_tier(labels: List[Any], body: str, title: str) -> str:
    """Classify risk as high or low based on labels and sensitive keywords."""
    label_names = []
    for l in labels:
        if isinstance(l, dict):
            label_names.append(l.get("name", "").lower())
        elif isinstance(l, str):
            label_names.append(l.lower())

    if "high-risk" in label_names or "needs-approval" in label_names:
        return "high"
    if "low-risk" in label_names:
        return "low"

    text = f"{title}\n{body}".lower()
    high_risk_keywords = [
        "auth", "secret", "token", "password", "models.yml",
        "migration", "workflow", "deploy", "release", "security",
    ]
    for kw in high_risk_keywords:
        if kw in text:
            return "high"

    return "low"


def check_glossary_context(
    body: str,
    title: str,
    repo_root: Optional[Path | str] = None,
) -> Tuple[List[str], List[str]]:
    """Read-only CONTEXT.md glossary check returning (contradictions, notes)."""
    root = resolve_repo_root(repo_root)
    context_file = root / "CONTEXT.md"
    if not context_file.is_file():
        return [], []

    ctx_text = context_file.read_text(encoding="utf-8", errors="replace")
    issue_text = f"{title}\n{body}"
    lower_issue = issue_text.lower()

    contradictions: List[str] = []
    notes: List[str] = []

    # Direct HITL Delivery Gate contradiction check
    if "HITL Delivery Gate" in ctx_text:
        mentions_protected = any(
            p in lower_issue for p in (".agents/skills/", ".agents/agents/", "agents.md")
        )
        mentions_auto_merge = bool(
            re.search(r"\bauto[- ]?merg(?:e|ing)\b", lower_issue)
        ) and not bool(
            re.search(r"\b(?:never|no|not|forbid|block)\b[^.\n]{0,40}\bauto[- ]?merg", lower_issue)
        )
        if mentions_protected and mentions_auto_merge:
            contradictions.append(
                "CONTEXT.md (HITL Delivery Gate) forbids auto-merging edits to `.agents/skills/`, "
                "`.agents/agents/`, or `AGENTS.md`—should those changes stay human-gated (WAIT FOR CÉSAR)?"
            )

    # Extract quoted/single-word _Avoid_ aliases as non-blocking glossary notes
    for match in re.finditer(r"_Avoid_:\s*(.+)", ctx_text):
        avoid_line = match.group(1).strip()
        quoted_terms = re.findall(r"['\"]([^'\"]+)['\"]", avoid_line)
        candidates = quoted_terms or [t.strip(" .`") for t in avoid_line.split(",")]
        for cand in candidates:
            # Check meaningful words/phrases from the avoid specification
            tokens = [tok for tok in re.findall(r"[a-zA-Z][a-zA-Z0-9_-]{3,}", cand) if tok.lower() not in ("the", "calling", "referring", "using", "agent", "stage")]
            for tok in tokens:
                if re.search(rf"\b{re.escape(tok.lower())}\b", lower_issue):
                    notes.append(
                        f"Issue mentions `{tok}` (flagged in CONTEXT.md `_Avoid_`: {cand}); verify canonical terminology in `planner`."
                    )
                    break

    return contradictions, notes


def formulate_clarifying_questions(issue_data: Dict[str, Any], parsed: Dict[str, str]) -> List[str]:
    """Formulate exactly 3-4 concrete clarifying questions when task card is incomplete."""
    title = issue_data.get("title", "")
    questions = []

    if not parsed.get("goal"):
        questions.append(f"What is the exact end-state goal and primary user expectation for '{title}'?")
    else:
        questions.append("What specific boundary conditions or constraints define success for this feature?")

    if not parsed.get("done_when"):
        questions.append("What are the concrete, testable acceptance criteria (done when)?")

    if not parsed.get("dont_touch"):
        questions.append("Which sensitive files, libraries, or existing workflows must NOT be touched?")

    # Always ensure test & edge case clarity
    if len(questions) < 4:
        questions.append("What specific edge cases (e.g. invalid inputs, timeouts, concurrency) must be tested?")

    return questions[:4]


def generate_brief(
    issue_data: Dict[str, Any],
    answers: Optional[Dict[str, str] | str] = None,
    models_path: Optional[Path | str] = None,
    repo_root: Optional[Path | str] = None,
) -> Tuple[str, bool, List[str]]:
    """Generate or normalize a brief from issue data.
    
    Returns:
        (brief_markdown_content, has_unanswered_questions, questions_list)
    """
    issue_num = issue_data.get("number", "N/A")
    title = issue_data.get("title", "")
    body = issue_data.get("body", "") or ""
    labels = issue_data.get("labels", [])
    url = issue_data.get("url") or f"https://github.com/cesarchavezcal/pinata-factory/issues/{issue_num}"

    briefer_model = get_briefer_model(models_path)
    risk_tier = determine_risk_tier(labels, body, title)
    parsed = parse_task_card(body)
    complete = is_task_card_complete(parsed, body)
    glossary_contradictions, glossary_notes = check_glossary_context(body, title, repo_root=repo_root)

    # Check answers provided
    parsed_answers: Dict[str, str] = {}
    if answers:
        if isinstance(answers, dict):
            parsed_answers = answers
        elif isinstance(answers, str):
            try:
                parsed_answers = json.loads(answers)
            except Exception:
                # Raw text answer
                parsed_answers = {"Answer": answers}

    has_unanswered = False
    questions: List[str] = []

    if complete and not glossary_contradictions:
        # Task card is already complete -> normalize and skip questions
        goal = parsed["goal"]
        done_when = parsed["done_when"]
        dont_touch = parsed["dont_touch"]
        edge_cases = parsed.get("edge_cases") or (
            "- Inputs with empty, boundary, or worst-case lengths\n"
            "- Error recovery without state corruption"
        )
        test_plan = parsed.get("test_plan") or (
            "- Author failing unit tests isolating expected behavior\n"
            "- Verify 100% test suite passes cleanly"
        )
        status_line = "**Status**: Complete (Task card normalized, questions skipped)"
        open_questions_section = "None (all resolved)"

    elif parsed_answers:
        # Answers provided by César -> Incorporate and resolve
        goal = parsed.get("goal") or f"Resolve issue #{issue_num}: {title}"
        done_when = parsed.get("done_when") or (
            "- Automated tests pass isolating the required behavior\n"
            "- Implementation satisfies acceptance criteria"
        )
        dont_touch = parsed.get("dont_touch") or "- Project files outside the ticket scope"
        
        answer_text = "\n".join(f"- **{k}**: {v}" for k, v in parsed_answers.items())
        done_when = f"{done_when}\n\n### César's Answers / Clarifications:\n{answer_text}"
        
        edge_cases = parsed.get("edge_cases") or "- Boundary values and error cases specified in clarifications"
        test_plan = parsed.get("test_plan") or "- Automated unit tests covering answered criteria"
        status_line = "**Status**: Complete (César's answers incorporated)"
        open_questions_section = "None (all resolved)"

    else:
        # Incomplete issue or direct CONTEXT.md contradiction -> Ask 3-4 questions and stop
        has_unanswered = True
        questions = list(glossary_contradictions)
        if not complete:
            for q in formulate_clarifying_questions(issue_data, parsed):
                if q not in questions:
                    questions.append(q)
        questions = questions[:4]
        goal = parsed.get("goal") or f"Resolve issue #{issue_num}: {title}"
        done_when = parsed.get("done_when") or "Pending César's answers to clarifying questions below"
        dont_touch = parsed.get("dont_touch") or "Pending César's answers"
        edge_cases = parsed.get("edge_cases") or "To be defined after clarifications"
        test_plan = parsed.get("test_plan") or "To be defined after clarifications"
        status_line = "**Status**: Awaiting César's response"
        open_questions_section = "\n".join(f"{i}. {q}" for i, q in enumerate(questions, start=1))

    brief_lines = [
        f"# Brief: Issue #{issue_num} — {title}",
        "",
        f"**Issue**: [#{issue_num}]({url})",
        f"**Briefer Model**: `{briefer_model}`",
        f"{status_line}",
        "",
        "## Goal",
        goal,
        "",
        "## Done when (testable)",
        done_when,
        "",
        "## Don't touch",
        dont_touch,
        "",
        "## Edge cases",
        edge_cases,
        "",
        "## Test plan",
        test_plan,
        "",
        "## Risk & Open questions",
        f"- **Risk**: {risk_tier}",
        "- **Open questions**:",
        open_questions_section,
        "",
    ]

    if glossary_notes:
        brief_lines.extend([
            "## Domain glossary note",
            *[f"- {note}" for note in glossary_notes],
            "",
        ])

    return "\n".join(brief_lines), has_unanswered, questions


def save_brief(issue_id: str | int, brief_content: str, repo_root: Optional[Path | str] = None) -> Path:
    brief_path = resolve_brief_path(issue_id, repo_root)
    brief_path.write_text(brief_content, encoding="utf-8")
    return brief_path


def read_brief(issue_id: str | int, repo_root: Optional[Path | str] = None) -> str:
    brief_path = resolve_brief_path(issue_id, repo_root)
    if not brief_path.is_file():
        raise FileNotFoundError(f"Brief file not found at {brief_path}")
    return brief_path.read_text(encoding="utf-8")


def has_unanswered_questions(brief_content: str) -> bool:
    """Check if brief indicates open, unanswered questions."""
    if "Status**: Awaiting César's response" in brief_content:
        return True
    
    # Check Open questions subsection
    match = re.search(r"## Risk & Open questions.*?- \*\*Open questions\*\*:\s*(.*?)(?=\n##|$)", brief_content, re.DOTALL)
    if match:
        oq = match.group(1).strip()
        if oq and not oq.lower().startswith("none"):
            return True
    return False


def validate_brief_for_orchestrate(issue_id: str | int, repo_root: Optional[Path | str] = None) -> str:
    """Validate that brief exists and has no open questions for $orchestrate.
    
    Returns the brief content to serve as the prompt.
    Raises FileNotFoundError or ValueError if invalid.
    """
    content = read_brief(issue_id, repo_root)
    if has_unanswered_questions(content):
        raise ValueError(
            f"Brief for issue #{issue_id} has unanswered questions. "
            f"Halting $orchestrate until César responds. Check .factory/briefs/{issue_id}.md."
        )
    return content


def log_brief_run(
    issue_id: str | int,
    tokens: Any,
    duration: Optional[float],
    has_unanswered: bool,
    runs_dir: Optional[Path] = None,
    models_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Append a brief phase record to runs.jsonl if run_log is available."""
    try:
        from scripts import run_log
    except ImportError:
        return {}

    briefer_model = get_briefer_model(models_path)
    auditor_model = get_auditor_model(models_path)
    result = "blocked" if has_unanswered else "merged"
    issue_val = int(issue_id) if str(issue_id).isdigit() else issue_id

    tokens_val = tokens
    if tokens_val is not None and str(tokens_val).isdigit():
        tokens_val = int(tokens_val)

    return run_log.record_run(
        issue=issue_val,
        pr=None,
        result=result,
        builder=briefer_model,
        auditor=auditor_model,
        pr_score=None,
        tokens=tokens_val,
        duration=duration,
        attempt_count=1,
        stage="brief",
        runs_dir=runs_dir,
    )


def fetch_issue_from_gh(issue_id: str | int) -> Dict[str, Any]:
    """Fetch issue metadata from gh CLI using governed identity."""
    cmd = [
        "gh", "issue", "view", str(issue_id),
        "--json", "number,title,body,labels,url"
    ]
    try:
        from scripts.git_identity import governed_identity, DEFAULT_GITHUB_USER
        with governed_identity(DEFAULT_GITHUB_USER):
            res = subprocess.run(cmd, capture_output=True, text=True, check=True)
            return json.loads(res.stdout)
    except Exception:
        res = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return json.loads(res.stdout)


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


def main() -> None:
    parser = argparse.ArgumentParser(description="$brief pre-prompt phase")
    parser.add_argument("--issue", required=True, help="Issue number or identifier")
    parser.add_argument("--answers", default=None, help="JSON or text answers from César to resolve open questions")
    parser.add_argument("--issue-data", default=None, help="Inline JSON string of issue data (for testing/mocking)")
    parser.add_argument("--check", action="store_true", help="Check if brief exists and has no unanswered questions")
    parser.add_argument("--json", action="store_true", help="Output JSON result")
    parser.add_argument("--repo-root", default=None, help="Target repository root path")
    args = parser.parse_args()

    raw_issue = args.issue
    parsed_id = parse_issue_identifier(raw_issue)
    if parsed_id is None:
        err_msg = (
            f"Rule 0 Violation: '$brief' requires an explicit anchored issue identifier (#<N> or <N>), "
            f"got: {raw_issue!r}. Run scripts/create_issue.py to provision an issue first."
        )
        if args.json:
            print(json.dumps({"status": "unanchored", "error": err_msg, "action": "create_issue"}))
        else:
            print(f"✗ {err_msg}", file=sys.stderr)
        sys.exit(1)

    if args.repo_root:
        repo_root = resolve_repo_root(args.repo_root)
    else:
        if str(REPO_ROOT) not in sys.path:
            sys.path.insert(0, str(REPO_ROOT))
        from scripts.factory_runner import resolve_target_repo_root
        repo_root = resolve_target_repo_root()

    issue_id = str(parsed_id)
    start_time = time.monotonic()


    if args.check:
        try:
            content = validate_brief_for_orchestrate(issue_id, repo_root=repo_root)
            if args.json:
                print(json.dumps({"status": "ready", "issue": issue_id, "brief": content}))
            else:
                print(f"✓ Brief for issue #{issue_id} is complete and ready for $orchestrate.")
            sys.exit(0)
        except Exception as exc:
            if args.json:
                print(json.dumps({"status": "blocked", "issue": issue_id, "error": str(exc)}))
            else:
                print(f"✗ Brief check failed: {exc}", file=sys.stderr)
            sys.exit(1)

    # Load issue data
    if args.issue_data:
        issue_data = json.loads(args.issue_data)
    else:
        try:
            issue_data = fetch_issue_from_gh(issue_id)
        except Exception as e:
            print(f"Error fetching issue #{issue_id} from GitHub: {e}", file=sys.stderr)
            sys.exit(1)

    brief_content, has_unanswered, questions = generate_brief(
        issue_data=issue_data,
        answers=args.answers,
        repo_root=repo_root,
    )

    brief_path = save_brief(issue_id, brief_content, repo_root=repo_root)
    duration = round(time.monotonic() - start_time, 2)
    # Estimate tokens: ~1 token per 4 chars for prompt + generated brief
    tokens_est = (len(issue_data.get("body", "")) + len(brief_content)) // 4

    try:
        log_brief_run(
            issue_id=issue_id,
            tokens=tokens_est,
            duration=duration,
            has_unanswered=has_unanswered,
            runs_dir=repo_root / ".factory" / "runs",
        )
    except Exception as e:
        sys.stderr.write(f"Warning: Could not log brief run: {e}\n")

    if args.json:
        print(json.dumps({
            "issue": issue_id,
            "brief_path": str(brief_path),
            "has_unanswered": has_unanswered,
            "questions": questions,
            "status": "blocked" if has_unanswered else "complete",
        }))
    else:
        print(f"✓ Brief written to {brief_path}")
        if has_unanswered:
            print("\n⚠️ Clarifying questions needed before building (stopping for César):")
            for i, q in enumerate(questions, start=1):
                print(f"  {i}. {q}")
            sys.exit(2)
        else:
            print(f"✓ Task card normalized. Ready for $orchestrate.")
            sys.exit(0)


if __name__ == "__main__":
    main()
