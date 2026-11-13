# Setup & GitHub/Linear Configuration Guide

This guide covers initial setup, GitHub merge policies, branch protection, secrets, labels, GitHub Pages dashboard setup, and legacy template sync for repositories working with `cesarchavezcal/subzero-agent-factory`.

> **Architecture Note ([ADR 0002](adr/0002-external-core-factory-architecture.md)):** For external Hub-and-Spoke operation (`$orchestrate new`, `factory_runner.py`, `.factory.yml`, and `skills_resolver.py`), see [`docs/external-factory-guide.md`](external-factory-guide.md). For the complete agent operating contract and workflow routing matrix, see [`README.md`](../README.md) and [`AGENTS.md`](../AGENTS.md).
>
> **Reminder (GitHub Free):** Working repositories **must be PUBLIC** (`--public`) so that GitHub Free allows required status checks (`ci`) and `allow_auto_merge`.

---

## 1. Labels & Skill Routing (`agent`, `epic`, `deploy`, `bug`)

Run the idempotent label script (also executed automatically by `./scripts/init.sh`):

```bash
./scripts/setup-labels.sh
```

This creates/updates:
- `agent` (`#0E8A16`) — Trigger: issue is picked up by the autonomous agent factory.
- `epic` (`#B60205`) — Planning only: split into `agent` sub-issues (`Part of #N`), with `deploy` on the final sub-issue.
- `deploy` (`#006B75`) — Deploy trigger: applied only to the final sub-issue of an epic; triggers deploy after green merge.
- `waiting-for-human` (`#FBCA04`), `in-progress` (`#1D76DB`), `rework` (`#D93F0B`), `ready-to-merge` (`#5319E7`), `feature` (`#A2EEEF`), `bug` (`#D73A4A`).

### Core Routing & Operating Rules Summary
- **Skill Routing**: `epic` + `agent` $\to$ `plan-epic`; `bug` + `agent` $\to$ `fix-bug`; `agent` alone $\to$ `implement-ticket`.
- **Manual Epic Runner (`$run-epic <#N | plain text request>` / `$orchestrate`)**:
  - **Find-or-Create & Idempotency**: Searches open issues via hidden marker (`<!-- run-epic-request: ... -->`), exact title, or keyword overlap (`find_or_create_issue.py`). Re-running an identical request reattaches without duplicates.
  - **Anti-Clash & Concurrency Guard**: Inspects `in-progress` labels, open PRs, and active branches to avoid colliding with concurrent runs.
  - **Plan-Then-Build**: Starts with a short plan in the thread; asks in the thread final message if any question exists, or writes `"No questions, starting build"` and builds immediately.
  - **GitHub Account Rule (`cesarchavezcal`)**: Every commit, push, and PR uses `cesarchavezcal` (`cesarchavezcal@gmail.com`), switching via `gh auth switch --user cesarchavezcal` and restoring the previous account when done.
  - **Communication & Closing Rules**: Never comment on issues or PRs; use `Closes #N` (and `Closes #EPIC` on the final `deploy` sub-issue) and validate branch/commit conventions via `python3 scripts/validate_conventions.py`.

### Linear
In Linear (**Workspace Settings $\to$ Labels**), create a label named **`agent`** (exact lowercase).

---

## 2. Model Setup & Configuration (`./scripts/setup-models.sh` & `models.yml`)

Run the interactive model setup script (also executed during `./scripts/init.sh`):

```bash
./scripts/setup-models.sh
# or via CLI flags:
./scripts/setup-models.sh --builder gemini-4-hydrogen-high --auditor gemini-3.8-flash-high
./scripts/setup-models.sh --defaults
```

- **Roles in [`models.yml`](../models.yml)**: `builder`, `auditor` (**must differ from `builder`**), `planner`, `epic_planner`, `subagents`, and `scorer`.
- **Allowed Models ([`models.allowed.yml`](../models.allowed.yml))**: `gemini-4-hydrogen-low`, `gemini-4-hydrogen-medium`, `gemini-4-hydrogen-high`, `gemini-3.8-flash-low`, `gemini-3.8-flash-medium`, `gemini-3.8-flash-high`, `grok-4.7`, and `cursor-small` *(Argon, Claude, and GPT models are strictly forbidden).*
- **Model Unavailability Rule**: If a configured model is unavailable, the factory stops immediately and informs the user with zero fallback and zero retries.

---

## 3. Grok Bot Webhook Secrets (`GROK_WEBHOOK_URL` & `GROK_WEBHOOK_AUTH`)

`.github/workflows/notify-grok.yml` triggers on `issues` (`types: [labeled]`) when `github.event.label.name == 'agent'` and sends the enriched payload (`idempotency_key`, `labels`, `models`) to `GROK_WEBHOOK_URL`.

```bash
gh secret set GROK_WEBHOOK_URL
gh secret set GROK_WEBHOOK_AUTH
```

> [!NOTE]
> **Optional Grok Bot Dispatch**: Configuring these secrets is optional when running locally via `$orchestrate`. If secrets are absent or the webhook returns 4xx/5xx, `.github/workflows/notify-grok.yml` logs a non-fatal annotation and exits `0`.

---

## 4. Allow Auto-Merge, Squash Merge & Preserve Branches

