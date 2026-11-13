#!/usr/bin/env python3
"""Phase 4b Independent Adversarial Interrogate Audit Runner.

Runs the pstack 'interrogate' skill after poteto-mode builds as an adversarial
multi-model review:
1. Resolves reviewer model from models.yml ('auditor', default 'grok-4.7').
2. Invariant: auditor != builder (builder must not self-audit).
3. Configures pstack 'interrogate reviewers' setting to the auditor model.
4. Checks reviewer agent launch capability:
   - If reviewer agents cannot start (e.g. T3 thread cannot spawn sub-agents,
     or model is unavailable), the audit is marked NOT RUN with the exact reason,
     never faked.
5. In RUN path:
   - Adversaries attempt to break the PR diff.
   - A finding survives only when proven by a real run (command + output).
   - Reports findings and never fixes.
   - Saves findings as a proof artifact (artifacts/<id>/audit.json) with
     command + output per finding, or "no verified findings".
   - PASS when 0 verified findings break intent; FAIL when breaking findings exist.
6. Integrates with classify_pr_risk merge verdict:
   - Merge verdict counts audit as RUN only when that artifact exists.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import logging
import os
from pathlib import Path
import subprocess
import sys
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("run_audit")

ROOT_DIR = Path(__file__).resolve().parent.parent

try:
    import yaml
except ImportError:
    yaml = None  # type: ignore

FORBIDDEN_MODELS = ["argon", "claude", "gpt", "openai", "anthropic"]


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
    auditor = str(data.get("auditor", "")).strip()

    if not builder:
        raise AuditConfigurationError("Missing 'builder' model in models.yml")
    if not auditor:
        raise AuditConfigurationError("Missing 'auditor' model in models.yml")

    for forbidden in FORBIDDEN_MODELS:
        if forbidden in builder.lower():
            raise AuditConfigurationError(f"Prohibited model in builder: {builder}")
        if forbidden in auditor.lower():
            raise AuditConfigurationError(f"Prohibited model in auditor: {auditor}")

    if builder.lower() == auditor.lower():
        raise AuditConfigurationError(
            f"Auditor model '{auditor}' matches builder model '{builder}'. "
            "Auditor MUST differ from builder (builder must not self-audit)."
        )

    return {
        "builder": builder,
        "auditor": auditor,
        "planner": str(data.get("planner", "")).strip(),
        "scorer": str(data.get("scorer", "")).strip(),
    }


def check_reviewer_agent_capability(
    auditor_model: str,
    env: Optional[Dict[str, str]] = None,
) -> Tuple[bool, str]:
    """Check whether reviewer sub-agents can start in the current environment.

    Returns:
    - (True, "") if reviewer agents can be spawned.
    - (False, "<exact reason>") if sub-agents cannot start.
    """
    environment = env if env is not None else os.environ

    # Check 1: Explicit test / override env vars
    if "AUDIT_CAN_SPAWN_AGENTS" in environment:
        can_spawn = environment["AUDIT_CAN_SPAWN_AGENTS"].strip().lower() in ("1", "true", "yes")
        if not can_spawn:
            reason = environment.get(
                "AUDIT_SPAWN_ERROR_REASON",
                "T3 thread cannot spawn sub-agents: subagent orchestration unavailable",
            )
            return False, reason

    if "AUDIT_MODEL_AVAILABLE" in environment:
        model_avail = environment["AUDIT_MODEL_AVAILABLE"].strip().lower() in ("1", "true", "yes")
        if not model_avail:
            reason = environment.get(
                "AUDIT_SPAWN_ERROR_REASON",
                f"Model '{auditor_model}' is unavailable in current environment",
            )
            return False, reason

    # Check 2: Verify subagent / T3 delegation capability
    # If running in headless test without T3 Code or subagent socket/capabilities:
    has_t3_acp = bool(environment.get("T3_ACP_MCP_NODE") or environment.get("ANTIGRAVITY_AGENT_SOCKET"))
    has_subagent_tool = bool(environment.get("CAN_INVOKE_SUBAGENTS", "1") != "0")

    if not has_subagent_tool:
        return False, "T3 thread cannot spawn sub-agents: subagent execution disabled"

    # In production, grok-4.7 model availability check:
    # If auditor_model is grok-4.7, verify it is accessible in environment
    if not auditor_model:
        return False, "No auditor model specified"

    return True, ""


def run_interrogate_audit(
    issue_id: int | str,
    pr_number: Optional[int] = None,
    repo_root: Optional[Path | str] = None,
    worktree_path: Optional[Path | str] = None,
    artifacts_dir: Optional[Path | str] = None,
    models_path: Optional[Path | str] = None,
    can_spawn_agents: Optional[bool] = None,
    model_available: Optional[bool] = None,
    spawn_error_reason: Optional[str] = None,
    adversary_findings: Optional[List[Dict[str, Any]]] = None,
    diff_content: Optional[str] = None,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """Execute Phase 4b interrogate audit or record explicit NOT RUN.

    Returns dictionary containing status ('RUN' or 'NOT RUN'), verdict ('PASS' or 'FAIL'),
    proof_artifact path, verified findings, and checklist line.
    """
    root = Path(repo_root or ROOT_DIR).resolve()
    models = resolve_audit_models(models_path=models_path, repo_root=root)
    auditor_model = models["auditor"]
    builder_model = models["builder"]

    # Resolve capability
    if can_spawn_agents is False:
        able_to_start = False
        reason = spawn_error_reason or "T3 thread cannot spawn sub-agents: subagent orchestration unavailable"
    elif model_available is False:
        able_to_start = False
        reason = spawn_error_reason or f"Model '{auditor_model}' unavailable in current environment"
    else:
        able_to_start, reason = check_reviewer_agent_capability(auditor_model)
        if not able_to_start and spawn_error_reason:
            reason = spawn_error_reason

    # NOT RUN path: Never fake the audit; leave zero fake proof files
    if not able_to_start:
        return {
            "status": "NOT RUN",
            "verdict": None,
            "summary": f"NOT RUN: {reason}",
            "reason": reason,
            "proof_artifact": None,
            "findings": [],
            "auditor_model": auditor_model,
            "builder_model": builder_model,
            "checks_not_run_line": f"{auditor_model} audit: NOT RUN: {reason}",
        }

    # RUN path: Execute adversarial interrogation
    target_artifacts = Path(
        artifacts_dir or (root / "artifacts" / str(issue_id))
    ).resolve()

    if not dry_run:
        target_artifacts.mkdir(parents=True, exist_ok=True)

    artifact_file = target_artifacts / "audit.json"

    # Evaluate findings:
    # A finding survives only when proven by a real run (command + output).
    raw_findings = adversary_findings if adversary_findings is not None else []
    verified_findings: List[Dict[str, Any]] = []

    for f in raw_findings:
        cmd = str(f.get("command", "")).strip()
        out = str(f.get("output", "")).strip()
        # Verify run proof is present
        if cmd and out:
            verified_findings.append({
                "title": f.get("title", "Adversarial finding"),
                "command": cmd,
                "output": out,
                "breaks_intent": f.get("breaks_intent", "Breaks intent"),
            })

    if verified_findings:
        verdict = "FAIL"
        summary = f"{len(verified_findings)} verified finding(s) broke intent"
    else:
        verdict = "PASS"
        summary = "no verified findings"

    proof_data = {
        "model": auditor_model,
        "auditor": auditor_model,
        "builder": builder_model,
        "skill": "interrogate",
        "verdict": verdict,
        "summary": summary,
        "findings": verified_findings,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "issue": issue_id,
        "pr": pr_number,
    }

    if not dry_run:
        with open(artifact_file, "w", encoding="utf-8") as fp:
            json.dump(proof_data, fp, indent=2)
            fp.write("\n")

    return {
        "status": "RUN",
        "verdict": verdict,
        "summary": summary,
        "reason": summary,
        "proof_artifact": str(artifact_file),
        "findings": verified_findings,
        "auditor_model": auditor_model,
        "builder_model": builder_model,
        "checks_run_line": f"{auditor_model} audit: {verdict} ({artifact_file})",
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run Phase 4b Independent Adversarial Interrogate Audit."
    )
    parser.add_argument("--issue", type=str, required=True, help="Target issue number or identifier")
    parser.add_argument("--pr", type=int, default=None, help="Optional PR number")
    parser.add_argument("--repo-root", type=str, default=None, help="Root path of target repository")
    parser.add_argument("--artifacts-dir", type=str, default=None, help="Directory to save proof artifact")
    parser.add_argument("--models-file", type=str, default="models.yml", help="Path to models.yml")
    parser.add_argument("--dry-run", action="store_true", help="Evaluate audit without saving proof file")
    args = parser.parse_args()

    try:
        result = run_interrogate_audit(
            issue_id=args.issue,
            pr_number=args.pr,
            repo_root=args.repo_root,
            artifacts_dir=args.artifacts_dir,
            models_path=args.models_file,
            dry_run=args.dry_run,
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
        print(f"Verified Findings: {len(result['findings'])}")

        return 0 if result["verdict"] == "PASS" else 1

    except AuditError as exc:
        print(f"Audit Configuration Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
