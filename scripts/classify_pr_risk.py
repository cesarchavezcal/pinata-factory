#!/usr/bin/env python3
"""Classify pull request diffs into the three-tier risk model:
'low-risk', 'normal', or 'high-risk'.

Risk Classification Model (#28 / #56):
1. Low-Risk ('low-risk'):
   - Docs only (e.g. *.md, docs/*, *.txt) with zero high-risk paths.
   - Tests only (e.g. tests/*) with zero high-risk paths.
   - Small code fix under 50 changed lines (additions + deletions < 50) with zero high-risk paths.
   - Auto-merge eligible upon green CI and passed independent verification/audit.

2. Normal Risk ('normal'):
   - Standard code changes (additions + deletions >= 50 lines) with zero high-risk paths.
   - Routes to the reviewer agent ('review-pr').
   - Auto-merge eligible upon green CI AND formal reviewer approval.

3. High-Risk ('high-risk' / 'needs-approval'):
   - Touching any protected or high-risk path/change type:
     * Auth / secrets (.env*, auth/*, secrets/*, token/credential management)
     * CI / workflows (.github/workflows/*)
     * Branch rules / rulesets (.github/rulesets/*, ruleset configs)
     * Dependencies or package manifests (package.json, requirements.txt, pyproject.toml, go.mod, Cargo.toml, etc.)
     * Model configs (models.yml, models.allowed.yml)
     * Database migrations / deletions (migrations/*, *.sql)
     * Deployment configurations (deploy/*, Dockerfile, docker-compose.*)
     * Factory core config (.factory/*)
     * Skill self-evolution & control plane (.agents/skills/*, AGENTS.md per ADR 0001)
   - NEVER auto-merges autonomously; halts and requests explicit human review from César.
"""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
from typing import Any, Dict, List, Optional

try:
    import merge_risk
except ImportError:
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import merge_risk
    except ImportError:
        merge_risk = None


DOC_EXTENSIONS = {".md", ".txt", ".rst", ".adoc"}
TEST_PATTERNS = [
    r"^tests/",
    r".*_test\.py$",
    r".*test_.*\.py$",
    r".*\.test\.[jt]sx?$",
    r".*\.spec\.[jt]sx?$",
]

HIGH_RISK_EXACT_FILES = {
    # Models & model routing
    "models.yml",
    "models.allowed.yml",
    "models.templates.yml",
    "AGENTS.md",
    # Package manifests and lockfiles
    "package.json",
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "requirements.txt",
    "pyproject.toml",
    "setup.py",
    "Pipfile",
    "Pipfile.lock",
    "go.mod",
    "go.sum",
    "Cargo.toml",
    "Cargo.lock",
    # Environment & secrets
    ".env",
    ".env.local",
    ".env.production",
    ".env.development",
    ".env.staging",
    ".env.test",
    # Deployment & containerization
    "Dockerfile",
    "docker-compose.yml",
    "docker-compose.yaml",
}

HIGH_RISK_PREFIXES = (
    ".github/workflows/",
    ".github/rulesets/",
    ".factory/",
    ".agents/skills/",
    ".agents/agents/",
    ".agents/rules/",
    "scripts/",
    "migrations/",
    "migration/",
    "auth/",
    "secrets/",
    "deploy/",
)

PROTECTED_EXACT_FILES = HIGH_RISK_EXACT_FILES
PROTECTED_PREFIXES = HIGH_RISK_PREFIXES


