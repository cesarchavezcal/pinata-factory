# Plan Specification: Issue #271 — Migrate Runners to `.agents/agents/` & Integrate `grill-with-docs`

**Issue**: [#271](https://github.com/cesarchavezcal/subzero-agent-factory/issues/271)
**Brief**: [`.factory/briefs/271.md`](../../.factory/briefs/271.md)
**Context**: [`artifacts/271/context.md`](./context.md)
**ADR**: [`docs/adr/0004-stage-agents-and-thin-skill-launchers.md`](../../docs/adr/0004-stage-agents-and-thin-skill-launchers.md)
**Risk Tier**: `high-risk`

---

## 1. Resolved Design Decisions (via `/grill-with-docs`)

1. **Canonical Naming (`CONTEXT.md`)**: Use pipeline-stage filenames in `.agents/agents/`: `orchestrate.md`, `brief.md`, `planner.md`, `work.md`, `review.md`, `ship.md`. Each declares its `models.yml` **Model Role** (`briefer`, `planner`, `builder`, `auditor`, `scorer`) in frontmatter.
2. **Thin Skill Launchers + Root Interactive Orchestration**: Keep thin (<5 KB / <6 KB) entrypoints in `.agents/skills/*/SKILL.md`. Interactive `/orchestrate <#N>` loads `.agents/agents/orchestrate.md` in the root session to spawn the 5 Stage Agents in isolated child agents/threads (Antigravity subagent/swarm, T3 thread, Orca worker) without an extra relay hop for Q&A; headless callers can invoke `.agents/agents/orchestrate.md` directly. Keep `.cursor/agents/` synced for Cursor compatibility.
3. **Spoke Worktree Overlay & HITL Delivery Gate Parity**:
   - Extend `scripts/skills_resolver.py` (`resolve_agents_overlay`, `clean_agents_overlay`, CLI) so spoke worktrees overlay `.agents/agents/` alongside `.agents/skills/` (ADR 0002).
   - Extend `scripts/classify_pr_risk.py` so `.agents/agents/` triggers `high-risk` HITL Delivery Gate enforcement alongside `.agents/skills/` and `AGENTS.md` (ADR 0001).
4. **`brief` Glossary Check (Decision 3A)**: `brief` performs a read-only `CONTEXT.md` check. It halts (overriding the complete-card fast-path) **only** on direct `CONTEXT.md` contradictions (e.g., `_Avoid_` alias conflicts or HITL gate violations); merely new/undefined terms are recorded as a `Domain glossary note` in `.factory/briefs/<N>.md` for `planner` to grill. Never mutates `CONTEXT.md` or `docs/adr/`.
5. **`planner` Gated `grill-with-docs` (Decision 4A)**: `planner` cross-references `CONTEXT.md` and `docs/adr/` silently first, and runs the one-question-at-a-time `grill-with-docs` interview (with inline `CONTEXT.md` updates and sparing ADRs) only when: (a) `/grill-with-docs` is explicitly requested, (b) `epic_planner` is active, or (c) `brief`/code recon surfaces domain ambiguities or code-vs-doc contradictions (stopping in headless mode to emit Question 1).

---

## 2. File Diff Plan

| Action | File(s) | Purpose |
| :--- | :--- | :--- |
| **Create** | `docs/adr/0004-stage-agents-and-thin-skill-launchers.md` | Record ADR 0004 architectural trade-offs |
| **Create** | `.agents/agents/{orchestrate,brief,planner,work,review,ship}.md` | Canonical Stage Agent contracts with `name`, `description`, `role`, `model`, `readonly` |
| **Modify** | `.agents/skills/{orchestrate,brief,planner,work,review,ship}/SKILL.md` | Thin launchers (<5–6 KB) dispatching `.agents/agents/<stage>.md` + `grill-with-docs` rules |
| **Modify** | `scripts/brief.py` | Add read-only `check_glossary_context` contradiction/note support |
| **Modify** | `scripts/skills_resolver.py` | Add `resolve_agents_overlay` / `clean_agents_overlay` + CLI parity |
| **Modify** | `scripts/classify_pr_risk.py` | Enforce `high-risk` HITL gate on `.agents/agents/` |
| **Modify** | `scripts/setup-models.sh`, `scripts/validate_models.py` | Sync & validate `.agents/agents/*.md` models + allow frontmatter slugs |
| **Modify** | `.factory/template-sync.json` | Add `.agents/agents/*` to `managedPaths` |
| **Modify** | `AGENTS.md`, `docs/shared-rules.md`, `SKILL-INDEX.md`, `CONTEXT.md` | Document Stage Agents, Model Roles, delegation, and `grill-with-docs` split |
| **Modify** | `tests/test_models.py`, `tests/test_five_runners_pipeline.py`, `tests/test_orchestrate_thin_harness.py`, `tests/test_planner_runner.py`, `tests/test_brief_phase.py`, `tests/test_shared_rules_and_skill_index.py`, `tests/test_skills_resolver.py`, `tests/test_classify_pr_risk.py` | TDD tests covering every new contract and invariant |

---

## 3. Test & Verification Plan
1. **Red**: Author failing tests first across the test modules above.
2. **Green & Refactor**: Implement shared helpers (`_overlay_entries`, `_clean_overlay_dir`, agent frontmatter sync) and Stage Agent files/skills.
3. **Verification**:
   - `python3 scripts/validate_models.py`
   - `python3 -m unittest discover -s tests -p 'test_*.py'`
   - Capture outputs in `artifacts/271/test-evidence.txt`, `artifacts/271/verify.md`, `artifacts/271/audit.json`, `artifacts/271/merge-risk.json`.
