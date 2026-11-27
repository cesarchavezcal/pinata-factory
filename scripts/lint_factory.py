#!/usr/bin/env python3
"""Actionable structural linter for Pinata Factory (SUBZERO001-SUBZERO009)."""

from __future__ import annotations

import argparse
import ast
import io
import json
import os
import re
import sys
import tokenize
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.model_policy import line_denial_reason

SKIP_DIRS = frozenset(
    {
        ".git",
        "__pycache__",
        ".venv",
        "venv",
        "node_modules",
        ".worktrees",
        ".factory/worktrees",
        "dist",
        "build",
    }
)

MODEL_SCAN_EXTENSIONS = frozenset(
    {".py", ".sh", ".md", ".mdc", ".yml", ".yaml", ".json", ".js", ".txt"}
)

MODEL_SKIP_FILES = frozenset(
    {
        "CHANGELOG.md",
        "skills-lock.json",
        "package-lock.json",
        "bun.lock",
        "config.json",
        "test_models.py",
    }
)

MODEL_PROVIDERS_GROUP = "gemini|grok|claude|gpt"
CLAUDE_FAMILIES = "opus|sonnet|haiku"
CURSOR_SMALL_LITERAL = "cursor" + "-small"
SLUG_PATTERN = re.compile(
    rf"(?i)\b(?:(?:{MODEL_PROVIDERS_GROUP})-[0-9][0-9a-z.-]*|claude-(?:{CLAUDE_FAMILIES})[0-9a-z.-]*|{CURSOR_SMALL_LITERAL})\b"
)
FORBIDDEN_PROVIDER_KEYWORDS = (
    "argon",  # forbidden pattern
    "claude",
    "gpt",
    "openai",
    "anthropic",
    "cursor",
    "grok" + "-2",  # forbidden pattern
    "grok-beta",  # forbidden pattern
)
FORBIDDEN_PROVIDER_PATTERN = re.compile(
    rf"(?i)\b(?:{'|'.join(FORBIDDEN_PROVIDER_KEYWORDS)})\b"
)
REGISTRY_SESSION_WORDS = frozenset({"claude", "gpt", "openai", "anthropic"})
USER_PATH_PATTERN = re.compile(r"/(?:User" + r"s|home)/[A-Za-z0-9._-]+/")
SKILL_LINK_PATTERN = re.compile(r"\[[^\]]*\]\(([^)]+/SKILL\.md)\)")
FORBIDDEN_GH_CMD_PATTERN = re.compile(
    r"(?:gh\s+(?:pr\s+(?:review|comment)|issue\s+comment)|gh\s+pr\s+merge\b[^\n]*--delete-branch|/pulls/[^\s/]+/reviews)"
)
WORKFLOW_INTERP_PATTERN = re.compile(
    r"\$\{\{\s*github\.(?:event\.[^}]+|head_ref|base_ref)\s*\}\}"
)
SECRET_PREFIXES = (
    "ghp" + "_",
    "gho" + "_",
    "github_" + "pat_",
    "sk" + "-(?:ant-|proj-)?",
    "xai" + "-",
)
SECRET_LITERAL_PATTERN = re.compile(
    rf"\b(?:{'|'.join(SECRET_PREFIXES)})[A-Za-z0-9_-]{{20,}}\b"
)
SHARED_STATE_TOKENS = (
    ".factory/memory",
    ".factory/runs",
    "projects.json",
    "active_project.json",
    "lessons.jsonl",
    "patterns.json",
    "runs.jsonl",
)
STATE_MUTATION_PATTERN = re.compile(
    r"(?:\.write_text\s*\(|\.write_bytes\s*\(|json\.dump\s*\(|os\.replace\s*\(|\.with_suffix\(\s*['\"]\.tmp['\"]\)|open\s*\([^\n]*['\"][wa]\+?['\"])"
)
PY_PHASE_COMMENT_PATTERN = re.compile(
    r"^#\s*(?:(?:step|phase|stage|part)\s+\d+\b|\d+[.)]\s+\S)",
    re.IGNORECASE,
)
PY_CODE_COMMENT_PATTERN = re.compile(
    r"^#\s*(?:def |class |import |from \S+ import |return\b|raise\b|if __name__|subprocess\.|self\.assert|[a-z_][a-z0-9_]*\s*=\s*(?:True|False|None|\[|\{|\d+|['\"]))"
)
JS_NOISE_COMMENT_PATTERN = re.compile(
    r"^\s*//\s*(?:(?:step|phase|stage|part)\s+\d+\b|\d+[.)]\s+\S|const |let |var |function |return\b|if\s*\(|for\s*\()",
    re.IGNORECASE,
)
SYNTHETIC_PASS_PATTERN = re.compile(
    r"(?:or\s+['\"]" + r"exit" + r":\s*0['\"]|&&\s*exit\s+" + r"0\b)"
)
PROSE_PIN_EXEMPT_TOKENS = (
    "ghp_",
    "gho_",
    "github_pat_",
    "sk-",
    "xai-",
    "secret",
    "token",
    "reviewer_github_token",
    "github_app_token",
    "argon",  # forbidden pattern
    "mit",
    "copyright",
    "denver technologies",
    "pocock",
    "attribution",
    "license",
)
PROSE_ASSERT_METHODS = frozenset(
    {"assertIn", "assertNotIn", "assertRegex", "assertNotRegex"}
)
REQUIRED_ROLES = (
    "builder",
    "auditor",
    "planner",
    "epic_planner",
    "subagents",
    "scorer",
    "briefer",
)
OPTIONAL_ROLES = ("extra_review",)
STAGE_AGENT_ROLES: dict[str, str | None] = {
    "orchestrate.md": None,
    "brief.md": "briefer",
    "planner.md": "planner",
    "work.md": "builder",
    "review.md": "auditor",
    "ship.md": "scorer",
    "routine-maker.md": "builder",
}
PR1_CI_HARDENED_PATHS = (
    "scripts/lint_factory.py",
    "tests/test_lint_factory.py",
    "tests/test_formal_smoke.py",
    ".github/workflows/ci.yml",
    "formal",
    ".agents/skills/formal-verify/SKILL.md",
    ".agents/skills/no-comments/SKILL.md",
    ".agents/skills/implement-ticket/SKILL.md",
    ".agents/skills/fix-bug/SKILL.md",
    "SKILLS.md",
    "SKILL-INDEX.md",
    "models.allowed.yml",
    "models.yml",
    "models.templates.yml",
    ".factory/work-item.schema.json",
    "scripts/setup-models.sh",
)
PR1_CI_ACTIVE_RULES = (
    "SUBZERO001",
    "SUBZERO002",
    "SUBZERO003",
    "SUBZERO004",
    "SUBZERO005",
    "SUBZERO006",
    "SUBZERO007",
    "SUBZERO008",
    "SUBZERO009",
)


