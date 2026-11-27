# Plan: Issue #292 — Provider model presets

## Files
- `models.templates.yml`: replace `grok` and `gemini-grok` with `claude`, `codex`, and `hybrid`. Keep `gemini` as default.
- `models.allowed.yml`: add the session slugs those presets use. Keep existing Gemini and Grok 4.7 entries.
- `scripts/model_policy.py`: one deny function for legacy ids versus allowlisted session models.
- `scripts/validate_models.py`, `scripts/setup-models.sh`: require the four presets, add `--detect`, stop when `FACTORY_UNAVAILABLE_MODELS` hits a chosen role.
- `scripts/score_pr.py`, `scripts/review_pr.py`, `scripts/run_audit.py`, `scripts/lint_factory.py`: same policy, so preset files are not rejected and legacy ids still fail.
- `AGENTS.md`, `.agents/rules/factory.md`, `.agents/skills/setup-models/SKILL.md`, `README.md`, `docs/setup.md`, `CONTEXT.md`, `.factory/config.json`, `.github/workflows/ci.yml`.

## Tests
- Four presets validate and `builder == auditor` fails.
- `--template claude` with the auditor slug marked unavailable exits non-zero and does not write `models.yml`.
- `--detect` with no session directory exits non-zero even if paid API key variables are set. One session selects that preset. Two sessions select `hybrid`.

## Verification
- `python3 -m unittest` on the model, score, review, and lint suites.
- `python3 scripts/validate_models.py` and `python3 scripts/lint_factory.py`.
- `verify-app` is the hub stub with no launch command. Runtime proof is the unit suite.

## Don't touch
WorktreeManager and skill pruning.