def get_high_risk_violation(path_str: str) -> Optional[str]:
    norm = path_str.replace(chr(92), '/').strip()
    basename = Path(norm).name

    # 1. Exact match checks
    if norm in HIGH_RISK_EXACT_FILES or basename in HIGH_RISK_EXACT_FILES:
        if norm.startswith('.github/workflows/') or 'workflow' in norm:
            return f'Touches protected workflow path: {norm}'
        if norm.startswith('models') or 'model' in norm:
            return f'Touches protected model configuration: {norm}'
        if norm == 'AGENTS.md' or norm.startswith('.agents/skills/'):
            return f'Touches protected skill evolution / control plane path: {norm} (ADR 0001)'
        if norm.startswith('.env') or 'env' in basename:
            return f'Touches protected auth/secrets configuration: {norm}'
        if 'docker' in norm.lower() or 'deploy' in norm.lower():
            return f'Touches protected deployment configuration: {norm}'
        return f'Touches protected dependency or config file: {norm}'

    # 2. Prefix checks
    for prefix in HIGH_RISK_PREFIXES:
        if norm.startswith(prefix):
            if prefix.startswith('.github/workflows'):
                return f'Touches protected workflow path: {norm}'
            if prefix.startswith('.github/rulesets'):
                return f'Touches protected branch ruleset configuration: {norm}'
            if prefix.startswith('.agents/skills'):
                return f'Touches protected skill evolution path: {norm} (ADR 0001)'
            if prefix.startswith('.agents/agents'):
                return f'Touches protected agent control plane path: {norm} (ADR 0001)'
            if prefix.startswith('.agents/rules'):
                return f'Touches protected rules control plane path: {norm} (ADR 0001)'
            if prefix.startswith('.factory'):
                return f'Touches protected factory config path: {norm}'
            if prefix.startswith('scripts'):
                return f'Touches protected script automation path: {norm}'
            if prefix.startswith('migrations') or prefix.startswith('migration'):
                return f'Touches protected database migrations path: {norm}'
            if prefix.startswith('auth') or prefix.startswith('secrets'):
                return f'Touches protected auth/secrets path: {norm}'
            if prefix.startswith('deploy'):
                return f'Touches protected deployment configuration: {norm}'
            return f'Touches protected high-risk path: {norm}'

    # 3. Pattern checks for non-test files
    is_test = False
    for pat in TEST_PATTERNS:
        if re.search(pat, norm):
            is_test = True
            break

    # Branch rulesets anywhere
    if '.github/rulesets' in norm or re.search(r'(^|/)rulesets?/', norm):
        return f'Touches protected branch ruleset configuration: {norm}'

    # Database migrations (.sql files or migration directories)
    if not is_test and (re.search(r'(^|/)migrations?/', norm) or norm.endswith('.sql')):
        return f'Touches protected database migration: {norm}'

    # Auth and secrets paths
    if not is_test and (re.search(r'(^|/)(auth|secrets)/', norm) or re.search(r'(^|/)\.env(\..+)?$', norm)):
        return f'Touches protected auth/secrets path: {norm}'

    # Deploy scripts and configurations
    if not is_test and (
        re.search(r'(^|/)deploy/', norm)
        or re.search(r'.*deploy.*\.sh$', norm)
        or re.search(r'(^|/)Dockerfile', norm)
    ):
        return f'Touches protected deployment configuration: {norm}'

    return None


get_protected_path_violation = get_high_risk_violation


def is_doc_path(path_str: str) -> bool:
    norm = path_str.replace(chr(92), '/').strip()
    if get_high_risk_violation(norm) is not None:
        return False
    if norm.startswith('docs/'):
        return True
    path = Path(norm)
    return path.suffix.lower() in DOC_EXTENSIONS


def is_test_path(path_str: str) -> bool:
    norm = path_str.replace(chr(92), '/').strip()
    if get_high_risk_violation(norm) is not None:
        return False
    for pattern in TEST_PATTERNS:
        if re.search(pattern, norm):
            return True
    return False


def parse_numstat(text: str) -> List[Dict[str, Any]]:
    stats = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split(None, 2)
        if len(parts) < 3:
            continue
        add_str, del_str, path = parts[0], parts[1], parts[2]
        additions = int(add_str) if add_str.isdigit() else 0
        deletions = int(del_str) if del_str.isdigit() else 0
        stats.append({'path': path, 'additions': additions, 'deletions': deletions})
    return stats


def classify_file_stats(stats: List[Dict[str, Any]]) -> Dict[str, Any]:
    if not stats:
        return {
            'classification': 'low-risk',
            'risk_tier': 'low-risk',
            'is_low_risk': True,
            'is_normal': False,
            'is_high_risk': False,
            'requires_cesar': False,
            'routes_to': 'auto-merge',
            'total_changed_lines': 0,
            'reasons': ['Empty diff - no files changed'],
            'files_count': 0,
        }

    total_changed_lines = sum(s['additions'] + s['deletions'] for s in stats)

    # Invariant: Any high-risk path immediately requires César approval
    violations = []
    for s in stats:
        v = get_high_risk_violation(s['path'])
        if v:
            violations.append(v)

    if violations:
        return {
            'classification': 'high-risk',
            'risk_tier': 'high-risk',
            'is_low_risk': False,
            'is_normal': False,
            'is_high_risk': True,
            'requires_cesar': True,
            'routes_to': 'cesar',
            'total_changed_lines': total_changed_lines,
            'reasons': violations,
            'files_count': len(stats),
        }

    all_docs = all(is_doc_path(s['path']) for s in stats)
    all_tests = all(is_test_path(s['path']) for s in stats)

    # 1. Docs only rule (low-risk)
    if all_docs:
        return {
            'classification': 'low-risk',
            'risk_tier': 'low-risk',
            'is_low_risk': True,
            'is_normal': False,
            'is_high_risk': False,
            'requires_cesar': False,
            'routes_to': 'auto-merge',
            'total_changed_lines': total_changed_lines,
            'reasons': ['Documentation-only changes across all files'],
            'files_count': len(stats),
        }

    # 2. Tests only rule (low-risk)
    if all_tests:
        return {
            'classification': 'low-risk',
            'risk_tier': 'low-risk',
            'is_low_risk': True,
            'is_normal': False,
            'is_high_risk': False,
            'requires_cesar': False,
            'routes_to': 'auto-merge',
            'total_changed_lines': total_changed_lines,
            'reasons': ['Test-only changes across all files'],
            'files_count': len(stats),
        }

    # 3. Small fix under 50 changed lines with no high-risk paths (low-risk)
    if total_changed_lines < 50:
        return {
            'classification': 'low-risk',
            'risk_tier': 'low-risk',
            'is_low_risk': True,
            'is_normal': False,
            'is_high_risk': False,
            'requires_cesar': False,
            'routes_to': 'auto-merge',
            'total_changed_lines': total_changed_lines,
            'reasons': [
                f'Small code fix: {total_changed_lines} changed lines (< 50 lines) with no high-risk paths'
            ],
            'files_count': len(stats),
        }

    # 4. Normal code fix (>= 50 lines, no high-risk paths) -> routes to reviewer agent
    return {
        'classification': 'normal',
        'risk_tier': 'normal',
        'is_low_risk': False,
        'is_normal': True,
        'is_high_risk': False,
        'requires_cesar': False,
        'routes_to': 'reviewer-agent',
        'total_changed_lines': total_changed_lines,
        'reasons': [
            f'Code diff has {total_changed_lines} changed lines (>= 50 lines) with no high-risk paths; routes to reviewer agent'
        ],
        'files_count': len(stats),
    }


