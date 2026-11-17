# Plan Specification: Issue #220 — Shared Rules and Skill Index

## Objective
Author `docs/shared-rules.md` and `SKILL-INDEX.md`, paired with automated unit tests in `tests/test_shared_rules_and_skill_index.py`, to establish shared rules and lazy discovery for the five runners.

## Architecture & Seams
1. **`docs/shared-rules.md`**:
   - Single-thread execution invariant (no concurrent competing branches/threads).
   - Single source of truth for model roles: `models.yml` is the sole authority; runner files must refer exclusively to roles (`briefer`, `planner`, `epic_planner`, `builder`, `auditor`, `scorer`, `subagents`) and never hardcode specific model strings (`gemini-...`, `claude-...`, `gpt-...`).
   - Merge policy and risk tiers: `low-risk` auto-merges only when 100% of CI checks pass; `normal` requires independent reviewer; `high-risk` requires César.
   - Verification standards: tests are not an audit; audit requires independent auditor model and command/output proofs.
2. **`SKILL-INDEX.md`**:
   - Root index file documenting all active skills in the factory ecosystem.
   - Organized by layer: Global Hub Layer vs. Project Layer.
   - Tables with columns: `Skill Name`, `Layer`, `Category`, `Role`, `When to Load`.
3. **`tests/test_shared_rules_and_skill_index.py`**:
   - Tests `docs/shared-rules.md` existence and required sections.
   - Tests `docs/shared-rules.md` forbids specific model family names outside comments/examples (enforces role references).
   - Tests `SKILL-INDEX.md` existence and coverage of active runner/planning skills.

No questions, starting build.
