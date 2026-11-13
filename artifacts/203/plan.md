# Plan Specification: Issue #203 (`cesarchavezcal/subzero-agent-factory`)

## Goal
Ensure `$orchestrate plan` (`plan-epic`) follows `wayfinder` -> `grill-with-docs` -> `to-spec` -> `to-tickets`, persists `artifacts/<id>/context.md` and `artifacts/<id>/plan.md` into `artifacts/<id>/` as soon as `grill-with-docs` finishes, and enables `wayfinder`, `to-spec`, and `to-tickets` in the active skill catalog.

## Files to Modify
1. `.agents/skills/orchestrate/SKILL.md`:
   - Update `Command Routing Matrix` and `### 1. Plan Mode: $orchestrate plan <#N | query>` to specify the `wayfinder` -> `grill-with-docs` -> `to-spec` -> `to-tickets` sequence and require writing `artifacts/<id>/context.md` and `artifacts/<id>/plan.md` into `artifacts/<id>/` once `grill-with-docs` completes.
   - Update `Planning Phase Hard Wall (plan-mode-read-only)` and `Interactive Planning Protocol (interactive-grill-protocol)` to clarify that while application source files and git/PR mutations (`git commit`, `git push`, `gh pr create`, `gh pr merge`) remain strictly forbidden during `$orchestrate plan`, writing planning documentation to `artifacts/<id>/context.md` and `artifacts/<id>/plan.md` is explicitly required once `grill-with-docs` finishes.
2. `.agents/skills/plan-epic/SKILL.md`:
   - Update `Workflow Overview`, `Strict Planning-Only Invariant`, `Phase 1: Intake & Scope Assessment`, and `Phase 2: Spec Synthesis & Ticket Decomposition (to-spec + to-tickets)` to require writing `artifacts/<id>/context.md` (in Phase 1) and `artifacts/<id>/plan.md` (synthesized via `to-spec` immediately after `grill-with-docs` finishes in Phase 2).
3. `.agents/skills/wayfinder/SKILL.md`, `.agents/skills/to-spec/SKILL.md`, `.agents/skills/to-tickets/SKILL.md`:
   - Remove `disable-model-invocation: true` from YAML frontmatter.
4. `tests/test_orchestrate_skill.py`:
   - Add unit tests verifying `$orchestrate plan` and `plan-epic` require `artifacts/<id>/context.md` and `artifacts/<id>/plan.md`, follow `grill-with-docs` -> `to-spec` -> `to-tickets`, and that `wayfinder`, `to-spec`, and `to-tickets` do not set `disable-model-invocation: true`.
5. `CHANGELOG.md`:
   - Record `#203` under `## [Unreleased]`.

## Don't Touch
- `scripts/factory_runner.py`, `scripts/select_project.py`
- `.factory.yml`, `models.yml`, deploy settings
