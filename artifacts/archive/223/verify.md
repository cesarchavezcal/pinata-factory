# Runtime Verification: Issue #223

## 1. Unit & Regression Test Evidence
- Command: `python3 -m unittest discover tests`
- Evidence: [test-evidence.txt](test-evidence.txt)
- Result: 408 tests ran, OK (0 failures, 0 errors).
- New Test Coverage: `tests/test_review_runner.py` (3 tests verifying `.agents/skills/review/SKILL.md` exists and is under 5 KB, model role `auditor` from `models.yml`, enforcement of `auditor != builder`, `verify-<app>` project check, dynamic loading of UI sub-skills `break-ui`, `match`, and `viewports`, autonomous review via `review-pr`, and risk-gated adversarial interrogation via `interrogate` with proofs to `verify.md` and `audit.json`).

## 2. Models Configuration & Synchronization
- Command: `python3 scripts/validate_models.py`
- Result: exitCode 0
- Active roles in `models.yml`:
  - builder: gemini-4-hydrogen-high
  - auditor: gemini-3.8-flash-high
  - planner: gemini-4-hydrogen-high
  - epic_planner: gemini-4-hydrogen-high
  - subagents: gemini-3.8-flash-low
  - scorer: gemini-4-hydrogen-low
  - briefer: gemini-3.8-flash-low

## 3. Phase 4a Runtime Verification
- Status: `NOT RUN: no verify-<app> skill in target repo`
- Reason: Hub repository contains generic template `verify-app`; project-specific verification skills live inside target repos.

## 4. Phase 4b Interrogate Audit
- Status: `SKIPPED (low-risk PR)`
- Reason: Issue #223 touches only runner documentation/skill (`.agents/skills/review/SKILL.md`) and tests (`tests/test_review_runner.py`), with zero modifications to protected paths.

## 5. Conventions Validation
- Branch: `feat/223-review-runner`
- Commit Message: `feat(runners): implement $review runner skill (#223)`
