---
name: planner
description: Second Stage Agent launcher ($planner <issue>). Dispatches .agents/agents/planner.md to read .factory/briefs/<N>.md, run wayfinder, gated grill-with-docs, to-spec, and to-tickets. Zero application code modifications.
---

# Planner Runner (`planner`)

Thin launcher for Stage Agent [`.agents/agents/planner.md`](../../agents/planner.md). Consumes `.factory/briefs/<N>.md` and synthesizes planning artifacts using `planner` / `epic_planner` from `models.yml`.

## Invocation

```bash
$planner <issue>
$orchestrate <issue>
```

## Operating Protocol & Invariants

1. **Model Roles**: Resolves `planner` (single ticket) or `epic_planner` (initiatives/epics) from `models.yml`; helper searches use `subagents`.
2. **Missing `#N`**: Mint a canonical #219 issue via `scripts/create_issue.py`, anchor that `#N`, then plan. Minting is not approval to edit application code.
3. **Input Handoff**: Reads `.factory/briefs/<N>.md` after the anchor. Halts if missing or blocked on open questions.
4. **Pure Planning Invariant**: **Zero application code edits**, zero git commits. Outputs stay under `<target_repo_root>/artifacts/<id>/` (plus `CONTEXT.md` and `docs/adr/` when `grill-with-docs` resolves domain terms/ADRs).

## Dynamic Sub-Skill Loading

| Sub-Skill | Purpose | When Loaded |
| :--- | :--- | :--- |
| **`wayfinder`** | Maps modules and seams | Always first |
| **`reframe`** | Surfaces expert concepts and reframes fuzzy scope | Primary on-demand on `planner` before `grill-with-docs` on fuzzy specs/epics or `/reframe` |
| **`how`** | Read-only subsystem architecture walkthrough | On-demand before boundary changes |
| **`architect`** | Sketches types, signatures, and module boundaries (`arena` if contested) | On-demand for boundary-crossing design |
| **`grill-with-docs`** | One-by-one domain/code/ADR grilling | Gated: when `/grill-with-docs` requested, `epic_planner`, or domain/code contradiction found |
| **`domain-modeling`** | Aligns domain terminology | Complex entity boundaries |
| **`interface-engineering`** | Frontend architecture & component planning | Automatically when brief touches UI |
| **`to-spec`** / **`to-tickets`** | Synthesizes `plan.md` / epic sub-issues | Spec and decomposition |

## Required Output Artifacts

- `<target_repo_root>/artifacts/<id>/context.md` (< 2 KB)
- `<target_repo_root>/artifacts/<id>/plan.md`

If open questions remain, stop and report them to César; otherwise output `"No questions, starting build"`.
