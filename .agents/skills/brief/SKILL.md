---
name: brief
description: Pre-prompt task-card normalization and clarifying inquiry phase before $orchestrate ($brief <issue>). Dispatches .agents/agents/brief.md on the briefer role from models.yml with a read-only CONTEXT.md glossary check.
---

# Issue Briefer (`brief`)

Thin launcher for Stage Agent [`.agents/agents/brief.md`](../../agents/brief.md). Normalizes issue task cards on the cheap `briefer` role in `models.yml` and runs a read-only `CONTEXT.md` glossary check.

## Invocation

```bash
$brief <issue>
python3 scripts/brief.py --issue <issue_number>
```

## Operating Protocol

1. **Issue Anchor Requirement**: `$brief` is the normalizer for an existing `#N`, not the discovery chat. Requires a valid issue identifier (`<issue_number>`). Exploratory chat must not call `scripts/brief.py`. If `#N` is missing, halt; minting happens when entering `$planner` or `$work`, and `$brief` runs only after that mint.
2. **Model Role**: Runs on `briefer` from `models.yml` (never hardcode model names).
3. **Read-Only `CONTEXT.md` Glossary Check**:
   - Read `CONTEXT.md` / `CONTEXT-MAP.md` read-only (never mutate `CONTEXT.md` or `docs/adr/`).
   - Halt and surface clarifying questions only on **direct `CONTEXT.md` contradictions**.
   - For new/undefined terms or `_Avoid_` aliases, preserve the complete-card fast-path and record a `Domain glossary note` for `planner`.
4. **6 Mandatory Sections**: `## Goal`, `## Done when (testable)`, `## Don't touch`, `## Edge cases`, `## Test plan`, `## Risk & Open questions`.
5. **Fast-Path vs. Stop Gate (Gated `reframe`)**:
   - **Fast-Path**: Complete task card (**Goal**, **Done when**, **Don't touch**, zero `CONTEXT.md` contradictions) -> bypass `reframe` completely and normalize immediately to `.factory/briefs/<N>.md`.
   - **Stop-Gate Path Only**: Incomplete, vague, or contradiction detected (or `/reframe` explicitly requested) -> invoke `reframe` capped to the **top 3–4 concepts** folded into 3–4 concrete questions at once, save `.factory/briefs/<N>.md` as `Awaiting César's response`, and stop immediately.
6. **Verify**: `python3 scripts/brief.py --issue <issue_number> --check` (exits `0` when ready).
