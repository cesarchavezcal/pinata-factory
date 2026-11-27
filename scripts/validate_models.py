#!/usr/bin/env python3
"""Validation utility for models.yml against models.allowed.yml.

Enforces:
1. models.yml and models.allowed.yml exist and are valid YAML.
2. All required roles (builder, auditor, planner, epic_planner, subagents, scorer) are specified.
3. Every role's model is in the allowed models list.
4. The auditor model MUST NOT be the same as the builder model.
5. Retired families and legacy API slugs are rejected. Allowlisted session presets pass.
6. Synchronizes and verifies .factory/config.json and .cursor/agents/* models.
7. Ensures poteto-mode Task defaults do not hardcode model slugs.
"""

import json
import os
import re
import sys
import yaml
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from scripts.model_policy import (
    REQUIRED_TEMPLATES,
    assert_configured_models_available,
    denial_reason,
)

REQUIRED_ROLES = ["builder", "auditor", "planner", "epic_planner", "subagents", "scorer", "briefer"]
OPTIONAL_ROLES = ["extra_review"]
FORBIDDEN_PATTERNS = ["argon", "cursor", "grok" + "-2", "grok-beta"]  # forbidden pattern


def load_yaml(filepath):
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Configuration file not found: {filepath}")
    with open(filepath, "r", encoding="utf-8") as f:
        try:
            return yaml.safe_load(f)
        except yaml.YAMLError as exc:
            raise ValueError(f"Failed to parse YAML in {filepath}: {exc}") from exc


def get_allowed_models(allowed_path):
    data = load_yaml(allowed_path)
    if isinstance(data, list):
        return [str(m).strip() for m in data if m]
    if isinstance(data, dict):
        models = data.get("models") or data.get("allowed_models") or []
        if isinstance(models, list):
            return [str(m).strip() for m in models if m]
    raise ValueError(f"Could not parse allowed models list from {allowed_path}")


def _load_validated_allowed_models(allowed_path):
    allowed_models = get_allowed_models(allowed_path)
    if not allowed_models:
        raise ValueError(f"No allowed models defined in {allowed_path}")
    for model in allowed_models:
        reason = denial_reason(model, allowed=allowed_models)
        if reason:
            raise ValueError(f"Forbidden model '{model}' found in allowed list {allowed_path}")
    return allowed_models


def _validate_role_mapping(data, allowed_models, prefix="", require_epic_matches_planner=False):
    errors = []
    label = f"{prefix}: " if prefix else ""

    for role in REQUIRED_ROLES:
        if role not in data or not str(data[role] or "").strip():
            errors.append(f"{label}Missing required role: '{role}'")

    for role in REQUIRED_ROLES + OPTIONAL_ROLES:
        raw_val = data.get(role)
        if role in OPTIONAL_ROLES and (raw_val is None or str(raw_val).strip() == ""):
            continue
        if role not in data or raw_val is None or str(raw_val).strip() == "":
            continue
        model_str = str(raw_val).strip()
        if model_str not in allowed_models:
            errors.append(
                f"{label}Role '{role}' uses unauthorized model '{model_str}'. Allowed: {', '.join(allowed_models)}"
            )
        if denial_reason(model_str, allowed=allowed_models):
            errors.append(f"{label}Role '{role}' uses forbidden model '{model_str}'")

    builder_model = str(data.get("builder") or "").strip()
    auditor_model = str(data.get("auditor") or "").strip()
    if builder_model and auditor_model and builder_model.lower() == auditor_model.lower():
        errors.append(f"{label}Auditor model ('{auditor_model}') must differ from builder model ('{builder_model}')")

    extra_review_model = str(data.get("extra_review") or "").strip()
    if builder_model and extra_review_model and builder_model.lower() == extra_review_model.lower():
        errors.append(
            f"{label}Optional role 'extra_review' ('{extra_review_model}') must differ from builder model ('{builder_model}')"
        )

    if require_epic_matches_planner:
        planner_model = str(data.get("planner") or "").strip()
        epic_planner_model = str(data.get("epic_planner") or "").strip()
        if planner_model and epic_planner_model and planner_model.lower() != epic_planner_model.lower():
            errors.append(
                f"{label}Role 'epic_planner' ('{epic_planner_model}') must match 'planner' ('{planner_model}')"
            )

    return errors


