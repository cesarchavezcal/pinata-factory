# Context Scout: Issue #203 (`cesarchavezcal/subzero-agent-factory`)

## Issue Summary
- **Number**: `#203`
- **Title**: `feat(orchestrate): persist context.md and plan.md in artifacts/<id>/ during $orchestrate plan`
- **Labels**: `agent`, `feature`

## Current Baseline on `origin/main` (`ab3900f`)
1. `.agents/skills/orchestrate/SKILL.md`:
   - `### 1. Plan Mode: $orchestrate plan <#N | query>` delegates to `plan-epic` (`models.yml` `epic_planner`), states pure decomposition with zero application file edits, and does not explicitly mandate persisting `artifacts/<id>/context.md` and `artifacts/<id>/plan.md` upon finishing `grill-with-docs` / `to-spec`.
   - `Planning Phase Hard Wall (plan-mode-read-only)` forbids file modifications during `/plan` without carving out the required planning artifacts `artifacts/<id>/context.md` and `artifacts/<id>/plan.md`.
2. `.agents/skills/plan-epic/SKILL.md`:
   - Workflow overview and Phases 1 & 2 describe `wayfinder` + `grill-with-docs` -> `to-spec` + `to-tickets`, but do not specify writing `artifacts/<id>/context.md` (Phase 1) and `artifacts/<id>/plan.md` (Phase 2 `to-spec` output) into `artifacts/<id>/` as soon as `grill-with-docs` finishes.
3. `.agents/skills/wayfinder/SKILL.md`, `.agents/skills/to-spec/SKILL.md`, and `.agents/skills/to-tickets/SKILL.md`:
   - Each file contains `disable-model-invocation: true` in its YAML frontmatter, hiding them from the agent's active skill list.

## Target State
- `orchestrate/SKILL.md` and `plan-epic/SKILL.md` explicitly follow `wayfinder` -> `grill-with-docs` -> `to-spec` -> `to-tickets` and mandate persisting `artifacts/<id>/context.md` and `artifacts/<id>/plan.md` in `artifacts/<id>/` immediately when `grill-with-docs` / `to-spec` finishes.
- `plan-mode-read-only` in `orchestrate/SKILL.md` keeps application code and git mutations read-only while explicitly permitting and requiring `artifacts/<id>/context.md` and `artifacts/<id>/plan.md`.
- `wayfinder`, `to-spec`, and `to-tickets` have `disable-model-invocation: true` removed from their frontmatter.
