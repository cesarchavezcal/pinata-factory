# Context Scout Brief: Issue #271

## Goal
Migrate `orchestrate`, `brief`, `planner`, `work`, `review`, and `ship` into `.agents/agents/*.md` backed by thin skill launchers in `.agents/skills/*/SKILL.md`, and integrate `grill-with-docs` across `planner` and `brief`.

## Targeted Systems & Seams
- **Harness Discovery**: Antigravity auto-discovers `.agents/skills/*/SKILL.md` and root `AGENTS.md`; T3 Code spawns isolated threads (`t3 thread start --model`); Orca spawns CLI workers. None auto-discover `.agents/agents/`.
- **Stage Agents vs. Model Roles**: Canonical filenames in `.agents/agents/` are `orchestrate.md`, `brief.md`, `planner.md`, `work.md`, `review.md`, `ship.md`; each declares its `models.yml` Model Role (`briefer`, `planner`, `builder`, `auditor`, `scorer`).
- **Thin Entrypoints**: `.agents/skills/*/SKILL.md` remain as thin launchers (<5 KB runners, <6 KB `orchestrate`).
- **Spoke Overlay & Governance**: `scripts/skills_resolver.py` must overlay `.agents/agents/` into spoke worktrees (ADR 0002); `scripts/classify_pr_risk.py` must enforce the HITL Delivery Gate on `.agents/agents/` (ADR 0001).
- **Model & Template Sync**: `scripts/setup-models.sh`, `scripts/validate_models.py`, and `.factory/template-sync.json` must sync/validate `.agents/agents/*.md` alongside `.cursor/agents/*.md`.
- **Grilling Split**: `brief` runs a read-only `CONTEXT.md` check (halting only on direct contradictions); `planner` runs gated interactive `grill-with-docs`.

## Invariants
- Never hardcode model slugs outside `models.yml`, `models.allowed.yml`, and synced agent frontmatter.
- Preserve `auditor != builder`, Rule 0, no `--delete-branch`, and read-only `brief` on `CONTEXT.md`/ADRs.
