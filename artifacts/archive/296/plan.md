# Plan Specification: Issue #296 — Switchable `gemini`, `grok`, and `gemini-grok` Model Templates

**Issue**: [#296](https://github.com/cesarchavezcal/pinata-factory/issues/296)
**Brief**: `.factory/briefs/296.md`
**Approved Design**: `docs/planning/model_templates_plan.md`
**Status**: Ready for Build (`$work`)
**Risk Tier**: `high-risk` (modifies `models.allowed.yml`, `models.templates.yml`, `AGENTS.md`, `.agents/rules/factory.md`, `.agents/agents/review.md`, `.agents/skills/setup-models/SKILL.md`, `scripts/` -> HITL Delivery Gate -> `WAIT FOR CÉSAR`)

---

## Problem Statement & Solution

Currently Pinata Factory enforces Gemini-only model selection and bans `"grok"` across validators, linters, scorer, reviewer, and audit scripts. Introducing three named **Model Templates** (`gemini`, `grok`, and `gemini-grok`) in `models.templates.yml` with allowlisted `grok-4.7-low` and `grok-4.7-high` slugs enables on-demand switching via `./scripts/setup-models.sh --template <name>` or `$setup-models` while preserving `gemini` as the default `models.yml`, enforcing `auditor != builder` and `extra_review != builder`, keeping `strictZeroCost`, and keeping `extra_review` strictly advisory and non-gating.

All open questions and glossary updates (`CONTEXT.md`: **Model Role** + **Model Template**) are resolved. Zero further questions remain.

---

## Template Matrix (Authoritative Mapping)

| Role (`models.yml`) | Mode | `gemini` (default) | `grok` | `gemini-grok` |
|---|---|---|---|---|
| `planner` | plan | `gemini-4-neon-xhigh` | `grok-4.7-high` | `gemini-4-neon-xhigh` |
| `epic_planner` | plan | `gemini-4-neon-xhigh` | `grok-4.7-high` | `gemini-4-neon-xhigh` |
| `builder` | build | `gemini-4-neon-medium` | `grok-4.7-low` | `gemini-4-neon-medium` |
| `auditor` | review | `gemini-4-neon-high` | `grok-4.7-high` | `gemini-4-neon-high` |
| `scorer` | ship | `gemini-4-hydrogen-low` | `grok-4.7-low` | `grok-4.7-low` |
| `subagents` | subagents | `gemini-4-neon-low` | `grok-4.7-low` | `grok-4.7-low` |
| `briefer` | brief | `gemini-4-neon-low` | `grok-4.7-low` | `grok-4-neon-low` |
| `extra_review` *(optional)* | extra review pass | *(omitted)* | *(omitted)* | `grok-4.7-high` *(advisory, non-gating)* |

---

## Implementation Plan (TDD Vertical Slices)

### Slice 1: Model Allowlist, Template Registry & Sync Manifest

1. **`models.allowed.yml` [MODIFY]**
   - Append `# Grok models`, `- grok-4.7-low`, `- grok-4.7-high` **at the end** of `models:` after the 10 existing Gemini models.
   - *Constraint*: Preserving lines 5–14 keeps 1-based indices `1` (`gemini-4-hydrogen-low`) and `6` (`gemini-3.8-flash-high`) intact for `tests/test_models.py:test_setup_script_interactive` (`b"1\n6\nY\n"`).

2. **`models.templates.yml` [NEW]**
   - Create declarative registry at repo root with `default_template: gemini` and `templates:` (`gemini`, `grok`, `gemini-grok`), each defining `description` and `roles` matching the Template Matrix above with per-mode rationale comments.
   - Keep `extra_review` omitted from `gemini` and `grok`, and set `extra_review: grok-4.7-high` in `gemini-grok`.

3. **`.factory/template-sync.json` [MODIFY]**
   - Add `"models.templates.yml"` to `managedPaths` (keep `"models.yml"` and `".factory/config.json"` in `preserveLocalPaths`).

4. **`scripts/classify_pr_risk.py` [MODIFY]**
   - Add `"models.templates.yml"` to `HIGH_RISK_EXACT_FILES` (lines 58–63) alongside `"models.yml"` and `"models.allowed.yml"` so template edits trigger `high-risk` (`WAIT FOR CÉSAR`).

5. **`models.yml` [KEEP DEFAULT `gemini`]**
   - Ensure the committed `models.yml` retains the `gemini` template role values with no `extra_review` key.

---

### Slice 2: Validation & Structural Linting (`scripts/validate_models.py`, `scripts/lint_factory.py`)

> **Code Hygiene Invariant**: All Python edits in `scripts/` and `tests/` MUST avoid `SUBZERO004` phase comments (`# 1. ...`, `# Phase ...`) and `SUBZERO005` swallowed exceptions. `scripts/lint_factory.py` and `tests/test_lint_factory.py` MUST pass `ruff check` and `mypy --strict --explicit-package-bases` (CI lines 118–119).

1. **`scripts/validate_models.py` [MODIFY]**
   - Add `OPTIONAL_ROLES = ["extra_review"]`.
   - Update `FORBIDDEN_PATTERNS` (line 21) from `["argon", "claude", "gpt", "openai", "anthropic", "grok", "cursor"]` to `["argon", "claude", "gpt", "openai", "anthropic", "cursor", "grok-2", "grok-beta"]`.
   - Update `validate_models(models_path, allowed_path)` (lines 45–87):
     - Validate all `REQUIRED_ROLES` are present and non-empty.
     - Validate every role in `REQUIRED_ROLES` and every non-empty role in `OPTIONAL_ROLES` (`extra_review`) is in `allowed_models` and contains no `FORBIDDEN_PATTERNS`. Ignore blank/null `extra_review` if unset.
     - Enforce case-insensitive `auditor != builder`, and when `extra_review` is set, enforce case-insensitive `extra_review != builder`.
   - Update `validate_config_sync(models_path, config_path)` (lines 90–135):
     - Read optional `extra_review = str(models_data.get("extra_review") or "").strip()`.
     - If `extra_review` is set, verify `cfg_models.get("extraReview", {}).get("model")` exists and matches `extra_review` (case-insensitively).
     - If `extra_review` is unset, fail with drift error if stale `"extraReview"` key remains in `cfg_models`.
   - Add `validate_templates(templates_path, allowed_path)`:
     - Load `models.templates.yml` and `allowed_models` (checking `FORBIDDEN_PATTERNS` on `allowed_models`).
     - Verify top-level dict has non-empty string `default_template`, dict `templates` containing `default_template` and `{"gemini", "grok", "gemini-grok"}`.
     - For each template: verify `description` (non-empty str) and `roles` (dict); require all `REQUIRED_ROLES`; reject unknown role keys outside `REQUIRED_ROLES + OPTIONAL_ROLES`; verify all present role values are in `allowed_models` and free of `FORBIDDEN_PATTERNS`; enforce `auditor != builder`, `extra_review != builder` (when present), and `epic_planner == planner`.
   - Update `scan_for_hardcoded_slugs(root_dir)` (line 303):
     - Add `"models.templates.yml"` to `excluded_files`.
     - Keep `grok-[0-9]` in `slug_regex` (line 284) so hardcoded `grok-4.7-*` slugs outside registry files remain flagged.
   - Update `main()` (lines 389–413):
     - Resolve `templates_path = os.environ.get("MODELS_TEMPLATES_YML", os.path.join(root_dir, "models.templates.yml"))`.
     - Run `validate_templates(templates_path, allowed_path)` whenever `os.path.exists(templates_path)`.
     - Print `extra_review` in summary output when set.

2. **`scripts/lint_factory.py` [MODIFY]**
   - Keep `MODEL_PROVIDERS_GROUP = "gemini|grok|claude|gpt"` (line 52) so `SLUG_PATTERN` continues flagging hardcoded `grok-*` slugs outside model registries.
   - Update `FORBIDDEN_PROVIDER_KEYWORDS` (lines 58–66) to replace `"grok"` with `"grok-2"`, `"grok-beta"` (preserving `"argon"`, `"claude"`, `"gpt"`, `"openai"`, `"anthropic"`, `"cursor"`).
   - Add `OPTIONAL_ROLES = ("extra_review",)` and append `"models.templates.yml"` to `PR1_CI_HARDENED_PATHS` (lines 153–169).
   - In `_check_subzero001`:
     - Update `is_registry = rel in {"models.yml", "models.allowed.yml", "models.templates.yml"}` (line 308).
     - Update fix/error strings (lines 299–300, 322) from `"non-Gemini"` to `"forbidden"`.
   - In `_check_subzero008`:
     - Validate optional `extra_review` in `models.yml` (if non-empty, must be in `allowed_models` and differ from `builder`).
     - Validate `.factory/config.json` `models.extraReview` matches `models.yml` `extra_review` when set, and flag drift if stale `extraReview` exists when `extra_review` is unset.
     - When `want("models.templates.yml")` and `(root / "models.templates.yml").is_file()`, validate `default_template` and every template's roles against `allowed_models` and `auditor != builder` / `extra_review != builder`.

---

### Slice 3: Policy, Scoring, Review & Audit Scripts

1. **`scripts/score_pr.py` [MODIFY]**
   - Update `FORBIDDEN_PATTERNS` (line 29) to `["argon", "claude", "gpt", "openai", "anthropic", "cursor", "grok-2", "grok-beta"]`.
   - Keep `load_allowed_models()` check in `check_scorer_availability()` (lines 97–101) so `grok-4.7-low` passes while unlisted models (e.g. `grok-4.6`, `grok-2`, `grok-beta`) fail with `ScorerConfigError`.

2. **`scripts/review_pr.py` [MODIFY]**
   - Update `FORBIDDEN_MODELS` (line 34) to `["argon", "claude", "gpt", "openai", "anthropic", "cursor", "grok-2", "grok-beta"]`.
   - Update `resolve_and_validate_models(repo_root)` (lines 77–141):
     - Resolve optional `extra_review = str(models_data.get("extra_review") or "").strip()`.
     - When non-empty: check against `FORBIDDEN_MODELS`, enforce `extra_review.lower() != builder.lower()` (raising `ModelConfigurationError`), and verify `extra_review in allowed_names` when `models.allowed.yml` exists.
     - Include `"extra_review": extra_review` in the returned dict when non-empty.
   - Update `main()` JSON `output_data["models"]` (lines 671–674) to include `"extra_review": models["extra_review"]` when present (purely informational; never modifies `evaluate_review` verdict).

3. **`scripts/run_audit.py` [MODIFY]**
   - Update `FORBIDDEN_MODELS` (line 47) to `["argon", "claude", "gpt", "openai", "anthropic", "cursor", "grok-2", "grok-beta"]`.
   - Update `resolve_audit_models(models_path, repo_root, auditor_override)` (lines 79–123):
     - Resolve optional `extra_review = str(data.get("extra_review") or "").strip()`.
     - Validate `builder`, `auditor`, and non-empty `extra_review` against `FORBIDDEN_MODELS`.
     - If `(root / "models.allowed.yml").is_file()` (or sibling `m_path.parent / "models.allowed.yml"`), check `builder`, `auditor`, and non-empty `extra_review` against `models.allowed.yml` (preserving compatibility for temp-dir unit tests without `models.allowed.yml`).
     - Enforce `extra_review.lower() != builder.lower()` when `extra_review` is non-empty.
     - Include `"extra_review": extra_review` in return dict when non-empty.
   - Update `run_interrogate_audit(...)` (lines 329–580):
     - Add optional parameters `extra_review_model: Optional[str] = None` and `advisory_findings: Optional[List[Any]] = None`.
     - Resolve effective advisory model `(extra_review_model or models.get("extra_review") or "").strip()`; validate against `FORBIDDEN_MODELS`, `!= builder_model`, and `models.allowed.yml` (if present).
     - **Non-Gating Contract**: Store `"extra_review_model"` and `"advisory_findings"` strictly as top-level keys on `proof_data` (`audit.json`) and the returned dict when `effective_extra_review` is set or `advisory_findings` is non-empty. NEVER append `extra_review` entries into `active_reviewers` (`reviewers`) or `verified_breaking_findings` (`findings`), because `scripts/validate_pr_proof.py` (lines 280–283) and `scripts/classify_pr_risk.py` (lines 447–490) enforce that `reviewers` match `auditor` and `findings` are empty on `PASS`. Thus `advisory_findings` can never flip `PASS` to `FAIL`.

---

### Slice 4: On-Demand Template Switching (`scripts/setup-models.sh`)

Update `scripts/setup-models.sh` preserving existing `--defaults`, explicit role flags, and interactive TTY/`pty` flows (`test_setup_script_interactive`):

1. **CLI Flags & Discovery**:
   - Define `TEMPLATES_FILE="$ROOT_DIR/models.templates.yml"`.
   - Add `--list-templates`: parse `models.templates.yml` and current `models.yml` (if present) via `python3`, determine active template by matching all `REQUIRED_ROLES` + normalized `extra_review`, print each template name, `(active)` / `(default)` markers, description, and role table, and exit `0`. Fail non-zero if `models.templates.yml` is missing.
   - Add `--template <name>`: require non-empty argument; fail fast (`exit 1`) on missing `models.templates.yml` or unknown `<name>` BEFORE writing `models.yml` or `.factory/config.json`.
   - Add `--extra-review <model>` (and `--extra_review <model>`): require argument when flag is passed; allow explicit override (or `""` to clear).
   - Update `--help` output to document `--list-templates`, `--template`, and `--extra-review`.

2. **Role Resolution Precedence & Stale Cleanup**:
   - When `--template <name>` is given, populate ALL roles (`CHOSEN_BUILDER`, `CHOSEN_AUDITOR`, `CHOSEN_PLANNER`, `CHOSEN_EPIC_PLANNER`, `CHOSEN_SUBAGENTS`, `CHOSEN_SCORER`, `CHOSEN_BRIEFER`, `CHOSEN_EXTRA_REVIEW`) directly from that template (`CHOSEN_EXTRA_REVIEW=""` if omitted by template — never inherit stale `extra_review` from prior `models.yml`), then apply any explicit CLI role overrides (`--builder`, ..., `--extra-review`) if supplied.
   - When `--defaults` is given, if `models.templates.yml` exists, apply `default_template` (`gemini`) and set `APPLIED_TEMPLATE="$default_template"` (with empty `CHOSEN_EXTRA_REVIEW`); otherwise keep git `HEAD` fallback.
   - When neither `--template` nor `--defaults` is given, preserve existing `select_model` interactive / flag behavior (leaving `CHOSEN_EXTRA_REVIEW` empty unless `--extra-review` was passed).
   - Validate `CHOSEN_EXTRA_REVIEW` when non-empty: must pass `is_allowed "$CHOSEN_EXTRA_REVIEW"` and differ case-insensitively from `CHOSEN_BUILDER`.

3. **Write & Synchronize**:
   - Write `models.yml` with `# Template: $APPLIED_TEMPLATE` header line when applied from a template (`--template` or `--defaults`), followed by the 7 required roles, and append `extra_review: $CHOSEN_EXTRA_REVIEW` ONLY when non-empty.
   - Sync `.factory/config.json`: update `builderStandard`, `builderComplex`, `rework`, `verifier`, `interrogator`, `planner`; when `CHOSEN_EXTRA_REVIEW` is non-empty set `models["extraReview"] = {"pool": "AGY_FAST", "providerInstanceId": "antigravity", "model": extra_review, "role": "advisory-review"}`; when empty execute `models.pop("extraReview", None)` so stale `extraReview` is cleanly removed.
   - Sync `.agents/agents/*.md` via `sync_agent_models(root, os.path.join(root, 'models.yml'))` (`map_model_to_antigravity_tier` already maps `*-low` to `flash` and `*-high` to `pro`).
   - Run `python3 "$ROOT_DIR/scripts/validate_models.py"` as final check.

---

### Slice 5: Skills, Agents, Rules & Changelog

> **Markdown Slug Rule (`SUBZERO001` & `scan_for_hardcoded_slugs`)**: NEVER write concrete hyphen-digit model slugs (such as `grok-4.7-low`, `grok-4.7-high`, `grok-2`, or `gemini-4-*`) inside `.agents/` markdown, `AGENTS.md`, or `CONTEXT.md`. Refer to `"Grok 4.7"` (space, no hyphen-digit), template names (`gemini`, `grok`, `gemini-grok`), and `models.yml` / `models.templates.yml` / `models.allowed.yml`.

1. **`.agents/skills/setup-models/SKILL.md` [MODIFY]**
   - Document `--list-templates`, `--template <gemini|grok|gemini-grok>`, `--extra-review <model>`, optional non-gating `extra_review` role, and interactive template-switching via `$setup-models` without hardcoding model slugs.
2. **`.agents/agents/review.md` [MODIFY]**
   - Document optional `extra_review` advisory pass after primary `auditor` interrogation when `extra_review` is configured in `models.yml`, recording findings under `extra_review_model` / `advisory_findings` in `audit.json` strictly as non-gating suggestions. Preserve frontmatter (`role: auditor`, `skills:` list).
3. **`AGENTS.md` & `.agents/rules/factory.md` [MODIFY]**
   - Update Model Configuration & Invariants sections: replace Gemini-only wording with allowlisted Gemini + Grok 4.7 templates (`models.templates.yml`), note optional non-gating `extra_review` (`!= builder`), and preserve strict prohibition on Claude, GPT, OpenAI, Anthropic, Cursor, Argon, legacy Grok, and paid API keys (`strictZeroCost: true`).
4. **`CHANGELOG.md` [MODIFY via CLI]**
   - Run `python3 scripts/update_changelog.py --type feat --issue 296 --summary "Add switchable gemini, grok, and gemini-grok model templates with optional advisory extra_review"`.

---

### Slice 6: Automated Unit Tests (`SUBZERO007`-Compliant)

1. **`tests/test_models.py` [MODIFY]**
   - Update `test_allowed_models_file_exists_and_valid`: assert `grok-4.7-low` and `grok-4.7-high` are in `allowed`, while `grok-2`, `grok-beta`, `gpt-4o`, `claude-3-5-sonnet`, `cursor-small`, `unauthorized-custom-model` remain absent.
   - Update `test_validation_rejects_non_gemini_models` (to `test_validation_rejects_forbidden_and_legacy_models`) keeping `gpt-4o`, `claude-3-5-sonnet`, `grok-2`, `grok-beta`, `cursor-small` rejected, and add test verifying `grok-4.7-*` and valid `extra_review` pass while `extra_review == builder` or unlisted `extra_review` fail.
   - Update `TestPotetoHardeningModelRules.test_allowed_models_contains_only_gemini` (lines 463–467) to validate every allowlisted slug starts with `"gemini-"` or `"grok-4.7-"`.
   - Add tests for `validate_templates()` (valid `models.templates.yml`, rejection of unknown roles, unallowlisted models, `auditor == builder`, `extra_review == builder`, `epic_planner != planner`) and `validate_config_sync()` (matching `extraReview` vs stale `extraReview` failure).
   - Add CLI tests for `scripts/setup-models.sh`: `--list-templates` (active marker), `--template grok`, `--template gemini-grok` (`extra_review` in `models.yml`, `models.extraReview` in `.factory/config.json`, `# Template: gemini-grok`), `--template gemini` (clean removal of `extra_review` and `models.extraReview`), `--extra-review <model>`, and invalid `--template nope` non-zero failure preserving prior files. Restore default `gemini` state after tests.
2. **`tests/test_lint_factory.py` [MODIFY]** (keep `ruff` + `mypy --strict` clean)
   - Add test coverage confirming `SUBZERO001` accepts allowlisted Grok 4.7 slugs inside `models.allowed.yml` / `models.templates.yml` while rejecting `grok-2` / `grok-beta` in registries and hardcoded `grok-4.7-low` outside registries, and `SUBZERO008` flags stale `models.extraReview` drift.
3. **`tests/test_score_pr.py` [MODIFY]**
   - Add tests verifying `check_scorer_availability("grok-4.7-low")` and `score_pr_diff(..., scorer_model="grok-4.7-low")` succeed while `grok-2`, `grok-beta`, `claude`, `gpt`, `cursor`, `argon` remain rejected.
4. **`tests/test_interrogate_audit.py` [MODIFY]**
   - Add tests verifying `resolve_audit_models()` accepts `grok-4.7-low`/`grok-4.7-high` and optional `extra_review`, rejects `extra_review == builder` and `grok-2`/`grok-beta`, and `run_interrogate_audit()` persists `extra_review_model` + `advisory_findings` in `audit.json` without flipping a `PASS` verdict to `FAIL` (and passes `classify_pr_risk.compute_merge_verdict` + `validate_pr_proof.validate_pr_proof`).
5. **`tests/test_review_pr.py` [MODIFY]**
   - Add tests verifying `resolve_and_validate_models()` accepts `grok-4.7-*` and optional `extra_review != builder`, while rejecting `extra_review == builder` and legacy `grok-2` / `grok-beta`.

---

## Out of Scope / Don't Touch
- Never allow Claude, GPT, OpenAI, Anthropic, Cursor, Argon, or legacy/unallowlisted Grok (`grok-2`, `grok-beta`, `grok-4.7-xhigh-fast`).
- Never relax `auditor != builder` or `extra_review != builder`.
- Keep `gemini` as the default `models.yml` committed on the branch.
- Do not modify `tests/test_quickstart_and_init.py` or `README.md` unless strictly needed (`README.md` has no `- \`grok-4.7\`` bullet so `test_quickstart_and_init.py` stays green).
- Never auto-merge (ADR 0001 HITL Delivery Gate -> `WAIT FOR CÉSAR`), never pass `--delete-branch`, never post comments on issues or PRs.

---

## Verification Plan (Record in `artifacts/296/test-evidence.txt`)

```bash
ruff check scripts/lint_factory.py tests/test_lint_factory.py tests/test_formal_smoke.py
mypy --strict --explicit-package-bases scripts/lint_factory.py tests/test_lint_factory.py tests/test_formal_smoke.py
python3 scripts/validate_models.py
python3 scripts/lint_factory.py
python3 scripts/score_pr.py --check-model
python3 -m unittest discover tests
```

CLI smoke sequence (restoring `gemini` default at the end):
```bash
./scripts/setup-models.sh --list-templates
./scripts/setup-models.sh --template grok
./scripts/setup-models.sh --template gemini-grok
./scripts/setup-models.sh --template gemini
python3 scripts/validate_models.py && python3 scripts/lint_factory.py
```
