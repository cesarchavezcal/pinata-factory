# Implementation Plan: Issue #264 — docs: update CHANGELOG.md and README.md for recent runner and intake features (#254-#260)

**Issue**: [#264](https://github.com/cesarchavezcal/subzero-agent-factory/issues/264)
**Stage**: `$planner` -> `$work` handoff
**Target Repository**: `cesarchavezcal/subzero-agent-factory`

## 1. Goal
Document all recent architecture and runner features merged in PRs #256-#263 across `CHANGELOG.md` and `README.md`, ensuring 100% alignment with the Five Runner Skills architecture, Rule 0 issue anchor requirements, programmatic issue generation, intake remote branch synchronization, and `ui-sdk` interface integration.

## 2. Requirements & Diff Plan

### `CHANGELOG.md`
Add the following entries under `## [Unreleased]`:
- **`### Added`**:
  - Rule 0 Issue-Anchor hard gate on `$orchestrate` and `$brief` intake to prevent unanchored prompt drift ([#259](https://github.com/cesarchavezcal/subzero-agent-factory/issues/259)).
  - Programmatic issue generation CLI (`scripts/create_issue.py`) and mechanical runner stage boundary guards ([#260](https://github.com/cesarchavezcal/subzero-agent-factory/issues/260)).
  - Integration of `@ui-sdk/react` and `ui-sdk` skill into interface-engineering and component evolution pipeline ([#258](https://github.com/cesarchavezcal/subzero-agent-factory/issues/258)).
  - Intake remote default branch synchronization in `scripts/select_project.py` with `--pull`/`--no-pull` flags ([#254](https://github.com/cesarchavezcal/subzero-agent-factory/issues/254)).
- **`### Changed`**:
  - Rename `$plan` runner skill to `$planner` to eliminate verb collisions with plan mode ([#255](https://github.com/cesarchavezcal/subzero-agent-factory/issues/255)).

### `README.md`
- **Workflow Overview**:
  - Emphasize the Rule 0 Issue-Anchor Hard Gate: every `$orchestrate` and `$brief` invocation requires an explicit anchored GitHub issue identifier (`#<N>`), with `scripts/create_issue.py` used to provision canonical issue forms.
  - Clarify Five Runner skills sequencing (`$brief ──▶ $planner ──▶ $work ──▶ $review ──▶ $ship`).
  - Document remote default branch auto-synchronization during `$orchestrate select <project>` / `select_project.py`.
  - Document `ui-sdk` support within interface engineering skills.
- **Repository Structure Map**:
  - Update `.agents/skills/` directory listing with current runners (`brief`, `planner`, `work`, `review`, `ship`, `interface-engineering`, `select-project`, `scaffold-project`, `factory-doctor`).
  - Update `scripts/` directory listing with newly added utility scripts (`brief.py`, `create_issue.py`, `factory_runner.py`, `factory_daemon.py`, `projects_registry.py`, `select_project.py`, `skills_resolver.py`).

## 3. Don't Touch
- Do not modify `models.yml` or `models.allowed.yml`.
- Do not modify core script logic in `scripts/factory_runner.py` or `scripts/brief.py`.
- Do not alter test suite logic.
- Do not remove existing valid changelog entries.

## 4. Edge Cases
- Invalid or broken markdown links in `CHANGELOG.md` or `README.md`.
- Stale references to deprecated `$plan` runner command or legacy `run-epic` paths.
- Escaped dollar signs (`\$orchestrate`, `\$planner`) in tables and code blocks to prevent LaTeX math delimiters from formatting prose.

## 5. Test Plan
- Run documentation validation and lint checks:
  - `python3 scripts/validate_conventions.py`
  - `python3 scripts/validate-models.py`
  - `python3 -m unittest discover tests`
- Verify `git status` reports only `CHANGELOG.md`, `README.md`, and planning artifacts.

## 6. Open Questions
None (all resolved).
