# Context: Issue #280 — Curated `pstack` Skills & Gated `/reframe`

- **Issue**: [#280](https://github.com/cesarchavezcal/subzero-agent-factory/issues/280)
- **Brief**: `.factory/briefs/280.md` (normalized, scope approved by César: Hybrid Phase 1 + 2 + gated `/reframe`)
- **Risk**: `high-risk` (ADR 0001: modifies `.agents/skills/`, `.agents/agents/`, `scripts/`, requires `WAIT FOR CÉSAR` + Phase 4b audit)

## Recon Findings & Constraints
1. **Upstream `pstack` Commit Pin (`0f77cd5...` vs `9e278fe4...`)**:
   - Currently pinned `0f77cd5dab1e006de02d6ad221d5620de026473a` lacks `reframe` (added in PR #1324 / updated in PR #1326) and leaves hardcoded `claude-*`/`grok-*` slugs in `how` and `architect`.
   - Upstream `9e278fe4d4ecd8bfe98b1b79bf4be662efb338cc` (matching `main` `ca782ed8...` under `pstack/`) includes all 9 skills and removes hardcoded slugs from `how` and `architect`.
   - Keep `poteto-mode` and `interrogate` pinned at `0f77cd5...` (preserving Subzero's customized `poteto-mode` + `test_init_skills_pinning.py`) and pin the 9 new skills at `9e278fe4...`.
2. **Model-Slug & Linter Compliance**:
   - `arena/SKILL.md` (Phase A.3 & Phase C) contains `claude-*`, `gemini-4-neon-xhigh`, and `~/.cursor/rules/pstack-models.mdc` — adapt to `models.yml` roles (`auditor != builder`), matching `poteto-mode/SKILL.md`.
   - Runner thin skills (`brief`, `planner`, `work`, `review`) must remain `< 5 KB` (`test_five_runners_pipeline.py`).
   - New tests must use structural/YAML assertions, avoiding `SUBZERO007` prose-pinning violations.
3. **`CONTEXT.md` Check (Read-Only)**:
   - Zero contradictions with `Stage Agent`, `Pure Planning Invariant`, `Task Card`, `Model Role`, or `HITL Delivery Gate`.
   - Individual skill names belong in `SKILLS.md` and `SKILL-INDEX.md` rather than `CONTEXT.md`.