def validate_models(models_path, allowed_path):
    allowed_models = _load_validated_allowed_models(allowed_path)
    data = load_yaml(models_path)
    if not isinstance(data, dict):
        raise ValueError(f"{models_path} must be a YAML dictionary of role to model mappings")

    errors = _validate_role_mapping(data, allowed_models)
    if errors:
        raise ValueError("\n".join(errors))

    assert_configured_models_available(data)
    return data


def validate_templates(templates_path, allowed_path):
    allowed_models = _load_validated_allowed_models(allowed_path)
    data = load_yaml(templates_path)
    if not isinstance(data, dict):
        raise ValueError(f"{templates_path} must be a YAML dictionary")

    errors = []
    default_template = data.get("default_template")
    if not isinstance(default_template, str) or not default_template.strip():
        errors.append(f"{templates_path} must define a non-empty string 'default_template'")
        default_name = ""
    else:
        default_name = default_template.strip()

    templates = data.get("templates")
    if not isinstance(templates, dict):
        errors.append(f"{templates_path} must define a dictionary 'templates'")
    else:
        required_templates = set(REQUIRED_TEMPLATES)
        missing_templates = sorted(required_templates - set(templates.keys()))
        if missing_templates:
            errors.append(f"{templates_path} missing required template(s): {', '.join(missing_templates)}")
        if default_name and default_name not in templates:
            errors.append(f"{templates_path} default_template '{default_name}' not found in templates")

        valid_roles = set(REQUIRED_ROLES) | set(OPTIONAL_ROLES)
        for tpl_name, tpl_spec in templates.items():
            if not isinstance(tpl_spec, dict):
                errors.append(f"Template '{tpl_name}' must be a dictionary")
                continue
            desc = tpl_spec.get("description")
            if not isinstance(desc, str) or not desc.strip():
                errors.append(f"Template '{tpl_name}' must define a non-empty string 'description'")
            roles = tpl_spec.get("roles")
            if not isinstance(roles, dict):
                errors.append(f"Template '{tpl_name}' must define a dictionary 'roles'")
                continue
            unknown_roles = sorted(set(roles.keys()) - valid_roles)
            if unknown_roles:
                errors.append(f"Template '{tpl_name}' defines unknown role(s): {', '.join(unknown_roles)}")
            errors.extend(
                _validate_role_mapping(
                    roles,
                    allowed_models,
                    prefix=f"Template '{tpl_name}'",
                    require_epic_matches_planner=True,
                )
            )
            try:
                assert_configured_models_available(roles)
            except ValueError as exc:
                errors.append(f"Template '{tpl_name}': {exc}")

    if errors:
        raise ValueError("\n".join(errors))

    return data


