# Plan Specification: Issue #222 — Implement $work Runner Skill

## Objective
Author `.agents/skills/work/SKILL.md` (< 5 KB) and accompanying unit test suite `tests/test_work_runner.py` to establish the standalone `$work` runner skill.

## Architecture & Seams
1. **Runner Skill Interface (`.agents/skills/work/SKILL.md`)**:
   - YAML frontmatter: `name: work`, description.
   - Operating Protocol:
     - Model role resolution from `models.yml` (`builder`).
     - Input requirement: reads `artifacts/<id>/plan.md`.
     - Sub-skill deferred loading:
       - `tdd`: loaded to author failing tests isolating expected behavior before fixing code.
       - `poteto-mode`: loaded on demand for specific implementation patterns or playbooks, avoiding eager preloading of the entire 250 KB folder.
       - Project-level design skills (`impeccable`, `copy`, `color`, `motion`): loaded only if required by `plan.md`.
     - Hard invariant: never merge; produces `artifacts/<id>/test-evidence.txt`.
2. **Automated Unit Tests (`tests/test_work_runner.py`)**:
   - Test existence of `.agents/skills/work/SKILL.md`.
   - Test file size is under 5,120 bytes (5 KB).
   - Test model role mapping (`builder` from `models.yml`).
   - Test sub-skill references (`tdd`, `poteto-mode`, project design skills).
   - Test input (`artifacts/<id>/plan.md`), output (`artifacts/<id>/test-evidence.txt`), and no-merge invariant.

No questions, starting build.
