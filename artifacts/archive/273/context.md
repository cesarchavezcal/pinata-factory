# Context Scout Brief: Issue #273

## Goal
Migrate `.cursor/agents/routine-maker.md` and `.cursor/rules/{factory,interface-engineering}.mdc` into `.agents/agents/` and `.agents/rules/`, update CI, sync scripts, docs, and tests, and remove `.cursor/`.

## Targeted Systems & Seams
- **Remaining `.cursor/` Assets**:
  - `.cursor/agents/routine-maker.md` -> migrate to `.agents/agents/routine-maker.md` (`mainAgent: true`, `subagent: true`, `model: pro`, `role: builder`, `tools`, `skills`). `builder.md` and `interrogator.md` are superseded by `.agents/agents/work.md` and `.agents/agents/review.md`.
  - `.cursor/rules/factory.mdc` and `.cursor/rules/interface-engineering.mdc` -> migrate to `.agents/rules/factory.md` and `.agents/rules/interface-engineering.md` (`trigger: always_on`).
- **CI & Governance**: `.github/workflows/ci.yml` validates `.cursor/agents/*.md`, `.cursor/rules/factory.mdc`, and `.factory/template-sync.json` (`managedPaths`). `scripts/classify_pr_risk.py` must also enforce ADR 0001 `high-risk` on `.agents/rules/`.
- **Spoke Overlay & Sync**: `scripts/skills_resolver.py` should overlay `.agents/rules/` alongside `.agents/skills/` and `.agents/agents/`; `.factory/template-sync.json` replaces `.cursor/rules` and `.cursor/agents` with `.agents/rules/*`.
- **Model Sync & Tests**: `scripts/validate_models.py` adds `"routine-maker.md": "builder"` to `STAGE_AGENT_ROLE_MAP`; `tests/test_models.py`, `tests/test_risk_gated_audit.py`, and `tests/test_interface_engineering_e2e.py` migrate assertions from `.cursor/` to `.agents/`.

## Invariants
- Preserve Argon/Claude/zero-API-key checks in `.github/workflows/ci.yml` against `.agents/agents/` and `.agents/rules/`.
- Keep `auditor != builder`, Rule 0, and `high-risk` HITL Delivery Gate intact.
