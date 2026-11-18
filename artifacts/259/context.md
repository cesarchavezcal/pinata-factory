# Context Scout: Issue #259 (Issue-Anchor Hard Gate on $orchestrate Intake)

## Objective
Enforce an immutable **Issue-Anchor Hard Gate (Rule 0)** on `$orchestrate` to guarantee that every factory run is permanently bound to a GitHub issue (`#<N>`), preventing premature code editing, untracked briefs, and orphaned execution artifacts.

## Core Decisions & Boundary Seams
1. **Intake Gate Rule 0 (`.agents/skills/orchestrate/SKILL.md`)**:
   - Every `$orchestrate` invocation must resolve a numeric issue anchor (`#<N>`).
   - If freeform text or an idea is passed instead of an issue number, the orchestrator halts immediately, drafts the issue title and body, runs `gh issue create`, captures the real issue number, and only then proceeds.
2. **Runner Invariant**:
   - No runner (`$brief`, `$planner`, `$work`, `$review`, `$ship`) may be invoked without an explicit issue argument.
   - Files are stored deterministically under `.factory/briefs/<N>.md` and `artifacts/<N>/`.
3. **Automated Verification Boundary**:
   - Unit tests ensure the argument parser rejects missing or ambiguous issue parameters and correctly routes freeform prompts through the issue creation gate.