@dataclass(frozen=True)
class Violation:
    rule_id: str
    path: str
    line: int
    error: str
    fix: str

    def format(self) -> str:
        return f"{self.path}:{self.line}: [{self.rule_id}] {self.error}. Fix: {self.fix}"

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "path": self.path,
            "line": self.line,
            "error": self.error,
            "fix": self.fix,
            "formatted": self.format(),
        }


@dataclass(frozen=True)
class RuleSpec:
    rule_id: str
    summary: str
    checker: Callable[[Path, Sequence[Path]], list[Violation]]


def _rel_path(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _is_archived_or_planning(rel: str) -> bool:
    return rel.startswith(("artifacts/archive/", "docs/planning/")) or rel in {
        "artifacts/poteto-hardening/plan.md",
        "artifacts/poteto-hardening/context.md",
    }


def _iter_files(
    root: Path, targets: Sequence[Path], extensions: frozenset[str] | None = None
) -> list[Path]:
    resolved_root = root.resolve()
    collected: list[Path] = []
    seen: set[Path] = set()

    def maybe_add(file_path: Path) -> None:
        resolved = file_path.resolve()
        if resolved in seen or not resolved.is_file():
            return
        if extensions is not None and resolved.suffix.lower() not in extensions:
            return
        seen.add(resolved)
        collected.append(resolved)

    scan_roots = list(targets) if targets else [resolved_root]
    for entry in scan_roots:
        candidate = entry if entry.is_absolute() else resolved_root / entry
        if candidate.is_file():
            maybe_add(candidate)
            continue
        if not candidate.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(candidate):
            current_dir = Path(dirpath)
            dirnames[:] = sorted(
                d
                for d in dirnames
                if d not in SKIP_DIRS
                and _rel_path(resolved_root, current_dir / d) not in SKIP_DIRS
            )
            for fname in sorted(filenames):
                maybe_add(current_dir / fname)
    return collected


def _read_lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


def _map_model_to_tier(model_slug: str) -> str:
    slug = model_slug.strip().lower()
    if not slug or slug in {"inherit", "flash", "flash_lite", "pro"}:
        return slug or "inherit"
    if "flash-lite" in slug or "flash_lite" in slug:
        return "flash_lite"
    if "flash" in slug or slug.endswith("-low"):
        return "flash"
    return "pro"


def _load_yaml_dict(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


def _extract_frontmatter(content: str) -> dict[str, Any]:
    if not content.startswith("---"):
        return {}
    parts = content.split("---", 2)
    if len(parts) < 3:
        return {}
    try:
        parsed = yaml.safe_load(parts[1])
    except yaml.YAMLError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _check_subzero001(root: Path, targets: Sequence[Path]) -> list[Violation]:
    violations: list[Violation] = []
    fix_msg = (
        "Read role from models.yml via load_models_config() or remove forbidden slug "
        "from models.allowed.yml (run ./scripts/setup-models.sh --defaults)"
    )
    for path in _iter_files(root, targets, MODEL_SCAN_EXTENSIONS):
        rel = _rel_path(root, path)
        if path.name in MODEL_SKIP_FILES:
            continue
        if not targets and _is_archived_or_planning(rel):
            continue
        is_registry = rel in {"models.yml", "models.allowed.yml", "models.templates.yml"}
        is_stage_agent = rel.startswith(".agents/agents/") and rel.endswith(".md")
        lines = _read_lines(path)
        for idx, line in enumerate(lines, start=1):
            stripped = line.strip()
            if is_registry:
                if stripped.startswith("#"):
                    continue
                reason = line_denial_reason(line, include_session_families=False)
                if not reason:
                    match = FORBIDDEN_PROVIDER_PATTERN.search(line)
                    if match and match.group(0).lower() not in REGISTRY_SESSION_WORDS:
                        reason = match.group(0)
                if reason:
                    violations.append(
                        Violation(
                            "SUBZERO001",
                            rel,
                            idx,
                            f"Forbidden model slug '{reason}'",
                            fix_msg,
                        )
                    )
                continue
            if is_stage_agent and idx <= 10 and re.match(r"^model:\s*\S+", stripped):
                continue
            matches = SLUG_PATTERN.findall(line)
            if matches:
                slugs = ", ".join(sorted(set(matches)))
                violations.append(
                    Violation(
                        "SUBZERO001",
                        rel,
                        idx,
                        f"Hardcoded or forbidden model slug '{slugs}'",
                        fix_msg,
                    )
                )
    return violations


def _check_subzero006(root: Path, targets: Sequence[Path]) -> list[Violation]:
    violations: list[Violation] = []
    for path in _iter_files(root, targets, MODEL_SCAN_EXTENSIONS):
        rel = _rel_path(root, path)
        if path.name in MODEL_SKIP_FILES:
            continue
        if not targets and _is_archived_or_planning(rel):
            continue
        lines = _read_lines(path)
        is_skill_doc = rel.startswith(".agents/") or rel in {"SKILLS.md", "SKILL-INDEX.md"}
        for idx, line in enumerate(lines, start=1):
            if user_match := USER_PATH_PATTERN.search(line):
                violations.append(
                    Violation(
                        "SUBZERO006",
                        rel,
                        idx,
                        f"Machine-specific path '{user_match.group(0)}'",
                        "Use Path.home() or shutil.which() instead of machine-local paths",
                    )
                )
            if is_skill_doc and path.suffix.lower() == ".md":
                for link_match in SKILL_LINK_PATTERN.finditer(line):
                    raw_target = link_match.group(1)
                    if raw_target.startswith("http"):
                        continue
                    base = root if rel in {"SKILLS.md", "SKILL-INDEX.md"} else path.parent
                    resolved_target = (base / raw_target).resolve()
                    if not resolved_target.is_file():
                        violations.append(
                            Violation(
                                "SUBZERO006",
                                rel,
                                idx,
                                f"Unresolved skill reference '{raw_target}'",
                                f"Install or create '{raw_target}' via npx skills experimental_install",
                            )
                        )
    return violations


def _check_templates_drift(
    templates_path: Path, allowed_models: list[str], fix_cmd: str
) -> list[Violation]:
    violations: list[Violation] = []
    tpl_data = _load_yaml_dict(templates_path)
    default_tpl = tpl_data.get("default_template")
    templates_obj = tpl_data.get("templates")
    if not isinstance(default_tpl, str) or not default_tpl.strip():
        violations.append(
            Violation(
                "SUBZERO008",
                "models.templates.yml",
                1,
                "Config/schema drift (missing default_template)",
                fix_cmd,
            )
        )
    if not isinstance(templates_obj, dict):
        violations.append(
            Violation(
                "SUBZERO008",
                "models.templates.yml",
                1,
                "Config/schema drift (missing templates mapping)",
                fix_cmd,
            )
        )
        return violations

    if isinstance(default_tpl, str) and default_tpl.strip() and default_tpl.strip() not in templates_obj:
        violations.append(
            Violation(
                "SUBZERO008",
                "models.templates.yml",
                1,
                f"Config/schema drift (default_template '{default_tpl.strip()}' not in templates)",
                fix_cmd,
            )
        )

    valid_role_keys = set(REQUIRED_ROLES) | set(OPTIONAL_ROLES)
    for tpl_name, tpl_spec in templates_obj.items():
        if not isinstance(tpl_spec, dict):
            violations.append(
                Violation(
                    "SUBZERO008",
                    "models.templates.yml",
                    1,
                    f"Config/schema drift (template '{tpl_name}' missing roles mapping)",
                    fix_cmd,
                )
            )
            continue
        raw_roles = tpl_spec.get("roles")
        if not isinstance(raw_roles, dict):
            violations.append(
                Violation(
                    "SUBZERO008",
                    "models.templates.yml",
                    1,
                    f"Config/schema drift (template '{tpl_name}' missing roles mapping)",
                    fix_cmd,
                )
            )
            continue
        roles_map: dict[Any, Any] = raw_roles
        for unknown_key in sorted(str(k) for k in roles_map if str(k) not in valid_role_keys):
            violations.append(
                Violation(
                    "SUBZERO008",
                    "models.templates.yml",
                    1,
                    f"Config/schema drift (template '{tpl_name}' has unknown role '{unknown_key}')",
                    fix_cmd,
                )
            )
        for req_role in REQUIRED_ROLES:
            r_val = str(roles_map.get(req_role) or "").strip()
            if not r_val:
                violations.append(
                    Violation(
                        "SUBZERO008",
                        "models.templates.yml",
                        1,
                        f"Config/schema drift (template '{tpl_name}' missing role '{req_role}')",
                        fix_cmd,
                    )
                )
            elif allowed_models and r_val not in allowed_models:
                violations.append(
                    Violation(
                        "SUBZERO008",
                        "models.templates.yml",
                        1,
                        f"Config/schema drift (template '{tpl_name}' role '{req_role}' uses unlisted '{r_val}')",
                        fix_cmd,
                    )
                )
        for opt_role in OPTIONAL_ROLES:
            opt_raw = roles_map.get(opt_role)
            opt_val = "" if opt_raw is None else str(opt_raw).strip()
            if opt_val and allowed_models and opt_val not in allowed_models:
                violations.append(
                    Violation(
                        "SUBZERO008",
                        "models.templates.yml",
                        1,
                        f"Config/schema drift (template '{tpl_name}' role '{opt_role}' uses unlisted '{opt_val}')",
                        fix_cmd,
                    )
                )
        t_builder = str(roles_map.get("builder") or "").strip()
        t_auditor = str(roles_map.get("auditor") or "").strip()
        t_extra = str(roles_map.get("extra_review") or "").strip()
        t_planner = str(roles_map.get("planner") or "").strip()
        t_epic = str(roles_map.get("epic_planner") or "").strip()
        if t_builder and t_auditor and t_builder.lower() == t_auditor.lower():
            violations.append(
                Violation(
                    "SUBZERO008",
                    "models.templates.yml",
                    1,
                    f"Config/schema drift (template '{tpl_name}' auditor matches builder)",
                    fix_cmd,
                )
            )
        if t_builder and t_extra and t_builder.lower() == t_extra.lower():
            violations.append(
                Violation(
                    "SUBZERO008",
                    "models.templates.yml",
                    1,
                    f"Config/schema drift (template '{tpl_name}' extra_review matches builder)",
                    fix_cmd,
                )
            )
        if t_planner and t_epic and t_planner.lower() != t_epic.lower():
            violations.append(
                Violation(
                    "SUBZERO008",
                    "models.templates.yml",
                    1,
                    f"Config/schema drift (template '{tpl_name}' epic_planner differs from planner)",
                    fix_cmd,
                )
            )
    return violations


def _check_subzero008(root: Path, targets: Sequence[Path]) -> list[Violation]:
    violations: list[Violation] = []
    fix_cmd = "Run ./scripts/setup-models.sh --sync and align maxRetries=1"
    target_rels = {_rel_path(root, t if t.is_absolute() else root / t) for t in targets}

    def want(rel_path: str) -> bool:
        if not targets:
            return True
        return any(
            rel_path == tr or rel_path.startswith(tr.rstrip("/") + "/") for tr in target_rels
        )

    models_path = root / "models.yml"
    allowed_path = root / "models.allowed.yml"
    models_data: dict[str, Any] = {}
    allowed_models: list[str] = []

    if allowed_path.is_file():
        raw_allowed = yaml.safe_load(allowed_path.read_text(encoding="utf-8"))
        if isinstance(raw_allowed, dict):
            allowed_models = [str(m).strip() for m in (raw_allowed.get("models") or []) if m]
        elif isinstance(raw_allowed, list):
            allowed_models = [str(m).strip() for m in raw_allowed if m]

    if models_path.is_file():
        models_data = _load_yaml_dict(models_path)
        if want("models.yml"):
            for role in REQUIRED_ROLES:
                val = str(models_data.get(role, "")).strip()
                if not val:
                    violations.append(
                        Violation("SUBZERO008", "models.yml", 1, f"Config/schema drift (missing role '{role}')", fix_cmd)
                    )
                elif allowed_models and val not in allowed_models:
                    violations.append(
                        Violation(
                            "SUBZERO008",
                            "models.yml",
                            1,
                            f"Config/schema drift (role '{role}' uses unlisted '{val}')",
                            fix_cmd,
                        )
                    )
            builder_val = str(models_data.get("builder", "")).strip()
            auditor_val = str(models_data.get("auditor", "")).strip()
            if builder_val and auditor_val and builder_val.lower() == auditor_val.lower():
                violations.append(
                    Violation(
                        "SUBZERO008",
                        "models.yml",
                        1,
                        "Config/schema drift (auditor matches builder)",
                        fix_cmd,
                    )
                )
            for opt_role in OPTIONAL_ROLES:
                opt_raw = models_data.get(opt_role)
                opt_val = "" if opt_raw is None else str(opt_raw).strip()
                if not opt_val:
                    continue
                if allowed_models and opt_val not in allowed_models:
                    violations.append(
                        Violation(
                            "SUBZERO008",
                            "models.yml",
                            1,
                            f"Config/schema drift (role '{opt_role}' uses unlisted '{opt_val}')",
                            fix_cmd,
                        )
                    )
                if builder_val and opt_val.lower() == builder_val.lower():
                    violations.append(
                        Violation(
                            "SUBZERO008",
                            "models.yml",
                            1,
                            f"Config/schema drift ({opt_role} matches builder)",
                            fix_cmd,
                        )
                    )

    templates_path = root / "models.templates.yml"
    if templates_path.is_file() and want("models.templates.yml"):
        violations.extend(_check_templates_drift(templates_path, allowed_models, fix_cmd))

    config_path = root / ".factory" / "config.json"
    if config_path.is_file() and want(".factory/config.json"):
        cfg = json.loads(config_path.read_text(encoding="utf-8"))
        checks = (
            ("intake.maxConcurrency", cfg.get("intake", {}).get("maxConcurrency")),
            ("builder.maxConcurrency", cfg.get("builder", {}).get("maxConcurrency")),
            ("gates.maxRetries", cfg.get("gates", {}).get("maxRetries")),
            ("models.rework.maxRetries", cfg.get("models", {}).get("rework", {}).get("maxRetries")),
        )
        for label, value in checks:
            if value is not None and int(value) > 1:
                violations.append(
                    Violation(
                        "SUBZERO008",
                        ".factory/config.json",
                        1,
                        f"Config/schema drift ({label}={value} exceeds 1)",
                        fix_cmd,
                    )
                )
        cfg_models = cfg.get("models", {})
        role_pairs = (
            ("builderStandard", "builder"),
            ("interrogator", "auditor"),
            ("planner", "planner"),
        )
        for cfg_key, model_role in role_pairs:
            cfg_slug = str(cfg_models.get(cfg_key, {}).get("model", "")).strip()
            expected_slug = str(models_data.get(model_role, "")).strip()
            if cfg_slug and expected_slug and cfg_slug.lower() != expected_slug.lower():
                violations.append(
                    Violation(
                        "SUBZERO008",
                        ".factory/config.json",
                        1,
                        f"Config/schema drift ({cfg_key}='{cfg_slug}' != models.yml {model_role}='{expected_slug}')",
                        fix_cmd,
                    )
                )
        expected_extra = str(models_data.get("extra_review") or "").strip()
        extra_cfg = cfg_models.get("extraReview")
        if expected_extra:
            cfg_extra = str(extra_cfg.get("model", "")).strip() if isinstance(extra_cfg, dict) else ""
            if not cfg_extra or cfg_extra.lower() != expected_extra.lower():
                violations.append(
                    Violation(
                        "SUBZERO008",
                        ".factory/config.json",
                        1,
                        f"Config/schema drift (extraReview='{cfg_extra}' != models.yml extra_review='{expected_extra}')",
                        fix_cmd,
                    )
                )
        elif "extraReview" in cfg_models:
            violations.append(
                Violation(
                    "SUBZERO008",
                    ".factory/config.json",
                    1,
                    "Config/schema drift (stale models.extraReview present while extra_review is unset)",
                    fix_cmd,
                )
            )

    schema_path = root / ".factory" / "work-item.schema.json"
    if schema_path.is_file() and want(".factory/work-item.schema.json"):
        schema_data = json.loads(schema_path.read_text(encoding="utf-8"))
        retry_max = schema_data.get("properties", {}).get("retryCount", {}).get("maximum")
        if retry_max is not None and int(retry_max) > 1:
            violations.append(
                Violation(
                    "SUBZERO008",
                    ".factory/work-item.schema.json",
                    1,
                    f"Config/schema drift (retryCount.maximum={retry_max}, must be <= 1)",
                    fix_cmd,
                )
            )

    agents_dir = root / ".agents" / "agents"
    if agents_dir.is_dir():
        for fname, role_key in sorted(STAGE_AGENT_ROLES.items()):
            rel_agent = f".agents/agents/{fname}"
            agent_file = agents_dir / fname
            if not agent_file.is_file() or not want(rel_agent) or not role_key:
                continue
            fm = _extract_frontmatter(agent_file.read_text(encoding="utf-8"))
            actual_tier = str(fm.get("model", "")).strip()
            expected_slug = str(models_data.get(role_key, "")).strip()
            expected_tier = _map_model_to_tier(expected_slug)
            if actual_tier and expected_slug and actual_tier != expected_tier:
                violations.append(
                    Violation(
                        "SUBZERO008",
                        rel_agent,
                        1,
                        f"Config/schema drift (tier '{actual_tier}' != '{expected_tier}')",
                        fix_cmd,
                    )
                )

    return violations


def _extract_subprocess_gh_op(call: ast.Call) -> str | None:
    if isinstance(call.func, ast.Attribute):
        owner = call.func.value
        if (
            isinstance(owner, ast.Name)
            and owner.id == "subprocess"
            and call.func.attr in {"run", "Popen", "call", "check_output", "check_call"}
            and call.args
        ):
            first = call.args[0]
            if isinstance(first, (ast.List, ast.Tuple)) and first.elts:
                head = first.elts[0]
                if isinstance(head, ast.Constant) and head.value == "gh":
                    sub = [
                        str(elt.value)
                        for elt in first.elts[1:3]
                        if isinstance(elt, ast.Constant) and isinstance(elt.value, str)
                    ]
                    return " ".join(["gh", *sub])
            if isinstance(first, ast.Constant) and isinstance(first.value, str):
                stripped = first.value.strip()
                if stripped == "gh" or stripped.startswith("gh "):
                    return stripped.split("\n", 1)[0][:40]
    return None


def _check_subzero002(root: Path, targets: Sequence[Path]) -> list[Violation]:
    violations: list[Violation] = []
    fix_msg = (
        "Route via scripts/gh_gateway.py "
        "(comments, formal reviews, and --delete-branch are prohibited)"
    )
    allowed_exclusions = ("prohibit", "forbid", "never", "re.search", "assertNotIn")
    for path in _iter_files(root, targets, frozenset({".py", ".sh", ".yml", ".yaml"})):
        rel = _rel_path(root, path)
        if not targets and _is_archived_or_planning(rel):
            continue
        is_script = rel.startswith("scripts/") and rel != "scripts/gh_gateway.py"
        text = path.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()

        if path.suffix.lower() == ".py" and is_script:
            try:
                tree = ast.parse(text)
            except SyntaxError:
                tree = None
            if tree is not None:
                for node in ast.walk(tree):
                    if isinstance(node, ast.Call):
                        op = _extract_subprocess_gh_op(node)
                        if op:
                            violations.append(
                                Violation(
                                    "SUBZERO002",
                                    rel,
                                    node.lineno,
                                    f"Unwrapped or forbidden GitHub operation '{op}'",
                                    fix_msg,
                                )
                            )

        if not rel.startswith("tests/"):
            for idx, line in enumerate(lines, start=1):
                if any(token in line for token in allowed_exclusions):
                    continue
                if match := FORBIDDEN_GH_CMD_PATTERN.search(line):
                    violations.append(
                        Violation(
                            "SUBZERO002",
                            rel,
                            idx,
                            f"Unwrapped or forbidden GitHub operation '{match.group(0)}'",
                            fix_msg,
                        )
                    )
    return violations


def _check_subzero003(root: Path, targets: Sequence[Path]) -> list[Violation]:
    violations: list[Violation] = []
    fix_msg = "Use transactional methods on scripts/factory_state.py"
    for path in _iter_files(root, targets, frozenset({".py"})):
        rel = _rel_path(root, path)
        if not rel.startswith("scripts/") or rel == "scripts/factory_state.py":
            continue
        lines = _read_lines(path)
        for idx, line in enumerate(lines, start=1):
            if not STATE_MUTATION_PATTERN.search(line):
                continue
            lo = max(0, idx - 9)
            hi = min(len(lines), idx + 3)
            window = "\n".join(lines[lo:hi])
            for target_tok in SHARED_STATE_TOKENS:
                if target_tok in window:
                    violations.append(
                        Violation(
                            "SUBZERO003",
                            rel,
                            idx,
                            f"Direct file mutation of shared state '{target_tok}'",
                            fix_msg,
                        )
                    )
                    break
    return violations


def _check_subzero009(root: Path, targets: Sequence[Path]) -> list[Violation]:
    violations: list[Violation] = []
    fix_msg = "Bind expression to step env: var or remove secret literal"
    for path in _iter_files(root, targets, MODEL_SCAN_EXTENSIONS):
        rel = _rel_path(root, path)
        if path.name in MODEL_SKIP_FILES:
            continue
        if not targets and _is_archived_or_planning(rel):
            continue
        lines = _read_lines(path)
        is_workflow = rel.startswith(".github/workflows/") and path.suffix.lower() in {
            ".yml",
            ".yaml",
        }
        in_run_block = False
        run_indent = 0
        for idx, line in enumerate(lines, start=1):
            if SECRET_LITERAL_PATTERN.search(line):
                violations.append(
                    Violation(
                        "SUBZERO009",
                        rel,
                        idx,
                        "Unsafe workflow interpolation or credential literal",
                        fix_msg,
                    )
                )
            if not is_workflow:
                continue
            stripped = line.lstrip()
            indent = len(line) - len(stripped)
            if in_run_block:
                if stripped and indent <= run_indent:
                    in_run_block = False
                elif WORKFLOW_INTERP_PATTERN.search(line):
                    violations.append(
                        Violation(
                            "SUBZERO009",
                            rel,
                            idx,
                            "Unsafe workflow interpolation or credential literal",
                            fix_msg,
                        )
                    )
            run_match = re.match(r"^(\s*(?:-\s+)?)run:\s*(.*)$", line)
            if run_match:
                prefix, rhs = run_match.groups()
                rhs_clean = rhs.strip()
                if rhs_clean.startswith(("|", ">")):
                    in_run_block = True
                    run_indent = len(prefix.replace("-", " "))
                elif WORKFLOW_INTERP_PATTERN.search(rhs_clean):
                    violations.append(
                        Violation(
                            "SUBZERO009",
                            rel,
                            idx,
                            "Unsafe workflow interpolation or credential literal",
                            fix_msg,
                        )
                    )
    return violations


def _is_swallowed_except(handler: ast.ExceptHandler) -> bool:
    if handler.type is not None and not (
        isinstance(handler.type, ast.Name)
        and handler.type.id in {"Exception", "BaseException"}
    ):
        return False
    if len(handler.body) != 1:
        return False
    stmt = handler.body[0]
    if isinstance(stmt, (ast.Pass, ast.Continue)):
        return True
    if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant):
        return stmt.value.value is Ellipsis
    if isinstance(stmt, ast.Return):
        return stmt.value is None or (
            isinstance(stmt.value, ast.Constant) and stmt.value.value is None
        )
    return False


def _check_subzero004(root: Path, targets: Sequence[Path]) -> list[Violation]:
    violations: list[Violation] = []
    fix_msg = (
        "Delete the comment or encode its invariant in types, assertions, or helper names"
    )
    for path in _iter_files(root, targets, frozenset({".py", ".js", ".html"})):
        rel = _rel_path(root, path)
        in_scope = rel.startswith(("scripts/", "tests/")) or rel in {
            "docs/metrics.js",
            "docs/index.html",
        }
        if not targets and not in_scope:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        ext = path.suffix.lower()
        if ext == ".py":
            try:
                tokens = list(tokenize.generate_tokens(io.StringIO(text).readline))
            except tokenize.TokenError:
                continue
            for tok in tokens:
                if tok.type != tokenize.COMMENT:
                    continue
                line_no = tok.start[0]
                comment = tok.string.strip()
                if line_no == 1 and comment.startswith("#!"):
                    continue
                if comment.startswith(("# type:", "# noqa", "# pragma:")):
                    continue
                if PY_PHASE_COMMENT_PATTERN.match(comment) or PY_CODE_COMMENT_PATTERN.match(
                    comment
                ):
                    violations.append(
                        Violation(
                            "SUBZERO004",
                            rel,
                            line_no,
                            "Redundant or phase-narrating comment",
                            fix_msg,
                        )
                    )
        else:
            in_script = ext == ".js"
            for idx, line in enumerate(text.splitlines(), start=1):
                if ext == ".html":
                    if "<script" in line.lower():
                        in_script = True
                    if "</script" in line.lower():
                        in_script = False
                        continue
                if in_script and JS_NOISE_COMMENT_PATTERN.match(line):
                    violations.append(
                        Violation(
                            "SUBZERO004",
                            rel,
                            idx,
                            "Redundant or phase-narrating comment",
                            fix_msg,
                        )
                    )
    return violations


def _check_subzero005(root: Path, targets: Sequence[Path]) -> list[Violation]:
    violations: list[Violation] = []
    fix_msg = "Propagate the exception or return an explicit typed failure / NOT RUN state"
    for path in _iter_files(root, targets, frozenset({".py", ".sh"})):
        rel = _rel_path(root, path)
        if not targets and not rel.startswith("scripts/"):
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()
        if path.suffix.lower() == ".py":
            try:
                tree = ast.parse(text)
            except SyntaxError:
                tree = None
            if tree is not None:
                for node in ast.walk(tree):
                    if isinstance(node, ast.ExceptHandler) and _is_swallowed_except(node):
                        violations.append(
                            Violation(
                                "SUBZERO005",
                                rel,
                                node.lineno,
                                "Swallowed exception or synthetic pass fallback",
                                fix_msg,
                            )
                        )
        for idx, line in enumerate(lines, start=1):
            if SYNTHETIC_PASS_PATTERN.search(line):
                violations.append(
                    Violation(
                        "SUBZERO005",
                        rel,
                        idx,
                        "Swallowed exception or synthetic pass fallback",
                        fix_msg,
                    )
                )
    return violations


def _extract_md_targets(fn_node: ast.AST) -> list[str]:
    docs: list[str] = []
    for node in ast.walk(fn_node):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            val = node.value.strip()
            if val.endswith(".md") and " " not in val:
                docs.append(val)
    return docs


def _reads_markdown_file(fn_node: ast.FunctionDef, setup_md_docs: list[str]) -> str | None:
    calls: set[str] = set()
    for node in ast.walk(fn_node):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Attribute):
                calls.add(node.func.attr)
            elif isinstance(node.func, ast.Name):
                calls.add(node.func.id)
    if "write_text" in calls or "write" in calls:
        return None
    if not (calls & {"read_text", "open", "read"}):
        return None
    fn_docs = _extract_md_targets(fn_node)
    if fn_docs:
        return fn_docs[0]
    if setup_md_docs:
        return setup_md_docs[0]
    return None


