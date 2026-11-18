# Context Scout: Issue #243

## Objective
Migrate the Subzero Agent Factory hub off `impeccable` and `design-director`, repointing all hub references (skills, agents, documentation, `$plan`, `$work`, `$orchestrate`, `$select-project`, `SKILL-INDEX.md`, `SKILLS.md`, `skills-lock.json`, tests, and ADR notes) to `interface-engineering`, and delete the obsolete skill trees (`.agents/skills/impeccable/`, `.agents/skills/design-director/`) and unused cursor agents (`.cursor/agents/impeccable-*.md`).

## Current Repository State
- Children 1–7 of Epic #235 are completely merged and closed.
- `interface-engineering` system is proven and active with full documentation, examples, and test suite.
- Residual references to `impeccable` and `design-director`:
  - Runner skills: `.agents/skills/plan/SKILL.md` (calls `design-director` on UI tickets), `.agents/skills/orchestrate/SKILL.md`, `.agents/skills/work/SKILL.md`, `.agents/skills/select-project/SKILL.md`.
  - Indexes: `SKILL-INDEX.md`, `SKILLS.md`.
  - Dependencies: `skills-lock.json`.
  - Agent personas: `.cursor/agents/impeccable-*.md`.
  - Docs: `docs/five-runners-design.md`, `docs/external-factory-guide.md`, `docs/adr/0003-design-director-meta-skill.md`.
  - Tests: `tests/test_plan_runner.py`, `tests/test_shared_rules_and_skill_index.py`, `tests/test_design_director_skill.py`.

## Target Changes
1. Repoint `$plan` in `.agents/skills/plan/SKILL.md` to load `interface-engineering` for UI/redesign tickets instead of `design-director`.
2. Repoint references in `.agents/skills/orchestrate/SKILL.md`, `.agents/skills/work/SKILL.md`, and `.agents/skills/select-project/SKILL.md`.
3. Update `SKILL-INDEX.md` and `SKILLS.md` to replace `design-director` and `impeccable` with `interface-engineering`.
4. Remove `impeccable` from `skills-lock.json`.
5. Update `docs/five-runners-design.md`, `docs/external-factory-guide.md`, and mark `docs/adr/0003-design-director-meta-skill.md` as superseded by #235.
6. Delete `.agents/skills/impeccable/`, `.agents/skills/design-director/`, and `.cursor/agents/impeccable-*.md`.
7. Update test suites (`tests/test_plan_runner.py`, `tests/test_shared_rules_and_skill_index.py`, remove obsolete `tests/test_design_director_skill.py`) and verify all 400+ unit tests pass.
8. Update `CHANGELOG.md` under `[Unreleased] -> Removed` and `[Unreleased] -> Changed`.
9. Prepare PR and risk evaluation: classify as `high-risk` per issue instructions (`WAIT FOR CÉSAR`, never auto-merged).
