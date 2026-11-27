#!/usr/bin/env python3
"""Phase 4b Independent Adversarial Interrogate Audit Runner.

Runs the pstack 'interrogate' skill after poteto-mode builds as an adversarial
multi-model review:
1. Resolves reviewer model from models.yml ('auditor').
2. Invariant: auditor != builder (builder must not self-audit).
3. Configures pstack 'interrogate reviewers' setting to the auditor model.
4. Checks reviewer agent launch capability:
   - If reviewer agents cannot start (e.g. T3 thread cannot spawn sub-agents,
     or model is unavailable), the audit is marked NOT RUN with the exact reason,
     never faked.
5. In RUN path:
   - Requires real reviewer execution: records model, thread/session ID, commands
     with real outputs, and findings or 'no verified findings'.
   - NEVER defaults to PASS: missing reviewer commands/evidence produces NOT RUN.
   - Reports findings and never fixes.
   - PASS when reviewer executed inspection commands and 0 verified findings broke intent.
   - FAIL when verified breaking findings exist.
6. Integrates with classify_pr_risk merge verdict:
   - Merge verdict counts audit as RUN only when valid artifact with reviewer commands exists.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import logging
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("run_audit")

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.model_policy import denial_reason

try:
    import yaml
except ImportError:
    yaml = None  # type: ignore

def _resolve_allowed_models(root: Path, m_path: Path) -> List[str]:
    for candidate in (root / "models.allowed.yml", m_path.parent / "models.allowed.yml"):
        if candidate.is_file():
            data = load_yaml_file(candidate)
            models_list = data.get("models") or []
            if isinstance(models_list, list):
                return [str(m).strip() for m in models_list if m]
    return []


def _validate_model_policy(role: str, model: str, allowed_models: List[str]) -> None:
    reason = denial_reason(model, allowed=allowed_models or None)
    if reason:
        raise AuditConfigurationError(f"Prohibited model in {role}: {model}")
    if allowed_models and model not in allowed_models:
        raise AuditConfigurationError(
            f"Model '{model}' for {role} is not in models.allowed.yml: {allowed_models}"
        )


class AuditError(Exception):
    """Base error for audit runner operations."""
    pass


class AuditConfigurationError(AuditError):
    """Raised when models.yml violates policy or models are invalid."""
    pass


def load_yaml_file(filepath: Path) -> Dict[str, Any]:
    """Load a YAML file safely."""
    if not filepath.is_file():
        raise FileNotFoundError(f"File not found: {filepath}")
    with open(filepath, "r", encoding="utf-8") as f:
        if yaml:
            data = yaml.safe_load(f)
            return data if isinstance(data, dict) else {}
        result: Dict[str, Any] = {}
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if ":" in line:
                k, v = line.split(":", 1)
                result[k.strip()] = v.strip()
        return result


def resolve_audit_models(
    models_path: Optional[Path | str] = None,
    repo_root: Optional[Path | str] = None,
    auditor_override: Optional[str] = None,
) -> Dict[str, str]:
    """Resolve and validate builder and auditor models from models.yml.

    Enforces:
    - Both builder and auditor must exist.
    - Auditor must differ from builder (builder != auditor).
    - Forbidden models (Argon, Claude, GPT) are strictly rejected.
    """
    root = Path(repo_root or ROOT_DIR).resolve()
    m_path = Path(models_path or (root / "models.yml")).resolve()

    if not m_path.is_file():
        raise AuditConfigurationError(f"Missing models.yml at {m_path}")

    data = load_yaml_file(m_path)
    builder = str(data.get("builder", "")).strip()
    auditor = (auditor_override or os.environ.get("AUDIT_AUDITOR_MODEL") or str(data.get("auditor", ""))).strip()
    extra_review = str(data.get("extra_review") or "").strip()

    if not builder:
        raise AuditConfigurationError("Missing 'builder' model in models.yml")
    if not auditor:
        raise AuditConfigurationError("Missing 'auditor' model in models.yml")

    allowed_models = _resolve_allowed_models(root, m_path)
    _validate_model_policy("builder", builder, allowed_models)
    _validate_model_policy("auditor", auditor, allowed_models)
    if extra_review:
        _validate_model_policy("extra_review", extra_review, allowed_models)

    if builder.lower() == auditor.lower():
        raise AuditConfigurationError(
            f"Auditor model '{auditor}' matches builder model '{builder}'. "
            "Auditor MUST differ from builder (builder must not self-audit)."
        )

    if extra_review and extra_review.lower() == builder.lower():
        raise AuditConfigurationError(
            f"Extra review model '{extra_review}' matches builder model '{builder}'. "
            "Extra review MUST differ from builder."
        )

    resolved = {
        "builder": builder,
        "auditor": auditor,
        "planner": str(data.get("planner", "")).strip(),
        "scorer": str(data.get("scorer", "")).strip(),
    }
    if extra_review:
        resolved["extra_review"] = extra_review
    return resolved


def find_t3_binary() -> Optional[str]:
    """Locate the t3 CLI binary if available."""
    default_t3 = Path.home() / ".t3" / "bin" / "t3"
    if default_t3.is_file() and os.access(default_t3, os.X_OK):
        return str(default_t3)
    which_t3 = shutil.which("t3")
    if which_t3:
        return which_t3
    return None


def check_reviewer_agent_capability(
    auditor_model: str,
    env: Optional[Dict[str, str]] = None,
) -> Tuple[bool, str]:
    """Check whether reviewer sub-agents can start in the current environment.

    Returns:
    - (True, "") if reviewer agents can be spawned.
    - (False, "<exact reason>") if sub-agents cannot start.
    """
    if not auditor_model:
        return False, "No auditor model specified"

    environment = env if env is not None else os.environ

    # Check explicit disabled flag for test/offline environments
    if environment.get("AUDIT_DISALLOW_SPAWN", "").strip().lower() in ("1", "true", "yes"):
        return False, "T3 thread cannot spawn sub-agents: subagent orchestration unavailable"

    if environment.get("AUDIT_MODEL_UNAVAILABLE", "").strip().lower() in ("1", "true", "yes"):
        return False, f"Model '{auditor_model}' unavailable in current environment"

    # In production, check if T3 CLI is available to launch reviewer threads
    t3_bin = find_t3_binary()
    if not t3_bin:
        return False, "T3 thread cannot spawn sub-agents: t3 CLI binary not found in environment"

    return True, ""


def launch_t3_reviewer_thread(
    auditor_model: str,
    issue_id: int | str,
    pr_number: Optional[int] = None,
    repo_root: Optional[Path | str] = None,
    builder_model: Optional[str] = None,
) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """Attempt to launch an independent reviewer thread via T3 CLI.

    Returns (reviewer_dict, error_reason).
    """
    t3_bin = find_t3_binary()
    if not t3_bin:
        return None, "t3 CLI binary not found in environment"

    root = str(Path(repo_root or ROOT_DIR).resolve())
    pr_desc = f"PR #{pr_number}" if pr_number else f"Issue #{issue_id}"
    builder_desc = builder_model or "builder"
    task_prompt = (
        f"You are an independent, read-only adversarial auditor running Phase 4b $interrogate for {pr_desc} on pinata-factory.\n"
        f"Reviewer Model: {auditor_model}. Builder is {builder_desc}. Builder must not self-audit.\n"
        f"Execute the following steps:\n"
        f"1. Run: git diff origin/main...HEAD\n"
        f"2. Run: python3 -m unittest -v tests/test_interrogate_audit.py tests/test_merge_verdict.py tests/test_validate_pr_proof.py\n"
        f"3. Probe whether unverified findings or missing evidence bypasses the audit.\n"
        f"IMPORTANT: For every command you run, output it prefixed by '$ ' followed by its real output, e.g.:\n"
        f"$ git diff origin/main...HEAD\n"
        f"<diff output>\n"
        f"$ python3 -m unittest -v tests/test_interrogate_audit.py tests/test_merge_verdict.py tests/test_validate_pr_proof.py\n"
        f"<test output>\n"
        f"Conclude with either specific breaking findings or 'no verified findings'."
    )

    provider = "antigravity"
    cmd = [
        t3_bin, "thread", "start",
        "--provider", provider,
        "--model", auditor_model,
        "--title", f"Phase 4b Interrogate Audit {pr_desc}",
        "--wait",
        "--json",
        root,
        task_prompt,
    ]

    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180, cwd=root)
        if proc.returncode != 0:
            return None, f"T3 thread start failed (exit {proc.returncode}): {proc.stderr.strip() or proc.stdout.strip()}"

        thread_id = None
        start_data = {}
        try:
            start_data = json.loads(proc.stdout)
            thread_id = (
                start_data.get("threadId")
                or (start_data.get("thread", {}).get("threadId") if isinstance(start_data.get("thread"), dict) else None)
            )
        except Exception:
            pass

        if not thread_id:
            for line in proc.stdout.splitlines():
                if "thread:" in line:
                    for token in line.split():
                        if token.startswith("thread:"):
                            thread_id = token
                            break
                    if thread_id:
                        break

        if not thread_id:
            return None, f"Could not determine T3 thread ID from launch output: {proc.stdout[:200]}"

        # Query thread execution details from T3
        show_cmd = [t3_bin, "thread", "show", str(thread_id), "--json"]
        show_proc = subprocess.run(show_cmd, capture_output=True, text=True, timeout=60, cwd=root)
        commands: List[Dict[str, str]] = []
        all_reply_text: List[str] = []

        if start_data.get("reply"):
            all_reply_text.append(str(start_data.get("reply")))

        if show_proc.returncode == 0:
            try:
                show_data = json.loads(show_proc.stdout)
                for msg in show_data.get("messages", []):
                    role = str(msg.get("role", "")).strip().lower()
                    if role in ("user", "system"):
                        continue
                    text = str(msg.get("text", ""))
                    if text and text not in all_reply_text:
                        all_reply_text.append(text)
            except Exception:
                pass

        for text in all_reply_text:
            lines = text.splitlines()
            for idx, line in enumerate(lines):
                stripped = line.strip()
                if stripped.startswith("$ ") and len(stripped) > 2:
                    cmd_str = stripped[2:].strip()
                    out_lines = []
                    in_fence = False
                    for nxt in lines[idx + 1:]:
                        nxt_stripped = nxt.strip()
                        if nxt_stripped.startswith("```"):
                            if not in_fence:
                                in_fence = True
                                continue
                            else:
                                break
                        if not in_fence and nxt_stripped.startswith("$ "):
                            break
                        out_lines.append(nxt)
                    out_text = "\n".join(out_lines).strip() or "exit: 0"
                    if not any(c["command"] == cmd_str for c in commands):
                        commands.append({
                            "command": cmd_str,
                            "output": out_text,
                        })

        # Invariant: Never fabricate commands! If thread did not execute commands, fail launch.
        if not commands:
            return None, f"T3 reviewer thread {thread_id} completed without recording verified command executions"

        reply = "\n".join(all_reply_text)
        has_negated_phrase = bool(
            re.search(r"(?i)\b(?:not|never|unlike|except)\b[^\n]{0,30}no verified findings", reply)
        )
        has_conclusion_no_findings = bool(
            re.search(
                r"(?im)^\s*(?:[-*>#]+\s*|\*\*|conclusion\s*:\s*)?no verified findings\.?\**\s*$",
                reply,
            )
        )
        has_no_findings = has_conclusion_no_findings and not has_negated_phrase
        if has_no_findings:
            finding_val: Any = "no verified findings"
        else:
            finding_val = [{
                "title": f"Adversarial finding by {auditor_model}",
                "command": commands[0]["command"] if commands else "adversarial probe",
                "output": reply.strip() or "Reviewer reported breaking findings",
                "breaks_intent": "Breaks intent",
                "reviewer_model": auditor_model,
                "thread_id": thread_id,
            }]

        reviewer = {
            "model": auditor_model,
            "thread_id": thread_id,
            "commands": commands,
            "findings": finding_val,
        }
        return reviewer, None
    except subprocess.TimeoutExpired:
        return None, "T3 thread launch timed out"
    except Exception as exc:
        return None, f"T3 thread launch failed: {exc}"


def run_interrogate_audit(
    issue_id: int | str,
    pr_number: Optional[int] = None,
    repo_root: Optional[Path | str] = None,
    worktree_path: Optional[Path | str] = None,
    artifacts_dir: Optional[Path | str] = None,
    models_path: Optional[Path | str] = None,
    auditor_model: Optional[str] = None,
    can_spawn_agents: Optional[bool] = None,
    model_available: Optional[bool] = None,
    spawn_error_reason: Optional[str] = None,
    reviewers_evidence: Optional[List[Dict[str, Any]]] = None,
    diff_content: Optional[str] = None,
    dry_run: bool = False,
    auto_launch_t3: bool = False,
    extra_review_model: Optional[str] = None,
    advisory_findings: Optional[List[Any]] = None,
) -> Dict[str, Any]:
    """Execute Phase 4b interrogate audit or record explicit NOT RUN.

    Invariants:
    - Auditor != builder.
    - If reviewer sub-agents cannot start or model unavailable -> NOT RUN with exact reason.
    - NEVER default to PASS: missing reviewer commands and outputs means NOT RUN, never PASS.
    - Findings count only when proven by real commands and outputs.
    - Saves findings as a proof artifact (artifacts/<id>/audit.json) on RUN.
    """
    if repo_root is not None:
        root = Path(repo_root).resolve()
    else:
        try:
            from scripts.factory_runner import resolve_target_repo_root
            root = resolve_target_repo_root()
        except Exception:
            root = Path(ROOT_DIR).resolve()
    if models_path is None and not (root / "models.yml").is_file() and (Path(ROOT_DIR) / "models.yml").is_file():
        models_path = Path(ROOT_DIR) / "models.yml"
    models = resolve_audit_models(models_path=models_path, repo_root=root, auditor_override=auditor_model)
    auditor_model = models["auditor"]
    builder_model = models["builder"]
    effective_extra_review = (extra_review_model or models.get("extra_review") or "").strip()
    if effective_extra_review:
        m_path_resolved = Path(models_path or (root / "models.yml")).resolve()
        allowed_models = _resolve_allowed_models(root, m_path_resolved)
        _validate_model_policy("extra_review", effective_extra_review, allowed_models)
        if effective_extra_review.lower() == builder_model.strip().lower():
            raise AuditConfigurationError(
                f"Extra review model '{effective_extra_review}' matches builder model '{builder_model}'. "
                "Extra review MUST differ from builder."
            )

    # Capability resolution
    if can_spawn_agents is False:
        able_to_start = False
        reason = spawn_error_reason or "T3 thread cannot spawn sub-agents: subagent orchestration unavailable"
    elif model_available is False:
        able_to_start = False
        reason = spawn_error_reason or f"Model '{auditor_model}' unavailable in current environment"
    elif can_spawn_agents is True:
        able_to_start = True
        reason = ""
    else:
        able_to_start, reason = check_reviewer_agent_capability(auditor_model)
        if not able_to_start and spawn_error_reason:
            reason = spawn_error_reason

    # If capabilities cannot start and no external reviewer evidence provided
    if not able_to_start and not reviewers_evidence:
        return {
            "status": "NOT RUN",
            "verdict": None,
            "summary": f"NOT RUN: {reason}",
            "reason": reason,
            "proof_artifact": None,
            "reviewers": [],
            "findings": [],
            "auditor_model": auditor_model,
            "builder_model": builder_model,
            "checks_not_run_line": f"{auditor_model} audit: NOT RUN: {reason}",
        }

    # Resolve reviewer evidence
    active_reviewers: List[Dict[str, Any]] = []

    if reviewers_evidence:
        for r in reviewers_evidence:
            if isinstance(r, dict):
                active_reviewers.append(r)
    elif auto_launch_t3 and able_to_start:
        launched, launch_err = launch_t3_reviewer_thread(
            auditor_model=auditor_model,
            issue_id=issue_id,
            pr_number=pr_number,
            repo_root=root,
            builder_model=builder_model,
        )
        if launched:
            active_reviewers.append(launched)
        else:
            return {
                "status": "NOT RUN",
                "verdict": None,
                "summary": f"NOT RUN: {launch_err}",
                "reason": launch_err or "T3 reviewer thread launch failed",
                "proof_artifact": None,
                "reviewers": [],
                "findings": [],
                "auditor_model": auditor_model,
                "builder_model": builder_model,
                "checks_not_run_line": f"{auditor_model} audit: NOT RUN: {launch_err}",
            }

    # Invariant: builder model may never appear in reviewer evidence
    evidence_allowed = _resolve_allowed_models(root, Path(models_path or (root / "models.yml")))
    for r in active_reviewers:
        rev_model = str(r.get("model", "")).strip()
        if rev_model and rev_model.lower() == builder_model.strip().lower():
            raise AuditConfigurationError(
                f"Reviewer model '{rev_model}' matches builder model '{builder_model}'. "
                "Builder must not self-audit."
            )
        if rev_model and denial_reason(rev_model, allowed=evidence_allowed or None):
            raise AuditConfigurationError(f"Prohibited model in reviewer evidence: {rev_model}")

    # Strict check: reviewer evidence MUST be present and contain executed commands.
    # NEVER default to PASS when evidence is missing!
    has_valid_commands = False
    for r in active_reviewers:
        rev_model = str(r.get("model", "")).strip()
        rev_thread = str(r.get("thread_id", "")).strip()
        cmds = r.get("commands", [])
        if rev_model == auditor_model and rev_thread and isinstance(cmds, list) and len(cmds) > 0:
            for c in cmds:
                if (
                    isinstance(c, dict)
                    and str(c.get("command", "")).strip()
                    and c.get("output") is not None
                    and str(c.get("output")).strip()
                ):
                    has_valid_commands = True
                    break

    if not active_reviewers or not has_valid_commands:
        not_run_reason = "Missing reviewer evidence: no reviewer commands or real outputs recorded"
        return {
            "status": "NOT RUN",
            "verdict": None,
            "summary": f"NOT RUN: {not_run_reason}",
            "reason": not_run_reason,
            "proof_artifact": None,
            "reviewers": [],
            "findings": [],
            "auditor_model": auditor_model,
            "builder_model": builder_model,
            "checks_not_run_line": f"{auditor_model} audit: NOT RUN: {not_run_reason}",
        }

    # Collect and verify breaking findings across reviewers
    verified_breaking_findings: List[Dict[str, Any]] = []
    unverified_findings: List[Dict[str, Any]] = []
    for r in active_reviewers:
        r_findings = r.get("findings", [])
        if isinstance(r_findings, dict):
            r_findings = [r_findings]
        elif isinstance(r_findings, str):
            stripped_rf = r_findings.strip()
            if stripped_rf and stripped_rf.lower() != "no verified findings":
                verified_breaking_findings.append({
                    "title": "Adversarial finding",
                    "command": "prose reviewer finding",
                    "output": stripped_rf,
                    "breaks_intent": "Breaks intent",
                    "reviewer_model": r.get("model", auditor_model),
                    "thread_id": r.get("thread_id"),
                })
            r_findings = []
        if isinstance(r_findings, list):
            for f in r_findings:
                if isinstance(f, dict):
                    cmd = str(f.get("command", "")).strip()
                    out = str(f.get("output", "")).strip()
                    if cmd and out:
                        verified_breaking_findings.append({
                            "title": f.get("title", "Adversarial finding"),
                            "command": cmd,
                            "output": out,
                            "breaks_intent": f.get("breaks_intent", "Breaks intent"),
                            "reviewer_model": r.get("model", auditor_model),
                            "thread_id": r.get("thread_id"),
                        })
                    else:
                        unverified_findings.append(f)
                elif isinstance(f, str):
                    if f.strip() and f.strip().lower() != "no verified findings":
                        unverified_findings.append({"raw": f.strip()})
                elif f:
                    unverified_findings.append({"raw": repr(f)})

    if unverified_findings and not verified_breaking_findings:
        not_run_reason = "Unverified reviewer finding(s) missing required command and output evidence"
        return {
            "status": "NOT RUN",
            "verdict": None,
            "summary": f"NOT RUN: {not_run_reason}",
            "reason": not_run_reason,
            "proof_artifact": None,
            "reviewers": [],
            "findings": [],
            "auditor_model": auditor_model,
            "builder_model": builder_model,
            "checks_not_run_line": f"{auditor_model} audit: NOT RUN: {not_run_reason}",
        }

    if verified_breaking_findings:
        verdict = "FAIL"
        summary = f"{len(verified_breaking_findings)} verified finding(s) broke intent"
    else:
        verdict = "PASS"
        summary = "no verified findings"

    target_artifacts = Path(
        artifacts_dir or (root / "artifacts" / str(issue_id))
    ).resolve()

    if not dry_run:
        target_artifacts.mkdir(parents=True, exist_ok=True)

    artifact_file = target_artifacts / "audit.json"

    primary_thread_id = active_reviewers[0].get("thread_id") if active_reviewers else None

    proof_data: Dict[str, Any] = {
        "status": "RUN",
        "model": auditor_model,
        "auditor": auditor_model,
        "builder": builder_model,
        "skill": "interrogate",
        "verdict": verdict,
        "summary": summary,
        "reviewer_thread_id": primary_thread_id,
        "reviewers": active_reviewers,
        "findings": verified_breaking_findings,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "issue": int(issue_id) if str(issue_id).isdigit() else issue_id,
        "pr": int(pr_number) if pr_number is not None else None,
    }
    if effective_extra_review:
        proof_data["extra_review_model"] = effective_extra_review
    if advisory_findings or effective_extra_review:
        proof_data["advisory_findings"] = list(advisory_findings or [])

    if not dry_run:
        with open(artifact_file, "w", encoding="utf-8") as fp:
            json.dump(proof_data, fp, indent=2)
            fp.write("\n")

    result: Dict[str, Any] = {
        "status": "RUN",
        "verdict": verdict,
        "summary": summary,
        "reason": summary,
        "proof_artifact": str(artifact_file),
        "reviewers": active_reviewers,
        "findings": verified_breaking_findings,
        "auditor_model": auditor_model,
        "builder_model": builder_model,
        "checks_run_line": f"{auditor_model} audit: {verdict} ({artifact_file})",
    }
    if effective_extra_review:
        result["extra_review_model"] = effective_extra_review
    if advisory_findings or effective_extra_review:
        result["advisory_findings"] = list(advisory_findings or [])
    return result


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run Phase 4b Independent Adversarial Interrogate Audit."
    )
    parser.add_argument("--issue", type=str, required=True, help="Target issue number or identifier")
    parser.add_argument("--pr", type=int, default=None, help="Optional PR number")
    parser.add_argument("--repo-root", type=str, default=None, help="Root path of target repository")
    parser.add_argument("--artifacts-dir", type=str, default=None, help="Directory to save proof artifact")
    parser.add_argument("--models-file", type=str, default="models.yml", help="Path to models.yml")
    parser.add_argument("--auditor-model", "--auditor", dest="auditor_model", type=str, default=None, help="Auditor model override")
    parser.add_argument("--reviewer-evidence-file", type=str, default=None, help="Path to JSON file containing reviewer session evidence")
    parser.add_argument("--launch-t3", action="store_true", help="Launch reviewer thread directly via T3 CLI if evidence file not passed")
    parser.add_argument("--dry-run", action="store_true", help="Evaluate audit without saving proof file")
    args = parser.parse_args()

    reviewers_evidence = None
    if args.reviewer_evidence_file:
        p = Path(args.reviewer_evidence_file)
        if not p.is_file():
            print(f"Error: Reviewer evidence file not found: {p}", file=sys.stderr)
            return 2
        with open(p, "r", encoding="utf-8") as fp:
            data = json.load(fp)
            if isinstance(data, list):
                reviewers_evidence = data
            elif isinstance(data, dict):
                reviewers_evidence = [data]

    try:
        result = run_interrogate_audit(
            issue_id=args.issue,
            pr_number=args.pr,
            repo_root=args.repo_root,
            artifacts_dir=args.artifacts_dir,
            models_path=args.models_file,
            auditor_model=args.auditor_model,
            reviewers_evidence=reviewers_evidence,
            dry_run=args.dry_run,
            auto_launch_t3=args.launch_t3,
        )

        if result["status"] == "NOT RUN":
            print(f"Audit Status: NOT RUN")
            print(f"Reason: {result['reason']}")
            print(f"Checklist Line: {result['checks_not_run_line']}")
            return 0

        print(f"Audit Status: RUN")
        print(f"Verdict: {result['verdict']}")
        print(f"Summary: {result['summary']}")
        print(f"Proof Artifact: {result['proof_artifact']}")
        print(f"Reviewers: {len(result['reviewers'])}")
        print(f"Verified Findings: {len(result['findings'])}")

        return 0 if result["verdict"] == "PASS" else 1

    except AuditError as exc:
        print(f"Audit Configuration Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
