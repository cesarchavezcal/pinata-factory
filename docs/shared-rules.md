# Shared Rules & Core Factory Constraints

This document centralizes common operational invariants, model resolution policies, merge rules, and verification standards for the **Subzero Agent Factory**. All runner skills (`$brief`, `$planner`, `$work`, `$review`, `$ship`) and sub-skills inherit these rules directly instead of duplicating invariant text.

---

## 0. CRITICAL INVARIANTS (Mechanical Stage & Negative Constraint Guards)

Under high context windows, agents (specifically Gemini models) must strictly respect these negative constraints and stage invariants:
1. **Rule 0 (Issue-Anchor Hard Gate)**: Every `$orchestrate` or `$brief` invocation MUST be bound to an explicit issue identifier (`#<N>` or `<N>`). Never proceed on freeform prompts without provisioning an issue via `scripts/create_issue.py` first.
2. **Pure Planning Invariant (`$plan` / `$planner`)**: Strictly zero application code modifications or git commits during planning. Only documentation artifacts under `<target_repo_root>/artifacts/<id>/` and `.factory/briefs/` may be created. Any application code edits during `$plan` constitute an immediate rule violation. All implementation edits must wait for `$work`.
3. **Canonical Issue Format Compliance**: Issues created must programmatically follow the canonical #219 structure via `scripts/create_issue.py` (Summary, Why, Plan, Done when, Don't touch, Open question, and Mexico City signature). Improvised formats are prohibited.
4. **Auditor != Builder Constraint**: The builder role may never audit or approve its own PR (`auditor != builder`).
5. **Zero Branch Deletion**: Never delete branches on merge (no `--delete-branch`).
6. **Zero Issue/PR Comments**: Never post comments on issues or PRs. Output questions exclusively in thread final messages.

---

## 1. Single-Thread Discipline

- **One Thread at a Time**: Factory operations proceed through a single active parent orchestration thread per task/issue, delegating each Stage Agent (`.agents/agents/*.md`) sequentially into an isolated child context/thread.
- **No Concurrent Race Conditions**: Agents must never spawn competing builder threads on the same worktree or branch.
- **Isolated Worktrees**: When autonomous work is dispatched across tasks, it operates in dedicated, isolated git worktrees managed by `factory_runner.py` (with `.agents/skills/` and `.agents/agents/` overlaid via `skills_resolver.py`).
- **Clean Handoffs**: Work passes between Stage Agents strictly through persistent handoff files (`.factory/briefs/<N>.md`, `artifacts/<id>/plan.md`, `test-evidence.txt`, `verify.md`, `audit.json`, `merge-risk.json`) rather than accumulative chat transcripts.
- **Domain Grilling Split (`grill-with-docs`)**: `brief` performs only a read-only `CONTEXT.md` check (halting only on direct contradictions); `planner` runs gated interactive `grill-with-docs` (updating `CONTEXT.md` and `docs/adr/` as decisions crystallize).

---

## 2. Model Roles & models.yml Resolution

- **Single Source of Truth**: `models.yml` is the sole authority for model selection.
- **Zero Model Names in Skill Files**: Runner files and agent prompts are strictly forbidden from hardcoding model strings (e.g. `gemini-...`, `claude-...`, `gpt-...`).
- **Canonical Model Roles**:
  - **`briefer`**: Pre-prompt normalization and ambiguity resolution (`$brief`).
  - **`planner`**: Single-ticket spec synthesis and architecture planning (`$planner`).
  - **`epic_planner`**: Initiative and epic-level decomposition (`$planner`).
  - **`builder`**: Test-driven implementation and code construction (`$work`).
  - **`auditor`**: Independent review and adversarial interrogation (`$review`). Strictly requires `auditor != builder`.
  - **`scorer`**: Merge-risk calculation and scoring (`$ship`).
  - **`subagents`**: Delegated helper tasks, searches, and file exploration.
- **Model Invariant**: If a required role is unavailable in the environment, the factory stops and notifies the user immediately. Fallback models and unconfigured retries are prohibited.

---

## 3. Merge Policy & Risk Tiers

Pull request merges are governed strictly by the Subzero 3-tier risk classification:

| Risk Tier | Diff Criteria | Governance & Merge Requirement |
| :--- | :--- | :--- |
| **`low-risk`** | Docs-only, tests-only, or small fix under 50 lines touching zero protected paths. | **Auto-merges** if and only if **100% of CI checks pass** (zero failing, zero pending, including non-test checks such as `archive-artifacts`). |
| **`normal`** | Standard code changes ($\ge 50$ lines) touching zero protected paths. | Requires approval from autonomous reviewer agent (`review-pr`) + 100% green CI before auto-merge. |
| **`high-risk`** | Touches auth, secrets, workflows, branch rules, deps, models, migrations, deploy, core factory config, `.agents/skills/`, `.agents/agents/`, or `AGENTS.md`. | **HALTS autonomous merge**. Strictly requires manual sign-off from César (`cesarchavezcal`). |

- **Zero Pending/Failing Gate**: A PR cannot merge while any check is failing or pending.
- **No Branch Deletions**: Never pass `--delete-branch` to `gh pr merge`.

---

## 4. Verification & Audit Standards

- **Passing Tests $\ne$ Review Approval**: Automated test passage is a prerequisite, not an independent review.
- **Auditor Independence**: The builder cannot audit its own work (`auditor != builder`).
- **Adversarial Audit Gate**: High-risk pull requests require an adversarial audit via `scripts/run_audit.py --issue <id>` using the configured `auditor` model.
- **Verifiable Proof**: Findings count only when demonstrated by a real terminal execution (command + output). Unverified opinions are rejected.
- **Target Repo Verification**: Phase 4a runtime verification checks for `.agents/skills/verify-<app>/SKILL.md` in the target repository worktree. If missing, mark `NOT RUN: no verify-<app> skill in target repo` without falling back to hub copies.
