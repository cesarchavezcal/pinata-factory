# Plan: Issue #225 — feat(runners): refactor thin $orchestrate harness and remove run-epic

## 1. Overview
Refactor `.agents/skills/orchestrate/SKILL.md` into a lean, sequential pipeline dispatcher (< 6 KB) and decommission the legacy `run-epic` skill per Phase 6 of Epic #216.

## 2. Steps
1. **Unit Test Construction** (`tests/test_orchestrate_thin_harness.py`):
   - Assert `.agents/skills/orchestrate/SKILL.md` exists and is strictly under 6 KB (6144 bytes).
   - Assert frontmatter defines `name: orchestrate`.
   - Assert sequential execution order: `brief -> plan -> work -> review -> ship`.
   - Assert individual standalone runner invocability.
   - Assert file-based handoff contracts (`.factory/briefs/<N>.md`, `plan.md`, `test-evidence.txt`, `verify.md`, `audit.json`, `merge-risk.json`).
   - Assert presence of Merge verdict keywords (`AUTO-MERGE`, `WAIT FOR CÉSAR`, `DO NOT MERGE`).
   - Assert that `.agents/skills/run-epic/SKILL.md` does NOT exist.
   - Assert planning skills (`wayfinder`, `to-spec`, `to-tickets`) do not set `disable-model-invocation: true`.
2. **Remove Obsolete Skills & Update Documentation**:
   - Delete `.agents/skills/run-epic/` (and obsolete `tests/test_run_epic_skill.py`).
   - Remove obsolete `tests/test_orchestrate_skill.py` (superseded by `test_orchestrate_thin_harness.py`).
   - Update `AGENTS.md`, `SKILLS.md`, `README.md`, and `docs/setup.md` to remove stale `run-epic` references and point to the five runner architecture.
3. **Author Thin `$orchestrate` Skill** (`.agents/skills/orchestrate/SKILL.md`):
   - Concise (< 6 KB) pipeline dispatcher outlining the 5 sequential stages, file handoffs, standalone subcommands, and merge verdict enforcement.
4. **Verification & Audit**:
   - Run tests: `python3 -m unittest discover tests`.
   - Produce `artifacts/225/test-evidence.txt`, `artifacts/225/verify.md`, `artifacts/225/audit.json`, and `artifacts/225/merge-risk.json`.
5. **Changelog & Pull Request**:
   - Update `CHANGELOG.md` under `## [Unreleased]`.
   - Commit changes with conventional commit `feat(runners): refactor thin $orchestrate harness and remove run-epic (#225)`.
   - Push branch `feat/225-orchestrate-thin-harness` via `governed_identity(target_user="cesarchavezcal")`.
   - Create PR with `Closes #225`, link PR, wait for checks, and auto-merge on 100% green checks without deleting branch.
   - Update checklist in `#216`.
