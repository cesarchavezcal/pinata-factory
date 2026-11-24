# Stage 4 Independent Verification & Audit Report: Issue #280 (Round 3)

- **Issue**: #280 (`feat: adopt curated pstack engineering skills and gated reframe`)
- **Review Round**: Round 3 (after targeted fix in `5d3ea832afc993e45e49d8e495b7632dd7691498` and evidence refresh in `989e1d9975a29bffa5125fce74307f5511ad4c8e`)
- **Branch**: `feat/280-adopt-curated-pstack-skills`
- **Commit Reviewed**: `989e1d9975a29bffa5125fce74307f5511ad4c8e` (`5d3ea83` tightens `scripts/score_pr.py` and `tests/test_score_pr.py`; `989e1d9` updates only `artifacts/280/test-evidence.txt`)
- **Timestamp (UTC)**: `2026-11-24T18:46:56Z`
- **Auditor Model**: `gemini-4-neon-high`
- **Builder Model**: `gemini-4-neon-medium`
- **Auditor Independence Check**: `PASS` (`models.yml`: `auditor: gemini-4-neon-high` != `builder: gemini-4-neon-medium`)
- **PR Risk Tier**: `high-risk` (`python3 scripts/classify_pr_risk.py --base origin/main --head HEAD --label` -> `high-risk`; requires `WAIT FOR CÉSAR` per ADR 0001)
- **Overall Verdict**: `PASS` (`no verified findings`; Round 2 `_strip_allowed_skill_sources` bypass finding is completely resolved)

---

## Sequential Verification Gates

### 1. Auditor Independence (`models.yml`)
- Verified `models.yml`: `auditor: gemini-4-neon-high`, `builder: gemini-4-neon-medium` (`auditor != builder` enforced).
- `python3 scripts/validate-models.py` exited `0` (`models.yml is valid and synchronized`).
- `python3 scripts/validate_models.py` and `python3 scripts/score_pr.py --check-model` both exited `0` (`Scorer model 'gemini-4-hydrogen-low' is valid and available`).

### 2. Builder Test Evidence (`artifacts/280/test-evidence.txt`)
- File exists (`130` lines, recorded `2026-11-24T18:42:38Z`, `head_commit: 5d3ea832afc993e45e49d8e495b7632dd7691498`) with real passing terminal outputs (`score_pr.py` exit `0`, `validate-models.py` exit `0`, `lint_factory.py` exit `0`, `tests/test_score_pr.py` `Ran 12 tests in 0.150s` `OK`, and `unittest discover tests` `Ran 495 tests in 21.093s` `OK`).
- `git diff 5d3ea832afc993e45e49d8e495b7632dd7691498..HEAD --stat` modifies only `artifacts/280/test-evidence.txt` (`1 file changed, 67 insertions(+), 128 deletions(-)`).
- Auditor independently re-executed the targeted and full test suites on `HEAD` (`989e1d9`):
  - `python3 -m unittest -v tests/test_score_pr.py` -> `Ran 12 tests in 0.148s` (`OK`, exit `0`).
  - `python3 -m unittest -v tests/test_pstack_adoption.py tests/test_init_skills_pinning.py tests/test_score_pr.py tests/test_shared_rules_and_skill_index.py tests/test_five_runners_pipeline.py` -> `Ran 32 tests in 0.273s` (`OK`, exit `0`).
  - `TMPDIR="$(python3 -c 'import os; print(os.path.realpath(os.environ.get("TMPDIR", "/tmp")))')" python3 -m unittest discover tests` -> `Ran 495 tests in 19.798s` (`OK`, exit `0`).
  - Fresh clone (`git clone --no-hardlinks . "$PROBE_DIR/repo"`): `.agents/skills/show-me-your-work/scripts/log.sh` preserved `-rwxr-xr-x@`, and `python3 -m unittest -v tests/test_pstack_adoption.py tests/test_init_skills_pinning.py tests/test_score_pr.py` passed (`Ran 20 tests in 0.252s`, `OK`, exit `0`).

### 3. Target-Repo Runtime Verification (`verify-<app>`)
- `NOT RUN: no verify-<app> skill in target repo` (`.agents/skills/verify-app/SKILL.md` is the generic hub template stub; no target-repo `verify-<app>` implementation exists in `subzero-agent-factory`).

### 4. UI Checks (`break-ui`, `match`, `viewports`)
- `NOT RUN: no UI changes in git diff origin/main..HEAD` (PR modifies `.agents/`, `scripts/init.sh`, `scripts/score_pr.py`, `skills-lock.json`, catalogs, docs, artifacts, and Python tests only).

