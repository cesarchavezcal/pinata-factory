# Context Brief: Poteto Hardening (`poteto-hardening`)

## Goal
Replace prose rules in `subzero-agent-factory` with structural enforcement (`Architecture -> Types -> Actionable Lints -> Formal Models + Real DB/E2E Tests`), apply `/no-comments`, and prove each check catches a historical bug.

## Recon Scope
- `run_command` (`ls`, `git log`) and `write_file` timed out (60s permission prompt) in planner subagent; `git log` was not executed directly.
- Evidence comes from reading `CHANGELOG.md`, `MEMORY.md`, `CONTEXT.md`, `.factory/`, `artifacts/archive/`, `.github/`, `.agents/`, `docs/`, `scripts/`, and 32 files in `tests/`.
- Pre-PR1 baseline: run `git log --oneline -n 100` and `python3 -m unittest discover tests`.

## Core Failure Seams
1. **Model/Config Drift**: `models.allowed.yml` keeps `grok/gpt/claude/cursor`; `validate_models.py` checks `argon` only; `setup-models.sh` indexes positionally; `work-item.schema.json` allows `maxRetries: 2` vs `1`.
2. **Task Card Split-Brain**: `create_issue.py` omits `## Goal` needed by `brief.py`, `review_pr.py`, `evaluator.py`.
3. **State & Concurrency**: `record_retro.py` vs `memory_store.py` schema conflict; fixed `.tmp` locks; unlocked `gh auth switch`; daemon lacks HMAC & locks.
4. **Proof/Merge Bypass**: `run_audit.py` fakes `"exit: 0"`; `classify_pr_risk.py` contradicts `can_auto_merge` and exempts `TEST_PATTERNS`; `evaluate_run.py` looks for missing `audit.log` & `pr_number`.
5. **Brittle Tests & Skills**: Prose/mock-pinning tests; `poteto-mode` cites uninstalled `no-comments` & `principle-*`.

## Open Gates
1. Skill Placement (César 2026-11-13): `formal-verify`/`no-comments` in hub `.agents/skills/`?
2. Formal Engine: TLA+/TLC + Python trace-conformance in CI?
3. State Store: SQLite WAL (`.factory/state.db`) + deterministic JSONL export?
4. Rule 0 & Baseline: Provision `#<N>` issue anchor and run `git log` + `unittest`.
