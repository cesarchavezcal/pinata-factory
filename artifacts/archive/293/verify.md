# Verify #293

**Target**: `cesarchavezcal/pinata-factory` worktree `~/.pinata-factory/worktrees/cesarchavezcal/pinata-factory/293`
**Builder model** (`models.yml`): `gemini-4-neon-medium`

## Runtime verification

Command:

```bash
python3 -m unittest discover tests
```

Local result on macOS (darwin 25.6.0): **exitCode 1**, 507 tests, 3 failures. Full log: `artifacts/293/test-evidence.txt`.

Failures, all `Path.resolve()` `/var` vs `/private/var` identity on this machine:

- `test_brief_phase.TestBriefGenerationAndNormalization.test_complete_issue_normalizes_without_questions`
- `test_dual_tier_memory.TestDualTierMemory.test_global_memory_path_default`
- `test_dual_tier_memory.TestDualTierMemory.test_local_memory_path`

These compare an unresolved tempfile path with `Path.resolve()`. Linux CI paths are already canonical, so this mismatch does not reproduce there. `tests.test_factory_runner`, `tests.test_project_adapter`, and `tests.test_projects_registry` passed, including persistence, unmerged-cleanup refusal, stale cleanup, bare-mirror clone, overlay exclude, and verification fallback.

## verify-app

`resolve_verification_plan` does not treat the hub template `verify-app` as a project skill. This repository has no separate runtime app surface. Phase 4a for this change is the unit suite above.

`NOT RUN: no project verify-<app> execution`. The hub template was not used as a fallback.
