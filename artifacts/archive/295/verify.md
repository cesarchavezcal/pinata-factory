# Verify: Issue #295

Independent review of `feat/295-clean-product-repos` at `cef523c040efcd346ecffce65cbc39f95505d7aa` before the proof commit. Worktree: `/Users/cesaradalbertochavezcalderon/Personal/pinata-factory-295`. PR: https://github.com/cesarchavezcal/pinata-factory/pull/304. Base: `origin/main` (`800aaea433726d95a27830ea5a918f2acb8b6989`).

This reviewer did not edit application code, did not merge, did not post GitHub comments, and did not pass `--delete-branch`. `scripts/review_pr.py` was `--dry-run` only (`submitted: false`).

## Auditor independence

`models.yml` on this commit (unchanged vs `origin/main`):

- `builder: gemini-4-neon-medium`
- `auditor: gemini-4-neon-high`
- `extra_review` is not set

Those two role strings differ. `grok-4.7-low` and `grok-4.7-high` are allowlisted in `models.allowed.yml` and also differ from each other. They are not the configured `builder` and `auditor` roles in `models.yml`.

This review thread is `grok-4.7-medium-fast`. It is a different agent from the builder thread. It is not `grok-4.7-high` and it is not `models.yml`'s `gemini-4-neon-high`. Cursor cannot pin the configured auditor slug. The model note in `audit.json` records that honestly.

`python3 scripts/run_audit.py --issue 295 --dry-run` resolved the configured auditor and then stopped:

```text
Audit Status: NOT RUN
Reason: Missing reviewer evidence: no reviewer commands or real outputs recorded
Checklist Line: gemini-4-neon-high audit: NOT RUN: Missing reviewer evidence: no reviewer commands or real outputs recorded
AUDIT_EXIT:0
```

The script cannot perform the interrogate headlessly. Without `--reviewer-evidence-file` or `--launch-t3` it returns NOT RUN and writes no proof. `--launch-t3` would start another reviewer thread, so it was not used. The adversarial review below was run in this thread. `run_audit.py` did not produce the verdict.

## PR existence

`gh pr view 304 --repo cesarchavezcal/pinata-factory` (2026-11-27):

- state `OPEN`, base `main`, head `feat/295-clean-product-repos`, mergeable `MERGEABLE`
- body contains `Closes #295`, `Closes #290`, and `**Verdict**: WAIT FOR CÉSAR`
- URL: https://github.com/cesarchavezcal/pinata-factory/pull/304

## verify-app

`.agents/skills/verify-app/SKILL.md` is present and is the hub stub. It still contains the `<app>` placeholder and `TODO: disposable launch command`. It does not prescribe a runnable factory check. This PR is scripts, docs, and rules, so the stub was not executed as an app UI verifier. No other repo's verify skill was used.

```text
ABSENT break-ui
ABSENT match
ABSENT viewports
verify-app skill file present
placeholder_app True
todo_launch True
```

UI checks:

- `break-ui`: NOT RUN: break-ui is not installed
- `match`: NOT RUN: match is not installed
- `viewports`: NOT RUN: viewports is not installed

## Runtime proof

A first sandboxed unit run made `git init` fail inside temp directories (19 errors). That run is discarded. The results below are the unsandboxed rerun.

### `python3 scripts/lint_factory.py`

stdout empty. Exit code 0.

### Named modules

```text
python3 -m unittest tests.test_scaffold_project tests.test_orchestrate_gate tests.test_brief_phase tests.test_factory_runner tests.test_projects_registry tests.test_sync_template
```

```text
FAIL: test_complete_issue_normalizes_without_questions (tests.test_brief_phase.TestBriefGenerationAndNormalization.test_complete_issue_normalizes_without_questions)
AssertionError: PosixPath('/private/var/folders/8r/wt6fj7h143x3g1gz5h[54 chars].md') != PosixPath('/var/folders/8r/wt6fj7h143x3g1gz5h24klq800[46 chars].md')

FAIL: test_worktree_path_resolution (tests.test_factory_runner.TestWorktreeManager.test_worktree_path_resolution)
AssertionError: PosixPath('/private/var/folders/8r/wt6fj7h143x3g1gz5h[59 chars]105') != PosixPath('/var/folders/8r/wt6fj7h143x3g1gz5h24klq800[51 chars]105')

Ran 66 tests in 5.220s
FAILED (failures=2)
UNIT_EXIT:1
```

64 tests passed, including the scaffold, orchestrate-gate, projects-registry, and sync-template tests. The passing run printed the expected Rule 0 rejection:

```text
Rule 0: Every runner invocation must be bound to an explicit issue identifier (#<N> or <N>), got: 'unanchored-text'
```

The other three path tests on this branch:

```text
FAIL: test_global_memory_path_default
AssertionError: PosixPath('/private/var/folders/8r/wt6fj7h143x3g1gz5h[37 chars]ory') != PosixPath('/var/folders/8r/wt6fj7h143x3g1gz5h24klq800[29 chars]ory')

FAIL: test_local_memory_path
AssertionError: PosixPath('/private/var/folders/8r/wt6fj7h143x3g1gz5h[50 chars]ory') != PosixPath('/var/folders/8r/wt6fj7h143x3g1gz5h24klq800[42 chars]ory')

FAIL: test_target_repo_verify_app_lookup_found
AssertionError: PosixPath('/private/var/folders/8r/wt6fj7h143x3g1gz5h[61 chars].md') != PosixPath('/var/folders/8r/wt6fj7h143x3g1gz5h24klq800[53 chars].md')

Ran 3 tests in 0.024s
FAILED (failures=3)
BRANCH_THREE_EXIT:1
```