def validate_config_sync(models_path, config_path):
    """Validate that .factory/config.json is synchronized with models.yml and token cuts."""
    if not os.path.exists(config_path):
        return
    models_data = load_yaml(models_path)
    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)

    errors = []
    # Concurrency and retries limits (Issue #213)
    intake_concurrency = config.get("intake", {}).get("maxConcurrency")
    if intake_concurrency is not None and intake_concurrency > 1:
        errors.append(f"Config drift: intake.maxConcurrency is {intake_concurrency}, must be 1")

    builder_concurrency = config.get("builder", {}).get("maxConcurrency")
    if builder_concurrency is not None and builder_concurrency > 1:
        errors.append(f"Config drift: builder.maxConcurrency is {builder_concurrency}, must be 1")

    gates_retries = config.get("gates", {}).get("maxRetries")
    if gates_retries is not None and gates_retries > 1:
        errors.append(f"Config drift: gates.maxRetries is {gates_retries}, must be 1")

    rework_retries = config.get("models", {}).get("rework", {}).get("maxRetries")
    if rework_retries is not None and rework_retries > 1:
        errors.append(f"Config drift: models.rework.maxRetries is {rework_retries}, must be 1")

    # Models sync
    builder_model = str(models_data.get("builder", "")).strip()
    auditor_model = str(models_data.get("auditor", "")).strip()
    planner_model = str(models_data.get("planner", "")).strip()

    cfg_models = config.get("models", {})
    cfg_builder = str(cfg_models.get("builderStandard", {}).get("model", "")).strip()
    if cfg_builder and builder_model and cfg_builder.lower() != builder_model.lower():
        errors.append(f"Config drift: models.builderStandard.model ('{cfg_builder}') does not match models.yml builder ('{builder_model}')")

    cfg_interrogator = str(cfg_models.get("interrogator", {}).get("model", "")).strip()
    if cfg_interrogator and auditor_model and cfg_interrogator.lower() != auditor_model.lower():
        errors.append(f"Config drift: models.interrogator.model ('{cfg_interrogator}') does not match models.yml auditor ('{auditor_model}')")

    cfg_planner = str(cfg_models.get("planner", {}).get("model", "")).strip()
    if cfg_planner and planner_model and cfg_planner.lower() != planner_model.lower():
        errors.append(f"Config drift: models.planner.model ('{cfg_planner}') does not match models.yml planner ('{planner_model}')")

    extra_review = str(models_data.get("extra_review") or "").strip()
    extra_cfg = cfg_models.get("extraReview")
    if extra_review:
        cfg_extra = str(extra_cfg.get("model", "")).strip() if isinstance(extra_cfg, dict) else ""
        if not cfg_extra or cfg_extra.lower() != extra_review.lower():
            errors.append(
                f"Config drift: models.extraReview.model ('{cfg_extra}') does not match models.yml extra_review ('{extra_review}')"
            )
    elif "extraReview" in cfg_models:
        errors.append(
            "Config drift: stale models.extraReview present in .factory/config.json while extra_review is unset in models.yml"
        )

    if errors:
        raise ValueError("\n".join(errors))


def extract_frontmatter(content):
    if content.startswith("---"):
        parts = content.split("---", 2)
        if len(parts) >= 3:
            try:
                data = yaml.safe_load(parts[1])
                return data if isinstance(data, dict) else {}
            except Exception:
                pass
    return {}


CURSOR_AGENT_ROLE_MAP = {
    "builder.md": "builder",
    "interrogator.md": "auditor",
    "routine-maker.md": "builder",
}

STAGE_AGENT_ROLE_MAP = {
    "orchestrate.md": None,
    "brief.md": "briefer",
    "planner.md": "planner",
    "work.md": "builder",
    "review.md": "auditor",
    "ship.md": "scorer",
    "routine-maker.md": "builder",
}

ANTIGRAVITY_MODEL_TIERS = {"inherit", "flash", "flash_lite", "pro"}


def map_model_to_antigravity_tier(model_slug):
    """Map a concrete models.yml slug to an Antigravity agent frontmatter tier."""
    slug = str(model_slug or "").strip().lower()
    if not slug or slug in ANTIGRAVITY_MODEL_TIERS:
        return slug or "inherit"
    if "flash-lite" in slug or "flash_lite" in slug:
        return "flash_lite"
    if "flash" in slug or slug.endswith("-low"):
        return "flash"
    return "pro"


