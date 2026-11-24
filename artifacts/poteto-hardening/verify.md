# Verification Proof: Poteto Hardening — Step 1 (PR 1 of 9, Re-audit after Rework Attempt 1)

- **Target**: `artifacts/poteto-hardening/`
- **Workspace Branch**: `CCH/chore-prevent-repeated-mistakes` (uncommitted working tree on top of `1f05718`)
- **Risk Tier**: `high-risk` (modifies `.github/workflows/ci.yml`, `scripts/lint_factory.py`, `scripts/validate_models.py`, `.agents/skills/*`)
- **Overall Verdict**: `PASS`

## 1. Auditor Independence Gate
- `models.yml` `builder`: `gemini-4-neon-medium`
- `models.yml` `auditor`: `gemini-4-neon-high`
- Verified: `auditor != builder` (`gemini-4-neon-high != gemini-4-neon-medium`).
- Reviewer Thread ID: `08b8dae0-124a-4f26-bc98-4762b65a5254`

## 2. Phase 4a Runtime Verification (`verify-<app>`)
- **Target Repo `verify-<app>` Status**: `NOT RUN: no verify-<app> skill in target repo` (`.agents/skills/` contains only `verify` and the `verify-app` stub; never falls back to hub copy).
- **UI Checks**: Not applicable (no UI source files modified in Step 1).

## 3. Rework Verification Against Previous 4 Findings
1. **`.github/workflows/ci.yml` (`formal-verify` TLC runner)**: **RESOLVED**
   - `.github/workflows/ci.yml:64` now invokes TLC with `"-config", cfg.name, spec.name` inside `cwd=formal_dir` (instead of relative `formal/...` paths).
   - `PATH="/opt/homebrew/opt/openjdk@17/bin:$PATH" TLA2TOOLS_JAR="$HOME/.cache/tlaplus/tla2tools.jar" python3 -m unittest -v tests/test_formal_smoke.py`: `Ran 4 tests in 2.651s — OK` (`EXIT=0`), including `test_ci_formal_verify_runner_executes_against_relative_formal_dir`.
2. **`scripts/validate_models.py` & `tests/test_models.py` (`docs/planning/` exclusion)**: **RESOLVED**
   - `scripts/validate_models.py:302,315-326` adds `excluded_rel_dirs = {"docs/planning"}` and prunes matching paths during `os.walk`; `tests/test_models.py:408-437` (`TestHardcodedSlugScan`) verifies exclusion of `docs/planning/` and continued scanning of non-planning docs (`docs/setup.md`).
   - `python3 scripts/validate_models.py`: `EXIT=0` (`✓ models.yml is valid and synchronized`).
   - `TMPDIR=/private/tmp python3 -m unittest discover tests`: `Ran 482 tests in 26.275s — OK` (`EXIT=0`).
3. **`SKILLS.md` & `SKILL-INDEX.md` (`SUBZERO006` + `PR1_CI_HARDENED_PATHS`)**: **RESOLVED**
   - Unresolved `product-function`, `ooux`, and `security-audit` links were removed from `SKILLS.md`, and `SKILLS.md` and `SKILL-INDEX.md` were added to `PR1_CI_HARDENED_PATHS` in `scripts/lint_factory.py:154-155`.
   - `python3 scripts/lint_factory.py --rules SUBZERO006 SKILLS.md SKILL-INDEX.md`: `EXIT=0` (`SUBZERO006_EXIT=0`).
   - `python3 scripts/lint_factory.py --json`: `EXIT=0` (`"passed": true`, `"violations": []`).
   - `python3 scripts/lint_factory.py --rules SUBZERO006 .agents/skills/fix-bug/SKILL.md .agents/skills/poteto-mode/SKILL.md AGENTS.md`: `EXIT=0` (`LINT_REF_EXIT=0`).
4. **Additional CI & Invariant Checks**:
   - `ci.yml` `Validate Factory Configuration & Invariants` step: `EXIT=0` (`Factory config, model orchestration, and template-sync manifest invariants OK.`).
   - `python3 -c 'import yaml; d = yaml.safe_load(open(".github/workflows/ci.yml")); print("ci.yml jobs:", list(d["jobs"].keys()))'`: `ci.yml jobs: ['formal-verify', 'ci']` (`EXIT=0`).
   - `python3 scripts/score_pr.py --check-model`: `✓ Scorer model 'gemini-4-hydrogen-medium' is valid and available.` (`EXIT=0`).

## 4. Not Run Locally (Tooling Absent)
- `ruff check` and `mypy --strict`: `NOT RUN locally: ruff and mypy not installed in environment`.

## 5. Non-Blocking Pre-PR / Scope Notes
- **Branch Push Naming (`$ship` gate)**: Local Orca workspace branch `CCH/chore-prevent-repeated-mistakes` fails `python3 scripts/validate_conventions.py branch CCH/chore-prevent-repeated-mistakes` (`EXIT=1`, invalid branch type `CCH`), whereas `python3 scripts/validate_conventions.py branch chore/prevent-repeated-mistakes` passes (`EXIT=0`). Push PR branch under a conventional prefix such as `chore/prevent-repeated-mistakes` before opening the PR so `.github/workflows/ci.yml:236` passes.
- **Plain-Text Skill Mentions**: `.agents/skills/fix-bug/SKILL.md`, `.agents/skills/poteto-mode/SKILL.md` (plus playbooks), and `SKILLS.md:22` still contain plain-text mentions of `ce-debug` and `principle-*` (`.agents/skills/ce-debug` and `.agents/skills/principle-*` are not installed), though no broken markdown `SKILL.md` links remain and `SUBZERO006` passes (`EXIT=0`).
