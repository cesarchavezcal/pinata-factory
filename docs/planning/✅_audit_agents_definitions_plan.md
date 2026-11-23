# Implementation Plan: Hardening `.agents/agents/` Definitions Post-Grill

Synthesize the resolved architectural decisions from the `/grill-with-docs` session into `.agents/agents/*.md` following `/writing-for-agents` principles.

---

## 1. Goal Description
Harden all agent prompt definitions in `.agents/agents/` (`orchestrate.md`, `brief.md`, `planner.md`, `work.md`, `review.md`, `ship.md`, `routine-maker.md`) and align them with [CONTEXT.md](file:///Users/cesaradalbertochavezcalderon/orca/workspaces/grok-bot-agent-factory/kelpie/CONTEXT.md), eliminating terminology contradictions, embedding negative invariants, and bounding tool execution.

---

## 2. Decisions Crystallized in Grill Session

1. **Routine Maker Role**: Defined as `models.yml:builder` across [CONTEXT.md](file:///Users/cesaradalbertochavezcalderon/orca/workspaces/grok-bot-agent-factory/kelpie/CONTEXT.md) and [`routine-maker.md`](file:///Users/cesaradalbertochavezcalderon/orca/workspaces/grok-bot-agent-factory/kelpie/.agents/agents/routine-maker.md) (authors skill diffs & PRs).
2. **Canonical Task Card in `brief.md`**: Normalizes into canonical #219 schema (`## Goal`, `## Why`, `## Plan`, `## Done when`, `## Don't touch`, `## Open questions`).
3. **Pure Planning Invariant in `planner.md`**: Tools bounded strictly to `docs/planning/`, `artifacts/<id>/`, `CONTEXT.md`, and `docs/adr/`. Shell commands restricted to read-only operations.
4. **Permanent Negative Constraints**: Embedded directly into `work.md` and `review.md` (no AI attribution, no issue/PR comments, no branch deletion, no fabricated proofs).

---

## 3. Proposed Changes by File

### [orchestrate.md](file:///Users/cesaradalbertochavezcalderon/orca/workspaces/grok-bot-agent-factory/kelpie/.agents/agents/orchestrate.md)
- Replace `interrogator` alias with Stage Agent `review` on `models.yml:auditor` per `CONTEXT.md:21`.
- Add explicit negative constraints: zero bot comments, preserve branches (`--delete-branch` strictly forbidden).
- Reference `docs/planning/` path alongside `artifacts/<id>/plan.md`.

### [brief.md](file:///Users/cesaradalbertochavezcalderon/orca/workspaces/grok-bot-agent-factory/kelpie/.agents/agents/brief.md)
- Update normalization output to canonical 6-part TaskCard: `## Goal`, `## Why`, `## Plan`, `## Done when`, `## Don't touch`, `## Open questions`.
- Embed negative constraint: Never comment on GitHub/Linear issues or PRs.

### [planner.md](file:///Users/cesaradalbertochavezcalderon/orca/workspaces/grok-bot-agent-factory/kelpie/.agents/agents/planner.md)
- Bound `write_file` / `edit_file` to `docs/planning/`, `artifacts/<id>/`, `CONTEXT.md`, and `docs/adr/`.
- Restrict `run_command` strictly to read-only inspection commands (`ls`, `git log`, `grep`, `find`).
- Mandate double-writing implementation plans to `docs/planning/` and `artifacts/<id>/plan.md`.

### [work.md](file:///Users/cesaradalbertochavezcalderon/orca/workspaces/grok-bot-agent-factory/kelpie/.agents/agents/work.md)
- Embed permanent negative invariants:
  - Never add `Co-Authored-By` or AI attribution to git commits.
  - Never delete branches (`--delete-branch` strictly forbidden).
  - Never comment on issues or PRs (questions go in thread final message).
  - Never modify files listed under `## Don't touch`.
- Mandate real terminal outputs in `artifacts/<id>/test-evidence.txt`.

### [review.md](file:///Users/cesaradalbertochavezcalderon/orca/workspaces/grok-bot-agent-factory/kelpie/.agents/agents/review.md)
- Embed anti-fabrication rules: strictly reject empty output, synthetic `"exit: 0"`, and prompt-echo strings (`"<diff output>"`).
- Enforce case-insensitive `auditor != builder` check.
- Validate `artifacts/<id>/test-evidence.txt` real exit codes.

### [ship.md](file:///Users/cesaradalbertochavezcalderon/orca/workspaces/grok-bot-agent-factory/kelpie/.agents/agents/ship.md)
- Explicitly list ADR 0001 protected paths triggering `WAIT FOR CÉSAR`.
- Reiterate squash-merge only without branch deletion.

### [routine-maker.md](file:///Users/cesaradalbertochavezcalderon/orca/workspaces/grok-bot-agent-factory/kelpie/.agents/agents/routine-maker.md)
- Confirm `role: builder` matching updated `CONTEXT.md:51`.
- Enforce mandatory Receipt of Causality schema validation.

---

## 4. Verification Plan

1. **Linter Check**:
   `python3 scripts/lint_factory.py --rules SUBZERO001,SUBZERO004,SUBZERO006 .agents/agents/*.md`
2. **Model Validation**:
   `python3 scripts/validate_models.py`
3. **CI Invariants & Unit Tests**:
   `python3 scripts/score_pr.py --check-model && TMPDIR=/private/tmp python3 -m unittest discover tests`