### Same five tests on `origin/main` (detached worktree, main not modified)

Worktree `/tmp/pinata-factory-295-main` at `800aaea433726d95a27830ea5a918f2acb8b6989`.

```text
FFFFF
FAIL: test_complete_issue_normalizes_without_questions
AssertionError: PosixPath('/private/var/...') != PosixPath('/var/...')

FAIL: test_worktree_path_resolution
AssertionError: PosixPath('/private/var/...105') != PosixPath('/var/...105')

FAIL: test_global_memory_path_default
AssertionError: PosixPath('/private/var/...ory') != PosixPath('/var/...ory')

FAIL: test_local_memory_path
AssertionError: PosixPath('/private/var/...ory') != PosixPath('/var/...ory')

FAIL: test_target_repo_verify_app_lookup_found
AssertionError: PosixPath('/private/var/...md') != PosixPath('/var/...md')

Ran 5 tests in 0.102s
FAILED (failures=5)
MAIN_FIVE_EXIT:1
```

`git diff --name-only origin/main...HEAD` does not include `tests/test_brief_phase.py`, `tests/test_factory_runner.py`, `tests/test_dual_tier_memory.py`, or `tests/test_verify_pinata_skill.py`. The five `/var` vs `/private/var` failures are pre-existing on `origin/main`. They are not a #295 regression.

Doc tests touched by the diff also passed:

```text
python3 -m unittest tests.test_quickstart_and_init tests.test_scaffold_orchestrator
Ran 7 tests in 0.001s
OK
DOC_EXIT:0
```

## Plan checks (commands)

`scaffold_framework_project` does not call the skill installer or the template copy. The contract text is five lines. Default parent is `Path.home() / "Projects"`. A target inside `ROOT_DIR` raises before mkdir. `dry_run` skips registry registration. `add_project` uses `~/.pinata-factory/projects.json` unless `registry_path` is passed.

```text
CALLS_install False
CALLS_sync False
AGENTS_LINE_COUNT 5
```

`scripts/brief.py` and `scripts/factory_runner.py` are not in the diff. Missing `--issue` still exits 2:

```text
brief.py: error: the following arguments are required: --issue
BRIEF_EXIT:2

factory_runner.py: error: the following arguments are required: --issue
RUNNER_EXIT:2
```

`.factory/config.json` `repository` is only `workingRepoVisibility: public`. `.factory/template-sync.json` still has `templateRepo cesarchavezcal/pinata-factory` and has no diff. `scripts/project_adapter.py` has no diff. `delivery.deleteBranchOnMerge` is false.

`README.md` names Claude as an install engine and says that does not allowlist Claude models. It says the Phase 2 plugin installer and the Phase 3 worktree move are not part of this change. The old opening line "Claude-free software factory" was removed. The remaining "100% Claude & GPT Free" line is the pre-existing model prohibition, not a new allowlist.

Completed planning docs use the `✅_` prefix. `docs/planning/handoff-pinata-factory-ux/README.md` links to `../✅_journey-pinata-factory-ux.md`. Archived plans under `artifacts/archive/` still use the old names, which the plan left alone.

Exploratory / mint / anchored:

- `tests/test_orchestrate_gate.py` `classify_factory_entry` returns `ANCHORED`, `MINT_AND_ANCHOR` (`scripts/create_issue.py`, `application_edits` false), and `EXPLORATORY` (no `gh issue create`). Those tests passed in the named suite.
- The same split is in `AGENTS.md`, `.agents/rules/factory.md`, and the orchestrate, brief, planner, and work agent/skill files. `work` refuses edits when `#N` or `plan.md` is missing and says minting is not approval to code.

`git log -1 --format=%B` on `cef523c` includes `Co-authored-by: Cursor <cursoragent@cursor.com>`. Not rewritten. No force-push of that commit.

## Scope of the extra files

- `docs/external-factory-guide.md`: required. It still told contributors to `$orchestrate new` and to install `find-skills`. The plan retires that default path, and `tests/test_scaffold_orchestrator.py` already required this guide to document the scaffold. The edit matches the clean contract. The doc tests passed.
- `.factory/briefs/291.md`, `.factory/briefs/299.md`, and `docs/planning/291-prune-global-skills.md`: link-only updates to the `✅_` filenames. Required by the plan's "fix links that cite the old names".
- `tests/test_quickstart_and_init.py` and `tests/test_scaffold_orchestrator.py`: assertion updates so the README and scaffold skill rewrite still satisfy the existing doc tests. Required. Both modules passed (7 tests, exit 0).

No unjustified behavior change in those files.

## review-pr dry run

`scripts/review_pr.py --dry-run` read the builder's `artifacts/295/test-evidence.txt`, saw `failures=`, and returned `REQUEST_CHANGES` with "All tests must pass before approval." It did not edit the PR body. That string match does not know the failures also happen on `origin/main`. This review does not treat those five pre-existing path comparisons as a #295 finding.

## CI

NOT SCORED. Ship owns CI.
