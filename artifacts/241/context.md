# Context Scout: Issue #241

## Objective
Author the specialized hub skill `interface-audit` under `.agents/skills/interface-audit/SKILL.md` to audit implementations or design systems across duplication, inconsistencies, accessibility, responsiveness, and missing abstractions.

## Current Repository State
- Methodology doc `docs/interface-engineering/methodology.md` defines the interface audit criteria (section 8).
- Initialized interface skills:
  - `interface-engineering` (orchestrator)
  - `interface-init` (project bootstrap)
  - `component-discovery` (registry/codebase search)
  - `interface-planning` (journey/intent to interface plan)
  - `interface-composition` (pragmatic screen assembly)
  - `component-evolution` (gap resolution & promotion candidates)
  - `interface-validation` (two-tier validation & verify-<app> reuse)
  - `design-system-governance` (human sign-off gate & high-risk changes)
- Existing testing harness in `tests/test_interface_engineering_skills.py` with 10 passing contract tests.

## Target Changes
1. Add `.agents/skills/interface-audit/SKILL.md` (< 5 KB):
   - Audits for duplication, inconsistencies, accessibility, responsiveness, and missing abstractions.
   - Enforces strict separation of observed facts from proposed improvements (fact vs improvement).
   - Document current system first before proposing improvements.
   - Backing skill for `/interface-audit`.
   - Links to `docs/interface-engineering/methodology.md`.
2. Add contract test methods in `tests/test_interface_engineering_skills.py`.
3. Update `CHANGELOG.md` under `[Unreleased] -> Added`.