def can_auto_merge(
    stats: List[Dict[str, Any]],
    ci_passed: bool = True,
    audit_passed: bool = True,
    reviewer_approved: bool = False,
) -> tuple[bool, str]:
    """Determine if a PR can autonomously auto-merge or requires manual human approval."""
    classification_res = classify_file_stats(stats)
    if classification_res['is_high_risk']:
        reasons_summary = '; '.join(classification_res.get('reasons', []))
        return False, f"PR classified as 'high-risk' ({reasons_summary}) — waiting for César"

    if not ci_passed:
        return False, 'CI check not green — auto-merge blocked'

    if classification_res['is_low_risk']:
        if not (audit_passed or reviewer_approved):
            return False, 'PR is low-risk and CI green, but audit/reviewer approval missing — auto-merge blocked'
        return True, 'Eligible for auto-merge: low-risk, CI green, and audit/review passed'

    if classification_res['is_normal']:
        if not reviewer_approved:
            return False, 'PR is normal-risk: awaiting reviewer agent approval — auto-merge blocked'
        return True, 'Eligible for auto-merge: normal-risk, CI green, and reviewer agent approved'

    return False, 'Auto-merge blocked'


def compute_merge_verdict(
    stats: Optional[List[Dict[str, Any]]] = None,
    classification: Optional[Dict[str, Any]] = None,
    ci_passed: bool = True,
    audit_passed: bool = True,
    auditor_model: Optional[str] = None,
    builder_model: Optional[str] = None,
    reviewer_approved: bool = False,
    reviewer_model: Optional[str] = None,
    builder_tests_passed: bool = False,
    checks_run: Optional[List[str]] = None,
    checks_not_run: Optional[List[str]] = None,
    merge_order: Optional[str] = None,
    audit_proof_artifact: Optional[str | Path] = None,
    merge_risk_rating: Optional[str] = None,
    merge_risk_proof_artifact: Optional[str | Path] = None,
    merge_risk_categories: Optional[Dict[str, Any]] = None,
    merge_risk_not_run: Optional[str] = None,
) -> Dict[str, Any]:
    """Compute explicit Merge verdict from risk classification, CI status, audit proof, and merge-risk score.

    Verdicts (#189 / #182 / #196):
    - AUTO-MERGE: merge-risk low + CI green + independent audit passed
    - WAIT FOR CÉSAR: merge-risk medium or high, or high-risk tier, with reason
    - DO NOT MERGE: failing or missing checks, missing merge-risk run, or builder self-review violation

    Invariants:
    - The builder may NOT mark its own work as reviewed.
    - poteto-mode tests are not a review; passing tests alone do not grant review approval.
    - merge-risk rating replaces the '< 50 lines' rule as the sole low-risk test.
    - Missing merge-risk is marked NOT RUN with reason; never faked and never treated as low.
    """
    if classification is None:
        classification = classify_file_stats(stats if stats is not None else [])

    tier = classification.get("risk_tier") or classification.get("classification", "high-risk")
    reasons = classification.get("reasons", [])
    reason_str = "; ".join(reasons) if reasons else "No details"

    checks_run_list = list(checks_run) if checks_run else []
    checks_not_run_list = list(checks_not_run) if checks_not_run else []
    order_str = merge_order.strip() if merge_order else "None (direct on main)"

    # Audit proof artifact check (#195 / #213):
    # Audit counts as RUN only when the proof artifact physically exists.
    # For low-risk PRs with reviewer approval, interrogate is optional/skipped.
    has_review = bool(reviewer_approved and reviewer_model)
    if audit_passed and not audit_proof_artifact:
        audit_passed = False
        if not (tier == "low-risk" and has_review):
            if not any("missing audit proof" in c.lower() for c in checks_not_run_list):
                checks_not_run_list.append("audit: NOT RUN (missing audit proof artifact: proof artifact required to count as RUN)")

    if audit_proof_artifact is not None:
        art_path = Path(audit_proof_artifact)
        if not art_path.is_file():
            audit_passed = False
            missing_msg = f"audit: NOT RUN (missing audit proof artifact {audit_proof_artifact})"
            if not any("missing audit proof" in c.lower() for c in checks_not_run_list):
                checks_not_run_list.append(missing_msg)
        else:
            try:
                content = json.loads(art_path.read_text(encoding="utf-8"))
                art_status = str(content.get("status", "")).strip().upper()
                art_verdict = str(content.get("verdict", "")).strip().upper()
                art_model = str(content.get("model") or content.get("auditor", "")).strip()
                reviewers = content.get("reviewers", [])

                has_valid_commands = False
                builder_as_reviewer = False
                effective_builder = (builder_model or str(content.get("builder", ""))).strip()
                if isinstance(reviewers, list) and len(reviewers) > 0:
                    for r in reviewers:
                        if not isinstance(r, dict):
                            continue
                        r_model = str(r.get("model", "")).strip()
                        r_thread = str(r.get("thread_id", "")).strip()
                        if effective_builder and r_model and r_model.lower() == effective_builder.lower():
                            builder_as_reviewer = True
                        cmds = r.get("commands")
                        if r_model and r_thread and isinstance(cmds, list) and len(cmds) > 0:
                            for c in cmds:
                                if (
                                    isinstance(c, dict)
                                    and str(c.get("command", "")).strip()
                                    and c.get("output") is not None
                                    and str(c.get("output")).strip()
                                ):
                                    has_valid_commands = True
                                    break

                # Check breaking findings at top-level and inside reviewers
                has_breaking_findings = False
                top_findings = content.get("findings")
                if isinstance(top_findings, dict) and len(top_findings) > 0:
                    has_breaking_findings = True
                elif isinstance(top_findings, list) and len(top_findings) > 0:
                    has_breaking_findings = True
                elif isinstance(top_findings, str) and top_findings.strip() and top_findings.strip().lower() != "no verified findings":
                    has_breaking_findings = True

                if isinstance(reviewers, list):
                    for r in reviewers:
                        if isinstance(r, dict):
                            r_findings = r.get("findings")
                            if isinstance(r_findings, dict) and len(r_findings) > 0:
                                has_breaking_findings = True
                            elif isinstance(r_findings, list) and len(r_findings) > 0:
                                has_breaking_findings = True
                            elif isinstance(r_findings, str) and r_findings.strip() and r_findings.strip().lower() != "no verified findings":
                                has_breaking_findings = True

                artifact_model_is_builder = bool(effective_builder and art_model and art_model.lower() == effective_builder.lower())

                missing_evidence = (art_status == "NOT RUN") or not has_valid_commands

                if builder_as_reviewer or artifact_model_is_builder:
                    audit_passed = False
                    self_audit_msg = f"audit: DO NOT MERGE (builder cannot self-audit as reviewer in {audit_proof_artifact})"
                    if not any("builder cannot self-audit" in c.lower() for c in checks_not_run_list):
                        checks_not_run_list.append(self_audit_msg)
                    reason = "Builder may not mark its own work as reviewed (auditor model equals builder model)"
                    return {
                        "status": "DO NOT MERGE",
                        "verdict_line": f"DO NOT MERGE ({reason})",
                        "reason": reason,
                        "risk_tier": tier,
                        "checks_run": checks_run_list,
                        "checks_not_run": checks_not_run_list,
                        "merge_order": order_str,
                        "classification": classification,
                    }
                elif has_breaking_findings or art_verdict == "FAIL" or (art_verdict and art_verdict != "PASS" and not missing_evidence):
                    audit_passed = False
                    fail_msg = f"audit: FAIL (breaking finding(s) in {audit_proof_artifact})" if has_breaking_findings else f"audit: FAIL ({art_verdict} in {audit_proof_artifact})"
                    if not any("audit: fail" in c.lower() for c in checks_not_run_list):
                        checks_not_run_list.append(fail_msg)
                    return {
                        "status": "DO NOT MERGE",
                        "verdict_line": f"DO NOT MERGE ({fail_msg})",
                        "reason": fail_msg,
                        "risk_tier": tier,
                        "checks_run": checks_run_list,
                        "checks_not_run": checks_not_run_list,
                        "merge_order": order_str,
                        "classification": classification,
                    }
                elif missing_evidence:
                    audit_passed = False
                    not_run_reason = content.get("reason") or "missing reviewer commands and execution evidence"
                    not_run_msg = f"audit: NOT RUN ({not_run_reason})"
                    if not any("audit: not run" in c.lower() for c in checks_not_run_list):
                        checks_not_run_list.append(not_run_msg)
                else:
                    if art_model and not auditor_model:
                        auditor_model = art_model
                    audit_passed = True
                    run_msg = f"audit: PASS ({auditor_model or art_model} - {audit_proof_artifact})"
                    if not any("audit: pass" in c.lower() for c in checks_run_list):
                        checks_run_list.append(run_msg)
            except Exception as exc:
                audit_passed = False
                corrupt_msg = f"audit: NOT RUN (invalid JSON proof artifact in {audit_proof_artifact}: {exc})"
                if not any("audit: not run" in c.lower() for c in checks_not_run_list):
                    checks_not_run_list.append(corrupt_msg)

    # Merge-risk scoring evaluation (#196):
    resolved_rating = merge_risk_rating.lower() if merge_risk_rating else None
    resolved_categories = merge_risk_categories
    resolved_not_run = merge_risk_not_run

    if merge_risk_proof_artifact is not None:
        mr_art_path = Path(merge_risk_proof_artifact)
        if not mr_art_path.is_file():
            resolved_not_run = f"missing merge-risk proof artifact {merge_risk_proof_artifact}"
            resolved_rating = None
            not_run_msg = f"merge-risk: NOT RUN ({resolved_not_run})"
            if not any("merge-risk: not run" in c.lower() for c in checks_not_run_list):
                checks_not_run_list.append(not_run_msg)
        else:
            try:
                mr_content = json.loads(mr_art_path.read_text(encoding="utf-8"))
                resolved_rating = str(mr_content.get("rating", "")).lower()
                resolved_categories = mr_content.get("categories")
                run_msg = f"merge-risk: PASS ({resolved_rating} - {merge_risk_proof_artifact})"
                if not any("merge-risk: pass" in c.lower() for c in checks_run_list):
                    checks_run_list.append(run_msg)
            except Exception as e:
                resolved_not_run = f"unreadable merge-risk proof artifact: {e}"
                resolved_rating = None
                checks_not_run_list.append(f"merge-risk: NOT RUN ({resolved_not_run})")
    elif resolved_rating:
        run_msg = f"merge-risk: PASS ({resolved_rating})"
        if not any("merge-risk: pass" in c.lower() for c in checks_run_list):
            checks_run_list.append(run_msg)
    elif resolved_not_run:
        not_run_msg = f"merge-risk: NOT RUN ({resolved_not_run})"
        if not any("merge-risk: not run" in c.lower() for c in checks_not_run_list):
            checks_not_run_list.append(not_run_msg)
    else:
        # Check sibling merge-risk.json if audit_proof_artifact was passed
        sibling_loaded = False
        if audit_proof_artifact is not None:
            sibling = Path(audit_proof_artifact).parent / "merge-risk.json"
            if sibling.is_file():
                try:
                    s_data = json.loads(sibling.read_text(encoding="utf-8"))
                    resolved_rating = str(s_data.get("rating", "")).lower()
                    resolved_categories = s_data.get("categories")
                    merge_risk_proof_artifact = str(sibling)
                    run_msg = f"merge-risk: PASS ({resolved_rating} - {sibling})"
                    if not any("merge-risk: pass" in c.lower() for c in checks_run_list):
                        checks_run_list.append(run_msg)
                    sibling_loaded = True
                except Exception:
                    pass

        if not sibling_loaded and not resolved_rating:
            if stats is not None and merge_risk is not None:
                eval_res = merge_risk.evaluate_merge_risk(
                    issue_id="dynamic",
                    stats=stats,
                    can_run=True,
                    dry_run=True,
                    audit_passed=audit_passed,
                    audit_proof_artifact=audit_proof_artifact,
                )
                if eval_res.get("status") == "RUN":
                    resolved_rating = eval_res.get("rating")
                    resolved_categories = eval_res.get("categories")
                    run_msg = f"merge-risk: PASS ({resolved_rating})"
                    if not any("merge-risk: pass" in c.lower() for c in checks_run_list):
                        checks_run_list.append(run_msg)
                else:
                    resolved_not_run = eval_res.get("reason", "evaluation failed")
                    checks_not_run_list.append(f"merge-risk: NOT RUN ({resolved_not_run})")
            else:
                resolved_not_run = "merge-risk step did not run"
                checks_not_run_list.append(f"merge-risk: NOT RUN ({resolved_not_run})")

    # Invariant 1: Builder cannot audit itself
    if auditor_model and builder_model and auditor_model.strip().lower() == builder_model.strip().lower():
        reason = "Builder may not mark its own work as reviewed (auditor model equals builder model)"
        return {
            "status": "DO NOT MERGE",
            "verdict_line": f"DO NOT MERGE ({reason})",
            "reason": reason,
            "risk_tier": tier,
            "merge_risk_rating": resolved_rating,
            "merge_risk_categories": resolved_categories,
            "merge_risk_not_run": resolved_not_run,
            "checks_run": checks_run_list,
            "checks_not_run": checks_not_run_list,
            "merge_order": order_str,
            "classification": classification,
        }

    # Invariant 2: Builder cannot review itself
    if reviewer_approved and reviewer_model and builder_model and reviewer_model.strip().lower() == builder_model.strip().lower():
        reason = "Builder may not mark its own work as reviewed (reviewer model equals builder model)"
        return {
            "status": "DO NOT MERGE",
            "verdict_line": f"DO NOT MERGE ({reason})",
            "reason": reason,
            "risk_tier": tier,
            "merge_risk_rating": resolved_rating,
            "merge_risk_categories": resolved_categories,
            "merge_risk_not_run": resolved_not_run,
            "checks_run": checks_run_list,
            "checks_not_run": checks_not_run_list,
            "merge_order": order_str,
            "classification": classification,
        }

    # Invariant 3: CI check green requirement
    if not ci_passed:
        reason = "Failing or missing checks: CI check not green"
        return {
            "status": "DO NOT MERGE",
            "verdict_line": f"DO NOT MERGE ({reason})",
            "reason": reason,
            "risk_tier": tier,
            "merge_risk_rating": resolved_rating,
            "merge_risk_categories": resolved_categories,
            "merge_risk_not_run": resolved_not_run,
            "checks_run": checks_run_list,
            "checks_not_run": checks_not_run_list,
            "merge_order": order_str,
            "classification": classification,
        }

    # Invariant 4: High-Risk path / sensitive area always halts and waits for César
    if classification.get("is_high_risk", False) or tier == "high-risk":
        reason = f"High-risk tier: {reason_str}"
        return {
            "status": "WAIT FOR CÉSAR",
            "verdict_line": f"WAIT FOR CÉSAR ({reason})",
            "reason": reason,
            "risk_tier": tier,
            "merge_risk_rating": resolved_rating or "high",
            "merge_risk_categories": resolved_categories,
            "merge_risk_not_run": resolved_not_run,
            "checks_run": checks_run_list,
            "checks_not_run": checks_not_run_list,
            "merge_order": order_str,
            "classification": classification,
        }

    # Invariant 5: Normal tier routes to reviewer agent and waits for César
    if classification.get("is_normal", False) or tier == "normal":
        if not reviewer_approved:
            reason = f"Normal risk tier: awaiting reviewer agent approval ({reason_str})"
        else:
            reason = f"Normal risk tier: reviewer approved ({reason_str})"
        return {
            "status": "WAIT FOR CÉSAR",
            "verdict_line": f"WAIT FOR CÉSAR ({reason})",
            "reason": reason,
            "risk_tier": tier,
            "merge_risk_rating": resolved_rating or "medium",
            "merge_risk_categories": resolved_categories,
            "merge_risk_not_run": resolved_not_run,
            "checks_run": checks_run_list,
            "checks_not_run": checks_not_run_list,
            "merge_order": order_str,
            "classification": classification,
        }

    # Invariant 6: Independent audit must be run and passed
    has_audit = audit_passed and bool(auditor_model)
    has_review = reviewer_approved and bool(reviewer_model)
    if not (has_audit or has_review):
        reason = "Failing or missing checks: independent audit not passed or missing proof (poteto-mode tests are not a review)"
        return {
            "status": "DO NOT MERGE",
            "verdict_line": f"DO NOT MERGE ({reason})",
            "reason": reason,
            "risk_tier": tier,
            "merge_risk_rating": resolved_rating,
            "merge_risk_categories": resolved_categories,
            "merge_risk_not_run": resolved_not_run,
            "checks_run": checks_run_list,
            "checks_not_run": checks_not_run_list,
            "merge_order": order_str,
            "classification": classification,
        }

    # Invariant 7: Merge-risk check (#196)
    # Never treat a missing merge-risk run as low.
    if resolved_not_run or not resolved_rating:
        reason = f"Failing or missing checks: merge-risk: NOT RUN ({resolved_not_run or 'missing run or proof'})"
        return {
            "status": "DO NOT MERGE",
            "verdict_line": f"DO NOT MERGE ({reason})",
            "reason": reason,
            "risk_tier": tier,
            "merge_risk_rating": None,
            "merge_risk_categories": resolved_categories,
            "merge_risk_not_run": resolved_not_run or "missing run or proof",
            "checks_run": checks_run_list,
            "checks_not_run": checks_not_run_list,
            "merge_order": order_str,
            "classification": classification,
        }

    # Mapping: merge-risk medium or high -> WAIT FOR CÉSAR
    if resolved_rating in ("medium", "high"):
        reason = f"Merge-risk is {resolved_rating} ({tier} tier: {reason_str})"
        return {
            "status": "WAIT FOR CÉSAR",
            "verdict_line": f"WAIT FOR CÉSAR ({reason})",
            "reason": reason,
            "risk_tier": tier,
            "merge_risk_rating": resolved_rating,
            "merge_risk_categories": resolved_categories,
            "merge_risk_not_run": resolved_not_run,
            "checks_run": checks_run_list,
            "checks_not_run": checks_not_run_list,
            "merge_order": order_str,
            "classification": classification,
        }

    # Mapping: merge-risk low + no proven interrogate findings + green CI -> AUTO-MERGE
    if has_audit:
        reason = "Low-risk (merge-risk: low) + CI green + independent audit passed"
    else:
        reason = "Low-risk (merge-risk: low) + CI green + reviewer approved"
    return {
        "status": "AUTO-MERGE",
        "verdict_line": f"AUTO-MERGE ({reason})",
        "reason": reason,
        "risk_tier": tier,
        "merge_risk_rating": resolved_rating,
        "merge_risk_categories": resolved_categories,
        "merge_risk_not_run": resolved_not_run,
        "checks_run": checks_run_list,
        "checks_not_run": checks_not_run_list,
        "merge_order": order_str,
        "classification": classification,
    }


