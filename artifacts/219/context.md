# Context Scout: Issue #219

## Goal
Switching a model is one change in `models.yml` (or one run of `$setup-models`). Skills, agents, and scripts name only roles (`builder`, `auditor`, `planner`, `epic_planner`, `scorer`, `subagents`, `briefer`). Real model names live strictly in `models.yml` and `models.allowed.yml`.

## Targeted Systems & Seams
1. **Model Source of Truth (`models.yml`, `models.allowed.yml`)**:
   - `models.yml`: maps roles (`builder`, `auditor`, `planner`, `epic_planner`, `subagents`, `scorer`, `briefer`) to model slugs.
   - `models.allowed.yml`: allowed model pool. Grok and Cursor slugs removed; only allowed Gemini slugs permitted.
2. **Model Validation (`scripts/validate_models.py`)**:
   - Validates `models.yml` against `models.allowed.yml` and role invariants (`auditor != builder`).
   - Extended scanner: enforces no model slugs (`gemini-`, `grok-`, `cursor-small`, `claude-`, `gpt-`, etc.) appear in skills, agent definitions, rules, docs, or scripts outside `models.yml` and `models.allowed.yml`.
   - Emits exact file path and line number on violation to fail CI.
3. **Agent Definitions (`.cursor/agents/`)**:
   - Consolidated into single `builder.md` and single `interrogator.md`.
   - Frontmatter `model:` generated directly from `models.yml`.
4. **Guided Setup Skill & Script (`.agents/skills/setup-models/SKILL.md`, `scripts/setup-models.sh`)**:
   - Interactive guided skill `$setup-models` in factory hub.
   - Queries available models, proposes cost/tier role mapping (`auditor != builder`), waits for approval, writes `models.yml`, and syncs agent frontmatter.
5. **Codebase Cleanup**:
   - Replace model slug literals with role names in skills, scripts, rules, and documentation.
6. **Test Coverage (`tests/test_models.py`, `tests/test_validate_pr_proof.py`)**:
   - Tests verify hardcoded slug validation failure with file and line.
   - Tests verify `$setup-models` / `setup-models.sh` forbids `auditor == builder`.
   - Tests verify agent frontmatter generation from `models.yml`.
