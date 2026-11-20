# 0004: Stage Agents in `.agents/agents/` with Thin Skill Launchers

## Status
Accepted

## Context
The Five Runner Skills pattern (`orchestrate`, `brief`, `planner`, `work`, `review`, `ship`) originally ran all stages inline inside one conversation thread via `.agents/skills/*/SKILL.md`. While token-lean compared to monolithic prompts, inline execution could not enforce true context isolation or mid-thread model switching across `models.yml` roles (`briefer`, `planner`, `builder`, `auditor`, `scorer`). Meanwhile, Antigravity, T3 Code, and Orca do not auto-discover static agent files from `.agents/agents/` or `.cursor/agents/`—Antigravity and T3 Code auto-discover `.agents/skills/*/SKILL.md` and root `AGENTS.md`, while T3 Code and Orca spawn workers via explicit prompts.

## Decision
We separate **Stage Agent contracts** from **harness entrypoints**:
1. **Canonical Stage Agents (`.agents/agents/`)**: `orchestrate.md`, `brief.md`, `planner.md`, `work.md`, `review.md`, and `ship.md` hold the isolated agent system prompts and follow Antigravity's custom-agent frontmatter schema (`mainAgent: true`, `subagent: true`, explicit `tools`, `skills: [...]`, and valid Antigravity `model` tiers `inherit | flash | pro` mapped from `models.yml`, plus `role:` for `models.yml`/T3/Orca resolution).
2. **Thin Skill Launchers (`.agents/skills/*/SKILL.md`)**: Remain as thin (<5–6 KB) discovery entrypoints so `/orchestrate` and standalone `$brief`, `$planner`, `$work`, `$review`, and `$ship` commands continue to work natively across Antigravity, T3 Code, and Orca.
3. **Root-Session Interactive Orchestration**: For interactive runs (`/orchestrate <#N>`), the root thread loads `.agents/agents/orchestrate.md` and spawns the five Stage Agents as isolated child agents/threads—avoiding an extra relay hop during `brief` clarifications, gated `grill-with-docs` interviews, and `WAIT FOR CÉSAR` pauses. Headless CLI/thread runners may launch `.agents/agents/orchestrate.md` directly.
4. **Spoke Overlay & HITL Parity**: `skills_resolver.py` overlays `.agents/agents/` into spoke worktrees alongside `.agents/skills/`, and `classify_pr_risk.py` enforces the ADR 0001 HITL Delivery Gate on `.agents/agents/` alongside `.agents/skills/` and `AGENTS.md`.

## Consequences
- **Positive**: True context isolation and `models.yml` role enforcement (including `auditor != builder`) across Antigravity, T3 Code, and Orca without losing slash-command discovery or standalone stage reruns.
- **Negative / Mitigations**: Maintaining thin wrappers alongside `.agents/agents/*.md` requires keeping both layers synchronized; enforced via automated runner, model-sync, template-sync, and risk-classification tests.
