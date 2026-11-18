# Runtime Verification: Issue #260 (Programmatic Issue Generation & Runner Stage Guards)

- **Status**: PASS (`exitCode === 0`)
- **App**: `subzero-agent-factory` (Hub)
- **Harness**: Hub Python test runner and CLI verification
- **Verification Date**: 2026-11-18T20:14:00Z
- **Auditor Role**: `gemini-3.8-flash-high` (`auditor != builder` strictly enforced)

---

## 1. Programmatic Issue Generator Verification (`scripts/create_issue.py`)
- **Canonical Structure Adherence (#219)**:
  - Verified `build_issue_body` produces the exact 6 mandatory sections:
    1. Opening narrative summary
    2. `## Why`
    3. `## Plan` (numbered list)
    4. `## Done when` (`- [ ]` checkbox list)
    5. `## Don't touch` (`•` bullet list)
    6. `## Open question` (defaults to "None (all resolved).")
    7. Signature: `Requested by César, <Date>, America/Mexico_City.`
- **Missing Required Section Enforcement**:
  - `python3 scripts/create_issue.py --title "..."` (missing Why, Plan, Done when, Don't touch) exits with code 1 and lists all missing fields.
- **Dry-run Execution**:
  - `python3 scripts/create_issue.py --dry-run ...` prints formatted body and exits with code 0 without executing `gh`.

---

## 2. Stage Boundary Guards & Issue Anchor Enforcement
- **Pure Planning Invariant (`$plan` / `$planner`)**:
  - `check_plan_stage_purity`: verifies that during `plan` stage, only `artifacts/` and `.factory/` files are allowed. Any untracked or modified application code (`.py`, `.ts`, `src/`) is flagged as a violation.
  - `enforce_stage_invariants`: mechanically raises `RuntimeError` on violations during `plan`, while permitting edits during `work`.
- **Issue Anchor Gate (Rule 0)**:
  - `scripts/brief.py` and `scripts/factory_runner.py` validate issue anchors via `parse_issue_identifier`. Un-anchored prompt text aborts with exit code 1.
- **Top-Level Agent Invariants**:
  - `AGENTS.md`, `.cursor/rules/factory.mdc`, and `docs/shared-rules.md` updated with the prominent `CRITICAL INVARIANTS` guard section.

---

## 3. Test Suite & Regression Proof
- **Targeted Unit Tests**:
  - `python3 -m unittest tests/test_create_issue.py tests/test_orchestrate_gate.py tests/test_brief_phase.py tests/test_factory_runner.py`: **44/44 tests passed in 1.702s**.
- **Full Factory Test Suite**:
  - `python3 -m unittest discover tests`: **451/451 tests passed in 29.745s**.
  - All daemons, worktree isolation, remote branch synchronization, and template sync tests pass cleanly.

---

## 4. Conventions Compliance
- **Zero Paid API Keys**: verified (`strictZeroCost: true`).
- **No Unsolicited Dependencies**: zero new third-party packages installed.
- **Auditor Independence**: `builder: gemini-4-hydrogen-high` vs `auditor: gemini-3.8-flash-high`.