### 5. PR Diff Lint Gate (`review-pr`) & Factory Checks
- **Bare Dry-Run Check**: `python3 scripts/review_pr.py --dry-run` exited `1` (`Error: Either --pr or --diff must be specified.`).
- **PR Review Dry-Run (against `.factory/briefs/280.md` and `artifacts/280/test-evidence.txt`)**:
  - `git diff origin/main..HEAD > "$DIFF_TMP" && python3 scripts/review_pr.py --diff "$DIFF_TMP" --task-card .factory/briefs/280.md --test-evidence artifacts/280/test-evidence.txt --dry-run --json` -> `verdict: "APPROVE"`, `round: 1/3`, `models: {"auditor": "gemini-4-neon-high", "builder": "gemini-4-neon-medium"}`, `findings: []`, `33` changed files inspected, `dry_run: true`, exit `0`. (Note: an earlier concurrent invocation executed while `discover tests` temporarily mutated `models.yml` was discarded; sequential run after `discover tests` confirmed exact `models.yml` values.)
- **PR Scorer**:
  - `python3 scripts/score_pr.py --base origin/main --head HEAD --json` -> exit `0` (`{"score": 8.0, "reason": "Large diff size (>300 lines) exceeds tracer-bullet target, comprehensive unit test coverage included", "model": "gemini-4-hydrogen-low"}`).
- **Factory Linters & Invariants**:
  - `python3 scripts/lint_factory.py` -> exit `0`.
  - Targeted `SUBZERO001..SUBZERO09` across all added/modified `.agents/` paths, `SKILLS.md`, `SKILL-INDEX.md`, `scripts/init.sh`, `tests/test_init_skills_pinning.py`, `tests/test_pstack_adoption.py`, plus `SUBZERO004,SUBZERO007` on `tests/test_score_pr.py` -> exit `0` (`TARGETED_SUBZERO_OK`).
  - `python3 scripts/run_log.py validate` (`Validated 43 run record(s)`), `python3 scripts/validate_conventions.py branch` (`feat/280-adopt-curated-pstack-skills` valid), `bash -n scripts/init.sh`, `bash -n .agents/skills/show-me-your-work/scripts/log.sh`, `python3 -m json.tool skills-lock.json`, and CI Node config/agent invariants -> all exit `0`.
  - `git ls-tree -r HEAD -- .agents/skills/show-me-your-work/scripts/log.sh` -> `100755`; `grep -nE "another vendor's model|~/.cursor/projects" .agents/skills/show-me-your-work/SKILL.md` -> exit `1` (zero matches).
  - `ruff` / `mypy` -> `NOT RUN: ruff and mypy not installed locally (executed in CI ubuntu-latest)`.

---

## 6. Adversarial Interrogation (`interrogate` / `audit.json`)

- **Verdict**: `PASS` (`no verified findings`)
- **Round 2 Resolution Verification (`scripts/score_pr.py`)**:
  - Inspected `git diff 15d7b0b7029cdb95fd5e206d422ee5ae96a07d4d..HEAD -- scripts/score_pr.py tests/test_score_pr.py`:
    - `ALLOWED_CURSOR_SKILL_URL_PATTERN` now strictly matches `r"https://github\.com/cursor/plugins/tree/[0-9a-f]{40}/pstack(?=\s|$)"` (full 40-char SHA, `/pstack`, whitespace/EOL boundary).
    - `_strip_allowed_skill_sources` replaces matched skill URLs/sources with `" "` (space-padded) rather than `""`, preventing adjacent token merging.
    - `tests/test_score_pr.py` adds `test_score_pr_diff_rejects_cursor_plugins_url_and_token_merge_bypasses` covering all 6 Round 2 vectors plus valid pinned entries (`12/12` tests passing).
  - Executed `22` adversarial bypass probes across `scripts/init.sh`, `skills-lock.json`, and `scripts/deploy.sh`:
    - All bash separator injections (`;MODEL=cursor-small`, `&&claude`, `||claude`, `|gpt-4o`, `$(gpt-4o)`, `?model=gemini-4-argon`, `#claude`), path segments (`/claude/pstack`), prefix concatenations (`MODEL=claude;https://...`, `echo claudehttps://...`), quoted URLs, short SHAs, non-`pstack` subdirs, whitespace-separated forbidden models, uppercase URLs, `skills-lock.json` adjacent token merging (`"claude"source": "cursor/plugins"x` -> `'      "claude x'`), split token merging (`"clau"source": "cursor/plugins"de"` -> `'      "clau de"'` without forming `claude`), `"source": "cursor/plugins"` with forbidden models, `"cursor/other"`, and non-exempt files (`scripts/deploy.sh`) were all blocked with `ScorerConfigError` or prevented from forming forbidden tokens.
- **Note**: Untracked workspace file `docs/planning/pstack_vs_poteto_mode_analysis.md` remains outside git index (not part of `origin/main..HEAD`).
