# AGENTS.md — Subzero Agent Factory (Codename: Subzero)

Autonomous software factory powered by T3 Code, official skills (`mattpocock/skills`, `pstack/poteto-mode`), and an external dispatcher (Grok Bot).

Detailed references:
- **Setup & Bootstrapping**: [`docs/setup.md`](docs/setup.md)
- **Model Configurations**: [`models.yml`](models.yml) and [`models.allowed.yml`](models.allowed.yml)
- **Merge & Governance Policy**: [`docs/merge-policy.md`](docs/merge-policy.md)
- **Rules & Invariants**: [`.cursor/rules/factory.mdc`](.cursor/rules/factory.mdc)
- **Skills Catalog**: [`SKILLS.md`](SKILLS.md)

---

## 1. Intake Gate & Skill Routing

Only GitHub or Linear issues carrying the **`agent`** label are processed. Ignore all others.

The unified orchestrator is **`$orchestrate`** ([`.agents/skills/orchestrate/SKILL.md`](.agents/skills/orchestrate/SKILL.md)):
- **`$brief <#N>`** ([`brief`](.agents/skills/brief/SKILL.md)): Cheap pre-prompt phase on `briefer` model that normalizes the task card into `.factory/briefs/<N>.md` (asks 3-4 questions if unclear). Consumed by `$orchestrate` as its prompt.
- **`epic` + `agent`** -> **`$orchestrate plan`** ([`plan-epic`](.agents/skills/plan-epic/SKILL.md)): Decompose into vertical sub-issues (`Part of #N`), each labeled `agent`, with the final slice labeled `deploy`. Epics are planning-only; no code edits.
- **`bug` + `agent`** -> **`$orchestrate bug`** ([`fix-bug`](.agents/skills/fix-bug/SKILL.md)): Reproduce first, write failing test, fix root cause, verify app runtime once, independent audit, PR `Closes #N`.
- **`agent` alone** -> **`$orchestrate code`** ([`implement-ticket`](.agents/skills/implement-ticket/SKILL.md)): Plan-then-build, `poteto-mode` TDD build, runtime verification, independent audit, PR `Closes #N`.
- **`$orchestrate <#N | query>`** (or legacy **`$run-epic`**): Autonomous initiative execution ([`.agents/skills/run-epic/SKILL.md`](.agents/skills/run-epic/SKILL.md)).

### Plan-Then-Build Protocol
1. Check task card for **Goal**, **Done when**, and **Don't touch**.
2. Outline a concise thread plan (files, tests, verification).
3. If questions remain, stop and ask in the thread final message.
4. If no questions, output `"No questions, starting build"` and build in the same run.

---

## 2. Models & Architecture (`models.yml`)

Models are configured exclusively in [`models.yml`](models.yml) (single source of truth) and synchronized via `./scripts/setup-models.sh` (validated via `scripts/validate_models.py`):
- **`builder`**: Implementation, verification, and bug fixes (`gemini-4-hydrogen-high`).
- **`auditor`**: Adversarial review and interrogate audit (`gemini-3.8-flash-high`). **Must differ from builder**.
- **`planner` / `epic_planner`**: Architecture, spec authoring, and epic decomposition.
- **`subagents`**: Background worker tasks (`gemini-3.8-flash-low`).
- **`scorer`**: PR diff quality scoring (`gemini-4-hydrogen-low`).
- **`briefer`**: Cheap pre-prompt issue normalization and clarifying questions (`gemini-3.8-flash-low`).

**Invariants**:
- Zero paid API keys; authenticated sessions only.
- Gemini models only (no Grok, Cursor, Claude, GPT, or Argon).
- `auditor != builder` strictly preserved.

---

## 3. Communication & Identity Invariants

- **Zero Issue/PR Comments**: Never post comments on issues or PRs. Deduce from code first; ask questions only in the thread final message for Grok Bot to relay to César.
- **GitHub Account (`cesarchavezcal`)**: All commits, pushes, and PRs must use `cesarchavezcal` (`cesarchavezcal@gmail.com`). Verify with `gh auth status` before git actions.

---

## 4. Execution, Verification & Merge Policy

- **Concurrency & Retries**: Max Concurrency is 1 (`maxConcurrency: 1`); Max Rework Retries is 1 attempt (`maxRetries: 1`).
- **Phase 4a Runtime Verification**: Look for `.agents/skills/verify-<app>/SKILL.md` in the target repo worktree; mark `NOT RUN: no verify-<app> skill in target repo` if absent (never fall back to a hub copy).
- **Phase 4b Risk-Gated Audit**:
  - `low-risk`: Interrogate audit is skipped; auto-merges with green CI and passing review.
  - `normal`: Reviewer agent review; auto-merges with green CI and reviewer approval.
  - `high-risk`: Strictly requires passing independent interrogate audit proof (`artifacts/<id>/audit.json`), but **never auto-merges** -> `WAIT FOR CÉSAR`.
- **Mandatory PR Template**: Every PR must follow [`.github/PULL_REQUEST_TEMPLATE.md`](.github/PULL_REQUEST_TEMPLATE.md) with sections:
  - `## Why`: Brief explanation of the problem and approach.
  - `## What changed`: Concise summary of modifications.
  - `## How it was tested`: Combined runtime verification proof, audit verdict, and models used from `models.yml`.
  - `Closes #N`: Mandatory closing directive (never `Refs #N`).
- **Merge Protocol**: Squash-merge via `gh pr merge <PR_NUMBER> --squash`. Never delete branches (`--delete-branch` strictly forbidden).
- **Changelog Maintenance Rule & Run Log**: Record changes in `CHANGELOG.md` under `## [Unreleased]` via `scripts/update_changelog.py` before committing. Record completed runs in `.factory/runs/runs.jsonl` using `scripts/run_log.py` (validated by CI).

### Skill Placement & Creation Rule (César's Rule 2026-11-13)
Before the factory adds or creates any skill, it MUST stop and ask César:
> **"Is this skill generic or project-specific?"**
Generic skills and templates live in the factory hub (`.agents/skills/`); project-specific skills live in the target project's repo (`.agents/skills/`). Never put a project-specific skill into the factory hub. Look for `.agents/skills/verify-<app>/SKILL.md` in the target repo worktree; mark `NOT RUN: no verify-<app> skill in target repo` if missing (never fall back to a hub copy).
