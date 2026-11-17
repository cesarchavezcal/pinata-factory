# Plan: Issue #226 — test(runners): verify handoff contracts and pipeline integration

## 1. Overview
Implement comprehensive integration tests in `tests/test_five_runners_pipeline.py` to validate handoff contracts, sequential ordering, standalone invocability, and missing artifact error gates across the Five Runner Skills Architecture.

## 2. Steps
1. **Integration Test Suite** (`tests/test_five_runners_pipeline.py`):
   - Verify all five runner skills exist under `.agents/skills/` and are strictly under 5 KB.
   - Verify `$orchestrate` skill exists and is strictly under 6 KB.
   - Verify sequential contract: `$brief -> $plan -> $work -> $review -> $ship`.
   - Verify role resolution across runners matches `models.yml` canonical roles (`briefer`, `planner`, `builder`, `auditor`, `scorer`) without hardcoding model names.
   - Verify handoff file chain and simulation:
     - Brief output `.factory/briefs/<N>.md`
     - Plan outputs `artifacts/<id>/plan.md` & `artifacts/<id>/context.md`
     - Work output `artifacts/<id>/test-evidence.txt`
     - Review outputs `artifacts/<id>/verify.md` & `artifacts/<id>/audit.json`
     - Ship output `artifacts/<id>/merge-risk.json`
   - Verify missing handoff file handling stops or flags missing proofs.
   - Verify standalone invocation contracts documented in each skill.
2. **Execute Full Test Suite**:
   - Run `python3 -m unittest discover tests`.
   - Ensure 100% test pass with 0 failures and 0 errors.
   - Save `artifacts/226/test-evidence.txt`.
3. **Verification & Audit**:
   - Produce `artifacts/226/verify.md`, `artifacts/226/audit.json`, and run `python3 scripts/merge_risk.py --issue 226` to generate `artifacts/226/merge-risk.json`.
4. **Changelog & Pull Request**:
   - Update `CHANGELOG.md` under `## [Unreleased]`.
   - Commit with message `test(runners): verify handoff contracts and pipeline integration (#226)`.
   - Push branch `feat/226-pipeline-integration-tests` via `governed_identity(target_user="cesarchavezcal")`.
   - Open PR targeting `main` with `Closes #226` and `Closes #216`.
   - Link PR, watch, and auto-merge on 100% green checks without deleting branch.
   - Update checkboxes on Epic #216 and verify parent epic closure.