def _exempt_loop_vars(fn_node: ast.FunctionDef) -> set[str]:
    exempt_vars: set[str] = set()
    for node in ast.walk(fn_node):
        if (
            isinstance(node, ast.For)
            and isinstance(node.target, ast.Name)
            and isinstance(node.iter, (ast.List, ast.Tuple))
        ):
                elts = [
                    elt.value.lower()
                    for elt in node.iter.elts
                    if isinstance(elt, ast.Constant) and isinstance(elt.value, str)
                ]
                if elts and all(
                    any(tok in val for tok in PROSE_PIN_EXEMPT_TOKENS) for val in elts
                ):
                    exempt_vars.add(node.target.id)
    return exempt_vars


def _has_exempt_prose_token(call: ast.Call, exempt_vars: set[str]) -> bool:
    for arg in call.args:
        if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
            lowered = arg.value.lower()
            if any(tok in lowered for tok in PROSE_PIN_EXEMPT_TOKENS):
                return True
        if isinstance(arg, ast.Name) and arg.id in exempt_vars:
            return True
    return False


def _check_subzero007(root: Path, targets: Sequence[Path]) -> list[Violation]:
    violations: list[Violation] = []
    fix_msg = "Test executable CLI, SQLite state, or formal model contracts instead"
    for path in _iter_files(root, targets, frozenset({".py"})):
        rel = _rel_path(root, path)
        if not rel.startswith("tests/") or not path.name.startswith("test_"):
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        try:
            tree = ast.parse(text)
        except SyntaxError:
            continue
        for cls_or_fn in tree.body:
            setup_docs: list[str] = []
            methods: list[ast.FunctionDef] = []
            if isinstance(cls_or_fn, ast.ClassDef):
                for member in cls_or_fn.body:
                    if isinstance(member, ast.FunctionDef):
                        if member.name == "setUp":
                            setup_docs = _extract_md_targets(member)
                        elif member.name.startswith("test_"):
                            methods.append(member)
            elif isinstance(cls_or_fn, ast.FunctionDef) and cls_or_fn.name.startswith(
                "test_"
            ):
                methods.append(cls_or_fn)

            for fn_node in methods:
                doc_label = _reads_markdown_file(fn_node, setup_docs)
                if not doc_label:
                    continue
                exempt_vars = _exempt_loop_vars(fn_node)
                for inner in ast.walk(fn_node):
                    if not isinstance(inner, ast.Call):
                        continue
                    if (
                        isinstance(inner.func, ast.Attribute)
                        and inner.func.attr in PROSE_ASSERT_METHODS
                        and not _has_exempt_prose_token(inner, exempt_vars)
                    ):
                        violations.append(
                            Violation(
                                "SUBZERO007",
                                rel,
                                inner.lineno,
                                f"Implementation/prose-pinning test on '{doc_label}'",
                                fix_msg,
                            )
                        )
    return violations


