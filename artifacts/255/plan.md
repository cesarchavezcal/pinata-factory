# Plan Specification: Issue #255 — Rename $plan Runner Skill to $planner

## 1. Goal & Rationale
Rename the runner skill from `plan` to `planner` (`.agents/skills/planner/SKILL.md`) to resolve namespace collisions with T3 Code's built-in `/plan` slash command (`BuiltinSlashCommandName.PLAN`). Update all orchestrator references, runner invocations, documentation, diagnostics, and test suites across the Subzero Agent Factory.

## 2. Requirements & Invariants
1. **Runner Skill Interface**:
   - Move `.agents/skills/plan/` to `.agents/skills/planner/`.
   - Update frontmatter: `name: planner` and description.
   - Maintain file size strictly under 5 KB (5120 bytes).
   - Resolve `planner` and `epic_planner` roles from `models.yml` without hardcoding model names.
   - Retain lazy dynamic loading of sub-skills: `wayfinder`, `to-spec`, `to-tickets`, `interface-engineering`, `domain-modeling`.
   - Preserve pure planning invariant (zero application edits, write only to `artifacts/<id>/`).
2. **Orchestrator & Runner Integration**:
   - Update `.agents/skills/orchestrate/SKILL.md` pipeline sequence: `$brief -> $planner -> $work -> $review -> $ship`.
   - Update standalone subcommands: `$planner <issue>` and `$orchestrate plan <issue>`.
   - Update cross-runner references in `.agents/skills/work/SKILL.md`, `.agents/skills/review/SKILL.md`, `.agents/skills/ship/SKILL.md`.
3. **Documentation & Index Updates**:
   - Update `README.md`, `AGENTS.md`, `SKILLS.md`, `SKILL-INDEX.md`.
   - Update `docs/five-runners-design.md` and `docs/shared-rules.md`.
   - Update `docs/interface-engineering/adaptation.md` and `docs/interface-engineering/methodology.md`.
4. **Tooling & Diagnostics**:
   - In `scripts/factory_doctor.py`, expand plan mode triggers to include `$planner` and `/planner` alongside built-in `/plan` and `/builtinslashcommandname.plan`.
5. **Testing**:
   - Rename `tests/test_plan_runner.py` to `tests/test_planner_runner.py`.
   - Assert `.agents/skills/planner/SKILL.md` exists, size < 5 KB, contains `name: planner`, resolves roles from `models.yml`, and dynamically references sub-skills.
   - Verify all 429+ tests in test suite pass with zero failures.

## 3. File Diff Plan
| Target File | Change Description |
| :--- | :--- |
| `.agents/skills/planner/SKILL.md` | Created from `.agents/skills/plan/SKILL.md`, renamed to `planner`, updated header & references |
| `.agents/skills/plan/` | Deleted |
| `.agents/skills/orchestrate/SKILL.md` | Updated runner sequence and subcommands to `$planner` |
| `.agents/skills/work/SKILL.md` | Updated handoff notes from `$plan` to `$planner` |
| `.agents/skills/review/SKILL.md` | Updated references from `$plan` to `$planner` |
| `README.md` | Updated Five Runners diagrams, tables, and commands |
| `AGENTS.md` | Updated runner listings |
| `SKILLS.md` | Renamed `plan` row to `planner` |
| `SKILL-INDEX.md` | Renamed `plan` entry to `planner` |
| `docs/five-runners-design.md` | Updated Phase 2 descriptions and tables |
| `docs/shared-rules.md` | Updated runner references |
| `docs/interface-engineering/adaptation.md` | Updated handoff flow |
| `docs/interface-engineering/methodology.md` | Updated manifest context references |
| `scripts/factory_doctor.py` | Added `$planner` and `/planner` intent matching |
| `tests/test_planner_runner.py` | Renamed from `tests/test_plan_runner.py`, updated paths and assertions |

## 4. Don't Touch
- `models.yml` (role name `planner` is already correct).
- Planning sub-skills (`wayfinder`, `to-spec`, `to-tickets`, `interface-engineering`, `domain-modeling`).
- Zero paid API keys rule.
- Never delete branches.
- `artifacts/archive/` historical records.

## 5. Verification Plan
- `python3 -m unittest tests/test_planner_runner.py`
- `python3 -m unittest discover tests`
- `python3 scripts/brief.py --issue 255 --check`