PRs merge via **squash merge** once the **`ci`** status check and independent verification pass, while preserving branches (`delete_branch_on_merge=false`):

```bash
REPO="$(gh repo view --json nameWithOwner --jq '.nameWithOwner')"
gh api --method PATCH "repos/$REPO" \
  -F allow_auto_merge=true \
  -F allow_squash_merge=true \
  -F allow_merge_commit=false \
  -F allow_rebase_merge=false \
  -F delete_branch_on_merge=false
```

---

## 5. Branch Protection & Ruleset on `main` (Required Check: `ci` Only, Strict Linear History)

The factory enforces quality gates on `main` via branch rulesets and protection:
- **Required Reviews**: `0` required approving reviews (`required_pull_request_reviews: null`). Reviewer agent approval is recorded directly in the PR body and run log, enabling single-account operation under `cesarchavezcal`.
- **Status Check**: Strict check **`ci`** from `.github/workflows/ci.yml`.

### CLI (`gh api PUT`)
```bash
REPO="$(gh repo view --json nameWithOwner --jq '.nameWithOwner')"
gh api --method PUT "repos/$REPO/branches/main/protection" --input - <<'EOF'
{
  "required_status_checks": {
    "strict": true,
    "contexts": ["ci"]
  },
  "enforce_admins": false,
  "required_pull_request_reviews": null,
  "restrictions": null,
  "required_linear_history": true,
  "allow_force_pushes": false,
  "allow_deletions": false,
  "required_conversation_resolution": true
}
EOF
```

### GitHub Web UI (Rulesets)
Navigate to **Settings $\to$ Rules $\to$ Rulesets $\to$ New branch ruleset** (`main-protection`, `Active`, target default branch `main`):
- [x] **Restrict deletions** & **Block force pushes**
- [x] **Require linear history**
- [ ] **Require a pull request before merging** (leave required approvals at 0 or null; gate is `ci` + agent approval)
- [x] **Require status checks to pass** (`Require branches to be up to date before merging`, status check: **`ci`**)

*(If the repository was created private on GitHub Free and returns HTTP `403`, run `gh repo edit "$REPO" --visibility public --accept-visibility-change-consequences && ./scripts/init.sh`.)*

---

## 6. Reviewer Agent Inspection & Merge Gate

The autonomous reviewer agent ([`review-pr`](../.agents/skills/review-pr/SKILL.md) / [`scripts/review_pr.py`](../scripts/review_pr.py)) inspects PR diffs, task cards, and test evidence under the `auditor` model from `models.yml`.

- **Verdict Recording**: Rather than requiring a secondary bot account or GitHub App, the reviewer verdict (`APPROVE` or `REQUEST_CHANGES`), findings, and review round number are recorded directly in the PR body under `## Reviewer Agent` and in the run log (`.factory/runs/runs.jsonl`).
- **Merge Gate**: The auto-merge gate is strictly green `ci` + Reviewer Agent Approve within the 3-tier risk model defined in [`docs/merge-policy.md`](merge-policy.md).
- **Single Account**: All PR creation, body edits, and merges are performed under `cesarchavezcal`.

---

## 7. App Verification Skill (`.agents/skills/verify-<app>`)

Each target application repository must define its own `.agents/skills/verify-<app>/SKILL.md` (copied from the hub template `.agents/skills/verify-app/SKILL.md`) and feature recipes under `.agents/skills/verify-<app>/features/`.

---

## 8. GitHub Pages Dashboard Setup

The static operational dashboard (`docs/index.html` and `docs/metrics.js`, reading `.factory/runs/runs.jsonl`) is hosted directly from `/docs` on the `main` branch.

> [!IMPORTANT]
> **César does this by hand in repo settings.**  
> Due to GitHub security permissions for GitHub Apps and PAT scopes, GitHub Pages activation cannot be automated via agent tokens. César turns on Pages in repo settings by hand.

1. Open `https://github.com/cesarchavezcal/subzero-agent-factory/settings/pages`.
2. Under **Build and deployment**, select **Source**: `Deploy from a branch`, **Branch**: `main`, and **Folder**: `/docs`, then click **Save**.
3. **Dashboard Metrics & Security**:
   - Displays PRs opened/merged, average latencies (`Kickoff → PR`, `PR → First Review`, `Review → Merge`), human interventions, and recent runs.
   - Gracefully renders an empty state when `.factory/runs/runs.jsonl` is empty or offline.
   - **No Secrets**: Zero API keys, tokens, or private credentials are ever stored in `docs/` or `.factory/runs/runs.jsonl`.

---

## 9. Legacy Template Sync (`./scripts/sync-template.sh`)

For repositories originally cloned from the template before the Hub-and-Spoke architecture ([ADR 0002](adr/0002-external-core-factory-architecture.md)), pull managed factory paths declared in `.factory/template-sync.json` without touching application code or `models.yml`:

```bash
./scripts/sync-template.sh                          # Sync from `main` (default)
./scripts/sync-template.sh --ref <branch-or-sha>    # Sync from a specific ref
./scripts/sync-template.sh --target /path/to/repo   # Sync another repo from a template checkout
./scripts/sync-template.sh --dry-run                # Preview diff summary without creating a branch/PR
```
