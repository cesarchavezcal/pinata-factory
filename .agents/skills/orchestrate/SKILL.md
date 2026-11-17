---
name: orchestrate
description: Unified top-level orchestrator interface for all factory flows ($orchestrate [plan | bug | code | <request>]), routing to plan-epic, fix-bug, implement-ticket, or run-epic.
---

# Unified Orchestrator (`orchestrate`)

The single entry point for orchestrating software engineering lifecycles in the Grok Bot Agent Factory. Instead of having to remember multiple disconnected commands (`$run-epic`, `$plan-epic`, `$implement-ticket`, `$fix-bug`), you invoke **`$orchestrate`** with an optional subcommand.

---

## Command Routing Matrix

```
$orchestrate <subcommand> [args]
```

| Invocations | Target Intent | Delegated Skill | Core Discipline |
| :--- | :--- | :--- | :--- |
| **`$brief <#N \| request>`** | **Pre-Prompt Normalization** | [`brief`](../brief/SKILL.md) | Cheap pre-prompt phase (`briefer` role from `models.yml`). Normalizes task card to `.factory/briefs/<N>.md`. Asks 3-4 questions if unclear. Consumed by `$orchestrate` as prompt. |
| **`$orchestrate plan <#N \| request>`** | **Planning Only (Initiative)** | [`plan-epic`](../plan-epic/SKILL.md) | Follows `wayfinder` $\to$ `grill-with-docs` $\to$ `to-spec` $\to$ `to-tickets`. Persists `artifacts/<id>/context.md` and `artifacts/<id>/plan.md`. Decomposes epic into vertical tracer-bullet sub-issues (`agent` on 100%, `deploy` on final). **Zero application code edits**. |
| **`$orchestrate bug <#N \| request>`** | **Defect Repair (Single)** | [`fix-bug`](../fix-bug/SKILL.md) | STEP 0 check -> reproduction-first hard gate -> TDD failing test -> root cause fix -> changelog -> verify-<app> proof -> Grok audit -> squash merge. |
| **`$orchestrate code <#N \| request>`** | **Feature Ticket (Single)** | [`implement-ticket`](../implement-ticket/SKILL.md) | STEP 0 check -> plan-then-build (`wayfinder` + `grill-with-docs`) -> `poteto-mode` TDD build -> changelog -> proof files -> Grok audit -> PR lint gate -> squash merge. |
| **`$orchestrate select [<project>]`** | **Project Selection Intake** | [`select-project`](../select-project/SKILL.md) | Interactively selects target project via `ask_question`, persists session context (`.factory/active_project.json`), and routes to dedicated thread or worktree. |
| **`$orchestrate new [<project-name>]`** | **External Project Wizard** | [`scaffold-project`](../scaffold-project/SKILL.md) | Interactive intake -> framework suggestion -> project-source skill install (`find-skills`) -> `.factory.yml` generation -> GitHub remote bootstrap (`gh repo create --public`). |
| **`$orchestrate <#N \| request>`**<br>*(Default with no subcommand)* | **Full Autonomous Initiative** | [`run-epic`](../run-epic/SKILL.md) | End-to-end loop: discovers/creates issue, auto-decomposes, iteratively executes each slice in dependency order, handles changelog updates, gates, deploys on final. |

---

## STEP 0: Prerequisites, Brief Gate & Verification Gate

Before running any implementation subcommand (`$orchestrate code`, `$orchestrate bug`, or `$orchestrate <#N>`), the orchestrator MUST perform these mandatory prerequisite checks:
1. **Brief Pre-Prompt Gate (`$brief <#N>`)**:
   - `$orchestrate` reads only `.factory/briefs/<N>.md` as its input prompt, rather than the full chat history.
   - If the brief is missing, `$orchestrate` runs `$brief <issue>` (`python3 scripts/brief.py --issue <N>`) first.
   - If the brief contains unanswered questions (`python3 scripts/brief.py --issue <N> --check` fails), **STOP execution immediately**. Do NOT edit code, do NOT build, do NOT guess. Fail clearly and report the questions in the thread final message for César.
   - The brief is reused for the 1 fix attempt; nothing is re-explained.
