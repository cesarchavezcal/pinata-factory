# Implementation Plan: Commit, Push & Open PR for Issue #296

## Goal Description

All five `/orchestrate` stages for issue `#296` completed locally on branch `grok_gemini_model_templates`, but committing, pushing, and opening the GitHub PR were withheld. This plan completes delivery by committing the verified changes under `cesarchavezcal`, pushing `grok_gemini_model_templates` to `cesarchavezcal/pinata-factory`, and opening the PR against `main` following `.github/PULL_REQUEST_TEMPLATE.md` so GitHub CI runs and the PR is ready for review (`WAIT FOR CÉSAR`).

---

## Proposed Steps

### 1. Identity & Staging
- Switch GitHub CLI to `cesarchavezcal` (`gh auth switch --user cesarchavezcal`) and confirm `git config user.name` (`cesarchavezcal`) and `git config user.email` (`cesarchavezcal@gmail.com`).
- Stage all `#296` files (modified scripts, tests, docs, `models.allowed.yml`, `models.templates.yml`, `models.yml`, `.factory/briefs/296.md`, `artifacts/296/*`, `docs/planning/✅_model_templates_plan.md`).
- Commit using a conventional commit message (`feat: add switchable Gemini, Grok, and Gemini+Grok model templates`) with zero `Co-Authored-By` or AI attribution.

### 2. PR Scoring & Push
- Run `python3 scripts/score_pr.py --base main --head HEAD` to capture the real PR diff score and reason for the PR body.
- Push `grok_gemini_model_templates` to `origin` (`git push -u origin grok_gemini_model_templates`).

### 3. Open PR (`Closes #296`)
- Open the PR via `gh pr create --repo cesarchavezcal/pinata-factory --base main --head grok_gemini_model_templates` with the exact sections from `.github/PULL_REQUEST_TEMPLATE.md`:
  - `## Why`
  - `## What changed`
  - `## How it was tested` (linking `artifacts/296/verify.md`, `artifacts/296/audit.json`, models from `models.yml`, and the real `score_pr.py` score)
  - `Closes #296`
  - `## Merge verdict` (`WAIT FOR CÉSAR` — ADR 0001 `high-risk`, never auto-merged)
- Restore `gh auth switch --user ace-cesar-c` once done.

---

## Verification Plan
- `git status` clean after commit.
- `python3 scripts/score_pr.py --base main --head HEAD` exits `0`.
- `gh pr view` confirms PR is open on `cesarchavezcal/pinata-factory`, targets `main`, includes `Closes #296`, and triggers GitHub CI.
