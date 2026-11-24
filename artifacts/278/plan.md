# Implementation Plan: Poteto Hardening PR 2 of 9 (Model Allowlist Cleanup, Config Single-Source & Role Safety)

## 1. Goal Description
Eliminate model configuration drift, non-Gemini slugs, positional indexing risks, max retry inconsistencies, and machine-local path literals across the factory, enforcing structural safety along the `/poteto-mode` ladder.

---

## 2. Invariants & Negative Constraints
1. **Gemini-Only Invariant**: The factory permits Gemini models only (no Claude, GPT, Grok, Argon, or Cursor).
2. **Auditor != Builder Invariant**: Preserved across all configurations and setup routines.
3. **Max Retries Invariant**: Strictly 1 rework attempt (`maxRetries: 1`).
4. **No Machine Paths**: All paths must use `Path.home()` or `shutil.which()`.
5. **ADR 0001 (HITL Delivery Gate)**: Modifying `models.allowed.yml`, `.factory/`, or `.agents/skills/` produces `WAIT FOR CÉSAR`.

---

## 3. Implementation Steps

### Step 1: `models.allowed.yml`
Purge non-Gemini models (`grok-*`, `gpt-*`, `claude-*`, `cursor-small`) from `models.allowed.yml`. Keep strictly verified Gemini slugs (Hydrogen and Neon tiers).

### Step 2: Synchronize Forbidden Model Patterns
Harmonize `FORBIDDEN_PATTERNS` across:
- `scripts/validate_models.py`
- `scripts/score_pr.py`
- `scripts/run_audit.py`
- `scripts/review_pr.py`
Set canonical pattern: `["argon", "claude", "gpt", "openai", "anthropic", "grok", "cursor"]`.

### Step 3: `scripts/setup-models.sh` & `.factory/config.json`
- In `scripts/setup-models.sh`, replace positional indexing (`ALLOWED_MODELS[2]`, `[3]`) with named role defaults.
- Align `.factory/config.json` to ensure clean synchronization with `models.yml`.

### Step 4: Unify `maxRetries: 1`
- In `.factory/work-item.schema.json:105-106`, set `maximum: 1` (replace `maximum: 2`).
- In `.agents/skills/implement-ticket/SKILL.md:24` and `.agents/skills/fix-bug/SKILL.md:27`, update diagrams and text from `max 2 retries` to `max 1 retry`.

### Step 5: `scripts/run_audit.py` Path Cleanup
Replace `Path("/Users/cesaradalbertochavezcalderon/.t3/bin/t3")` in `scripts/run_audit.py:128` with `Path.home() / ".t3" / "bin" / "t3"`.

### Step 6: Linter & Test Suite Updates
- Ensure `SUBZERO001`, `SUBZERO006`, and `SUBZERO008` in `scripts/lint_factory.py` pass cleanly.
- In `tests/test_models.py`, replace `test_validation_accepts_multiprovider_models` with `test_validation_rejects_non_gemini_models` asserting that non-Gemini slugs are rejected.
- Add test coverage for `maxRetries: 1` in `work-item.schema.json`.

---

## 4. Verification Plan
```bash
python3 scripts/validate_models.py
python3 scripts/lint_factory.py
python3 scripts/score_pr.py --check-model
python3 scripts/validate_conventions.py branch chore/278-model-allowlist-cleanup
TMPDIR=/private/tmp python3 -m unittest discover tests
```
