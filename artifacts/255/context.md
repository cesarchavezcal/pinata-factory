# Context Scout Brief: Issue #255 — Rename $plan Runner Skill to $planner

## Problem & Collision
In T3 Code and IDE harnesses, `/plan` is a built-in slash command represented internally as `BuiltinSlashCommandName.PLAN`. Having a Subzero runner skill named `plan` (`.agents/skills/plan/SKILL.md`) caused slash command collisions whenever users or tools invoked planning commands.

## Architecture & Seams
1. **Runner Skill Tree**:
   - Source: `.agents/skills/plan/SKILL.md` (to be moved to `.agents/skills/planner/SKILL.md`).
   - Skill name: `planner`.
   - Size limit: Under 5 KB.
   - Dynamic sub-skill loading: `wayfinder`, `to-spec`, `to-tickets`, `interface-engineering`, `domain-modeling`.
   - Role resolution: `planner` / `epic_planner` from `models.yml`.

2. **Orchestrator Pipeline**:
   - Pipeline flow: `$brief -> $planner -> $work -> $review -> $ship`.
   - Updated files: `.agents/skills/orchestrate/SKILL.md`, `.agents/skills/work/SKILL.md`, `.agents/skills/review/SKILL.md`, `.agents/skills/ship/SKILL.md`, `.agents/skills/brief/SKILL.md`.

3. **System Documentation & Indices**:
   - `README.md`, `AGENTS.md`, `SKILLS.md`, `SKILL-INDEX.md`.
   - `docs/five-runners-design.md`, `docs/shared-rules.md`, `docs/interface-engineering/adaptation.md`, `docs/interface-engineering/methodology.md`.

4. **Diagnostics & Tooling**:
   - `scripts/factory_doctor.py`: support `$planner` and `/planner` alongside built-in `/plan` (`BuiltinSlashCommandName.PLAN`).

5. **Test Suite**:
   - Rename `tests/test_plan_runner.py` to `tests/test_planner_runner.py`.
   - Update tests to assert existence and behavior of `.agents/skills/planner/SKILL.md`.
