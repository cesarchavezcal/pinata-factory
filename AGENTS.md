# AGENTS.md — Pinata Factory (`pinata-factory`)

Autonomous software factory powered by T3 Code, official skills (`mattpocock/skills`, `pstack/poteto-mode`), and an external dispatcher (Grok Bot).

Detailed references:
- **Setup & Bootstrapping**: [`docs/setup.md`](docs/setup.md)
- **Model Configurations**: [`models.yml`](models.yml) and [`models.allowed.yml`](models.allowed.yml)
- **Merge & Governance Policy**: [`docs/merge-policy.md`](docs/merge-policy.md)
- **Rules & Invariants**: [`.agents/rules/factory.md`](.agents/rules/factory.md)
- **Skills Catalog**: [`SKILLS.md`](SKILLS.md)

---

## CRITICAL INVARIANTS (Mechanical Stage & Negative Constraint Guards)

Under high context windows, agents (specifically Gemini models) must strictly respect these negative constraints and stage invariants:
1. **Rule 0 (Issue-Anchor Hard Gate)**: **Exploratory chat** (PM framing, Designer ideation, `CONTEXT.md` / `design.md`) proceeds with no issue id and mints nothing. No application code. Entering `$planner` or `$work` without `#N` auto-mints a canonical #219 issue via `scripts/create_issue.py` (`--title`, `--summary`, `--why`, `--plan`, `--done-when`, `--dont-touch`, `--open-questions`, Mexico City signature) and anchors that `#N` before continuing. The Stage 1 **Brief** (`.factory/briefs/<N>.md` only) still requires `#N`; run `$brief` only after the mint. `scripts/brief.py` and `scripts/factory_runner.py` stay strict `#N`-only, and exploratory chat must not call them. Application code edits are refused until that `#N` exists and `artifacts/<id>/plan.md` is approved. `$planner` still writes zero application code. New product repos are Clean Product Repos from `python3 scripts/scaffold_project.py` or `$select-project new` under `~/Projects/<app>` (`.factory.yml` plus a 5-line `AGENTS.md`). They are not created by cloning this hub with `gh repo create --template`.
2. **Pure Planning Invariant (`$plan` / `$planner`)**: Strictly zero application code modifications or git commits during planning. Only documentation artifacts under `<target_repo_root>/artifacts/<id>/`, `.factory/briefs/`, `docs/planning/`, `CONTEXT.md`, and `docs/adr/` may be created. Any application code edits during `$plan` constitute an immediate rule violation. All implementation edits must wait for `$work`.
3. **Canonical Issue Format Compliance**: Issues created must programmatically follow the canonical #219 structure via `scripts/create_issue.py` (Summary, Why, Plan, Done when, Don't touch, Open question, and Mexico City signature). Improvised formats are prohibited.
4. **Auditor != Builder Constraint**: The builder role may never audit or approve its own PR (`auditor != builder`).
5. **Zero Branch Deletion**: Never delete branches on merge (no `--delete-branch`).
6. **Zero Issue/PR Comments**: Never post comments on issues or PRs. Output questions exclusively in thread final messages.

---

## 1. Intake Gate & Skill Routing

Only GitHub or Linear issues carrying the **`agent`** label are processed. Ignore all others.

