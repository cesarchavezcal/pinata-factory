# Context Scout: Issue #213

## Goal
Cut both Grok Bot usage (dispatcher; no T3 polling) and T3 model usage in `$orchestrate`, without weakening merge safety on high-risk work.

## Scope & Decisions to Encode
1. **Risk-Gated Audit**: Low-risk PRs run `review-pr` only (skip Phase 4b interrogate panel). High-risk PRs require the full interrogate panel with `auditor != builder`.
2. **Low-Risk Merge Verdict**: `compute_merge_verdict` does not require an interrogate proof artifact for low-risk AUTO-MERGE when reviewer agent approval + merge-risk low + green CI are present.
3. **No Review Stacking on Low/Normal Risk**: Avoid running swarm-verify + interrogate + review-pr all at once on low/normal risk.
4. **Max 1 Fix Attempt**: `gates.maxRetries` and `models.rework.maxRetries` are 1; matching text across `factory.mdc`, `AGENTS.md`, `implement-ticket`, and agent files updated to 1 retry.
5. **models.yml as Single Source of Truth**:
   - `setup-models.sh` synchronizes `.cursor/agents/*` frontmatter and `.factory/config.json` from `models.yml`.
   - `validate_models.py` enforces sync and fails if those files or `poteto-mode` default slugs drift.
   - `grok-4.7-build-fast` is rejected unless explicitly in `models.allowed.yml`.
   - Grok models remain configurable in `models.allowed.yml` and can be re-selected via `setup-models.sh` without code changes.
6. **poteto-mode Defaults**: Read `models.yml` dynamically instead of hardcoding `grok-4.7-xhigh-fast` or `claude-opus-5-5-xhigh`.
7. **Stale Copy Cleanup**: Remove hardcoded defaults and builder references in `run_audit.py` (docstring and prompt) and Phase 4b tables in `implement-ticket` and `orchestrate`.
8. **Concurrency**: Intake and builder `maxConcurrency` set to 1.
9. **Trim Always-On Context**: Replace ~32 KB `AGENTS.md` with a concise stub linking to dedicated documentation; `$orchestrate` does not read all of `poteto-mode/SKILL.md` (22 KB) on every run.
10. **Run Log Schema Extensions**: Update `.factory/schemas/run.schema.json` and `scripts/run_log.py` to record `tokens` (or "NOT RUN"), `duration`, `attempt_count`, and `stage` while preserving validity of all existing 14 required fields.

## Non-Negotiables & Invariants
- `auditor != builder` strictly enforced.
- Grok stays configurable in `models.allowed.yml`.
- User explicitly instructed: "don't run any grok model".
- Deploy, branch protection, CI checks, and secrets unchanged.
- High-risk and medium merge-risk PRs still require `WAIT FOR CÉSAR`.
