# Context Scout: Issue #240

## Objective
Author the specialized hub skills `interface-validation` and `design-system-governance` under `.agents/skills/` to provide structured validation and governance across component libraries and composed interfaces.

## Current Repository State
- Methodology doc `docs/interface-engineering/methodology.md` defines validation and governance rules (sections 6 & 7).
- Initialized interface skills:
  - `interface-engineering` (orchestrator)
  - `interface-init` (project bootstrap)
  - `component-discovery` (registry/codebase search)
  - `interface-planning` (journey/intent to interface plan)
  - `interface-composition` (pragmatic screen assembly)
  - `component-evolution` (gap resolution & promotion candidates)
- Existing testing harness in `tests/test_interface_engineering_skills.py` with 8 passing contract tests.

## Target Changes
1. Add `.agents/skills/interface-validation/SKILL.md` (< 5 KB):
   - Two validation tiers: Component-level & Interface-level.
   - Delegates to project `verify-<app>` when present; explicitly marks `NOT RUN: <reason>` when absent. Never falsifies verification.
   - Reference `docs/interface-engineering/methodology.md`.
2. Add `.agents/skills/design-system-governance/SKILL.md` (< 5 KB):
   - Governs proposals for canonical registry, token, and foundation changes.
   - Requires mandatory human approval for canonical and foundation modifications.
   - Enforces `high-risk` classification; `Ship` never auto-merges.
   - Documented proposal and regression workflow for structural/behavioral changes.
   - Reference `docs/interface-engineering/methodology.md`.
3. Add contract test methods to `tests/test_interface_engineering_skills.py`.
4. Update `CHANGELOG.md` under `[Unreleased] -> Added`.
