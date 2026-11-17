---
name: implement-ticket
description: High-level orchestrator skill that takes an issue ticket through plan, build, audit, PR, and merge
---

# Implement Ticket Orchestrator (`implement-ticket`)

High-level orchestrator skill designed for autonomous feature tickets and issue-driven development following the Grok Bot Agent Factory model.

---

## Workflow Overview

```
0. STEP 0: Prerequisites & Verification Gate (Read poteto-mode & verify-<app>; stop & ask if verify-<app> missing)
     ↓
1. Intake & Context Scout (Configured builder or subagents model; proof: artifacts/<id>/context.md)
     ↓
2. Planning & Grilling (Configured planner model from models.yml; proof: artifacts/<id>/plan.md)
     ↓
3. Build (Configured builder model from models.yml: poteto-mode + tdd; proof: artifacts/<id>/test-evidence.txt)
     ↓
4. Verification & Audit (verify-<app> proof: artifacts/<id>/verify.md; Grok audit proof: artifacts/<id>/audit.json)
     ↓ (If audit fails: rework with planner or builder model distinct from auditor, max 2 retries)
5. PR & Squash Merge (Closes #N; PR links all proof files; green CI 'ci' + audit PASS; gh pr merge --squash without --delete-branch)
     ↓
6. Deploy Check (Deploy ONLY if issue has 'deploy' label, after green merge)
```

---

## STEP 0: Prerequisites, Brief Gate & Verification Gate

Before running any phase or modifying any repository file, the orchestrator MUST perform these mandatory prerequisite checks:
1. **Brief Pre-Prompt Gate (`$brief <#N>`)**:
   - Reads only `.factory/briefs/<N>.md` as its input prompt, rather than the full chat history.
   - If the brief is missing, runs `$brief <issue>` (`python3 scripts/brief.py --issue <N>`) first.
   - If the brief contains unanswered questions (`python3 scripts/brief.py --issue <N> --check` fails), **STOP execution immediately**. Do NOT edit code, do NOT build, do NOT guess. Fail clearly and report the questions in the thread final message for César.
   - The brief is reused for the 1 fix attempt; nothing is re-explained.
2. **Read `poteto-mode`**: Read [`poteto-mode`](../poteto-mode/SKILL.md) completely. Its TDD discipline, concise reporting, and unslopped execution are non-negotiable hard rules.
3. **Read `verify-<app>`**: Look for `.agents/skills/verify-<app>/SKILL.md` in the target repo worktree. Generic templates like [`verify-app`](../verify-app/SKILL.md) live in the hub, but project-specific verification skills live in the target repository's worktree. Never fall back to a hub copy.
4. **Missing Verification Gate**: If `verify-<app>` does not exist in the target repo worktree:
   - Mark verify `NOT RUN: no verify-<app> skill in target repo` (never fall back to a hub copy).
   - **STOP execution immediately**.
   - Do NOT edit code, do NOT build, do NOT guess.
   - Stop and ask César in the thread final message to create or configure `verify-<app>` in the target repository.

---

## Phase 1: Intake & Context Scout

- **Trigger**: Issue carries the `agent` label (and does not carry `bug` or `epic`).
  - *Precedence Rule*: `epic` takes highest precedence (routes to `plan-epic`), followed by `bug` (routes to `fix-bug`).
- **Model Resolution (`models.yml`)**:
  - Read configured models from [`models.yml`](../../../models.yml).
  - **Model Not Available Rule**: If any required model is unavailable in the environment, **stop and tell the user immediately**. Do NOT use a fallback model, and do NOT retry.
- **GitHub Account Invariant**:
  - Every commit, push, and PR must use the GitHub account `cesarchavezcal`.
  - Check `gh auth status` first before any push or `gh` command; if not `cesarchavezcal`, remember the active account, switch with `gh auth switch --user cesarchavezcal`, and switch back when done.
  - Maintain git email `cesarchavezcal@gmail.com` via `includeIf`, never changing the global git email.
