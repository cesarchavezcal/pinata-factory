# Plan Specification: Issue #221 — Implement $plan Runner Skill

## Objective
Author `.agents/skills/plan/SKILL.md` (< 5 KB) and accompanying unit test suite `tests/test_plan_runner.py` to establish the standalone `$plan` runner skill.

## Architecture & Seams
1. **Runner Skill Interface (`.agents/skills/plan/SKILL.md`)**:
   - YAML frontmatter: `name: plan`, description.
   - Operating Protocol:
     - Model role resolution from `models.yml` (`planner` for issues, `epic_planner` for epics).
     - Input requirement: reads `.factory/briefs/<N>.md`.
     - Sub-skill deferred loading:
       - `wayfinder`: always loaded to inspect seams and modules.
       - `to-spec`: loaded to formulate concrete spec and edge cases into `artifacts/<id>/plan.md`.
       - `to-tickets`: loaded when planning epics to slice tracer-bullet sub-issues.
       - `design-director`: automatically triggered when the brief touches UI, styling, or redesigns.
     - Hard gate: pure planning only (zero application code modifications).
     - Handoff file: `artifacts/<id>/plan.md` (and `context.md`).
2. **Automated Unit Tests (`tests/test_plan_runner.py`)**:
   - Test existence of `.agents/skills/plan/SKILL.md`.
   - Test file size is under 5,120 bytes (5 KB).
   - Test model role mapping (`planner`, `epic_planner` from `models.yml`).
   - Test presence of sub-skill references (`wayfinder`, `to-spec`, `to-tickets`, `design-director`).
   - Test pure planning invariant and output artifact specifications.

No questions, starting build.
