# Runtime Verification: Issue #222

## 1. Unit & Regression Test Evidence
- Command: `python3 -m unittest discover tests`
- Evidence: [test-evidence.txt](test-evidence.txt)
- Result: 405 tests ran, OK (0 failures, 0 errors).
- New Test Coverage: `tests/test_work_runner.py` (3 tests verifying `.agents/skills/work/SKILL.md` exists and is under 5 KB, model role `builder` from `models.yml`, consumption of `artifacts/<id>/plan.md`, pairing with `tdd` and on-demand `poteto-mode` page loading, output to `artifacts/<id>/test-evidence.txt`, and enforcement of the never-merge invariant).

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
- Reason: Issue #222 touches only runner documentation/skill (`.agents/skills/work/SKILL.md`) and tests (`tests/test_work_runner.py`), with zero modifications to protected paths.

## 5. Conventions Validation
- Branch: `feat/222-work-runner`
- Commit Message: `feat(runners): implement $work runner skill (#222)`
