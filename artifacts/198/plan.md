# Implementation Plan: Issue #198

## 1. Goal
Switch factory Gemini roles from `gemini-3.8-flash` to `gemini-4-hydrogen` (`gemini-4-hydrogen-high` for builder/planners, `gemini-4-hydrogen-low` for scorer), while setting `auditor` to `gemini-3.8-flash-high` per César's updated scope (no Grok models) and keeping `subagents` as `cursor-small`.

## 2. Technical Strategy
1. **Model Whitelist (`models.allowed.yml`)**:
   - Add `gemini-4-hydrogen-low`, `gemini-4-hydrogen-medium`, `gemini-4-hydrogen-high`.
   - Retain existing `gemini-3.8-flash-*` entries for backwards compatibility.
2. **Setup Automation (`scripts/setup-models.sh`)**:
   - Update default builder to `gemini-4-hydrogen-high` and default scorer to `gemini-4-hydrogen-low`.
   - Update help text and option descriptions.
3. **Committed Configuration (`models.yml`)**:
   - Update `builder: gemini-4-hydrogen-high`
   - Update `planner: gemini-4-hydrogen-high`
   - Update `epic_planner: gemini-4-hydrogen-high`
   - Update `scorer: gemini-4-hydrogen-low`
   - Update `auditor: gemini-3.8-flash-high` (maintains invariant `auditor != builder`) and maintain `subagents: cursor-small`.
4. **Automation Scripts (`scripts/`)**:
   - `scripts/score_pr.py`: update default scorer to `gemini-4-hydrogen-low`.
   - `scripts/evaluate_run.py`: update default role dictionary and builder fallback to `gemini-4-hydrogen-high` / `low`.
   - `scripts/run_log.py`: update default builder argument to `gemini-4-hydrogen-high`.
   - `scripts/setup-labels.sh`: update label description for rework.
5. **Factory Configuration & Skills**:
   - `.factory/config.json`: update scout, planner, builderStandard, rework, verifier model strings.
   - `.factory/WORK-ITEM.example.json` and `.factory/work-item.schema.json`.
   - Skills: `.agents/skills/fix-bug/SKILL.md`, `implement-ticket/SKILL.md`, `run-epic/SKILL.md`.
   - Cursor definitions: `.cursor/agents/builder-flash.md`, `.cursor/agents/routine-maker.md`, `.cursor/rules/factory.mdc`.
6. **Documentation & Changelog**:
   - `AGENTS.md`, `CONTEXT.md`, `README.md`, `docs/setup.md`.
   - `CHANGELOG.md`: document model upgrade under `[Unreleased]`.
7. **Test Suite**:
   - Update test assertions across `tests/test_models.py`, `tests/test_score_pr.py`, `tests/test_evaluate_run.py`, etc.
   - Run full test suite (`python3 -m unittest discover tests`).
8. **Proof Files & Smoke Run**:
   - Real smoke run proof recorded in `artifacts/198/smoke.md` (thread id `mcp:launch:a36337cb42c46554b0a1cdbbc98745ec43d770cce29aea8d8ccec58b5a2e97a0`).
   - Test evidence recorded in `artifacts/198/test-evidence.txt`.
   - Verification status recorded in `artifacts/198/verify.md`.
   - Audit status recorded in `artifacts/198/audit.json` (or NOT RUN).

## 3. Risk & Merge Order
- High-risk classification due to model configuration change.
- Verdict: WAIT FOR CÉSAR.
- Concurrent PR #197 (`feat/195-interrogate-audit`):
  - Overlap in `CHANGELOG.md` and skill docs.
  - Recommended merge order: PR #197 merges first, then rebase #198 onto `main`, or cleanly merge #198 after #197.
