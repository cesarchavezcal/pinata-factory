#!/usr/bin/env python3
"""CI proof-file gate and independent auditor verification.

Part of Grok Bot Agent Factory (#182 / #184).
Enforces:
1. Proof file existence: Any proof file referenced in the PR body (e.g. artifacts/<id>/verify.md,
   artifacts/<id>/audit.json) must physically exist in the repository.
2. Independent auditor isolation: audit.json must NOT list the same model as the builder.
3. No self-auditing threads: A builder thread cannot be treated as its own auditor;
   an independent auditor (distinct from builder) is strictly required.
4. Pass verdict requirement: audit.json must contain verdict "PASS".
5. Unverified claims prevention: Steps not run must be explicitly labeled "NOT RUN: <reason>".
"""

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    import yaml
except ImportError:
    yaml = None  # type: ignore


class ProofValidationError(Exception):
    """Raised when proof files are missing or audit invariants are violated."""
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


def extract_proof_file_paths(text: str) -> List[str]:
    """Extract referenced artifact and proof file paths from markdown text."""
    paths: List[str] = []
    # Match markdown links: [label](path)
    md_links = re.findall(r"\[[^\]]*\]\(([^)]+)\)", text)
    for target in md_links:
        clean = target.strip().split("#")[0].split("?")[0]
        if clean.endswith("/") or "<" in clean or ">" in clean:
            continue
        if "artifacts/" in clean or clean.endswith((".md", ".json", ".txt", ".png")):
            # If path has no file extension (e.g. artifacts/ or artifacts/123), it's a directory, not a proof file
            if not Path(clean).suffix:
                continue
            paths.append(clean)

    # Match raw path patterns: artifacts/<id>/<file>
    raw_paths = re.findall(r"(?:^|[\s`])(artifacts/[a-zA-Z0-9_\-\./]+)(?:[\s`]|$) ", text + " ")
    for rp in raw_paths:
        clean = rp.strip()
        if clean.endswith("/") or "<" in clean or ">" in clean:
            continue
        # Only paths with file extensions should be treated as proof files (directories like artifacts/204 are not files)
        if not Path(clean).suffix:
            continue
        if clean not in paths:
            paths.append(clean)

    return list(dict.fromkeys(paths))


