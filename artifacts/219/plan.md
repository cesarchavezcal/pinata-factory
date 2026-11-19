# Plan: Issue #219 — Easy Model Switching

## Architecture & Implementation Plan

### 1. Model Registry and Invariants
- `models.allowed.yml`: Ensure only authorized Gemini models exist (`gemini-4-hydrogen-*`, `gemini-3.8-flash-*`). Remove `grok-4.7` and `cursor-small` from allowed list.
- `models.yml`: Single source of truth for runtime model roles (`builder`, `auditor`, `planner`, `epic_planner`, `subagents`, `scorer`, `briefer`). Ensure `subagents` is `gemini-3.8-flash-low`, and `builder != auditor`.

### 2. CI Check: Model Slug Validation Scanner in `scripts/validate_models.py`
- Extend `validate_models.py` with `scan_for_hardcoded_slugs(root_dir)`:
  - Scans tracked code files (skills `.agents/skills/**`, agents `.cursor/agents/**`, scripts `scripts/**`, rules `.cursor/rules/**`, docs `docs/**`, `AGENTS.md`, `README.md`, `CONTEXT.md`).
  - Ignores `models.yml`, `models.allowed.yml`, `tests/**`, `.factory/runs/**`, `.factory/briefs/**`, `artifacts/**`, `.git/**`.
  - Flags any occurrence of hardcoded model slugs (`gemini-`, `grok-`, `cursor-small`, `claude-`, `gpt-`).
  - Prints violating file and line number: `✗ Hardcoded model slug '<slug>' at <file>:<line>`.
  - Exits non-zero so CI is red if any slug is hardcoded outside allowed registry files.

### 3. Agent Frontmatter Generation & Consolidation
- Consolidate `.cursor/agents/`:
  - Retain one builder agent: `.cursor/agents/builder.md`.
  - Retain one interrogator agent: `.cursor/agents/interrogator.md`.
  - Remove deprecated agent duplicates (`builder-flash.md`, `builder-grok.md`, `evaluator-grok.md`, `interrogator-grok.md`).
  - Keep `routine-maker.md` clean of model slugs.
- Frontmatter generator function (`sync_agent_models(root_dir)`):
  - Reads `builder` and `auditor` from `models.yml`.
  - Updates `builder.md` with `model: <builder_model>`.
  - Updates `interrogator.md` with `model: <auditor_model>`.
  - Can be invoked directly or via `setup-models.sh` / `validate_models.py --sync-agents`.

### 4. Guided Hub Skill `$setup-models` & Script Upgrade
- Implement `.agents/skills/setup-models/SKILL.md`:
  - Generic hub skill for guided model configuration.
  - Queries available models from `models.allowed.yml`.
  - Proposes role assignment based on cost and capability:
    - cheap models for `briefer`, `scorer`, and `subagents`.
    - strong models for `builder` and `planner`.
    - independent model for `auditor` (`auditor != builder`).
  - Shows proposed role map, prompts for user confirmation/approval, and writes `models.yml`.
  - Regenerates agent frontmatter.
- Upgrade `scripts/setup-models.sh` and python helper to support interactive or headless role configuration matching the skill.

### 5. Codebase Decoupling: Replace Slugs with Roles
- Replace model slug literals across:
  - `.agents/skills/`: `brief/SKILL.md`, `fix-bug/SKILL.md`, `implement-ticket/SKILL.md`, `orchestrate/SKILL.md`, `review-pr/SKILL.md`, `review/SKILL.md`, `ship/SKILL.md`, `work/SKILL.md`.
  - `scripts/`: `brief.py`, `classify_pr_risk.py`, `evaluate_run.py`, `run_log.py`, `score_pr.py`, `validate_pr_proof.py`.
  - `AGENTS.md`, `README.md`, `CONTEXT.md`, `.cursor/rules/factory.mdc`, `docs/setup.md`.
  - `.github/workflows/ci.yml`: Update agent file existence checks to `builder.md` and `interrogator.md`.

### 6. Test Suite Updates
- In `tests/test_models.py`:
  - Test validation fails with file:line when a slug appears outside `models.yml` / `models.allowed.yml`.
  - Test `$setup-models` / `setup-models.sh` rejects `auditor == builder`.
  - Test agent frontmatter generation from `models.yml`.
  - Test `models.allowed.yml` contains no Grok or Cursor models.
- In `tests/test_validate_pr_proof.py` and `tests/test_risk_gated_audit.py`:
  - Update any references expecting old agent filenames or slug assertions to check the new `builder.md` / `interrogator.md` and role decoupling.
- Ensure 100% of all tests pass.

## Edge Cases
- Comments or documentation containing model slugs in forbidden locations must be cleaned or rephrased with role names.
- Regex scanner must not trigger on `validate_models.py` itself or regex patterns.
- Interactive setup gracefully handles non-interactive/default executions.

No questions, starting build.
