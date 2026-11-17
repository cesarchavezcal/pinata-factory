# Context: Issue #225 — feat(runners): refactor thin $orchestrate harness and remove run-epic

## Domain Truth & Architectural Directives
- **Subzero Architecture**: Issue #225 executes Phase 6 of Epic #216 (Five Runner Skills Architecture).
- **Core Role**: `$orchestrate` is refactored from a monolithic 18.5 KB routing hub into a thin, modular pipeline coordinator (< 6 KB) that executes the five runner skills in order:
  `$brief -> $plan -> $work -> $review -> $ship`.
- **Individual Invocability**: Every runner remains independently invocable by hand (`$brief`, `$plan`, `$work`, `$review`, `$ship`), allowing targeted reruns without token bloat.
- **File-Based Handoff Invariant**: Context is passed between pipeline stages via small discrete files:
  1. `$brief` $\to$ `.factory/briefs/<N>.md`
  2. `$plan` $\to$ `artifacts/<id>/plan.md` & `artifacts/<id>/context.md`
  3. `$work` $\to$ `artifacts/<id>/test-evidence.txt`
  4. `$review` $\to$ `artifacts/<id>/verify.md` & `artifacts/<id>/audit.json`
  5. `$ship` $\to$ `artifacts/<id>/merge-risk.json`
- **Decommissioning `run-epic`**: Fully autonomous self-looping epic execution is decommissioned; César manages and dispatches epic sub-issues directly. `.agents/skills/run-epic/SKILL.md` is removed.
- **Merge Governance**: `$orchestrate` enforces the standard Merge verdict protocol (`AUTO-MERGE`, `WAIT FOR CÉSAR`, `DO NOT MERGE`).