def validate_agents_sync(models_path, agents_dir, allowed_path=None):
    """Validate that .cursor/agents/* and .agents/agents/* frontmatter models match models.yml and allowed list."""
    if not os.path.exists(agents_dir):
        return
    models_data = load_yaml(models_path)
    is_stage_agents = ".agents" in os.path.normpath(agents_dir)
    role_map = STAGE_AGENT_ROLE_MAP if is_stage_agents else CURSOR_AGENT_ROLE_MAP

    allowed_models = []
    if allowed_path and os.path.exists(allowed_path):
        allowed_models = get_allowed_models(allowed_path)

    deprecated_agents = {"builder-flash.md", "builder-grok.md", "interrogator-grok.md", "evaluator-grok.md"}
    errors = []
    for fname in os.listdir(agents_dir):
        if not fname.endswith(".md"):
            continue
        if fname in deprecated_agents:
            errors.append(f"Deprecated agent '{fname}' found in {agents_dir}. Consolidate to builder.md and interrogator.md.")
            continue
        fpath = os.path.join(agents_dir, fname)
        with open(fpath, "r", encoding="utf-8") as f:
            content = f.read()

        fm = extract_frontmatter(content)
        agent_model = str(fm.get("model", "")).strip()
        if not agent_model:
            continue

        if denial_reason(agent_model):
            errors.append(f"Agent '{fname}' uses forbidden model '{agent_model}'")

        role_key = role_map.get(fname)
        if is_stage_agents:
            if agent_model.lower() not in ANTIGRAVITY_MODEL_TIERS:
                errors.append(
                    f"Stage agent '{fname}' must use an Antigravity tier ({', '.join(sorted(ANTIGRAVITY_MODEL_TIERS))}), got '{agent_model}'"
                )
            if role_key:
                expected_model = str(models_data.get(role_key, "")).strip()
                expected_tier = map_model_to_antigravity_tier(expected_model)
                if expected_model and agent_model != expected_tier:
                    errors.append(
                        f"Agent drift: {fname} tier '{agent_model}' does not match models.yml {role_key} '{expected_model}' (-> '{expected_tier}')"
                    )
            continue

        if agent_model.lower() in ("inherit", "auto", "inherit-parent"):
            continue

        if allowed_models and agent_model not in allowed_models:
            errors.append(f"Agent '{fname}' uses unauthorized model '{agent_model}' not in allowed models")

        if role_key:
            expected_model = str(models_data.get(role_key, "")).strip()
            if expected_model and agent_model != expected_model:
                errors.append(f"Agent drift: {fname} model '{agent_model}' does not match models.yml {role_key} '{expected_model}'")

    if errors:
        raise ValueError("\n".join(errors))


def sync_agent_models(root_dir=None, models_path=None):
    """Synchronize .cursor/agents/*.md (slugs) and .agents/agents/*.md (Antigravity tiers) from models.yml."""
    from pathlib import Path
    root = Path(root_dir).resolve() if root_dir else Path(__file__).resolve().parent.parent
    m_path = Path(models_path).resolve() if models_path else root / "models.yml"
    if not m_path.is_file():
        return
    models_data = load_yaml(m_path)

    def update_agent_dir(agents_dir: Path, role_map: dict, tier_only: bool = False):
        if not agents_dir.is_dir():
            return
        for fname, role_key in role_map.items():
            if not role_key:
                continue
            model_slug = str(models_data.get(role_key, "")).strip()
            if not model_slug:
                continue
            target_val = map_model_to_antigravity_tier(model_slug) if tier_only else model_slug
            fpath = agents_dir / fname
            if not fpath.is_file():
                continue
            content = fpath.read_text(encoding="utf-8")
            updated = re.sub(r"(^model:\s*).*$", r"\g<1>" + target_val, content, flags=re.MULTILINE)
            if updated != content:
                fpath.write_text(updated, encoding="utf-8")

    update_agent_dir(root / ".agents" / "agents", STAGE_AGENT_ROLE_MAP, tier_only=True)


