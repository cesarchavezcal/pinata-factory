# Plan Specification: Issue #273 — Migrate `.cursor/` Assets to `.agents/` & Retire `.cursor/`

**Issue**: [#273](https://github.com/cesarchavezcal/subzero-agent-factory/issues/273)
**Brief**: [`.factory/briefs/273.md`](../../.factory/briefs/273.md)
**Context**: [`artifacts/273/context.md`](./context.md)
**Risk Tier**: `high-risk` (touches `.github/workflows/ci.yml`, `.agents/`, `AGENTS.md`, `scripts/`, `.factory/template-sync.json`)

---

## 1. Migration Design
1. **Migrate `routine-maker`**: Create `.agents/agents/routine-maker.md` with Antigravity custom-agent frontmatter (`name: routine-maker`, `mainAgent: true`, `subagent: true`, `model: pro`, `role: builder`, `tools`, `skills: ["factory-doctor"]`). Drop `.cursor/agents/builder.md` and `.cursor/agents/interrogator.md` (already superseded by `.agents/agents/work.md` and `.agents/agents/review.md`).
2. **Migrate Always-On Rules**: Move `.cursor/rules/factory.mdc` -> `.agents/rules/factory.md` and `.cursor/rules/interface-engineering.mdc` -> `.agents/rules/interface-engineering.md` using Antigravity rule frontmatter (`trigger: always_on`, `description: ...`).
3. **CI & Risk Gate Parity**:
   - Update `.github/workflows/ci.yml` to scan `.agents/agents/*.md` and `.agents/rules/factory.md` for retired `argon` references and verify `.agents/agents/*` and `.agents/rules/*` in `.factory/template-sync.json` (removing `.cursor/rules` and `.cursor/agents`).
   - Update `scripts/classify_pr_risk.py` so `.agents/rules/` is protected under ADR 0001 `high-risk`.
4. **Spoke Worktree Overlay & Model Sync**:
   - Extend `scripts/skills_resolver.py` (`resolve_rules_overlay`, `clean_rules_overlay`, CLI) to overlay `.agents/rules/*.md` into spoke worktrees alongside `.agents/skills/` and `.agents/agents/`.
   - Add `"routine-maker.md": "builder"` to `STAGE_AGENT_ROLE_MAP` in `scripts/validate_models.py`; remove obsolete `.cursor/agents` references from `scripts/setup-models.sh` and `scripts/validate_models.py` (while keeping `validate_agents_sync` clean).
5. **Docs & Tests**:
   - Update `AGENTS.md`, `README.md`, `docs/interface-engineering/adaptation.md`, `.agents/skills/implement-ticket/SKILL.md`, and `.agents/skills/setup-models/SKILL.md`.
   - Update `tests/test_models.py`, `tests/test_risk_gated_audit.py`, `tests/test_interface_engineering_e2e.py`, `tests/test_skills_resolver.py`, and `tests/test_classify_pr_risk.py`; delete `.cursor/`.

---

## 2. Verification Plan
1. **Red**: Update/add failing tests in `tests/test_models.py`, `tests/test_risk_gated_audit.py`, `tests/test_interface_engineering_e2e.py`, `tests/test_skills_resolver.py`, and `tests/test_classify_pr_risk.py` first.
2. **Green & Refactor**: Migrate files, update scripts/CI/docs, remove `.cursor/`, and run `python3 scripts/validate_models.py` + full `python3 -m unittest discover -s tests -p 'test_*.py'`.
3. **Review & Ship**: Run independent `gemini-3.8-flash-high` audit (`artifacts/273/audit.json`), `merge_risk.py` (`artifacts/273/merge-risk.json`), open PR, verify green CI, and emit **`WAIT FOR CÉSAR`**.
