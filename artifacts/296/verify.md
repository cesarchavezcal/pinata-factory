# Verification & Adversarial Review Report — Issue #296 (Rework Attempt 1/1)

- **Issue**: [#296](https://github.com/cesarchavezcal/pinata-factory/issues/296) — Switchable `gemini`, `grok`, and `gemini-grok` model templates
- **Auditor Model (`models.yml:auditor`)**: `gemini-4-neon-high`
- **Builder Model (`models.yml:builder`)**: `gemini-4-neon-medium`
- **Auditor Independence Check**: PASS (`gemini-4-neon-high` != `gemini-4-neon-medium`, verified in `models.yml`)
- **Risk Tier**: `high-risk` (modifies `models.allowed.yml`, `models.templates.yml`, `models.yml`, `AGENTS.md`, `.agents/rules/factory.md`, `.agents/agents/review.md`, `.agents/skills/setup-models/SKILL.md`, `.factory/`, `scripts/`)
- **Overall Audit Verdict**: **PASS** (`no verified findings`; prior finding resolved in Rework Attempt 1/1)
- **Merge Governance Note**: `WAIT FOR CÉSAR` (ADR 0001 HITL Delivery Gate applies — never auto-merge PRs modifying `models.*`, `AGENTS.md`, `.agents/`, `.factory/`, or `scripts/`)

---

## 1. Runtime Verification Gate (`verify-<app>`)

- **`verify-<app>`**: `NOT RUN: no verify-<app> skill in target repo` (`.agents/skills/verify-app/SKILL.md` is the generic factory hub stub template, not a target-repo `verify-<app>` skill).
- **`extra_review` Advisory Pass**: `NOT RUN: extra_review is not configured in active gemini default models.yml`.

---

## 2. Rework Verification (`score_pr_diff` Repro Fix)

Prior Round 1 finding (`ScorerConfigError` on `scripts/lint_factory.py:66` and `scripts/review_pr.py:123`) was fixed by adding `# forbidden pattern` inline comments on `scripts/lint_factory.py:65-66`, changing `scripts/review_pr.py:123` to `"Forbidden models (Argon, Claude, GPT, Cursor, and legacy Grok) are strictly prohibited."`, and adding `tests/test_score_pr.py:test_score_pr_diff_accepts_lint_factory_and_review_pr_forbidden_lines`.

Independent re-execution output:
```bash
$ python3 -c '
from pathlib import Path
from scripts.score_pr import score_pr_diff
for rel, lineno in [("scripts/lint_factory.py", 65), ("scripts/lint_factory.py", 66), ("scripts/review_pr.py", 123)]:
    line = Path(rel).read_text(encoding="utf-8").splitlines()[lineno - 1]
    diff = f"diff --git a/{rel} b/{rel}\n--- a/{rel}\n+++ b/{rel}\n@@ -{lineno},1 +{lineno},1 @@\n+{line}\n"
    res = score_pr_diff(diff, summary="feat: add switchable model templates\n\nCloses #296")
    sc = res["score"]
    mdl = res["model"]
    print(f"{rel}:{lineno}: PASS (score={sc}, model={mdl})")
'
scripts/lint_factory.py:65: PASS (score=8.5, model=gemini-4-hydrogen-low)
scripts/lint_factory.py:66: PASS (score=8.5, model=gemini-4-hydrogen-low)
scripts/review_pr.py:123: PASS (score=8.5, model=gemini-4-hydrogen-low)
```

---

## 3. Independent CLI, Validator, Linter & Test Execution

### 3.1 Baseline Validators & Linter
```bash
$ python3 scripts/validate_models.py
✓ models.yml is valid and synchronized:
  - builder: gemini-4-neon-medium
  - auditor: gemini-4-neon-high
  - planner: gemini-4-neon-xhigh
  - epic_planner: gemini-4-neon-xhigh
  - subagents: gemini-4-neon-low
  - scorer: gemini-4-hydrogen-low
  - briefer: gemini-4-neon-low
(exit 0)

$ python3 scripts/lint_factory.py
lint_factory exit=0

$ python3 scripts/lint_factory.py --rules SUBZERO001,SUBZERO004,SUBZERO005,SUBZERO006,SUBZERO007,SUBZERO008,SUBZERO009 models.allowed.yml models.templates.yml models.yml .agents/skills/setup-models/SKILL.md .agents/agents/review.md AGENTS.md scripts/lint_factory.py scripts/setup-models.sh tests/test_lint_factory.py tests/test_formal_smoke.py
hardened_lint exit=0

$ python3 scripts/score_pr.py --check-model
✓ Scorer model 'gemini-4-hydrogen-low' is valid and available.
```

### 3.2 Independent Unit Test Runs & PR Review Gate
```bash
$ python3 -m unittest -v tests/test_models.py tests/test_lint_factory.py tests/test_score_pr.py tests/test_review_pr.py
Ran 80 tests in 8.483s
OK

$ python3 -m unittest -v tests.test_interrogate_audit.TestInterrogateAuditRunner.test_grok_4_7_and_advisory_extra_review_non_gating
Ran 1 test in 0.019s
OK

$ HOME=/tmp TMPDIR=/private/tmp python3 -m unittest tests/test_classify_pr_risk.py tests/test_validate_pr_proof.py tests/test_quickstart_and_init.py tests/test_changelog.py tests/test_brief_phase.py tests/test_merge_verdict.py tests/test_risk_gated_audit.py
Ran 96 tests in 0.313s
OK
```

- `review_pr.evaluate_review` against `.factory/briefs/296.md` and refreshed `artifacts/296/test-evidence.txt`:
  `evaluate_review verdict: APPROVE findings: []`
- `artifacts/296/test-evidence.txt` (224 lines): verified clean verbatim passing logs (`Ran 80 tests in 9.021s — OK`, `Ran 96 tests in 0.318s — OK`, `score_pr_diff` PASS, template switching roundtrip, `validate_models.py`, `lint_factory.py`).
- `models.yml` and `.factory/config.json`: confirmed restored to `gemini` default (`# Template: gemini`, `builder: gemini-4-neon-medium`, `auditor: gemini-4-neon-high`, `extra_review` omitted, `extraReview present: False`).

### 3.3 Local Toolchain / CI Note
- `ruff` and `mypy` (`ruff check`, `mypy --strict --explicit-package-bases` in `.github/workflows/ci.yml:118-119`) and `tla2tools.jar` are not installed locally in this environment (`ruff not found`, `mypy not found`) and will execute in GitHub CI.
