# Plan Specification: Issue #223 — Implement $review Runner Skill

## Objective
Author `.agents/skills/review/SKILL.md` (< 5 KB) and accompanying unit test suite `tests/test_review_runner.py` to establish the standalone `$review` runner skill.

## Architecture & Seams
1. **Runner Skill Interface (`.agents/skills/review/SKILL.md`)**:
   - YAML frontmatter: `name: review`, description.
   - Operating Protocol:
     - Model role resolution from `models.yml` (`auditor`).
     - Enforcement of `auditor != builder` invariant.
     - Phase 4a (Verification Gate):
       - Look for `.agents/skills/verify-<app>/SKILL.md` in target repo worktree.
       - If missing, mark `NOT RUN: no verify-<app> skill in target repo` and halt.
     - Visual UI Checks (Dynamic loading):
       - If ticket touches UI/frontend, load `break-ui` (worst-case stress test), `match` (design fidelity), and `viewports` (responsive layout test).
     - Autonomous PR Review:
       - Run `scripts/review_pr.py` to assess code quality and conformance.
     - Phase 4b (Adversarial Interrogate Audit):
       - For `high-risk` PRs, run `scripts/run_audit.py --issue <id>` using the independent auditor model.
       - Findings must be verified by terminal commands + output.
     - Handoff Artifacts:
       - Saves `artifacts/<id>/verify.md` and `artifacts/<id>/audit.json`.
2. **Automated Unit Tests (`tests/test_review_runner.py`)**:
   - Test existence of `.agents/skills/review/SKILL.md`.
   - Test file size is under 5,120 bytes (5 KB).
   - Test model role mapping (`auditor` from `models.yml`, `auditor != builder`).
   - Test presence and handling of `verify-<app>`, `break-ui`, `match`, `viewports`, `review-pr`, and `interrogate`.
   - Test outputs (`artifacts/<id>/verify.md`, `artifacts/<id>/audit.json`).

No questions, starting build.