- Parse issue number `#N`, title, description, and attached labels.
- Perform targeted read-only reconnaissance across the codebase.
- **Required Proof File**: Produce a tight context brief (`<2KB`) and write to `artifacts/<id>/context.md` inside `<target_repo_root>/artifacts/<id>/` (the active target project's repository or worktree; never write client project artifacts in the Factory Hub root).

---

## Phase 2: Planning & Grilling (Plan-Then-Build Protocol)

- **Planner Model**: Read `planner` from [`models.yml`](../../../models.yml).
- **Skills**:
  - [`wayfinder`](../wayfinder/SKILL.md): Locate key seams, interfaces, and architecture boundaries.
  - [`grill-with-docs`](../grill-with-docs/SKILL.md): Challenge proposed changes against existing architecture, domain models, and ADRs.
  - [`domain-modeling`](../domain-modeling/SKILL.md): Align terminology and entities.
  - [`to-spec`](../to-spec/SKILL.md): Write a clear, testable specification before coding.
- **Plan-Then-Build Rules**:
  1. **Task Card Check**: Check the issue task card first. If **Goal**, **Done when**, or **Don't touch** is missing, ambiguous, or incomplete, stop immediately and ask in the thread final message per `AGENTS.md` Section 2.
  2. **Thread Plan First**: Every issue thread starts with a short plan directly in the thread (files, tests, verification).
  3. **Self-Deduce First**: Exhaustively resolve technical choices, types, conventions, and constraints from the codebase, git history, and documentation.
  4. **Open Questions (Stop Gate)**: If ANY open question, scope ambiguity, or product trade-off remains:
     - **NEVER comment on the issue or PR**.
     - Stop execution immediately without editing files.
     - Write the questions directly in the **thread final message**. The external dispatcher (**Grok Bot**) will relay the questions to César and pause until answered.
  5. **No Questions (Immediate Build)**: If there are NO open questions:
     - Write `"No questions, starting build"`.
     - Continue directly to the build (Phase 3) in the same run without waiting for a separate build message.
- **Required Proof File**: Save the plan specification to `artifacts/<id>/plan.md`.

---

## Phase 3: Build (`poteto-mode` + `tdd`)

- **Builder Model**: Read `builder` from [`models.yml`](../../../models.yml). Sub-agents use `subagents` from `models.yml`.
- **Discipline**:
  - Follow official [`poteto-mode`](../poteto-mode/SKILL.md) under the `autopilot-full` playbook:
    - **Reproduce / Benchmark**: Verify current baseline state.
    - **Test First ([`tdd`](../tdd/SKILL.md))**: Author failing automated tests isolating expected behavior.
    - **Fix / Implement**: Write minimal, clean code to turn tests green.
    - **Refactor & Verify**: Clean up seams and ensure zero test regressions.
- **Required Proof File**: Save the test execution log and evidence to `artifacts/<id>/test-evidence.txt`.

---

## Phase 4: Runtime Verification & Independent Audit

1. **Runtime Verification**:
   - Model: Configured `builder` model.
   - Look for `.agents/skills/verify-<app>/SKILL.md` in the target repo worktree; if missing, mark verify `NOT RUN: no verify-<app> skill in target repo` (never fall back to a hub copy).
   - When present in target repo, run the application verification suite (`verify-<app>`).
   - Verify all unit, integration, and runtime checks pass cleanly (`exitCode === 0`).
   - **Required Proof File**: Save runtime verification evidence (including screenshots or Playwright traces) to `artifacts/<id>/verify.md` (or record `NOT RUN: no verify-<app> skill in target repo`).
2. **Adversarial Audit (`interrogate` skill with Configured Auditor)**:
   - Model: Read `auditor` from [`models.yml`](../../../models.yml) (default `gemini-3.8-flash-high`).
   - Invariant: A builder thread cannot be treated as its own auditor (`auditor != builder`).
   - Risk-Gated Policy: Skipped for `low-risk` PRs; for `high-risk` PRs, `$orchestrate` launches the audit as a separate read-only T3 thread with the configured `auditor` model using [`.cursor/agents/interrogator-grok.md`](../../../.cursor/agents/interrogator-grok.md), running the pstack `interrogate` skill after poteto-mode builds (`python3 scripts/run_audit.py --issue <id>`), configuring `interrogate reviewers: <auditor>`.
   - Adversarial review: reviewer agents try to break the PR diff. A finding counts only when proven by a real run (command + output). Reports and never fixes.
   - **Required Proof File**: Findings and verdict (`PASS`) are saved to `artifacts/<id>/audit.json` (command + output per verified finding, or "no verified findings"). The merge verdict counts the audit as RUN only when this artifact exists. CI fails the PR if `audit.json` lists the same model as the builder or if a builder thread self-audits.
   - **NOT RUN Guard**: If reviewer agents cannot start (e.g. T3 thread cannot spawn sub-agents or model is unavailable), the audit is marked `NOT RUN: <exact reason>`, never faked.
3. **Rework Rule**:
   - If verification fails or audit returns findings:
     - Escalate rework using configured `planner` or `builder` model distinct from `auditor`.
     - Maximum 1 rework attempt (`maxRetries: 1`).
     - If still unresolved after 1 retry, stop and report blocker in the thread final message.

---

## Phase 5: PR, Reviewer Agent Gate & Squash Merge

1. **GitHub Account & Identity Rule**:
   - Every commit, push, and PR must use the GitHub account `cesarchavezcal`.
   - Run `gh auth status` first before any push or `gh` command. If the active account is not `cesarchavezcal`, remember the previous active account, switch using `gh auth switch --user cesarchavezcal`, and switch back to the earlier account when done.
   - Maintain the git email `cesarchavezcal@gmail.com` via `includeIf`, and never change the global git email.
2. **Branch, Changelog & PR**:
   - Create a branch off `main` conforming to Conventional Branch ([`conventionalbranch.org`](https://conventionalbranch.org/)): `feat/<issue-number>-<slug>` (or `chore/`, `docs/`, `refactor/` as appropriate).
   - **Automated Changelog Rule (`scripts/update_changelog.py`)**:
     - Before committing, record the change under `## [Unreleased]` in `CHANGELOG.md`:
       ```bash
       python3 scripts/update_changelog.py --summary "<Summary>" --type feat --issue <ISSUE_NUMBER>
       ```
     - Including the changelog update in the PR branch ensures it is reviewed by the auditor / reviewer agent, validated by CI, and atomically squash-merged onto `main`.
   - Commit changes following Conventional Commits ([`conventionalcommits.org`](https://www.conventionalcommits.org/)): `<type>(<scope>): <summary> (#<issue>)` as `cesarchavezcal` (`cesarchavezcal@gmail.com`).
   - Open a PR targeting `main` with title conforming to Conventional Commits.
   - **T3 PR Scoring Rule (`scripts/score_pr.py`)**:
     - T3 scores each opened PR diff using the configured `scorer` model from `models.yml` (default `gemini-4-hydrogen-low`, signed-in model session, zero paid API keys).
     - If the scorer model is unavailable, stop immediately and report in thread final message with zero fallback or retries.
     - The PR score (1–10 + concise rationale) is placed in the PR body under `## How it was tested` (`- **PR Score**: <score>/10 — <short reason> (scorer: <model>)`).
   - **PR Template & Proof Links Mandate**: PR body MUST strictly follow the short 4-section template (`.github/PULL_REQUEST_TEMPLATE.md`): `Why`, `What changed`, `How it was tested` (linking `artifacts/<id>/verify.md` and `artifacts/<id>/audit.json`), and `Closes #N`. Every claimed step MUST link its proof file. A step without a proof file counts as NOT DONE and cannot be claimed.
   - **Issue Link Invariant**: PR body MUST include `Closes #N` so GitHub automatically closes the issue upon merge. If this issue carries the `deploy` label as the final sub-issue of an epic, the PR body MUST ALSO include `Closes #<EPIC_NUMBER>`.
3. **Autonomous Reviewer Agent Gate ([`review-pr`](../review-pr/SKILL.md))**:
   - After opening the PR, the builder dispatches the autonomous reviewer agent lint gate (`scripts/review_pr.py`):
     ```bash
     python3 scripts/review_pr.py --pr <PR_NUMBER> --issue <ISSUE_NUMBER>
     ```
   - Reviewer agent operates with `auditor` model from `models.yml` (differs from `builder`, zero Argon/Claude/GPT, no fallback).
   - Reviewer reads the PR diff, task card (Goal, Done when, Don't touch), and test evidence, then records its evaluation (`APPROVE` or `REQUEST_CHANGES`) directly in the PR body under `## Reviewer Agent` and in the run log.
   - **Review Loop (Max 3 Rounds)**:
     - If `REQUEST_CHANGES` is evaluated, builder addresses findings in up to 3 review rounds.
     - If not approved after 3 rounds, execution **halts immediately** and reports blocker to César in the thread final message.
4. **Three-Tier Risk Merge Policy (`scripts/classify_pr_risk.py`)**:
   - **`low-risk`**: Auto-merges upon green `ci` check.
   - **`normal`**: Auto-merges upon green `ci` check **AND** reviewer agent approval recorded in the PR body.
   - **`high-risk` / `needs-approval`**: **NEVER auto-merges autonomously**. Halts and reports "waiting for César" in the thread final message per ADR 0001.
5. **Merge Command & Run Log Recording**:
   - Execute squash merge:
     ```bash
     gh pr merge <PR_NUMBER> --squash
     ```
   - **Strict Rule**: NEVER pass `--delete-branch`. Never delete branches.
   - **No Bot Comments Invariant**: No bot comments on PRs or issues.
   - **Run Log Recording**: Record the run outcome with the evaluated PR score into `.factory/runs/runs.jsonl`:
     ```bash
     python3 scripts/run_log.py record --issue <ISSUE_NUMBER> --pr <PR_NUMBER> --result merged --score <SCORE>
     ```

---

## Phase 6: Epic Sub-Issue Deploy Rule

- **Deploy Check**:
  - Inspect the issue labels for the **`deploy`** label.
  - If the issue carries the **`deploy`** label:
    - This is the designated final sub-issue of an epic.
    - Execute deployment steps ONLY AFTER the PR has cleanly merged to `main` with green CI.
  - If the issue does NOT carry the `deploy` label:
    - **No deploy**. Complete the ticket without deploying.

---

## Final-Report Step Checklist

The orchestrator's final report in the thread MUST include a step checklist showing the exact command run and the proof file produced for every step. Any step without a proof file or unable to run must be explicitly marked `NOT RUN: <reason>`:

| Step | Command Run | Proof File / Status |
| :--- | :--- | :--- |
| **Step 0: Prerequisites** | `cat .agents/skills/poteto-mode/SKILL.md .agents/skills/verify-<app>/SKILL.md` | Verified present |
| **Phase 1: Context Scout** | Context reconnaissance commands | `artifacts/<id>/context.md` |
| **Phase 2: Planning & Grilling** | Plan specification generation | `artifacts/<id>/plan.md` |
| **Phase 3: Build (`poteto-mode` + `tdd`)** | `python3 -m unittest ...` | `artifacts/<id>/test-evidence.txt` |
| **Phase 4a: Verification** | Look for `.agents/skills/verify-<app>/SKILL.md` in target repo worktree; if missing, mark verify `NOT RUN: no verify-<app> skill in target repo` (never fall back to a hub copy) | `artifacts/<id>/verify.md` (or NOT RUN: no verify-<app> skill in target repo) |
| **Phase 4b: Adversarial Audit** | Risk-gated: Skipped for low-risk; for high-risk, run pstack `interrogate` skill (`interrogate reviewers: <auditor>`) via `python3 scripts/run_audit.py --issue <id>` (or mark `NOT RUN: <exact reason>`) | `artifacts/<id>/audit.json` (findings with command + output, or "no verified findings") |
| **Phase 5: PR & Lint Gate** | `python3 scripts/review_pr.py` | PR #`<number>` |

---

## Final Merge Verdict Requirement

Every `implement-ticket` final report in the thread and PR body MUST end with an explicit Merge verdict line, one of:
- `AUTO-MERGE (low-risk + CI green + independent audit passed)`
- `WAIT FOR CÉSAR (high-risk or normal tier, with the reason)`
- `DO NOT MERGE (failing or missing checks)`

Requirements:
- The verdict is computed from `scripts/classify_pr_risk.py` output + CI status + audit proof, not self-asserted by the builder.
- The builder may NOT mark its own work as reviewed (`builder != auditor`, `builder != reviewer`).
- `poteto-mode` tests are NOT a review; passing tests alone do not grant review approval.
- Must explicitly list which checks ran vs `NOT RUN` (with real proof files or commands).
- Must explicitly state the merge order for stacked PRs (e.g. `PR #188 -> PR #189` or `None (direct on main)`).

---

## Skill Placement & Creation Rule (César's Rule 2026-11-13)

Before the factory adds or creates any skill, it MUST stop and ask César:
> **"Is this skill generic or project-specific?"**
and wait for his response.
- **Generic skills & templates**: Live in the factory hub (`.agents/skills/`).
- **Project-specific skills**: Live in the target project's repo (`.agents/skills/`).
Never put a project-specific skill into the factory hub. When running Phase 4a verification, look for `.agents/skills/verify-<app>/SKILL.md` in the target repo worktree; if missing, mark verify `NOT RUN: no verify-<app> skill in target repo` (never fall back to a hub copy).

