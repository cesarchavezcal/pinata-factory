# Runtime Verification: Issue #224

## 1. Unit & Regression Test Evidence
- Command: `python3 -m unittest discover tests`
- Evidence: [test-evidence.txt](test-evidence.txt)
- Result: 411 tests ran, OK (0 failures, 0 errors).
- New Test Coverage: `tests/test_ship_runner.py` (3 tests verifying `.agents/skills/ship/SKILL.md` exists and is under 5 KB, model role `scorer` from `models.yml`, integration with `merge-risk` and `scripts/merge_risk.py`, 5-dimension scoring, strict 100% green CI gate for low-risk, prohibition of branch deletion `--delete-branch`, mandatory halt with `WAIT FOR CÉSAR` on medium/high-risk, and artifact output `merge-risk.json`).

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
- Reason: Issue #224 touches only runner skill documentation (`.agents/skills/ship/SKILL.md`) and unit tests (`tests/test_ship_runner.py`), with zero modifications to protected paths.

## 5. Conventions Validation
- Branch: `feat/224-ship-runner`
- Commit Message: `feat(runners): implement $ship runner skill (#224)`
