# Runtime Verification: Issue #220

## 1. Unit & Regression Test Evidence
- Command: `python3 -m unittest discover tests`
- Evidence: [test-evidence.txt](test-evidence.txt)
- Result: 399 tests ran, OK (0 failures, 0 errors).
- New Test Coverage: `tests/test_shared_rules_and_skill_index.py` (4 tests verifying `docs/shared-rules.md` presence and required sections, model role resolution invariant, `SKILL-INDEX.md` presence at root, and full coverage of global hub and project skills).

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
- Reason: The factory hub repository does not maintain an application runtime verification skill (only client projects require `verify-<app>`).

## 4. Phase 4b Interrogate Audit
- Status: `SKIPPED (low-risk PR)`
- Reason: Issue #220 touches only documentation (`docs/shared-rules.md`, `SKILL-INDEX.md`) and tests (`tests/test_shared_rules_and_skill_index.py`). Per the Subzero Risk Classification model, Phase 4b adversarial interrogation is skipped for low-risk changes.

## 5. Conventions Validation
- Branch: `feat/220-shared-rules-and-skill-index`
- Commit Message: `feat(runners): author shared rules file and skill index (#220)`