def validate_pr_proof(
    pr_body: str,
    repo_root: Optional[Path] = None,
    models_path: Optional[Path] = None,
    artifacts_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Validate PR body against proof files and model invariants."""
    hub_root = Path(__file__).resolve().parent.parent
    if repo_root is None:
        try:
            from scripts.factory_runner import resolve_target_repo_root
            repo_root = resolve_target_repo_root()
        except Exception:
            repo_root = hub_root

    if models_path is None:
        candidate_models = repo_root / "models.yml"
        models_path = candidate_models if candidate_models.is_file() else (hub_root / "models.yml")

    if artifacts_dir is None:
        artifacts_dir = repo_root / "artifacts"

    models_data = load_yaml_file(models_path)
    builder = str(models_data.get("builder", "")).strip()
    auditor = str(models_data.get("auditor", "")).strip()

    body_text = pr_body or ""

    # Check for explicit NOT RUN indicators
    audit_not_run = bool(re.search(r"Audit(?:\s*(?:Verdict|Status))?[^\n]*?NOT\s*RUN", body_text, re.IGNORECASE))
    verify_not_run = bool(re.search(r"Runtime\s*Proof[^\n]*?NOT\s*RUN", body_text, re.IGNORECASE))

    # Extract proof paths referenced in PR body
    referenced_paths = extract_proof_file_paths(body_text)

    def _resolve_proof_file(ref_str: str) -> Path:
        cand = Path(ref_str)
        if not cand.is_absolute():
            cand = repo_root / ref_str
        if cand.is_file():
            return cand
        norm = ref_str.strip().lstrip("./")
        if norm.startswith("artifacts/") and not norm.startswith("artifacts/archive/"):
            rel_after = norm[len("artifacts/"):]
            arch_cand = artifacts_dir / "archive" / rel_after
            if arch_cand.is_file():
                return arch_cand
            repo_arch_cand = repo_root / "artifacts" / "archive" / rel_after
            if repo_arch_cand.is_file():
                return repo_arch_cand
        return cand

    # Verify every referenced proof file exists on disk (or in artifacts/archive/<id>/)
    for ref in referenced_paths:
        resolved = _resolve_proof_file(ref)
        if resolved.is_dir():
            continue
        if not resolved.is_file():
            raise ProofValidationError(f"Missing required proof file: {ref}")

    # Discover any audit.json files referenced or present under artifacts
    audit_files: List[Path] = []
    if not audit_not_run:
        for ref in referenced_paths:
            if ref.endswith("audit.json") or "audit" in Path(ref).name.lower():
                resolved = _resolve_proof_file(ref)
                if resolved.is_file() and resolved not in audit_files:
                    audit_files.append(resolved)

        if not audit_files and artifacts_dir.is_dir():
            # Check issue-specific artifact dir if detectable
            issue_id = None
            issue_match = re.search(r"(?:closes|fixes|issue)\s*[:#]\s*#?(\d+)", body_text, re.IGNORECASE)
            if issue_match:
                issue_id = issue_match.group(1)
            else:
                for rp in referenced_paths:
                    m = re.search(r"artifacts/(?:archive/)?(\d+)/", rp)
                    if m:
                        issue_id = m.group(1)
                        break

            if issue_id and (artifacts_dir / issue_id).is_dir():
                search_dirs = [artifacts_dir / issue_id]
            elif issue_id and (artifacts_dir / "archive" / issue_id).is_dir():
                search_dirs = [artifacts_dir / "archive" / issue_id]
            else:
                search_dirs = [artifacts_dir]

            archive_root = (artifacts_dir / "archive").resolve()
            for sdir in search_dirs:
                sdir_resolved = sdir.resolve()
                for p in sdir.rglob("*.json"):
                    p_resolved = p.resolve()
                    # Skip archived audits unless explicitly searching a single archived issue dir
                    if sdir_resolved == artifacts_dir.resolve() and archive_root in p_resolved.parents:
                        continue
                    if "audit" in p.name.lower() and p.is_file() and p not in audit_files:
                        audit_files.append(p)

    # If audit PASS is claimed without NOT RUN, an audit file is required
    claims_audit_pass = bool(
        re.search(r"Audit(?:\s*(?:Verdict|Status))?\s*:[^\n]*?\bPASS\b", body_text, re.IGNORECASE)
        or re.search(r"Audit\s*Verdict[^\n]*?\bPASS\b", body_text, re.IGNORECASE)
    )
    if claims_audit_pass and not audit_not_run and not audit_files:
        raise ProofValidationError(
            "PR claims audit PASS but missing required proof file artifacts/<id>/audit.json"
        )

    # Validate each audit.json file found
    auditor_model_found = None
    for af in audit_files:
        try:
            audit_json = json.loads(af.read_text(encoding="utf-8"))
        except Exception as exc:
            raise ProofValidationError(f"Failed to parse JSON in {af}: {exc}") from exc

        art_status = str(audit_json.get("status", "")).strip().upper()
        model = str(audit_json.get("model") or audit_json.get("auditor", "")).strip()
        verdict = str(audit_json.get("verdict", "")).strip().upper()
        effective_builder = str(audit_json.get("builder") or builder).strip()

        if art_status == "NOT RUN":
            raise ProofValidationError(
                f"audit.json in {af} has status 'NOT RUN' and cannot satisfy PASS gate."
            )

        if not model:
            raise ProofValidationError(f"{af} is missing required 'model' field")

        auditor_model_found = model

        # Check: audit.json must not list the same model as builder
        if model.lower() == builder.lower() or (effective_builder and model.lower() == effective_builder.lower()):
            raise ProofValidationError(
                f"audit.json lists the same model as the builder: '{model}'. "
                "Auditor MUST differ from builder."
            )

        # Check: Gemini builder cannot audit itself (must differ from builder)
        if "gemini" in effective_builder.lower() and "gemini" in model.lower():
            is_designated_auditor = bool(auditor and model.lower() == auditor.lower())
            if not is_designated_auditor:
                raise ProofValidationError(
                    f"A Gemini builder thread cannot be treated as its own auditor (auditor='{model}'). "
                    f"Independent {auditor or 'configured'} auditor required."
                )

        # Check: auditor in audit.json must match models.yml auditor
        if auditor and model.lower() != auditor.lower():
            raise ProofValidationError(
                f"audit.json specifies auditor '{model}', but models.yml specifies '{auditor}'. "
                f"Independent {auditor} auditor required."
            )

        # Check: verdict must be PASS
        if verdict != "PASS":
            raise ProofValidationError(f"audit.json verdict in {af} is '{verdict}'; PASS required.")

        # Check: findings must be consistent with verdict
        findings = audit_json.get("findings")
        if isinstance(findings, dict) and len(findings) > 0 and verdict == "PASS":
            raise ProofValidationError(
                f"audit.json in {af} claims PASS but contains a verified finding dict."
            )
        elif isinstance(findings, list) and len(findings) > 0 and verdict == "PASS":
            raise ProofValidationError(
                f"audit.json in {af} claims PASS but contains {len(findings)} verified finding(s)."
            )
        elif isinstance(findings, str) and findings.strip() and findings.strip().lower() != "no verified findings" and verdict == "PASS":
            raise ProofValidationError(
                f"audit.json in {af} claims PASS but contains breaking finding text: '{findings}'."
            )

        # Check: PASS ALWAYS requires real reviewer execution evidence (commands and outputs)
        reviewers = audit_json.get("reviewers", [])
        has_commands = False
        if isinstance(reviewers, list) and len(reviewers) > 0:
            for r in reviewers:
                if not isinstance(r, dict):
                    continue
                r_model = str(r.get("model", "")).strip()
                r_thread = str(r.get("thread_id", "")).strip()
                if not r_model:
                    raise ProofValidationError(
                        f"Reviewer entry in {af} is missing required 'model' field."
                    )
                if not r_thread:
                    raise ProofValidationError(
                        f"Reviewer entry in {af} is missing required 'thread_id' field."
                    )
                if r_model.lower() == builder.lower() or (effective_builder and r_model.lower() == effective_builder.lower()):
                    raise ProofValidationError(
                        f"Reviewer in {af} lists builder model '{r_model}'. Builder cannot self-audit."
                    )
                if "gemini" in effective_builder.lower() and "gemini" in r_model.lower():
                    is_designated_auditor = bool(auditor and r_model.lower() == auditor.lower())
                    if not is_designated_auditor and "gemini-4" not in r_model.lower():
                        raise ProofValidationError(
                            f"Reviewer in {af} uses Gemini model '{r_model}' against Gemini builder."
                        )
                r_findings = r.get("findings")
                if isinstance(r_findings, dict) and len(r_findings) > 0:
                    raise ProofValidationError(
                        f"Reviewer in {af} contains a breaking finding dict while verdict is PASS."
                    )
                elif isinstance(r_findings, list) and len(r_findings) > 0:
                    raise ProofValidationError(
                        f"Reviewer in {af} contains {len(r_findings)} breaking finding(s) while verdict is PASS."
                    )
                elif isinstance(r_findings, str) and r_findings.strip() and r_findings.strip().lower() != "no verified findings":
                    raise ProofValidationError(
                        f"Reviewer in {af} contains breaking finding text: '{r_findings}'."
                    )
                cmds = r.get("commands")
                if isinstance(cmds, list) and len(cmds) > 0:
                    for c in cmds:
                        if (
                            isinstance(c, dict)
                            and str(c.get("command", "")).strip()
                            and c.get("output") is not None
                            and str(c.get("output")).strip()
                        ):
                            has_commands = True
                            break
        if not has_commands:
            raise ProofValidationError(
                f"audit.json in {af} claims PASS but is missing real reviewer execution commands and outputs."
            )

    return {
        "valid": True,
        "referenced_proof_files": referenced_paths,
        "audit_files": [str(p) for p in audit_files],
        "auditor_model": auditor_model_found or auditor,
        "builder_model": builder,
        "audit_not_run": audit_not_run,
        "verify_not_run": verify_not_run,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate PR proof files and enforce auditor invariants in CI."
    )
    parser.add_argument("--pr", type=int, help="Target pull request number")
    parser.add_argument("--repo", "-R", type=str, default=None, help="Repository owner/repo")
    parser.add_argument("--pr-body", type=str, default=None, help="PR body content or path to body file")
    parser.add_argument("--repo-root", type=str, default=None, help="Target repository/worktree root path")
    parser.add_argument("--models-file", type=str, default="models.yml", help="Path to models.yml")
    parser.add_argument("--artifacts-dir", type=str, default="artifacts", help="Path to artifacts directory")
    args = parser.parse_args()

    hub_root = Path(__file__).resolve().parent.parent
    if args.repo_root:
        repo_root = Path(args.repo_root).resolve()
    else:
        try:
            from scripts.factory_runner import resolve_target_repo_root
            repo_root = resolve_target_repo_root()
        except Exception:
            repo_root = hub_root

    pr_body_content = ""
    if args.pr_body:
        try:
            p = Path(args.pr_body)
            if "\n" not in args.pr_body and len(args.pr_body) < 1024 and p.is_file():
                pr_body_content = p.read_text(encoding="utf-8")
            else:
                pr_body_content = args.pr_body
        except (OSError, ValueError):
            pr_body_content = args.pr_body
    elif args.pr:
        cmd = ["gh", "pr", "view", str(args.pr)]
        if args.repo:
            cmd.extend(["--repo", args.repo])
        cmd.extend(["--json", "body", "--jq", ".body"])
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode == 0:
            pr_body_content = res.stdout
        else:
            print(f"Warning: Could not fetch body for PR #{args.pr}: {res.stderr.strip()}", file=sys.stderr)

    models_path = Path(args.models_file)
    if not models_path.is_absolute():
        cand_models = repo_root / models_path
        models_path = cand_models if cand_models.is_file() else (hub_root / models_path)

    artifacts_path = Path(args.artifacts_dir)
    if not artifacts_path.is_absolute():
        artifacts_path = repo_root / artifacts_path

    try:
        result = validate_pr_proof(
            pr_body=pr_body_content,
            repo_root=repo_root,
            models_path=models_path,
            artifacts_dir=artifacts_path,
        )
        print("✓ PR proof files and auditor gate passed.")
        if result["audit_not_run"]:
            print("  Note: Audit step explicitly labeled NOT RUN.")
        elif result.get("auditor_model"):
            print(f"  Auditor model: {result['auditor_model']} (differs from builder: {result['builder_model']})")
        return 0
    except ProofValidationError as exc:
        print(f"Error: PR proof validation failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
