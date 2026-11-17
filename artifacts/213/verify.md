# Runtime Verification: Issue #213

## 1. Unit & Regression Test Evidence
- Command: `python3 -m unittest discover -s tests -p "test_*.py"`
- Evidence: [test-evidence.txt](test-evidence.txt)
- Result: 382 tests ran in 39.818s, OK (0 failures, 0 errors).
- New Test Coverage: `tests/test_risk_gated_audit.py` (10 tests covering low-risk skips interrogate, high-risk halts with WAIT FOR CÉSAR, auditor != builder enforcement, maxRetries: 1, validate-models config drift detection, and run_log token schema extensions).

## 2. Models Configuration & Synchronization
- Command: `python3 scripts/validate_models.py`
- Result: exitCode 0
- Models configuration:
  - builder: gemini-4-hydrogen-high
  - auditor: gemini-3.8-flash-high
  - planner: gemini-4-hydrogen-high
  - epic_planner: gemini-4-hydrogen-high
  - subagents: cursor-small
  - scorer: gemini-4-hydrogen-low

## 3. Phase 4a Runtime Verification
- Status: `NOT RUN: no verify-<app> skill in target repo`
- Reason: The factory core hub does not contain a project-specific `verify-<app>` skill (generic template `verify-app` is maintained for client projects).

## 4. Phase 4b Interrogate Audit
- Status: `NOT RUN: user explicitly instructed "don't run any grok model"`
- Reason: Adversarial interrogate panel was not dispatched per user instruction "don't run any grok model" and strict zero-paid-API-keys policy.

## 5. Conventions Validation
- Branch: `chore/213-cut-token-usage` (conforms to conventional branch standards)
- Commit: `chore(factory): cut token usage — risk-gated audit, 1 retry, models.yml as single source (#213)`