The unified orchestrator is **`$orchestrate`** ([`.agents/agents/orchestrate.md`](.agents/agents/orchestrate.md), loaded in the root session via [`.agents/skills/orchestrate/SKILL.md`](.agents/skills/orchestrate/SKILL.md)), coordinating the five Stage Agents in isolated child contexts/threads across Antigravity, T3 Code, and Orca:
- **`$brief <#N>`** ([`brief`](.agents/agents/brief.md)): Cheap pre-prompt Stage Agent on `briefer` model with a read-only `CONTEXT.md` glossary check, normalizing task cards into `.factory/briefs/<N>.md`.
- **`$planner <#N>`** ([`planner`](.agents/agents/planner.md)): Architecture reconnaissance, gated `grill-with-docs` grilling, spec synthesis, and vertical slicing (`plan.md`).
- **`$work <#N>`** ([`work`](.agents/agents/work.md)): Test-driven code construction via `tdd` and on-demand `poteto-mode` pages (`test-evidence.txt`).
- **`$review <#N>`** ([`review`](.agents/agents/review.md)): Independent runtime verification, UI checks, and adversarial audit (`verify.md`, `audit.json`).
- **`$ship <#N>`** ([`ship`](.agents/agents/ship.md)): 5-category merge-risk scoring and strict 100% green CI gate for low-risk auto-merging (`merge-risk.json`).
- **`no-comments`** ([`no-comments`](.agents/skills/no-comments/SKILL.md)): Generic factory hub skill enforcing structural /no-comments hygiene via types, schemas, and assertions.

### Plan-Then-Build Protocol
1. Check task card for **Goal**, **Done when**, and **Don't touch**.
2. Outline a concise thread plan (files, tests, verification).
3. If questions remain, stop and ask in the thread final message.
4. If no questions, output `"No questions, starting build"` and build in the same run.

---

## 2. Models & Architecture (`models.yml`)

Models are configured exclusively in [`models.yml`](models.yml) (single source of truth) from allowlisted presets in [`models.templates.yml`](models.templates.yml) (`gemini` default, `grok`, and `gemini-grok`) and synchronized via `./scripts/setup-models.sh` (validated via `scripts/validate_models.py`):
- **`builder`**: Implementation, verification, and bug fixes (configured in `models.yml`).
- **`auditor`**: Adversarial review and interrogate audit (configured in `models.yml`). **Must differ from builder**.
- **`planner` / `epic_planner`**: Architecture, spec authoring, and epic decomposition.
- **`subagents`**: Background worker tasks.
- **`scorer`**: PR diff quality scoring.
- **`briefer`**: Cheap pre-prompt issue normalization and clarifying questions.
- **`extra_review`** *(optional)*: Non-gating advisory second-opinion review pass (e.g. enabled in `gemini-grok`); **must differ from builder** when set and never gates merge verdicts.
- **`routine-maker`**: Outer loop self-evolution agent operating under builder model.

**Invariants**:
- Zero paid API keys; authenticated sessions only (`strictZeroCost: true`).
- Allowlisted Gemini and Grok 4.7 templates only (`models.allowed.yml` / `models.templates.yml`); Claude, GPT, OpenAI, Anthropic, Cursor, Argon, and legacy Grok remain strictly prohibited.
- `auditor != builder` and `extra_review != builder` (when set) strictly preserved.

---

## 3. Communication & Identity Invariants

- **Zero Issue/PR Comments**: Never post comments on issues or PRs. Deduce from code first; ask questions only in the thread final message for Grok Bot to relay to César.
- **GitHub Account (`cesarchavezcal`)**: All commits, pushes, and PRs must use `cesarchavezcal` (`cesarchavezcal@gmail.com`). Verify with `gh auth status` before git actions.

---

## 4. Execution, Verification & Merge Policy

- **Concurrency & Retries**: Max Concurrency is 1 (`maxConcurrency: 1`); Max Rework Retries is 1 attempt (`maxRetries: 1`).
- **Phase 4a Runtime Verification**: Resolve project `verify-<app>`, then `.factory.yml:verify_command`, then the auto-detected test command. Mark `NOT RUN: no verify-<app> skill in target repo and no verify_command` only when that chain is exhausted (never fall back to a hub copy).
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
Generic skills and templates live in the factory hub (`.agents/skills/`); project-specific skills live in the target project's repo (`.agents/skills/`). Never put a project-specific skill into the factory hub. Look for `.agents/skills/verify-<app>/SKILL.md` in the target repo worktree; if it is missing, use `.factory.yml:verify_command` or the auto-detected test command, and mark `NOT RUN: no verify-<app> skill in target repo and no verify_command` only when that chain is exhausted (never fall back to a hub copy).