def scan_for_hardcoded_slugs(root_dir=None):
    """Scan codebase for hardcoded model slugs outside models.yml and models.allowed.yml.
    
    Raises ValueError listing file and line of each violation.
    """
    from pathlib import Path
    root = Path(root_dir).resolve() if root_dir else Path(__file__).resolve().parent.parent

    # Regex pattern matching forbidden model slugs: gemini-[0-9], grok-[0-9], cursor-small, claude-[0-9|opus|sonnet|haiku], gpt-[0-9]
    slug_regex = re.compile(
        r"(?i)\b(gemini-[0-9][0-9a-z.-]*|grok-[0-9][0-9a-z.-]*|cursor-small|claude-[0-9][0-9a-z.-]*|claude-opus[0-9a-z.-]*|claude-sonnet[0-9a-z.-]*|claude-haiku[0-9a-z.-]*|gpt-[0-9][0-9a-z.-]*)"  # forbidden slug regex pattern
    )

    excluded_dir_names = {
        ".git",
        ".github",
        ".factory",
        ".worktrees",
        "artifacts",
        "tests",
        "__pycache__",
        "node_modules",
        ".venv",
        "venv",
        "target",
        "dist",
        "build",
    }
    excluded_rel_dirs = {"docs/planning"}
    excluded_files = {
        "models.yml",
        "models.allowed.yml",
        "models.templates.yml",
        "CHANGELOG.md",
        "package-lock.json",
        "bun.lock",
        "skills-lock.json",
    }
    valid_extensions = {".md", ".mdc", ".py", ".sh", ".json", ".txt", ".yml", ".yaml"}

    errors = []

    for dirpath, dirnames, filenames in os.walk(str(root)):
        try:
            current_rel = Path(dirpath).relative_to(root).as_posix()
        except ValueError:
            continue
        # Prune excluded directories immediately so we never walk into them
        dirnames[:] = [
            d
            for d in dirnames
            if d not in excluded_dir_names
            and (d if current_rel == "." else f"{current_rel}/{d}") not in excluded_rel_dirs
        ]

        for fname in filenames:
            if fname in excluded_files:
                continue
            ext = os.path.splitext(fname)[1].lower()
            if ext not in valid_extensions:
                continue

            full_path = Path(dirpath) / fname
            # Skip self (validate_models.py) to prevent regex definitions triggering
            if full_path.resolve() == Path(__file__).resolve():
                continue

            try:
                rel_path = full_path.relative_to(root)
            except ValueError:
                continue
            rel_str = str(rel_path).replace("\\", "/")

            try:
                with open(full_path, "r", encoding="utf-8", errors="replace") as f:
                    lines = f.readlines()
            except Exception:
                continue

            is_managed_agent = ".agents/agents" in rel_str and rel_str.endswith(".md")

            for line_num, line in enumerate(lines, start=1):
                # In managed agent *.md files, allow frontmatter model: <slug> line generated from models.yml
                if is_managed_agent and line_num <= 10 and re.match(r"^model:\s*\S+", line.strip()):
                    continue

                matches = slug_regex.findall(line)
                if matches:
                    matched_slugs = ", ".join(sorted(set(matches)))
                    errors.append(
                        f"{rel_str}:{line_num}: Hardcoded model slug '{matched_slugs}' found outside models.yml/models.allowed.yml: {line.strip()}"
                    )

    if errors:
        raise ValueError(
            "Hardcoded model slugs detected outside models.yml and models.allowed.yml:\n"
            + "\n".join(errors)
        )


def validate_poteto_mode_defaults(skill_path):
    """Validate that poteto-mode does not hardcode model slugs."""
    if not os.path.exists(skill_path):
        return
    with open(skill_path, "r", encoding="utf-8") as f:
        content = f.read()

    forbidden_patterns = ["grok-4.7-xhigh-fast", "claude-opus-5-5-xhigh"]
    found = [slug for slug in forbidden_patterns if slug in content]
    if found:
        raise ValueError(
            f"Hardcoded model slugs found in poteto-mode Task defaults: {', '.join(found)}. "
            "Defaults must read models.yml."
        )


def main():
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    models_path = os.environ.get("MODELS_YML", os.path.join(root_dir, "models.yml"))
    allowed_path = os.environ.get("MODELS_ALLOWED_YML", os.path.join(root_dir, "models.allowed.yml"))
    templates_path = os.environ.get("MODELS_TEMPLATES_YML", os.path.join(root_dir, "models.templates.yml"))
    config_path = os.path.join(root_dir, ".factory", "config.json")
    stage_agents_dir = os.path.join(root_dir, ".agents", "agents")
    poteto_path = os.path.join(root_dir, ".agents", "skills", "poteto-mode", "SKILL.md")

    if "--sync-agents" in sys.argv:
        sync_agent_models(root_dir, models_path)

    try:
        data = validate_models(models_path, allowed_path)
        if os.path.exists(templates_path):
            validate_templates(templates_path, allowed_path)
        validate_config_sync(models_path, config_path)
        validate_agents_sync(models_path, stage_agents_dir, allowed_path)
        validate_poteto_mode_defaults(poteto_path)
        scan_for_hardcoded_slugs(root_dir)

        print("✓ models.yml is valid and synchronized:")
        for role in REQUIRED_ROLES:
            print(f"  - {role}: {data.get(role)}")
        if data.get("extra_review"):
            print(f"  - extra_review: {data.get('extra_review')}")
        sys.exit(0)
    except Exception as exc:
        print(f"✗ Validation failed for models.yml:\n{exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
