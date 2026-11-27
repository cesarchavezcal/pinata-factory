---
trigger: always_on
description: Pinata Factory (`pinata-factory`) — Multi-Model Autonomous Pipeline (High-Level Orchestrators + Matt Pocock + pstack Autopilot-full)
---

# Pinata Factory Rules

This repository follows the **Pinata Factory** autonomous workflow. Read `AGENTS.md` and `.factory/config.json` before acting.

## CRITICAL INVARIANTS (Mechanical Stage & Negative Constraint Guards)
Under high context windows, agents (specifically Gemini models) must strictly respect these negative constraints and stage invariants:
1. **Rule 0 (Issue-Anchor Hard Gate)**: **Exploratory chat** (PM framing, Designer ideation, `CONTEXT.md` / `design.md`) proceeds with no issue id and mints nothing. No application code. Entering `$planner` or `$work` without `#N` auto-mints a canonical #219 issue via `scripts/create_issue.py` (`--title`, `--summary`, `--why`, `--plan`, `--done-when`, `--dont-touch`, `--open-questions`, Mexico City signature) and anchors that `#N` before continuing. The Stage 1 **Brief** (`.factory/briefs/<N>.md` only) still requires `#N`; run `$brief` only after the mint. `scripts/brief.py` and `scripts/factory_runner.py` stay strict `#N`-only, and exploratory chat must not call them. Application code edits are refused until that `#N` exists and `artifacts/<id>/plan.md` is approved. `$planner` still writes zero application code. New product repos are Clean Product Repos from `python3 scripts/scaffold_project.py` or `$select-project new` under `~/Projects/<app>` (`.factory.yml` plus a 5-line `AGENTS.md`). They are not created by cloning this hub with `gh repo create --template`.
2. **Pure Planning Invariant (`$plan` / `$planner`)**: Strictly zero application code modifications or git commits during planning. Only documentation artifacts under `<target_repo_root>/artifacts/<id>/` and `.factory/briefs/` may be created. Any application code edits during `$plan` constitute an immediate rule violation. All implementation edits must wait for `$work`.
3. **Canonical Issue Format Compliance**: Issues created must programmatically follow the canonical #219 structure via `scripts/create_issue.py` (Summary, Why, Plan, Done when, Don't touch, Open question, and Mexico City signature). Improvised formats are prohibited.
4. **Auditor != Builder Constraint**: The builder role may never audit or approve its own PR (`auditor != builder`).
5. **Zero Branch Deletion**: Never delete branches on merge (no `--delete-branch`).
6. **Zero Issue/PR Comments**: Never post comments on issues or PRs. Output questions exclusively in thread final messages.

## 0. Working Repository Creation & Bootstrap
- New product repos come from `python3 scripts/scaffold_project.py` or `$select-project new` under `~/Projects/<app>` (`.factory.yml` plus a 5-line `AGENTS.md`). They are not created with `gh repo create --template cesarchavezcal/pinata-factory`.
- `./scripts/init.sh` bootstraps this hub checkout only. It installs and verifies locked skills, creates labels (`agent`, `epic`, `deploy`, `bug`, etc.), configures merge policy, and protects `main`.
- When a remote is created, public visibility stays the default (`workingRepoVisibility` remains `public`) so GitHub Free can use branch protection and auto-merge. That is not template cloning.

## 1. Intake Gate & Skill Routing (`agent`, `bug`, `epic` Labels)
- Process **only** GitHub Issues or Linear Issues carrying the `agent` label. Ignore all other issues.
- **Routing Matrix & Precedence**:
  - **`epic` + `agent`** -> **`plan-epic`**: Planning-only thread that decomposes an epic into vertical sub-issues (`Part of #N`). Every created sub-issue MUST get the `agent` label; exactly one final sub-issue gets the `deploy` label. Verify all sub-issues have `agent` before ending. Epics stay planning-only (no build).
    - *Precedence*: `epic` takes priority over all other labels. If an issue carries `epic` + `bug` + `agent`, it routes to `plan-epic`.
  - **`bug` + `agent`** -> **`orchestrate`**: Starts with short plan in thread. Read issue/error/logs -> reproduce first (if cannot reproduce or open questions, stop and ask in thread final message; if no questions, write "No questions, starting build" and build immediately in same run) -> write failing test -> fix root cause (`tdd`) -> verify all tests + run app once -> independent audit -> PR `Closes #N` -> squash merge on green.
  - **`agent` alone (or with `feature`)** -> **`orchestrate`**: Starts with short plan in thread. If questions, stop and ask in thread final message; if no questions, write "No questions, starting build" and continue to build in same run -> plan (`grill-with-docs` + `wayfinder`) -> build (`poteto-mode` reproduce, test, fix, verify) -> independent audit -> rework rule -> PR `Closes #N` -> squash merge on green CI.
- **Manual Labeling Order (`epic` before `agent`)**:
  - When manually adding labels to an existing issue in GitHub or Linear, **always add `epic` before `agent`** so `epic` is already present on the issue payload when `agent` triggers `.github/workflows/notify-grok.yml`.
- **Deploy Rule**:
  - Deploy only on the last sub-issue of an epic (carrying the `deploy` label), after its green merge.
  - Intermediate sub-issues never deploy.
