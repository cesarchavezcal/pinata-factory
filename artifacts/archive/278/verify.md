# Verification Proof: Issue #278 (chore(models): clean allowlist, single-source config, and enforce role safety)

- **Target**: `artifacts/278/`
- **Workspace Branch**: `chore/278-model-allowlist-cleanup`
- **Risk Tier**: `high-risk` (modifies `models.allowed.yml` and `.agents/skills/` under ADR 0001)
- **Overall Verdict**: `PASS`

## 1. Auditor Independence Gate
- `models.yml` `builder`: `gemini-4-neon-medium`
- `models.yml` `auditor`: `gemini-4-neon-high`
- Verified: `auditor != builder` (`gemini-4-neon-high != gemini-4-neon-medium`).
- Reviewer Thread ID: `auditor-278-review`

## 2. Phase 4a Runtime Verification (`verify-<app>`)
- **Target Repo `verify-<app>` Status**: `NOT RUN: no verify-<app> skill in target repo` (`.agents/skills/` contains only `verify` and the `verify-app` stub; never falls back to hub copy).
- **UI Checks**: Not applicable (infrastructure, models allowlist, and linter rules; no UI source files modified).

## 3. Verification Commands Executed
1. **Model Configuration Invariants**:
   - Command: `python3 scripts/validate_models.py`
   - Result: `✓ models.yml is valid and synchronized` (`EXIT=0`).
2. **Subzero Factory Linter**:
   - Command: `python3 scripts/lint_factory.py`
   - Result: `✓ Lint check passed: 0 violations` (`EXIT=0`).
3. **PR Diff Scorer Model Check**:
   - Command: `python3 scripts/score_pr.py --check-model`
   - Result: `✓ Scorer model 'gemini-4-hydrogen-low' is valid and available.` (`EXIT=0`).
4. **Conventional Branch Check**:
   - Command: `python3 scripts/validate_conventions.py branch chore/278-model-allowlist-cleanup`
   - Result: `Branch 'chore/278-model-allowlist-cleanup' conforms to Conventional Branch.` (`EXIT=0`).
5. **Model Rules & Allowlist Tests**:
   - Command: `python3 -m unittest tests/test_models.py`
   - Result: `Ran 9 tests in 0.054s — OK` (`EXIT=0`).
6. **Interrogate Audit Tests**:
   - Command: `python3 -m unittest tests/test_interrogate_audit.py`
   - Result: `Ran 22 tests in 0.154s — OK` (`EXIT=0`).
7. **Full Factory Test Discovery**:
   - Command: `TMPDIR=/private/tmp python3 -m unittest discover tests`
   - Result: `Ran 486 tests in 26.048s — OK` (`EXIT=0`).

## 4. Auditor Findings
- **Findings**: 0 verified findings.
- **Verdict**: `PASS`.
