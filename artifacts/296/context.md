# Context: Issue #296 — Switchable `gemini`, `grok`, and `gemini-grok` Model Templates

- **Issue**: [#296](https://github.com/cesarchavezcal/pinata-factory/issues/296) | **Brief**: `.factory/briefs/296.md` | **Plan**: `docs/planning/model_templates_plan.md`
- **Risk**: `high-risk` (`models.*`, `AGENTS.md`, `.agents/`, `scripts/` -> HITL Delivery Gate -> `WAIT FOR CÉSAR`)

## Recon Findings: Seams, Constants, Functions & Tests
1. **Allowlist & Interactive Indices (`models.allowed.yml`)**:
   - Append `grok-4.7-low`, `grok-4.7-high` after existing 10 Gemini slugs so `tests/test_models.py:266` (`1\n6\nY\n`) preserves 1-based indices.
2. **Lift Blanket `"grok"` Ban + Keep Legacy Rejected**:
   - `scripts/validate_models.py`: `FORBIDDEN_PATTERNS` (L21), `validate_models` (L45), `validate_config_sync` (L90), `scan_for_hardcoded_slugs` `excluded_files` (L303), `main` (L389); `map_model_to_antigravity_tier` (L169) already maps `-low`->`flash`, `-high`->`pro`.
   - `scripts/lint_factory.py`: `FORBIDDEN_PROVIDER_KEYWORDS` (L58), `_check_subzero001` (`is_registry` L308), `_check_subzero008` (L385), `PR1_CI_HARDENED_PATHS` (L153). Keep `MODEL_PROVIDERS_GROUP` (L52) with `grok` for hardcoded slug detection. Must pass `ruff` + `mypy --strict`.
   - `scripts/score_pr.py`: `FORBIDDEN_PATTERNS` (L29).
   - `scripts/review_pr.py`: `FORBIDDEN_MODELS` (L34), `resolve_and_validate_models` (L77).
   - `scripts/run_audit.py`: `FORBIDDEN_MODELS` (L47), `resolve_audit_models` (L79), `run_interrogate_audit` (L329). Keep `extra_review_model`/`advisory_findings` top-level (never in `reviewers`/`findings`) so `validate_pr_proof.py` & `classify_pr_risk.py` PASS gates stay intact.
3. **Critical Traps**:
   - Never write `grok-[0-9]`/`gemini-[0-9]` slugs in markdown (`AGENTS.md`, `.agents/`, `CONTEXT.md`) -> `SUBZERO001` & `scan_for_hardcoded_slugs` fail.
   - Update `tests/test_models.py:463` (`test_allowed_models_contains_only_gemini`).
   - Clear stale `extra_review` & `models.extraReview` when switching off `gemini-grok`.
