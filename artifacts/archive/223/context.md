# Context Scout: Issue #223

## Objective
Author the standalone `$review` runner skill (`.agents/skills/review/SKILL.md`) that drives runtime verification (`verify-<app>`), UI layout checks (`break-ui`, `match`, `viewports`), autonomous code review (`review-pr`), and risk-gated adversarial interrogation (`interrogate`), paired with unit tests in `tests/test_review_runner.py`.

## Key Systems & Seams
1. **Runner Skill Interface (`.agents/skills/review/SKILL.md`)**:
   - Model role: `auditor` from `models.yml` (e.g. `gemini-3.8-flash-high`).
   - Invariant: `auditor != builder` strictly enforced.
   - Project Verification: Checks for project-specific `.agents/skills/verify-<app>/SKILL.md`. If missing in target repo worktree, marks `NOT RUN: no verify-<app> skill in target repo` and halts. Never falls back to hub template.
   - UI Verification: For UI changes, dynamically loads visual testing skills (`break-ui`, `match`, `viewports`).
   - Autonomous Review Gate: Runs `scripts/review_pr.py` to evaluate diff against task card.
   - Risk-Gated Interrogate: For `high-risk` PRs, runs adversarial interrogation via `scripts/run_audit.py --issue <id>` to break PR diff, producing `artifacts/<id>/audit.json`.
   - Output proof artifacts: `artifacts/<id>/verify.md` and `artifacts/<id>/audit.json`.
   - Size limit: Under 5 KB.
2. **Automated Verification (`tests/test_review_runner.py`)**:
   - Tests file existence and size (<5 KB).
   - Tests role resolution (`auditor` from `models.yml`, `auditor != builder`).
   - Tests `verify-<app>` gate and missing skill handling.
   - Tests UI sub-skills (`break-ui`, `match`, `viewports`) and `review-pr`.
   - Tests risk-gated `interrogate` invocation and output proof artifacts (`verify.md`, `audit.json`).
