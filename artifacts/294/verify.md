# Verify — issue #294 / PR #305

**Reviewer runtime (this session):** Cursor Grok 4.6 (`cursor-grok-4.6-medium-fast`). This is not `models.yml` `auditor` (`gemini-4-neon-high`). That Gemini slug is not available here. The builder session that wrote the code was Grok 4.7. `models.yml` still has `builder: gemini-4-neon-medium` and `auditor: gemini-4-neon-high` (strings differ).

**Commit reviewed:** `a294379e77204405815dd40012705e94bdd709de`  
**Worktree:** `/Users/cesaradalbertochavezcalderon/Personal/grok-bot-agent-factory/.factory/worktrees/cesarchavezcal/pinata-factory/294`

## 1. verify-<app>

Looked for `<target_repo_root>/.agents/skills/verify-<app>/SKILL.md`.

Only hub stub present: `.agents/skills/verify-app/SKILL.md`.

**NOT RUN: no verify-<app> skill in target repo.**

Did not run the hub stub as proof.

## 2. UI checks

No UI change in this PR.

- **break-ui:** NOT RUN: not a UI change
- **match:** NOT RUN: not a UI change
- **viewports:** NOT RUN: not a UI change

## 3. New module tests (re-run by this reviewer)

Sandbox first run failed with `PermissionError` creating `/var/folders/.../.claude` (sandbox). Re-ran outside sandbox.

Command:

```
python3 -m unittest tests.test_global_factory_setup
```

Real output:

```
...........
----------------------------------------------------------------------
Ran 11 tests in 3.374s

OK
```

exit 0.

## 4. Don't-touch

Command:

```
git diff origin/main...HEAD --name-only -- README.md AGENTS.md CONTEXT.md models.yml models.allowed.yml models.templates.yml scripts/init.sh scripts/git_identity.py scripts/skills_resolver.py scripts/factory_runner.py scripts/setup-models.sh .agents/
```

Output: empty (no don't-touch files modified).

Full name-only diff (11 files, all allowed by the plan):

```
.factory/briefs/294.md
CHANGELOG.md
artifacts/294/context.md
artifacts/294/plan.md
artifacts/294/test-evidence.txt
docs/planning/global-factory-setup-294.md
scripts/global_factory_setup.py
share/pinata-factory/BOOTSTRAP.md
share/pinata-factory/plugins/antigravity/plugin.json
share/pinata-factory/plugins/claude/plugin.json
tests/test_global_factory_setup.py
```

No new skill directory under `.agents/skills/`.

## 5. Adversarial checks vs plan

Read `scripts/global_factory_setup.py` and `tests/test_global_factory_setup.py`. Behavior that matches the plan (no counterexample command):

- Install is idempotent with readback; symlink kept when probe succeeds; copy fallback per engine when probe rejects symlink.
- `check_for_update` never calls `apply_update`; default `timeout_s` is `2.0`; mid-task deferral skips fetcher; notice text has no banned urgency words.
- `effective_skill` returns project-local `.agents/skills/<name>` when `SKILL.md` exists.
- Auth uses injected runners; tests patch `subprocess.run` / `Popen` and do not invoke real `gh`.
- Uninstall removes Factory-owned links/copies only; discard raises `WorktreeEscapeError` outside `.pinata-factory/worktrees`.
- Library code does not call `Path.home()` or `os.path.expanduser` (only `main()` reads `HOME`).

**Verified finding (plan: keep `python3 -m unittest discover tests` green; CI 100% green):** this branch fails `tests.test_score_pr.TestScorePR.test_score_pr_cli_base_and_head` because `score_pr.py` treats the substring `claude` as a forbidden model reference. That test **passes on origin/main** and **fails on this branch**. GitHub check `ci` is FAILURE.

Command (this branch):

```
python3 scripts/score_pr.py --base HEAD~1 --head HEAD --json
```

Output:

```
ERROR: Forbidden model or reference 'claude' detected in PR diff: +    manifest = source_root / "share" / "pinata-factory" / "plugins" / "claude" / "plugin.json"
```

Same unittest on origin/main (`800aaea`, worktree `/tmp/pinata-factory-main-294`): OK.

The five `/private/var` vs `/var` failures in builder `test-evidence.txt` also fail on origin/main (same five tests). They did **not** fail GitHub `ci` (Ubuntu). Recorded as pre-existing on macOS only.

## 6. review_pr.py

`--help` accepted `--pr`, `--issue`, `--diff`, `--dry-run`, `--json`. Ran dry-run so it would not edit the PR body.

```
python3 scripts/review_pr.py --pr 305 --issue 294 --repo cesarchavezcal/pinata-factory --diff /tmp/pr-305.diff --task-card .factory/briefs/294.md --test-evidence artifacts/294/test-evidence.txt --dry-run --json
```

Verdict `REQUEST_CHANGES` because builder `artifacts/294/test-evidence.txt` contains `FAILED (failures=5)` from full-suite discover. Dry-run: `"recorded": false`, `"submitted": false`.

## 7. run_audit.py

`--help` then:

```
python3 scripts/run_audit.py --issue 294 --pr 305 --repo-root <worktree> --artifacts-dir <worktree>/artifacts/294 --dry-run
```

Exact result:

```
Audit Status: NOT RUN
Reason: Missing reviewer evidence: no reviewer commands or real outputs recorded
Checklist Line: gemini-4-neon-high audit: NOT RUN: Missing reviewer evidence: no reviewer commands or real outputs recorded
```

Passing this session's real model in `--reviewer-evidence-file` was rejected:

```
Audit Configuration Error: Prohibited model in reviewer evidence: cursor-grok-4.6-medium-fast
```

Did not invent a `gemini-4-neon-high` evidence payload. Interrogate audit status: **NOT RUN**.

## 8. CI (`gh pr checks 305`)

```
ci	fail	52s	https://github.com/cesarchavezcal/pinata-factory/actions/runs/46029063373/job/140608044906
formal-verify	pass	17s	https://github.com/cesarchavezcal/pinata-factory/actions/runs/46029063373/job/140607885963
```

CI log FAIL: `test_score_pr_cli_base_and_head` `AssertionError: 1 != 0` (Ran 513 tests, failures=1).

## Gate

Independent review **FAIL**: new module tests are green and don't-touch is clean, but existing suite / GitHub `ci` is red on a branch-introduced `claude` scorer hit. High-risk PR remains WAIT FOR CÉSAR (no merge from this stage).
