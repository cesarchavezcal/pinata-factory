---
name: orchestrate
description: Unified top-level orchestrator interface for all factory flows ($orchestrate [plan | work | review | ship | <issue>]), coordinating the five Stage Agents in sequence.
---

# Unified Orchestrator (`orchestrate`)

Thin root entrypoint for [`.agents/agents/orchestrate.md`](../../agents/orchestrate.md). In interactive runs (`/orchestrate <#N>`), the **root session** loads `.agents/agents/orchestrate.md` directly so it can talk to César without relay hops while spawning each Stage Agent in an isolated child agent/thread (Antigravity subagent/swarm, T3 `t3 thread start`, or Orca worker). Headless runners may launch `.agents/agents/orchestrate.md` directly.

---

## 1. Five Stage Agents Pipeline

When invoked as `$orchestrate <issue>`, `orchestrate` sequentially delegates to the five Stage Agents in `.agents/agents/`:

```
$brief ──▶ $planner ──▶ $work ──▶ $review ──▶ $ship
```

1. **`$brief`** ([`.agents/agents/brief.md`](../../agents/brief.md), role `briefer`): Pre-prompt normalization + read-only `CONTEXT.md` check. Persists `.factory/briefs/<N>.md`.
2. **`$planner`** ([`.agents/agents/planner.md`](../../agents/planner.md), role `planner` / `epic_planner`): `wayfinder` recon, gated `grill-with-docs`, `to-spec` / `to-tickets`, and `interface-engineering` (UI). Persists `<target_repo_root>/artifacts/<id>/plan.md` and `context.md`.
3. **`$work`** ([`.agents/agents/work.md`](../../agents/work.md), role `builder`): TDD construction via `tdd` and targeted `poteto-mode` pages. Persists `<target_repo_root>/artifacts/<id>/test-evidence.txt`.
4. **`$review`** ([`.agents/agents/review.md`](../../agents/review.md), role `auditor`, launching `interrogator` in a separate read-only thread with configured `auditor` from `models.yml`, enforcing `auditor != builder`): Runtime verification (`verify-<app>`), UI checks, `review-pr`, and `interrogate`. Persists `verify.md` and `audit.json`.
5. **`$ship`** ([`.agents/agents/ship.md`](../../agents/ship.md), role `scorer`): 5-dimension merge-risk scoring and strict 100% green CI gate. Persists `merge-risk.json`.

---

## 2. STEP 0: Verification, Issue-Anchor & Placement Gates

1. **Rule 0 (Issue-Anchor Hard Gate)**: Freeform text is **exploratory chat**, not an immediate `scripts/create_issue.py`. Exploratory chat mints nothing and edits no application code (`CONTEXT.md` and `design.md` only). Entering `$planner` or `$work` without `#N` mints a canonical #219 issue via `scripts/create_issue.py` (`--title`, `--summary`, `--why`, `--plan`, `--done-when`, `--dont-touch`, `--open-questions`, Mexico City signature) and anchors that `#N` before continuing. Run `$brief` only after the mint. Application edits wait for that `#N` and an approved `artifacts/<id>/plan.md`.
2. **STEP 0 Verification Check**: Verify `poteto-mode`. Resolve verification in order: a project `.agents/skills/verify-<app>/SKILL.md` that is not a hub symlink, then `.factory.yml` `verify_command`, then the test command auto-detected by `project_adapter.py`. Run the first match. Only when every step is missing, mark `NOT RUN: no verify-<app> skill in target repo and no verify_command` and stop and ask César to configure `verify-<app>` or `verify_command`. Never fall back to a hub copy of `verify-<app>` for another repository.
3. **Skill Placement Rule**: Before adding any skill, ask César: *"Is this skill generic or project-specific?"*. Generic skills live in the factory hub; project-specific skills live in the target repo.

---

## 3. File-Based Handoff Contracts

All artifacts persist under `<target_repo_root>/artifacts/<id>/`:

| Stage | Input Dependency | Produced Proof Artifact |
| :--- | :--- | :--- |
| **`$brief`** | GitHub/Linear issue | `.factory/briefs/<N>.md` |
| **`$planner`** | `.factory/briefs/<N>.md` | `artifacts/<id>/plan.md`<br>`artifacts/<id>/context.md` |
| **`$work`** | `artifacts/<id>/plan.md` | `artifacts/<id>/test-evidence.txt` |
| **`$review`** | PR git diff + test evidence | `artifacts/<id>/verify.md`<br>`artifacts/<id>/audit.json` |
| **`$ship`** | Verification and audit proof | `artifacts/<id>/merge-risk.json` |

---

## 4. Standalone Execution & Subcommands

Every stage remains runnable standalone by hand:

```bash
$brief <issue>
$planner <issue>
$work <issue>
$review <issue>
$ship <issue>

$orchestrate <issue>            # Full sequential pipeline
$orchestrate plan <issue>       # Planning stage ($brief -> $planner)
$orchestrate work <issue>       # Build stage ($work)
$orchestrate review <issue>     # Verification stage ($review)
$orchestrate ship <issue>       # Release stage ($ship)
$orchestrate select [<project>] # Interactive project intake (select-project)
$select-project new [<name>]    # Clean Product Repo under ~/Projects/<app> (scaffold-project)
```

---

## 5. Final Merge Verdict Requirement

Every `$orchestrate` run and PR body MUST end with an explicit `Merge verdict`:
- **`AUTO-MERGE`**: Low-risk (or normal with independent reviewer approval), 100% green CI, and passing independent audit.
- **`WAIT FOR CÉSAR`**: Medium-risk or high-risk (including `.agents/` and `AGENTS.md`), or when human sign-off is required.
- **`DO NOT MERGE`**: Failing CI, missing proof files, or self-auditing detected.

Invariants: `auditor != builder`, passing unit tests alone are not review approval, never pass `--delete-branch`. See [`docs/shared-rules.md`](../../../docs/shared-rules.md) and [`SKILL-INDEX.md`](../../../SKILL-INDEX.md).
