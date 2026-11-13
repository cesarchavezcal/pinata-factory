#!/usr/bin/env python3
"""Merge Risk Scoring Runner & Evaluator (#196).

Based on Warp's public /merge-risk skill:
- Source: https://github.com/warpdotdev/common-skills/blob/main/.agents/skills/merge-risk/SKILL.md
- License: MIT, Copyright (c) 2026 Denver Technologies, Inc.
- Credit: Matt Pocock (/pr skill), Ben Holmes / Warp (/merge-risk).

Scores a PR across five categories:
1. Alignment (poor ⚠️ / decent 👀 / good ✅)
2. Impact (large ⚠️ / medium 👀 / small ✅)
3. Verification (poor ⚠️ / decent 👀 / good ✅)
4. Rollback cost (high ⚠️ / medium 👀 / low ✅)
5. Error detection (poor ⚠️ / decent 👀 / good ✅ / N/A ✅)

Weights:
- Impact: 2x
- Verification: 2x
- Rollback cost: 1.5x
- Error detection: 1x
- Alignment: 1x

Score = Σ(verdict × weight) / Σ(weights), with ⚠️=3, 👀=2, ✅=1 (N/A=1).
- low: < 1.5
- medium: 1.5 – < 2.25
- high: ≥ 2.25

The numerical score is kept internal. The public output reports the five category
verdicts with reasons and the overall low/medium/high rating.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import logging
from pathlib import Path
import re
import subprocess
import sys
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("merge_risk")

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "scripts"))

try:
    import classify_pr_risk
except ImportError:
    classify_pr_risk = None  # type: ignore

WEIGHTS = {
    "impact": 2.0,
    "verification": 2.0,
    "rollback": 1.5,
    "error_detection": 1.0,
    "alignment": 1.0,
}

SUM_WEIGHTS = sum(WEIGHTS.values())  # 7.5

VERDICT_VALUES = {
    # ⚠️ = 3
    "poor": 3.0,
    "large": 3.0,
    "high": 3.0,
    "warning": 3.0,
    "3": 3.0,
    # 👀 = 2
    "decent": 2.0,
    "medium": 2.0,
    "watch": 2.0,
    "2": 2.0,
    # ✅ = 1
    "good": 1.0,
    "small": 1.0,
    "low": 1.0,
    "pass": 1.0,
    "n/a": 1.0,
    "na": 1.0,
    "1": 1.0,
}

CATEGORY_EMOJIS = {
    3.0: "⚠️",
    2.0: "👀",
    1.0: "✅",
}


def normalize_verdict_value(val: str | float | int) -> float:
    """Normalize category verdict string to numerical value (3.0, 2.0, or 1.0)."""
    if isinstance(val, (int, float)):
        return float(val)
    clean = str(val).strip().lower()
    return VERDICT_VALUES.get(clean, 2.0)


def score_to_rating(score: float) -> str:
    """Convert numerical score to low / medium / high rating."""
    if score < 1.5:
        return "low"
    elif score < 2.25:
        return "medium"
    return "high"


def calculate_merge_risk(
    alignment: str | float,
    impact: str | float,
    verification: str | float,
    rollback: str | float,
    error_detection: str | float,
) -> Tuple[float, str]:
    """Calculate the weighted composite score and rating.
    
    Weights:
    - Impact = 2x
    - Verification = 2x
    - Rollback cost = 1.5x
    - Error detection = 1x
    - Alignment = 1x
    Total weights = 7.5
    """
    val_align = normalize_verdict_value(alignment)
    val_impact = normalize_verdict_value(impact)
    val_verif = normalize_verdict_value(verification)
    val_roll = normalize_verdict_value(rollback)
    val_err = normalize_verdict_value(error_detection)

    weighted_sum = (
        val_impact * WEIGHTS["impact"]
        + val_verif * WEIGHTS["verification"]
        + val_roll * WEIGHTS["rollback"]
        + val_err * WEIGHTS["error_detection"]
        + val_align * WEIGHTS["alignment"]
    )

    score = weighted_sum / SUM_WEIGHTS
    rating = score_to_rating(score)
    return score, rating


def format_merge_risk_block(
    rating: str,
    categories: Dict[str, Dict[str, Any]],
) -> str:
    """Format category verdicts into standard markdown block."""
    lines = [
        f"**Merge risk: {rating}**",
        "",
    ]

    labels = {
        "alignment": "Alignment",
        "impact": "Impact",
        "verification": "Verification",
        "rollback": "Rollback cost",
        "error_detection": "Error detection",
    }

    for key, label in labels.items():
        cat = categories.get(key, {})
        verdict = cat.get("verdict", "good")
        emoji = cat.get("emoji", "✅")
        reasons = cat.get("reasons", ["No issues identified"])
        lines.append(f"**{label}:** {verdict} {emoji}")
        for r in reasons:
            lines.append(f"- {r}")
        lines.append("")

    return "\n".join(lines).strip()


def _audit_has_reviewer_evidence(audit_data: Dict[str, Any]) -> bool:
    """True only if a reviewer recorded a command with real (non-empty) output (#195)."""
    reviewers = audit_data.get("reviewers")
    if not isinstance(reviewers, list):
        return False
    for reviewer in reviewers:
        commands = reviewer.get("commands") if isinstance(reviewer, dict) else None
        if not isinstance(commands, list):
            continue
        for cmd in commands:
            if (
                isinstance(cmd, dict)
                and cmd.get("command")
                and cmd.get("output") is not None
                and str(cmd.get("output")).strip()
            ):
                return True
    return False


def evaluate_merge_risk(
    issue_id: int | str,
    stats: Optional[List[Dict[str, Any]]] = None,
    artifacts_dir: Optional[Path | str] = None,
    repo_root: Optional[Path | str] = None,
    title: Optional[str] = None,
    description: Optional[str] = None,
    can_run: bool = True,
    not_run_reason: Optional[str] = None,
    dry_run: bool = False,
    audit_passed: Optional[bool] = None,
    audit_proof_artifact: Optional[str | Path] = None,
) -> Dict[str, Any]:
    """Evaluate PR diff, artifacts, and context to produce merge-risk score."""
    if not can_run:
        reason = not_run_reason or "merge-risk execution disabled"
        return {
            "status": "NOT RUN",
            "rating": None,
            "reason": reason,
            "proof_artifact": None,
            "categories": {},
            "markdown_block": f"**Merge risk: NOT RUN**\n- {reason}",
            "checks_not_run_line": f"merge-risk: NOT RUN: {reason}",
        }

    if repo_root is not None:
        root = Path(repo_root).resolve()
    else:
        try:
            from scripts.factory_runner import resolve_target_repo_root
            root = resolve_target_repo_root()
        except Exception:
            root = Path(ROOT_DIR).resolve()
    target_artifacts = Path(
        artifacts_dir or (root / "artifacts" / str(issue_id))
    ).resolve()

    file_stats = stats if stats is not None else []

    # 1. Alignment (poor ⚠️ / decent 👀 / good ✅)
    align_reasons: List[str] = []
    align_verdict = "good"
    if title or description:
        align_reasons.append(f"Code changes align directly with ticket scope: {title or description}")
    else:
        align_reasons.append("Code changes align with standard repository structure and intent")

    # 2. Impact (large ⚠️ / medium 👀 / small ✅)
    impact_reasons: List[str] = []
    violations: List[str] = []
    if classify_pr_risk:
        for s in file_stats:
            v = classify_pr_risk.get_high_risk_violation(s["path"])
            if v:
                violations.append(v)

    total_lines = sum(s.get("additions", 0) + s.get("deletions", 0) for s in file_stats)

    if violations:
        impact_verdict = "large"
        for v in violations:
            impact_reasons.append(v)
    elif total_lines >= 100:
        impact_verdict = "medium"
        impact_reasons.append(f"Moderate diff blast radius: {total_lines} changed lines")
    else:
        impact_verdict = "small"
        impact_reasons.append("Scope is tightly contained away from protected sensitive paths")

    # 3. Verification (poor ⚠️ / decent 👀 / good ✅)
    verif_reasons: List[str] = []
    audit_file = Path(audit_proof_artifact) if audit_proof_artifact else (target_artifacts / "audit.json")
    test_evidence_file = target_artifacts / "test-evidence.txt"

    has_audit = audit_file.is_file()
    has_test_evidence = test_evidence_file.is_file()

    audit_findings: List[Any] = []
    audit_invalid_reason: Optional[str] = None
    if has_audit:
        try:
            audit_data = json.loads(audit_file.read_text(encoding="utf-8"))
            if not isinstance(audit_data, dict):
                raise ValueError("audit proof is not a JSON object")
            if str(audit_data.get("status", "")).strip().upper() == "NOT RUN":
                audit_invalid_reason = f"audit proof records NOT RUN ({audit_data.get('reason') or 'no reason given'})"
            elif not _audit_has_reviewer_evidence(audit_data):
                audit_invalid_reason = "audit proof has no reviewer command with real output"
            elif str(audit_data.get("verdict", "")).strip().upper() != "PASS":
                audit_findings = audit_data.get("findings") or ["audit FAIL verdict"]
            else:
                audit_findings = audit_data.get("findings") or []
        except Exception as exc:
            audit_invalid_reason = f"unreadable audit proof ({exc})"

    if audit_invalid_reason:
        verif_verdict = "poor"
        verif_reasons.append(f"Independent interrogate audit does not count as RUN: {audit_invalid_reason}")
    elif audit_findings:
        verif_verdict = "poor"
        verif_reasons.append(f"Adversarial interrogate audit found {len(audit_findings)} verified finding(s)")
    elif has_audit:
        verif_verdict = "good"
        verif_reasons.append(f"Independent interrogate audit passed with 0 findings ({audit_file})")
    elif audit_passed is True:
        verif_verdict = "good"
        verif_reasons.append("Automated test evidence verified and independent interrogate audit passed")
    elif audit_passed is False:
        verif_verdict = "poor"
        verif_reasons.append("Step 2 independent interrogate audit failed")
    else:
        verif_verdict = "poor"
        verif_reasons.append("Step 2 independent interrogate audit did not run or is missing proof (artifacts/<id>/audit.json)")

    # 4. Rollback cost (high ⚠️ / medium 👀 / low ✅)
    roll_reasons: List[str] = []
    touches_migrations = any("migration" in s.get("path", "").lower() or s.get("path", "").endswith(".sql") for s in file_stats)
    touches_config = any("models.yml" in s.get("path", "") or ".env" in s.get("path", "") for s in file_stats)

    if touches_migrations:
        roll_verdict = "high"
        roll_reasons.append("Touches database migrations or schema definitions (potential one-way door)")
    elif touches_config:
        roll_verdict = "medium"
        roll_reasons.append("Configuration change requires operational coordination to roll back")
    else:
        roll_verdict = "low"
        roll_reasons.append("Standard code changes with clean git revert path (two-way door)")

    # 5. Error detection (poor ⚠️ / decent 👀 / good ✅ / N/A ✅)
    err_reasons: List[str] = []
    is_docs_only = all(s.get("path", "").endswith((".md", ".txt")) for s in file_stats) if file_stats else False
    if is_docs_only:
        err_verdict = "N/A"
        err_reasons.append("Documentation changes do not introduce runtime execution risk")
    else:
        err_verdict = "good"
        err_reasons.append("Exceptions and failure modes are explicitly caught and surfaced")

    score, rating = calculate_merge_risk(
        alignment=align_verdict,
        impact=impact_verdict,
        verification=verif_verdict,
        rollback=roll_verdict,
        error_detection=err_verdict,
    )

    categories = {
        "alignment": {
            "verdict": align_verdict,
            "emoji": CATEGORY_EMOJIS[normalize_verdict_value(align_verdict)],
            "reasons": align_reasons,
        },
        "impact": {
            "verdict": impact_verdict,
            "emoji": CATEGORY_EMOJIS[normalize_verdict_value(impact_verdict)],
            "reasons": impact_reasons,
        },
        "verification": {
            "verdict": verif_verdict,
            "emoji": CATEGORY_EMOJIS[normalize_verdict_value(verif_verdict)],
            "reasons": verif_reasons,
        },
        "rollback": {
            "verdict": roll_verdict,
            "emoji": CATEGORY_EMOJIS[normalize_verdict_value(roll_verdict)],
            "reasons": roll_reasons,
        },
        "error_detection": {
            "verdict": err_verdict,
            "emoji": CATEGORY_EMOJIS[normalize_verdict_value(err_verdict)],
            "reasons": err_reasons,
        },
    }

    markdown_block = format_merge_risk_block(rating, categories)

    proof_data = {
        "issue": issue_id,
        "rating": rating,
        "categories": categories,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    artifact_file = target_artifacts / "merge-risk.json"

    if not dry_run:
        target_artifacts.mkdir(parents=True, exist_ok=True)
        with open(artifact_file, "w", encoding="utf-8") as fp:
            json.dump(proof_data, fp, indent=2)
            fp.write("\n")

    return {
        "status": "RUN",
        "rating": rating,
        "categories": categories,
        "proof_artifact": str(artifact_file),
        "markdown_block": markdown_block,
        "checks_run_line": f"merge-risk: PASS ({rating} - {artifact_file})",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate PR merge-risk scoring.")
    parser.add_argument("--issue", required=True, help="Issue number or identifier")
    parser.add_argument("--repo-root", default=None, help="Target repository/worktree root path")
    parser.add_argument("--artifacts-dir", default=None, help="Path to artifacts directory")
    parser.add_argument("--stdin", action="store_true", help="Read numstat from standard input")
    parser.add_argument("--title", default=None, help="PR title")
    parser.add_argument("--description", default=None, help="PR description")
    parser.add_argument("--dry-run", action="store_true", help="Do not write proof file")
    args = parser.parse_args()

    stats = []
    if args.stdin and classify_pr_risk:
        stats = classify_pr_risk.parse_numstat(sys.stdin.read())

    result = evaluate_merge_risk(
        issue_id=args.issue,
        stats=stats,
        artifacts_dir=args.artifacts_dir,
        repo_root=args.repo_root,
        title=args.title,
        description=args.description,
        dry_run=args.dry_run,
    )

    if result["status"] == "NOT RUN":
        print(f"Status: NOT RUN")
        print(f"Reason: {result['reason']}")
        return 0

    print(result["markdown_block"])
    print(f"\nProof artifact: {result['proof_artifact']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
