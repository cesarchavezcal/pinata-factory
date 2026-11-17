# Runtime Verification: Issue #236

## 1. Unit & Regression Test Evidence
- Command: `python3 -m unittest discover tests`
- Evidence: [test-evidence.txt](test-evidence.txt)
- Result: 408 tests ran, OK (0 failures, 0 errors).
- New Test Coverage: `tests/test_interface_methodology.py` (9 tests verifying existence of `docs/interface-engineering/methodology.md`, explicit Reuse -> Compose -> Extend -> Create ordering, Composition vs Specialization definitions with concrete examples, rejection of BEM as structural hierarchy, non-dogmatic Atomic Design reference rules, strict separation of discovery from improvement, human approval and high-risk classification for canonical foundation changes, milestone-based component promotion rules, component metadata schema and project manifest spec, and clean hub-vs-project layering with zero client design tokens).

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
- Reason: Issue #236 authoring generic documentation (`docs/interface-engineering/methodology.md`) and unit tests (`tests/test_interface_methodology.py`), with zero modifications to protected paths.

## 5. Conventions Validation
- Branch: `feat/236-shared-vocabulary-contracts`
- Commit Message: `feat(interface): shared vocabulary, contracts and decision rules (#236)`
