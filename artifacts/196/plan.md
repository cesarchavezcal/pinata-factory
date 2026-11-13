# Plan: Merge-Risk Scoring for Merge Verdict (#196)

## Purpose
Replace the coarse `< 50 lines` rule with comprehensive 5-category merge-risk scoring (Alignment, Impact, Verification, Rollback cost, Error detection).

## Execution Order
1. **Build**: poteto-mode TDD build.
2. **Review**: independent interrogate audit (#195) + review-pr.
3. **merge-risk**: evaluate PR risk based on step 2 results (especially verification).
4. **Merge verdict**: AUTO-MERGE / WAIT FOR CÉSAR / DO NOT MERGE.

## Artifact Deliverables
- `.agents/skills/merge-risk/SKILL.md` (hub generic skill with MIT license & Denver Tech copyright)
- `scripts/merge_risk.py` (scoring engine & evaluator)
- `scripts/classify_pr_risk.py` (merge verdict integration)
- `.agents/skills/orchestrate/SKILL.md` (orchestrator order & checklist update)
- `tests/test_merge_risk.py` (unit tests covering scoring, low-risk, high-risk, NOT RUN)
- `tests/test_merge_verdict.py` (integration tests)
- `CHANGELOG.md`
- `artifacts/196/*` proof files
