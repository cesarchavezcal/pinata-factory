# Shared Rules & Core Factory Constraints

This document centralizes common operational invariants, model resolution policies, merge rules, and verification standards for the **Subzero Agent Factory**. All runner skills (`$brief`, `$planner`, `$work`, `$review`, `$ship`) and sub-skills inherit these rules directly instead of duplicating invariant text.

---

## 1. Single-Thread Discipline

- **One Thread at a Time**: Factory operations proceed through a single active execution thread per task/issue.
- **No Concurrent Race Conditions**: Agents must never spawn competing builder threads on the same worktree or branch.
- **Isolated Worktrees**: When autonomous work is dispatched across tasks, it operates in dedicated, isolated git worktrees managed by `factory_runner.py`.
- **Clean Handoffs**: Work passes between pipeline stages strictly through persistent handoff files (`.factory/briefs/<N>.md`, `artifacts/<id>/plan.md`, `test-evidence.txt`, `verify.md`, `audit.json`, `merge-risk.json`) rather than accumulative chat transcripts.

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
| **`high-risk`** | Touches auth, secrets, workflows, branch rules, deps, models, migrations, deploy, core factory config, or skill files. | **HALTS autonomous merge**. Strictly requires manual sign-off from César (`cesarchavezcal`). |

- **Zero Pending/Failing Gate**: A PR cannot merge while any check is failing or pending.
- **No Branch Deletions**: Never pass `--delete-branch` to `gh pr merge`.

---

## 4. Verification & Audit Standards

- **Passing Tests $\ne$ Review Approval**: Automated test passage is a prerequisite, not an independent review.
- **Auditor Independence**: The builder cannot audit its own work (`auditor != builder`).
- **Adversarial Audit Gate**: High-risk pull requests require an adversarial audit via `scripts/run_audit.py --issue <id>` using the configured `auditor` model.
- **Verifiable Proof**: Findings count only when demonstrated by a real terminal execution (command + output). Unverified opinions are rejected.
- **Target Repo Verification**: Phase 4a runtime verification checks for `.agents/skills/verify-<app>/SKILL.md` in the target repository worktree. If missing, mark `NOT RUN: no verify-<app> skill in target repo` without falling back to hub copies.