RULES: dict[str, RuleSpec] = {
    "SUBZERO001": RuleSpec("SUBZERO001", "Hardcoded or forbidden model slugs", _check_subzero001),
    "SUBZERO002": RuleSpec("SUBZERO002", "Unwrapped or forbidden gh CLI calls", _check_subzero002),
    "SUBZERO003": RuleSpec("SUBZERO003", "Direct writes to shared runtime state", _check_subzero003),
    "SUBZERO004": RuleSpec("SUBZERO004", "Redundant or phase-narrating comments", _check_subzero004),
    "SUBZERO005": RuleSpec("SUBZERO005", "Swallowed exceptions or synthetic exit-0 fallbacks", _check_subzero005),
    "SUBZERO006": RuleSpec("SUBZERO006", "Machine-local paths or unresolved skill links", _check_subzero006),
    "SUBZERO007": RuleSpec("SUBZERO007", "Prose-pinning unit tests on markdown docs", _check_subzero007),
    "SUBZERO008": RuleSpec("SUBZERO008", "Model/config/schema/agent drift", _check_subzero008),
    "SUBZERO009": RuleSpec("SUBZERO009", "Unsafe workflow interpolation or secret literals", _check_subzero009),
}


def run_lint(
    root: Path,
    rules: Sequence[str],
    targets: Sequence[Path],
) -> list[Violation]:
    violations: list[Violation] = []
    for rule_id in rules:
        spec = RULES[rule_id]
        violations.extend(spec.checker(root, targets))
    return sorted(violations, key=lambda v: (v.path, v.line, v.rule_id))


