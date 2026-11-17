# Context Scout: Issue #216 (Five Runner Skills Architecture)

## Objective
Architect the transition of Subzero Agent Factory from a monolithic skills library into five discrete, lightweight runner skills (`$brief`, `$plan`, `$work`, `$review`, `$ship`) orchestrated by a thin `$orchestrate` harness. Maximize token efficiency by loading sub-skills only when explicitly needed, communicating via discrete artifact handoff files rather than full chat history.

## Core Decisions & Boundary Conditions
1. **Runner Separation**: Five distinct runner skills (`$brief`, `$plan`, `$work`, `$review`, `$ship`) invoked sequentially by `$orchestrate` or independently by hand.
2. **Layering Separation**:
   - **Global Hub Layer** (`.agents/skills/`): 5 runners, router (`orchestrate`), planning (`wayfinder`, `to-spec`, `to-tickets`, `domain-modeling`, `plan-epic`), build (`poteto-mode`, `tdd`), review (`break-ui`, `match`, `viewports`, `review-pr`, `interrogate`), ship (`merge-risk`), design meta-skill (`design-director`), intake (`select-project`), template (`verify-app`).
   - **Project Layer** (`<project>/.agents/skills/`): Project-specific verification (`verify-<app>`) and visual/styling skills (`impeccable`, `copy`, `color`, `defaults`, `icons`, `emil-design-eng`, `animate`, `motion`, `animation-performance`, `mobile-native`).
3. **Token Economics**:
   - Small runner definitions (~2-4 KB) with deferred sub-skill loading.
   - Skill index (`SKILL-INDEX.md`) avoiding eager loading of `AGENTS.md` (32 KB), `SKILLS.md` (12 KB), and `poteto-mode/` (250 KB).
   - Clean file-based handoffs (`.factory/briefs/<N>.md`, `artifacts/<id>/plan.md`, test evidence, audit proof, merge-risk score).
   - Zero model names in runner files; all routing via `models.yml`.
4. **Governance & Merge Safety**:
   - Low-risk PRs auto-merge only if 100% of checks pass (no pending/failing checks, including non-test jobs).
   - High-risk and medium-risk PRs wait for César.
   - `run-epic` removed; epics decomposed and driven by César directly.
