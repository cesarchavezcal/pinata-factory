# Context Scout: Issue #220

## Objective
Author the shared rules document (`docs/shared-rules.md`) and the central skill index (`SKILL-INDEX.md`) to establish the shared governance and on-demand discovery contracts required by the Five Runner Skills Architecture (#216).

## Key Systems & Seams
1. **Shared Rules (`docs/shared-rules.md`)**:
   - Single-thread execution discipline.
   - Strict `models.yml` role resolution invariant (runner skill files must never hardcode model names).
   - Merge safety & risk governance (3 tiers: `low-risk`, `normal`, `high-risk`; auto-merge for `low-risk` only when 100% of CI checks pass).
   - Independent verification and audit proof requirements.
2. **Skill Index (`SKILL-INDEX.md`)**:
   - Compact reference matrix detailing Skill Name, Layer (Global Hub vs. Project Repo), Primary Role, and Loading Trigger.
   - Prevents eager context consumption of `AGENTS.md` (32 KB), `SKILLS.md` (12 KB), and `poteto-mode/` (250 KB).
3. **Automated Verification (`tests/test_shared_rules_and_skill_index.py`)**:
   - Validates existence, structure, and required sections of `docs/shared-rules.md` and `SKILL-INDEX.md`.
   - Asserts zero banned model names inside `docs/shared-rules.md` (only canonical roles: `builder`, `auditor`, `planner`, `epic_planner`, `subagents`, `scorer`, `briefer`).
   - Asserts all global hub skills are cataloged in `SKILL-INDEX.md`.
