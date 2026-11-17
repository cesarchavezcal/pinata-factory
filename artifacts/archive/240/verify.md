# Runtime Verification: Issue #240

## 1. Unit & Regression Test Evidence
- Command: `python3 -m unittest discover tests`
- Evidence: [test-evidence.txt](test-evidence.txt)
- Result: 418 tests ran, OK (0 failures, 0 errors).
- New Test Coverage: `tests/test_interface_engineering_skills.py` (10 tests verifying `.agents/skills/interface-validation/SKILL.md` and `.agents/skills/design-system-governance/SKILL.md` exist and are under 5 KB, two-tier validation covering component-level behavior/a11y and interface-level layout/flows, delegation to `verify-<app>` and explicit `NOT RUN` logging when absent, human approval requirement for canonical and foundation changes, high-risk classification with no auto-merge by Ship, proposal/regression workflow for structural/behavioral changes, product-specific registry modeling, and zero client design tokens in hub skills).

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
- Reason: Issue #240 authors hub skill definitions (`.agents/skills/interface-validation/SKILL.md`, `.agents/skills/design-system-governance/SKILL.md`) and unit tests (`tests/test_interface_engineering_skills.py`), with zero modifications to protected paths.

## 5. Conventions Validation
- Branch: `feat/240-validation-and-governance`
- Commit Message: `feat(interface): interface-validation and design-system-governance (#240)`
