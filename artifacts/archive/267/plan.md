# Implementation Plan: Issue #267 — feat(models): support Grok, OpenAI, Cursor, and Anthropic in models.allowed.yml and $setup-models

## Requirements & Scope
1. Update `models.allowed.yml` to include the standard requested multi-provider tiers:
   - Gemini: `gemini-4-hydrogen-high`, `gemini-4-hydrogen-medium`, `gemini-4-hydrogen-low`, `gemini-3.8-flash-high`, `gemini-3.8-flash-medium`, `gemini-3.8-flash-low`
   - Grok: `grok-2`, `grok-beta`
   - OpenAI: `gpt-4o`, `gpt-4o-mini`
   - Anthropic: `claude-3-5-sonnet`, `claude-3-5-haiku`
   - Cursor: `cursor-small`
2. Update `scripts/validate_models.py`:
   - Replace blanket provider string prohibition in `models.allowed.yml` validation with strict whitelist adherence (`data[role]` must be in `allowed_models`).
   - Retain forbidden patterns for unapproved junk/deprecated strings or enforce that any role model must be an exact match from `models.allowed.yml`.
   - Preserve `scan_for_hardcoded_slugs` to ensure no model slugs are leaked into code or skills.
   - Preserve hard invariant `builder != auditor`.
3. Update `tests/test_models.py`:
   - Update tests that previously asserted `grok-4.7` or `cursor-small` were rejected by pattern to assert that unlisted models (e.g. `unauthorized-custom-model` or `unknown-provider-model`) are rejected.
   - Add test cases verifying multi-provider models from `models.allowed.yml` pass validation.
   - Verify `setup-models.sh` accepts multi-provider choices.
4. Run full test suite (`python3 -m unittest discover tests`) and `python3 scripts/validate_models.py`.

## Edge Cases
- `builder` and `auditor` assigned from same non-Gemini provider (e.g. `builder: gpt-4o`, `auditor: gpt-4o` must be rejected).
- `builder` and `auditor` from different models within same or different providers (e.g. `builder: gpt-4o`, `auditor: claude-3-5-sonnet` or `auditor: gpt-4o-mini` must pass).
- Case sensitivity and whitespace in model names.

## Test Plan
- Run `python3 scripts/validate_models.py`
- Run `python3 -m unittest tests/test_models.py`
- Run `python3 -m unittest discover tests`
