# Verify: Issue #292

**verify-app:** present at `.agents/skills/verify-app/SKILL.md`. It is the hub stub. Launch, doctor, and drive commands are still placeholders, so there is no app surface to drive.

**Runtime proof:** unit tests in the issue worktree.

```text
python3 -m unittest tests.test_models tests.test_score_pr tests.test_review_pr tests.test_lint_factory tests.test_interrogate_audit -q
python3 scripts/validate_models.py
python3 scripts/lint_factory.py
```

exitCode: 0 after the audit rework (unavailable-model stop, four presets, scorer acceptance of this diff).

`verify-app` user-surface drive: NOT RUN: stub skill has no launch command.
