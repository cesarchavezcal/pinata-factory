# Plan: Issue #214 — Cheap $brief Pre-Prompt Phase

## Architecture & Seams
1. **Briefer Role & Configuration (`models.yml`, `scripts/validate_models.py`, `scripts/setup-models.sh`)**:
   - Add `briefer: gemini-3.8-flash-low` to `models.yml`.
   - Update `REQUIRED_ROLES` in `scripts/validate_models.py` to enforce presence of `briefer`.
   - Update `scripts/setup-models.sh` with `--briefer` parameter and defaults.
2. **Issue Briefer Engine (`scripts/brief.py`)**:
   - `generate_brief(issue_data, answers)`:
     - Extracts and validates Goal, Done when, Don't touch.
     - Complete task cards bypass questions and produce normalized task card in `.factory/briefs/<N>.md`.
     - Incomplete task cards formulate 3-4 clarifying questions, mark status `Awaiting César's response`, and halt.
     - Answers submitted by César are incorporated into the brief and resolve the gate.
   - `validate_brief_for_orchestrate(issue_id)`:
     - Reads `.factory/briefs/<N>.md`.
     - Raises clear error if missing or if unanswered questions exist.
     - Provides brief content as prompt.
   - `log_brief_run(...)`:
     - Appends brief telemetry (`stage="brief"`, estimated tokens, duration, `builder=briefer_model`) to `.factory/runs/runs.jsonl`.
3. **Generic Skill Definition (`.agents/skills/brief/SKILL.md`) & `AGENTS.md`**:
   - Author generic hub skill `brief/SKILL.md`.
   - Document `$brief` and `briefer` role in `AGENTS.md`.
4. **Orchestrator Gates & Worktree Sync**:
   - Document Brief Pre-Prompt Gate in `.agents/skills/orchestrate/SKILL.md` and `.agents/skills/implement-ticket/SKILL.md`.
   - Update `scripts/factory_runner.py` `_sync_planning_artifacts` to mirror `.factory/briefs/<id>.md` into isolated worktrees.
5. **Testing**:
   - Comprehensive test suite in `tests/test_brief_phase.py` covering:
     - Briefer role in `models.yml` and validation.
     - Complete issue normalization without questions.
     - Incomplete issue generating 3-4 questions and halting.
     - Incorporation of César's answers.
     - `$orchestrate` reading valid brief and failing on unanswered questions.
     - Run log recording of brief tokens and duration.
     - Skill presence and `AGENTS.md` documentation.

No questions, starting build.
