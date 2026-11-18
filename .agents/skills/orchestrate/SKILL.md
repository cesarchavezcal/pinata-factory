---
name: orchestrate
description: Unified top-level orchestrator interface for all factory flows ($orchestrate [plan | work | review | ship | <issue>]), coordinating the five runners in sequence.
---

# Unified Orchestrator (`orchestrate`)

The lightweight pipeline dispatcher for the Subzero Agent Factory. It coordinates the Five Runner Skills Architecture in strict sequential order, passes state exclusively through discrete file handoffs, and supports individual standalone runner execution.

---

## 1. Five Runners Execution Pipeline

When invoked as `$orchestrate <issue>`, the orchestrator executes the five runner skills in order:

```
$brief ──▶ $planner ──▶ $work ──▶ $review ──▶ $ship
```

1. **`$brief`** ([`brief`](../brief/SKILL.md)): Pre-prompt task card normalization and clarifying questions (`briefer` role). Persists `.factory/briefs/<N>.md`.
2. **`$planner`** ([`planner`](../planner/SKILL.md)): Codebase reconnaissance and spec synthesis (`planner` / `epic_planner` role). Auto-loads `interface-engineering` for UI. Persists `<target_repo_root>/artifacts/<id>/plan.md` and `context.md`.
3. **`$work`** ([`work`](../work/SKILL.md)): Test-driven code construction via `tdd` and on-demand `poteto-mode` pages (`builder` role). Persists `<target_repo_root>/artifacts/<id>/test-evidence.txt`.
4. **`$review`** ([`review`](../review/SKILL.md)): Independent runtime verification (`verify-<app>`), UI checks, autonomous PR review (`review-pr`), and adversarial audit (`interrogate`) (`auditor` role, enforcing `auditor != builder`). For high-risk PRs, launches `interrogator-grok` in a separate read-only T3 thread with configured auditor (e.g. `gemini-3.8-flash-high`). Persists `verify.md` and `audit.json`.
5. **`$ship`** ([`ship`](../ship/SKILL.md)): 5-dimension merge-risk scoring (`scorer` role) and strict 100% green CI gate for auto-merging low-risk PRs. Persists `merge-risk.json`.

---

## 2. STEP 0: Verification, Issue-Anchor & Placement Gates

1. **Rule 0 (Issue-Anchor Hard Gate)**: Every `$orchestrate` invocation **must be bound to an explicit issue identifier** (`#<N>` or `<N>`).
   - If `$orchestrate` is invoked with freeform prompt text or an idea instead of an issue number:
     - **HALT immediately**. Do not run `$planner` and do not modify application code.
     - Draft the issue sections (Summary, Why, Plan, Done when, Don't touch).
     - Run `python3 scripts/create_issue.py` (enforcing 100% #219 canonical format) to provision the issue on GitHub.
     - Capture the newly created issue number `#<N>` and emit it in the thread.
     - Only then proceed to `$brief <N>` ➔ `$planner <N>` ➔ `$work <N>`.
   - Never proceed with synthetic, un-anchored, or floating execution IDs.
2. **STEP 0 Verification Check**: Verify `poteto-mode` is present. Look for `.agents/skills/verify-<app>/SKILL.md` in the target repo worktree. If missing, mark `NOT RUN: no verify-<app> skill in target repo` (never fall back to a hub copy) and stop and ask César to configure `verify-<app>` in the target repository.
3. **Skill Placement Rule**: Before adding any skill, ask César: *"Is this skill generic or project-specific?"*. Generic skills live in the hub, project-specific skills in the target repo.

---

## 3. File-Based Handoff Contracts

All artifacts must be persisted to `<target_repo_root>/artifacts/<id>/` so client repo artifacts never land in the hub root:

| Stage | Input Dependency | Produced Proof Artifact |
| :--- | :--- | :--- |
| **`$brief`** | GitHub/Linear issue | `.factory/briefs/<N>.md` |
| **`$planner`** | `.factory/briefs/<N>.md` | `artifacts/<id>/plan.md`<br>`artifacts/<id>/context.md` |
| **`$work`** | `artifacts/<id>/plan.md` | `artifacts/<id>/test-evidence.txt` |
| **`$review`** | PR git diff + test evidence | `artifacts/<id>/verify.md`<br>`artifacts/<id>/audit.json` |
| **`$ship`** | Verification and audit proof | `artifacts/<id>/merge-risk.json` |

---

## 4. Standalone Execution & Subcommands

Every runner can be invoked standalone or individually by hand:

```bash
# Standalone direct runner execution:
$brief <issue>      # Run brief normalization only
$planner <issue>    # Run specification & decomposition only
$work <issue>       # Run TDD implementation only
$review <issue>     # Run verification & adversarial audit only
$ship <issue>       # Run merge-risk scoring & release gate only

# Orchestrator subcommands:
$orchestrate <issue>            # Full sequential pipeline
$orchestrate plan <issue>       # Planning stage ($brief -> $planner)
$orchestrate work <issue>       # Build stage ($work)
$orchestrate review <issue>     # Verification stage ($review)
$orchestrate ship <issue>       # Release stage ($ship)
$orchestrate select [<project>] # Interactive project intake (select-project)
$orchestrate new [<name>]       # Scaffold new external project (scaffold-project)
```

---

## 5. Final Merge Verdict Requirement

Every `$orchestrate` run and PR body MUST conclude with an explicit Merge verdict line:
- **`AUTO-MERGE`**: Applicable ONLY when PR is low-risk (`merge-risk: low`), CI is 100% green, and independent audit passed.
- **`WAIT FOR CÉSAR`**: Required when merge risk is medium or high, or when human authorization is needed.
- **`DO NOT MERGE`**: Required when CI checks fail, proof files are missing, or self-auditing is detected.

Governance invariants:
- The builder may NOT mark its own work as reviewed (`auditor != builder`).
- Passing unit tests alone are NOT a review approval.
- Never delete branches on PR merge (no `--delete-branch`).

---

## 6. Architectural Governance & Shared Policies

Centralized governance rules, concurrency controls, and model resolution guidelines live in:
- **[`docs/shared-rules.md`](../../../docs/shared-rules.md)**: Universal constraints, identity protocols, and single source of truth in `models.yml`.
- **[`SKILL-INDEX.md`](../../../SKILL-INDEX.md)**: On-demand dynamic lookup table for global hub and target project skills.
