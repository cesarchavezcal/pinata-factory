# Context Scout: Issue #222

## Objective
Author the standalone `$work` runner skill (`.agents/skills/work/SKILL.md`) that consumes `artifacts/<id>/plan.md` and drives test-driven code construction with targeted `poteto-mode` page loading, paired with unit tests in `tests/test_work_runner.py`.

## Key Systems & Seams
1. **Runner Skill Interface (`.agents/skills/work/SKILL.md`)**:
   - Model role: `builder` from `models.yml` (zero hardcoded model strings).
   - Input contract: Consumes `artifacts/<id>/plan.md` (and tests plan/spec).
   - Discipline: Pairs with `tdd` skill (red-green-refactor loop) and loads targeted `poteto-mode` pages on demand rather than eager loading the full 250 KB folder.
   - Design skill loading: Loads project design skills (`impeccable`, `copy`, `color`, `motion`) only when specified in the plan.
   - Output proof file: Generates `artifacts/<id>/test-evidence.txt`.
   - Never merge: Strictly builds and verifies tests; never merges or creates PRs (handled by Review and Ship).
   - Size limit: Under 5 KB.
2. **Automated Verification (`tests/test_work_runner.py`)**:
   - Tests file existence and size (<5 KB).
   - Tests role resolution (`builder` from `models.yml`).
   - Tests deferred sub-skill loading (`tdd`, `poteto-mode` page targeting, project design skills).
   - Tests proof artifact generation (`artifacts/<id>/test-evidence.txt`) and no-merge invariant.