- **Issue Closing**: Every PR body MUST include `Closes #N` (never `Refs #N`) so the issue closes when the PR merges; for epics, the final deploy sub-issue PR also includes `Closes #EPIC`. Agents never close issues by hand.
- Track active work in `.factory/work-items/<id>.json` (conforming to `.factory/work-item.schema.json`). Do not commit runtime work-item instances unless requested.

## 2. Workflow & Agent-Run Rules (Plan-Then-Build & GitHub Account)
- **Plan-Then-Build**:
  - **Task Card Verification**: Inspect the issue task card first; if **Goal**, **Done when**, or **Don't touch** is missing, ambiguous, or incomplete, ask in the thread final message and stop immediately without editing files.
  - Every issue thread starts with a short plan in the thread (files, tests, verification).
  - If there is ANY open question, ask it in the thread and stop without editing files. Wait for the human answer, then build.
  - If there are NO questions, write `"No questions, starting build"` and continue to the build in the same run (no waiting for a separate build message).
  - Epics (`epic` label) stay planning-only: create the `agent` sub-issues, no build.
  - Keep all existing gates: PR with `Closes #N`, independent audit, squash-merge only when `ci` is green AND the audit passes, deploy only for the `deploy` sub-issue.
- **GitHub Account Rule (`cesarchavezcal`)**:
  - Every commit, push, and PR must use the `cesarchavezcal` account.
  - Check `gh auth status` first before any push or `gh` command. If the active account is not `cesarchavezcal`, remember the active account, switch using `gh auth switch --user cesarchavezcal`, and switch back to the earlier account when done.
  - Maintain git email `cesarchavezcal@gmail.com` via `includeIf`, never changing the global git email.

## 3. Communication Rules (Zero Issue/PR Comments)
- **NEVER comment on issues or PRs**.
- When a bug cannot be reproduced, or when grilling/clarification is needed for César:
  1. Deduce everything possible from the codebase, tests, and existing docs first.
  2. If genuine ambiguities or reproduction blockers remain, stop execution immediately.
  3. Write the numbered questions or reproduction block directly in the **thread final message**.
  4. The external dispatcher (**Grok Bot**) relays the message to César. Do NOT post a GitHub/Linear comment or add a `waiting-for-human` comment.

## 4. Build, Verification & Merge
- Building runs exclusively through official pstack `/poteto-mode` (`.agents/skills/poteto-mode/SKILL.md`) using the **`Autopilot-full`** playbook (`.agents/skills/poteto-mode/playbooks/autopilot-full.md`) and seam-first [`tdd`](.agents/skills/tdd/SKILL.md).
- **Max Concurrency**: `1` isolated Git worktree off `main`.
- **Proof & Merge Gate**:
  1. Green CI check (`ci`).
  2. Independent runtime verification via project `verify-<app>`, else `.factory.yml:verify_command`, else the auto-detected test command, with `exitCode === 0` using the configured `builder` model (or `NOT RUN: no verify-<app> skill in target repo and no verify_command` when the chain is exhausted; never fall back to a hub copy).
  3. Risk-Gated Independent Audit: Skipped for `low-risk`; for `high-risk` changes, strictly requires passing cross-model adversarial interrogation using configured `auditor` from `models.yml` (`artifacts/<id>/audit.json`).
  4. Merge Governance: `low-risk` auto-merges on green CI + passing review; `high-risk` produces `WAIT FOR CÉSAR` and never auto-merges.
- **Squash Merge (Never Delete Branches)**:
  - Merge using `gh pr merge <PR_NUMBER> --squash`.
  - **Strict Rule**: NEVER pass `--delete-branch`. Never delete branches.

## 5. Model Configuration (`models.yml`) & Invariants (Zero API Keys, Zero Claude, Zero Argon)
- **Dynamic Model Configuration & Templates**: All models are configured in `models.yml` at the repo root and managed via `./scripts/setup-models.sh` (supporting `--list-templates` and `--template <gemini|grok|gemini-grok>` from `models.templates.yml`, with `gemini` as default):
  - `builder`: Implementation, bug fixing, and verification.
  - `auditor`: Adversarial code review and interrogation. **Must differ from builder**.
  - `planner`: Architecture discovery, specification, and ticket planning.
  - `epic_planner`: Decomposition of initiative epics into vertical sub-issues.
  - `subagents`: Background subagents and auxiliary workers.
  - `scorer`: PR diff quality scoring.
  - `briefer`: Pre-prompt task card normalization.
  - `extra_review` *(optional)*: Non-gating advisory second-opinion review pass (**must differ from builder** when set; never blocks `PASS` verdicts).
- **Allowed Models (`models.allowed.yml`)**: Allowlisted Gemini and Grok 4.7 options are declared strictly in `models.allowed.yml`.
- **Model Not Available Rule**: If a configured model is unavailable, **stop and tell the user immediately**. No fallback model, no retries.
- **Rework Escalation**: On verification or audit failure, escalate rework using the configured `planner` or `builder` model — strictly distinct from the `auditor` — for a maximum of **1 attempt** (`maxRetries: 1`). Stop and block if still failing after 1 attempt.
- **Invariants**: Never use Claude, GPT, OpenAI, Anthropic, Cursor, Argon, or legacy Grok models (`disallowClaude: true`), and never require paid API keys (`strictZeroCost: true`).