2. **Verify `poteto-mode`**: Verify [`.agents/skills/poteto-mode/SKILL.md`](../poteto-mode/SKILL.md) is present. Its TDD discipline, concise reporting, and unslopped execution are non-negotiable hard rules.
3. **Read `verify-<app>`**: Look for `.agents/skills/verify-<app>/SKILL.md` in the target repo worktree. Generic templates like [`verify-app`](../verify-app/SKILL.md) live in the hub, but project-specific verification skills live in the target repository's worktree. Never fall back to a hub copy.
4. **Missing Verification Gate**: If `verify-<app>` does not exist in the target repo worktree:
   - Mark verify `NOT RUN: no verify-<app> skill in target repo` (never fall back to a hub copy).
   - **STOP execution immediately**.
   - Do NOT edit code, do NOT build, do NOT guess.
   - Stop and ask César in the thread final message to create or configure `verify-<app>` in the target repository.

---

## Subcommand Details

### 1. Plan Mode: `$orchestrate plan <#N | query>`
Use when you want to analyze an initiative, synthesize a spec, and break it down into cleanly formatted GitHub sub-issues (or a single ticket specification) without building application code yet.
- **Underlying Engine**: [`plan-epic`](../plan-epic/SKILL.md)
- **Model**: `epic_planner` from [`models.yml`](../../../models.yml)
- **Workflow Sequence**: [`wayfinder`](../wayfinder/SKILL.md) $\to$ [`grill-with-docs`](../grill-with-docs/SKILL.md) $\to$ [`to-spec`](../to-spec/SKILL.md) $\to$ [`to-tickets`](../to-tickets/SKILL.md)
- **Rules**:
  - Pure planning & decomposition: modifies zero application source files.
  - **Required Planning Artifacts**: As soon as `grill-with-docs` finishes and decisions are crystallized, `$orchestrate plan` MUST persist the reconnaissance brief and `to-spec` specification into `<target_repo_root>/artifacts/<id>/` (i.e. `artifacts/<id>/` inside the active target project's repository or worktree; never write client project artifacts into the Factory Hub root):
    - Context scout brief: `artifacts/<id>/context.md`
    - Synthesized plan specification (`to-spec` output): `artifacts/<id>/plan.md`
  - **Automatic Post-Merge Archiving (`artifacts/archive/<id>/`)**: Once an issue/PR is merged and closed, completed `artifacts/<id>/` directories are automatically moved into `<target_repo_root>/artifacts/archive/<id>/` via `.github/workflows/archive-artifacts.yml` and `scripts/archive_artifacts.py --sweep-closed` during `factory_runner.py` pre-flight.
  - Every created sub-issue MUST receive the `agent` label.
  - Exactly one final sub-issue receives the `deploy` label.
  - Enforces mandatory post-creation verification gate before exiting.

### 2. Defect Mode: `$orchestrate bug <#N | query>`
Use when fixing a reported bug, crash, or regression.
- **Underlying Engine**: [`fix-bug`](../fix-bug/SKILL.md)
- **Models**: `builder` and `auditor` from [`models.yml`](../../../models.yml) (enforces `auditor != builder`)
- **Rules**:
  - **Reproduction-First Hard Gate**: Never write fixes without reproducing the symptom first. If unable to reproduce or questions remain, stops and asks in thread final message.
  - **TDD Red Phase**: Writes a failing automated test isolating the root cause before fixing.
  - **Zero Band-Aids**: Eliminates root causes via `ce-debug` rather than swallowing exceptions.
  - **Required Proof Files**: Every defect resolution phase must produce real proof file paths:
    - Context & Reproduction: `artifacts/<id>/reproduce.md`
    - Test Evidence: `artifacts/<id>/test-evidence.txt`
    - Runtime Verification: `artifacts/<id>/verify.md`
    - Adversarial Audit: `artifacts/<id>/audit.json`

### 3. Code Mode: `$orchestrate code <#N | query>`
Use when building a single discrete feature or task.
- **Underlying Engine**: [`implement-ticket`](../implement-ticket/SKILL.md)
- **Models**: `planner`, `builder`, `auditor`, and `scorer` from [`models.yml`](../../../models.yml)
- **Rules**:
  - **STEP 0 Hard Gate**: Reads `poteto-mode` and `verify-<app>` first; stops and asks if `verify-<app>` is missing.
  - **Plan-Then-Build Protocol**: Thread plan first. If questions, stops and asks. If no questions, writes `"No questions, starting build"` and proceeds immediately.
  - Autonomous Reviewer Agent gate (`scripts/review_pr.py`) + 3-tier risk policy (`scripts/classify_pr_risk.py`).
  - **Risk-Gated Adversarial Audit Gate (Phase 4b)**: A builder thread cannot be treated as its own auditor (`auditor != builder`). Phase 4b is risk-gated: skipped for `low-risk` PRs; for `high-risk` PRs, `$orchestrate` launches the audit as a separate read-only T3 thread with the configured `auditor` model from [`models.yml`](../../../models.yml) (default `gemini-3.8-flash-high`) using [`.cursor/agents/interrogator-grok.md`](../../../.cursor/agents/interrogator-grok.md), running the pstack `interrogate` skill after poteto-mode builds (`python3 scripts/run_audit.py --issue <id>`), configuring `interrogate reviewers: <auditor>`. Reviewer agents try to break the PR diff; findings count only when proven by a real run (command + output). Reports and never fixes. Findings are saved as a proof artifact (`artifacts/<id>/audit.json`), and the merge verdict counts the audit as RUN only when that artifact exists. If reviewer agents cannot start (e.g. T3 thread cannot spawn sub-agents or model unavailable), the audit is marked `NOT RUN: <exact reason>`, never faked.
  - **Merge-Risk Scoring (Phase 4c)**: Runs last in the review sequence using [`merge-risk`](../merge-risk/SKILL.md) (`python3 scripts/merge_risk.py --issue <id>`), scoring the PR across 5 categories: Alignment (1x), Impact (2x), Verification (2x), Rollback cost (1.5x), and Error detection (1x). Verification consumes step 2 audit findings; if step 2 did not run, verification is poor (⚠️) and verdict cannot be AUTO-MERGE. Saves proof artifact (`artifacts/<id>/merge-risk.json`).
  - **Required Proof Files**: Every phase ends with a required proof file path:
    - Context scout: `artifacts/<id>/context.md`
    - Plan specification: `artifacts/<id>/plan.md`
    - Test evidence: `artifacts/<id>/test-evidence.txt`
    - Runtime verification: `artifacts/<id>/verify.md`
    - Audit record: `artifacts/<id>/audit.json` (CI fails if audit.json shows builder model or if self-audited)
    - Merge-risk score record: `artifacts/<id>/merge-risk.json`
    - PR body: links each proof file; steps without proof files cannot be claimed.

### 4. External Project Wizard: `$orchestrate new [<project-name>]`
Use when bootstrapping a new external client project connected to Subzero.
- **Underlying Engine**: [`scaffold-project`](../scaffold-project/SKILL.md) / `scripts/scaffold_project.py`
- **Rules**:
  - Discovers purpose and suggests framework (Next.js, Expo, Vite, Python, Rust, Go).
  - Installs project-local skills via `npx skills add https://github.com/vercel-labs/skills --skill find-skills` in target project source.
  - Generates `.factory.yml` matching framework test commands.
  - Bootstraps public GitHub repo with labels and optional webhook wiring.

### 5. Default Mode: `$orchestrate <#N | query>`
Use when you want full autonomous execution of an entire epic or multi-step initiative from a single prompt.
- **Underlying Engine**: [`run-epic`](../run-epic/SKILL.md)
- **Rules**:
  - Accepts explicit `#N` or free text query.
  - Runs `scripts/find_or_create_issue.py` (searches open issues or creates new issue with task card & hidden marker `<!-- run-epic-request: ... -->`).
  - Reuses existing sub-issues or invokes `plan-epic` to generate them.
  - Executes sub-issues sequentially in dependency order, dispatching `fix-bug` for bug tickets and `implement-ticket` for features.
  - **Plan-to-Production Hard Gate**: `$orchestrate` alone works from plan to production. Never execute ad-hoc file edits in the conversation thread when `$orchestrate` is called. It must drive the full pipeline through issues, isolated worktrees, PRs, and CI verification.
  - **Epic Auto-Close Protocol**: Sub-issues declare `Part of #N` to reference their parent epic. When a sub-issue PR merges, `scripts/evaluate_run.py` ticks that sub-issue in the epic's checklist (`- [ ] #SUB` -> `- [x] #SUB`) and closes the epic as completed if and only if every sub-issue in its checklist is closed. An epic is never closed while any sub-issue remains open.
  - **Planning Phase Hard Wall (`plan-mode-read-only`)**: Whenever `/plan` (or `/BuiltinSlashCommandName.PLAN`) or a planning inquiry is present, the agent is strictly forbidden from running application code or git write/mutation operations (`git commit`, `git push`, `gh pr create`, `gh pr merge`, application file modifications). Only planning documentation artifacts (`artifacts/<id>/context.md` and `artifacts/<id>/plan.md`) may be written once `grill-with-docs` completes during `$orchestrate plan`. The agent remains out of implementation mode until the user issues an explicit build command (`"$orchestrate code"`, `"apply this"`, `"proceed"`).
  - **Executive Principle ("Assume Inquiry, Never Presume Authorization")**: Questions ending in `?` or asking "did you...", "can we..." require factual reporting only; they NEVER authorize unilateral execution.
  - **Interactive Planning Protocol (`interactive-grill-protocol`)**: When `$orchestrate plan` or `/plan` is invoked in an interactive session, the agent MUST activate `$grill-with-docs`:
    1. Strictly forbidden from spitting out an entire architecture or task list in its first response.
    2. Explores codebase and `CONTEXT.md`, finds ambiguities, and asks **ONE question at a time with a recommended answer**, waiting for user reply before proceeding.
    3. As soon as `grill-with-docs` finishes, synthesizes the spec via `to-spec` and persists `artifacts/<id>/context.md` and `artifacts/<id>/plan.md` into `artifacts/<id>/`.
  - **Pre-Flight Grilling & Scoping Gate (`orchestrate-preflight-grill`)**: Before creating branches or writing code, `$orchestrate` must challenge scope: deconstruct parallel multi-page requests into sequential milestones, declare a clean slate on legacy components, define the component whitelist & negative constraints, and present the contract for user sign-off.

### 6. Project Selection Intake: `$orchestrate select [<project-name>]`
Use when you want to choose which project to touch in a multi-project session, or when starting in the Factory Hub without a specific repository target.
- **Underlying Engine**: [`select-project`](../select-project/SKILL.md) / `scripts/select_project.py`
- **Rules**:
  - Automatically lists configured projects (`.factory/projects.json`) with discovery fallback to T3 Code and local repositories.
  - Prompts interactively via `ask_question` and saves active selection in `.factory/active_project.json`.
  - **Workspace Boundary Routing**: For interactive UI skills (`$design-director`, `$impeccable`), launches a dedicated project-bound thread via `t3_thread_launch` to avoid sandbox pre-tool hook denials. For autonomous PR workflows, routes to `factory_runner.py` staging worktrees.

---

## Backward Compatibility & Aliases

To preserve existing muscle memory and automated scripts, the legacy top-level skill names remain active as direct aliases to `$orchestrate`:
- `$plan-epic ...` $\to$ `$orchestrate plan ...`
- `$fix-bug ...` $\to$ `$orchestrate bug ...`
- `$implement-ticket ...` $\to$ `$orchestrate code ...`
- `$scaffold ...` $\to$ `$orchestrate new ...`
- `$run-epic ...` $\to$ `$orchestrate ...`

---

## Final-Report Step Checklist

The `$orchestrate` final report in the thread MUST include a step checklist showing the exact command run and the proof file produced for every step. Any step without a proof file or unable to run must be explicitly marked `NOT RUN: <reason>`:

| Step | Command Run | Proof File / Status |
| :--- | :--- | :--- |
| **Step 0: Prerequisites** | `cat .agents/skills/poteto-mode/SKILL.md .agents/skills/verify-<app>/SKILL.md` | Verified present |
| **Phase 1: Context Scout** | Context reconnaissance commands | `artifacts/<id>/context.md` |
| **Phase 2: Planning & Grilling** | Plan specification generation | `artifacts/<id>/plan.md` |
| **Phase 3: Build (`poteto-mode` + `tdd`)** | `python3 -m unittest ...` | `artifacts/<id>/test-evidence.txt` |
| **Phase 4a: Verification** | Look for `.agents/skills/verify-<app>/SKILL.md` in target repo worktree; if missing, mark verify `NOT RUN: no verify-<app> skill in target repo` (never fall back to a hub copy) | `artifacts/<id>/verify.md` (or NOT RUN: no verify-<app> skill in target repo) |
| **Phase 4b: Adversarial Audit** | Risk-gated: Skipped for low-risk; for high-risk, run pstack `interrogate` skill (`interrogate reviewers: <auditor>`) via `python3 scripts/run_audit.py --issue <id>` (or mark `NOT RUN: <exact reason>`) | `artifacts/<id>/audit.json` (findings with command + output, or "no verified findings") |
| **Phase 4c: Merge-Risk Scoring** | Run generic `merge-risk` skill via `python3 scripts/merge_risk.py --issue <id>` | `artifacts/<id>/merge-risk.json` (5 category verdicts, reasons, rating) |
| **Phase 5: PR & Lint Gate** | `python3 scripts/review_pr.py` | PR #`<number>` |

---

## Final Merge Verdict Requirement

Every `$orchestrate` final report in the thread and PR body MUST end with an explicit Merge verdict line, one of:
- `AUTO-MERGE (low-risk (merge-risk: low) + CI green + independent audit passed)`
- `WAIT FOR CÉSAR (merge-risk is medium/high, or high-risk tier, with reason)`
- `DO NOT MERGE (failing or missing checks, missing proof)`

Requirements:
- The verdict is computed from `scripts/classify_pr_risk.py` output + CI status + audit proof + merge-risk score, not self-asserted by the builder.
- The builder may NOT mark its own work as reviewed (`builder != auditor`, `builder != reviewer`).
- `poteto-mode` tests are NOT a review; passing tests alone do not grant review approval.
- Must display the 5 category verdicts with reasons and overall rating (low/medium/high).
- Must explicitly list which checks ran vs `NOT RUN` (with real proof files or commands).
- Must explicitly state the merge order for stacked PRs (e.g. `PR #197 -> PR #198` or `None (direct on main)`).

---

## Skill Placement & Creation Rule (César's Rule 2026-11-13)

Before the factory adds or creates any skill, it MUST stop and ask César:
> **"Is this skill generic or project-specific?"**
and wait for his response.
- **Generic skills & templates**: Live in the factory hub (`.agents/skills/`).
- **Project-specific skills**: Live in the target project's repo (`.agents/skills/`).
Never put a project-specific skill into the factory hub. When running Phase 4a verification, look for `.agents/skills/verify-<app>/SKILL.md` in the target repo worktree; if missing, mark verify `NOT RUN: no verify-<app> skill in target repo` (never fall back to a hub copy).


