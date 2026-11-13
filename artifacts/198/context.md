# Context Scout: Issue #198

- **Issue**: #198 `chore(models): switch Gemini roles from 3.8 Flash to Gemini 4 Hydrogen`
- **Requester**: César (2026-11-13)
- **Target Model**: `gemini-4-hydrogen` (Antigravity & Cursor providers)
- **Role Assignments**:
  - `builder`: `gemini-4-hydrogen-high` (thinking level high)
  - `planner`: `gemini-4-hydrogen-high` (thinking level high)
  - `epic_planner`: `gemini-4-hydrogen-high` (thinking level high)
  - `scorer`: `gemini-4-hydrogen-low` (thinking level low)
  - `auditor`: updated to `gemini-3.8-flash-high` per César's updated scope (invariant: `auditor != builder`; no Grok models)
  - `subagents`: stays `cursor-small` (untouched)
- **Key Constraints**:
  - Zero paid API keys
  - High-risk tier (model change requires César's manual sign-off before merge)
  - Smoke test proof from real T3 thread launch
  - Concurrent PR #197 (`feat/195-interrogate-audit`) touching orchestrate scripts; note conflicts and merge order