def format_merge_verdict_block(verdict_data: Dict[str, Any]) -> str:
    """Format verdict dictionary into standardized markdown block."""
    lines = [
        "## Merge verdict",
        "",
        f"- **Verdict**: {verdict_data['verdict_line']}",
    ]

    rating = verdict_data.get("merge_risk_rating")
    categories = verdict_data.get("merge_risk_categories")

    if rating:
        lines.append(f"- **Merge Risk**: {rating}")
        if categories:
            cat_order = [
                ("alignment", "Alignment"),
                ("impact", "Impact"),
                ("verification", "Verification"),
                ("rollback", "Rollback cost"),
                ("error_detection", "Error detection"),
            ]
            for key, label in cat_order:
                cat = categories.get(key, {})
                verdict = cat.get("verdict", "")
                emoji = cat.get("emoji", "")
                reasons = cat.get("reasons", [])
                reason_summary = "; ".join(reasons) if reasons else "No details"
                lines.append(f"  - **{label}**: {verdict} {emoji} ({reason_summary})")
    elif verdict_data.get("merge_risk_not_run"):
        lines.append(f"- **Merge Risk**: NOT RUN ({verdict_data['merge_risk_not_run']})")

    lines.append("- **Checks Run**:")
    if verdict_data.get("checks_run"):
        for c in verdict_data["checks_run"]:
            lines.append(f"  - {c}")
    else:
        lines.append("  - None")

    lines.append("- **Checks NOT RUN**:")
    if verdict_data.get("checks_not_run"):
        for c in verdict_data["checks_not_run"]:
            lines.append(f"  - {c}")
    else:
        lines.append("  - None")

    lines.append(f"- **Merge Order**: {verdict_data.get('merge_order', 'None (direct on main)')}")
    return "\n".join(lines)


