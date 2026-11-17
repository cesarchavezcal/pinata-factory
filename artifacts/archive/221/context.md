# Context Scout: Issue #221

## Objective
Implement the standalone `$plan` runner skill (`.agents/skills/plan/SKILL.md`) that consumes `.factory/briefs/<N>.md`, scouts the repository architecture, and synthesizes specifications and tracer-bullet tickets while lazily loading sub-skills (`wayfinder`, `to-spec`, `to-tickets`, and conditional `design-director`).

## Key Systems & Seams
1. **Runner Contract (`.agents/skills/plan/SKILL.md`)**:
   - Model role: `planner` for single tickets, `epic_planner` for epics from `models.yml` (zero hardcoded model names).
   - Input: Reads `.factory/briefs/<N>.md`.
   - Deferred Sub-Skill Loading:
     - Always loads `wayfinder` for codebase reconnaissance and seam location.
     - Loads `to-spec` for spec synthesis and `to-tickets` for tracer-bullet ticket slicing.
     - Automatically triggers `design-director` if task card indicates frontend UI, components, or visual redesign.
   - Outputs: Produces `artifacts/<id>/context.md` (<2KB scout brief) and `artifacts/<id>/plan.md` (synthesized specification).
   - Invariant: Pure planning — strictly zero application code edits.
   - Size limit: Kept under 5 KB per issue acceptance criteria.
2. **Automated Verification (`tests/test_plan_runner.py`)**:
   - Verifies `.agents/skills/plan/SKILL.md` exists and file size is under 5 KB.
   - Verifies required model role resolution (`planner` and `epic_planner` from `models.yml`).
   - Verifies dynamic loading triggers for `wayfinder`, `to-spec`, `to-tickets`, and `design-director`.
   - Verifies pure planning invariant (zero application edits) and output artifacts (`context.md` and `plan.md`).
