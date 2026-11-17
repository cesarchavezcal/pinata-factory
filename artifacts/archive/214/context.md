# Context Scout: Issue #214

## Objective
Add a cheap `$brief <issue>` pre-prompt phase before `$orchestrate` to achieve high-quality prompt sharpening (testable criteria, non-goals, edge cases, clear scope) without the excessive token consumption of interactive assistants or expensive models re-planning.

## Target Systems & Seams
1. **Model Configuration (`models.yml`, `scripts/validate_models.py`, `scripts/setup-models.sh`)**:
   - Introduce `briefer` role in `models.yml` (default `gemini-3.8-flash-low`).
   - Validate `briefer` is required, conforms to allowed models, and rejects prohibited models.
   - Synchronize via `setup-models.sh` with `--briefer` support.
2. **Pre-Prompt Normalization Engine (`scripts/brief.py`)**:
   - Reads issue details (`gh issue view` via `governed_identity`).
   - Analyzes task card: if complete (Goal, Done when, Don't touch), skips questions and normalizes into `.factory/briefs/<N>.md`.
   - If incomplete: asks 3-4 concrete clarifying questions and halts without guessing.
   - Updates brief with César's answers upon provision.
   - Checks brief readiness for `$orchestrate`.
   - Records brief phase telemetry (`stage="brief"`, tokens, duration) to `.factory/runs/runs.jsonl`.
3. **Generic Hub Skill (`.agents/skills/brief/SKILL.md`)**:
   - Generic skill in hub per César's instruction.
   - Documented concisely in `AGENTS.md`.
4. **Orchestrator Integration (`.agents/skills/orchestrate/SKILL.md`, `implement-ticket/SKILL.md`, `factory_runner.py`)**:
   - Step 0 Brief Pre-Prompt Gate: reads `.factory/briefs/<N>.md` as prompt.
   - Halts if brief has open questions.
   - Worktree runner synchronizes brief file into issue staging worktrees.
