# Plan: Issue #224 — feat(runners): implement $ship runner skill

## 1. Overview
Implement the fifth runner skill `$ship` (`.agents/skills/ship/SKILL.md`) in accordance with the Five Runner Skills Architecture (Epic #216). This replaces the obsolete legacy ship skill with the lightweight, risk-gated release runner.

## 2. Steps
1. **Unit Test Construction** (`tests/test_ship_runner.py`):
   - Assert `.agents/skills/ship/SKILL.md` exists and is under 5 KB (5120 bytes).
   - Assert frontmatter defines `name: ship`.
   - Assert role resolution references `models.yml` and `scorer`.
   - Assert strict non-hardcoded models invariant.
   - Assert invocation contracts (`$ship <issue>` and pipeline integration).
   - Assert integration with `merge-risk` and `scripts/merge_risk.py`.
   - Assert 5 scoring dimensions (Alignment, Impact, Verification, Rollback, Error Detection).
   - Assert strict 100% green CI auto-merge rule for low-risk PRs.
   - Assert prohibition of branch deletion (`--delete-branch` forbidden).
   - Assert mandatory halt with `WAIT FOR CÉSAR` on medium or high risk.
   - Assert artifact production (`artifacts/<id>/merge-risk.json`).
2. **Author `$ship` Skill** (`.agents/skills/ship/SKILL.md`):
   - Overwrite legacy file with concise, structured runner specification (< 5 KB).
   - Remove obsolete `.agents/skills/ship/agents/` folder.
3. **Verification & Audit**:
   - Run `pytest tests/test_ship_runner.py` and record `artifacts/224/test-evidence.txt`.
   - Author `artifacts/224/verify.md` and `artifacts/224/audit.json`.
   - Run `python3 scripts/merge_risk.py --issue 224` to generate `artifacts/224/merge-risk.json`.
4. **Changelog & Pull Request**:
   - Update `CHANGELOG.md` under `## [Unreleased]`.
   - Commit changes with conventional commit `feat(runners): implement $ship runner skill`.
   - Push to `origin/feat/224-ship-runner` via `governed_identity(target_user="cesarchavezcal")`.
   - Open PR targeting `main` with `Closes #224`.
   - Link PR via `link_pull_request`, wait for checks, and auto-merge on 100% green checks without deleting branch.
   - Update checklist in `#216`.