def apply_pr_label(pr_number: int, classification: str) -> None:
    """Apply the risk label to a GitHub pull request via gh."""
    valid_labels = {'low-risk', 'normal', 'high-risk', 'needs-approval'}
    label_to_apply = 'high-risk' if classification in {'high-risk', 'needs-approval'} else classification
    if label_to_apply not in valid_labels:
        raise ValueError(f'Invalid classification label: {classification}. Expected {valid_labels}')

    labels_to_remove = [l for l in ['low-risk', 'normal', 'high-risk', 'needs-approval'] if l != label_to_apply]
    cmd = ['gh', 'pr', 'edit', str(pr_number), '--add-label', label_to_apply]
    for r in labels_to_remove:
        cmd.extend(['--remove-label', r])

    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError:
        cmd_fallback = ['gh', 'pr', 'edit', str(pr_number), '--add-label', label_to_apply]
        subprocess.run(cmd_fallback, check=True, capture_output=True, text=True)


def get_git_diff_numstat(base_ref: Optional[str] = None, head_ref: str = 'HEAD') -> str:
    candidates = []
    if base_ref:
        candidates.append(['git', 'diff', '--numstat', f'{base_ref}...{head_ref}'])
        candidates.append(['git', 'diff', '--numstat', base_ref, head_ref])
    else:
        for default_base in ['origin/main', 'main', 'HEAD~1']:
            candidates.append(['git', 'diff', '--numstat', f'{default_base}...{head_ref}'])
            candidates.append(['git', 'diff', '--numstat', default_base, head_ref])
        candidates.append(['git', 'diff', '--numstat', 'HEAD'])

    for cmd in candidates:
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, check=True)
            return res.stdout
        except (subprocess.CalledProcessError, FileNotFoundError):
            continue

    return ''