def _resolve_plan(
    args: argparse.Namespace,
) -> tuple[Path, list[str], list[Path]]:
    root = Path(args.root).resolve()
    target_paths = [Path(p) for p in args.paths]
    if args.rules:
        selected = [r.strip().upper() for r in args.rules.split(",") if r.strip()]
        unknown = [r for r in selected if r not in RULES]
        if unknown:
            raise ValueError(f"Unknown rule ID(s): {', '.join(unknown)}")
        return root, selected, target_paths
    if args.all or target_paths or root != ROOT_DIR:
        return root, list(RULES.keys()), target_paths
    hardened_targets = [root / rel for rel in PR1_CI_HARDENED_PATHS if (root / rel).exists()]
    return root, list(PR1_CI_ACTIVE_RULES), hardened_targets


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pinata Factory structural linter")
    parser.add_argument("paths", nargs="*", help="Files or directories to check")
    parser.add_argument("--root", default=str(ROOT_DIR), help="Repository root directory")
    parser.add_argument("--rules", default="", help="Comma-separated rule IDs (e.g. SUBZERO001,SUBZERO009)")
    parser.add_argument("--all", action="store_true", help="Run all rules SUBZERO001-SUBZERO009 across repo")
    parser.add_argument("--ci", action="store_true", help="Run PR-1 CI active rule profile")
    parser.add_argument("--json", action="store_true", help="Emit structured JSON output")
    parser.add_argument("--list-rules", action="store_true", help="Print supported rules and exit")
    parsed = parser.parse_args(list(argv) if argv is not None else None)

    if parsed.list_rules:
        for rule_id, spec in RULES.items():
            print(f"{rule_id}: {spec.summary}")
        return 0

    try:
        root, selected_rules, targets = _resolve_plan(parsed)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    violations = run_lint(root, selected_rules, targets)
    if parsed.json:
        print(
            json.dumps(
                {
                    "passed": len(violations) == 0,
                    "rules": selected_rules,
                    "violations": [v.to_dict() for v in violations],
                },
                indent=2,
            )
        )
    else:
        for violation in violations:
            print(violation.format())

    return 0 if not violations else 1


if __name__ == "__main__":
    sys.exit(main())