def main() -> int:
    parser = argparse.ArgumentParser(description='Classify PR risk into low-risk, normal, or high-risk.')
    parser.add_argument('--stdin', action='store_true', help='Read git diff --numstat from standard input')
    parser.add_argument('--base', type=str, default=None, help='Base git ref for diff comparison (e.g. origin/main)')
    parser.add_argument('--head', type=str, default='HEAD', help='Head git ref for diff comparison')
    parser.add_argument('--label', action='store_true', help='Output only the label string (low-risk, normal, or high-risk)')
    parser.add_argument('--apply-pr', type=int, default=None, help='PR number to apply the resulting risk label to via gh')

    # Merge verdict arguments (#189)
    parser.add_argument('--verdict', action='store_true', help='Compute and output the explicit Merge verdict line/block')
    parser.add_argument('--ci-passed', action='store_true', default=False, help='Indicate that CI checks are green')
    parser.add_argument('--ci-failed', action='store_true', default=False, help='Indicate that CI checks failed')
    parser.add_argument('--audit-passed', action='store_true', default=False, help='Indicate that independent audit passed')
    parser.add_argument('--auditor-model', type=str, default=None, help='Model used for independent audit (from models.yml)')
    parser.add_argument('--builder-model', type=str, default=None, help='Model used by builder (from models.yml)')
    parser.add_argument('--reviewer-approved', action='store_true', default=False, help='Indicate reviewer agent approved')
    parser.add_argument('--reviewer-model', type=str, default=None, help='Model used by reviewer agent')
    parser.add_argument('--check-run', action='append', default=[], help='Check executed with proof (can be repeated)')
    parser.add_argument('--check-not-run', action='append', default=[], help='Check NOT RUN with reason (can be repeated)')
    parser.add_argument('--merge-order', type=str, default=None, help='Merge order for stacked PRs')
    parser.add_argument('--audit-proof-file', '--audit-proof-artifact', dest='audit_proof_artifact', type=str, default=None, help='Path to audit proof artifact (artifacts/<id>/audit.json)')
    parser.add_argument('--merge-risk-proof-file', '--merge-risk-proof-artifact', dest='merge_risk_proof_artifact', type=str, default=None, help='Path to merge-risk proof artifact (artifacts/<id>/merge-risk.json)')
    parser.add_argument('--merge-risk-rating', type=str, default=None, help='Merge-risk rating (low, medium, high)')
    parser.add_argument('--merge-risk-not-run', type=str, default=None, help='Indicate merge-risk was NOT RUN with reason')

    args = parser.parse_args()

    if args.stdin:
        numstat_text = sys.stdin.read()
    else:
        numstat_text = get_git_diff_numstat(args.base, args.head)

    stats = parse_numstat(numstat_text)
    result = classify_file_stats(stats)

    if args.apply_pr:
        apply_pr_label(args.apply_pr, result['classification'])

    if args.verdict:
        ci_status = args.ci_passed and not args.ci_failed
        verdict_res = compute_merge_verdict(
            stats=stats,
            classification=result,
            ci_passed=ci_status,
            audit_passed=args.audit_passed,
            auditor_model=args.auditor_model,
            builder_model=args.builder_model,
            reviewer_approved=args.reviewer_approved,
            reviewer_model=args.reviewer_model,
            checks_run=args.check_run,
            checks_not_run=args.check_not_run,
            merge_order=args.merge_order,
            audit_proof_artifact=args.audit_proof_artifact,
            merge_risk_rating=args.merge_risk_rating,
            merge_risk_proof_artifact=args.merge_risk_proof_artifact,
            merge_risk_not_run=args.merge_risk_not_run,
        )
        print(format_merge_verdict_block(verdict_res))
        return 0

    if args.label:
        print(result['classification'])
    else:
        print(json.dumps(result, indent=2))

    return 0


if __name__ == '__main__':
    sys.exit(main())
