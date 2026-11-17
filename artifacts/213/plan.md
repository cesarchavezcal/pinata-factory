# Plan: Issue #213 — Cut Token Usage

## Architecture & Seams
1. **Risk-Gated Audit Gate (`scripts/classify_pr_risk.py`)**:
   - `compute_merge_verdict`:
     - Low-risk: If `tier == "low-risk"`, skip Phase 4b interrogate requirement; permit `AUTO-MERGE (Low-risk (merge-risk: low) + CI green + reviewer approved)`.
     - High-risk: If `tier == "high-risk"`, require passing interrogate audit with `auditor != builder` before allowing `WAIT FOR CÉSAR`. If audit is missing, return `DO NOT MERGE (Failing or missing checks: high-risk PR requires independent adversarial interrogate audit)`.
2. **Models Configuration & Synchronization**:
   - `scripts/setup-models.sh`:
     - Updates `models.yml`.
     - Updates `.factory/config.json` (`models.*`, `intake.maxConcurrency: 1`, `builder.maxConcurrency: 1`, `gates.maxRetries: 1`, `models.rework.maxRetries: 1`).
     - Updates `.cursor/agents/*.md` frontmatter (`model: <model>`).
     - Replaces `grok-4.7-build-fast` with builder model.
     - Runs `scripts/validate_models.py`.
   - `scripts/validate_models.py`:
     - Validates `models.yml` against `models.allowed.yml`.
     - Validates `.factory/config.json` against `models.yml`.
     - Validates `.cursor/agents/*` frontmatter against `models.yml`.
     - Disallows `grok-4.7-build-fast` unless in `models.allowed.yml`.
     - Validates `.agents/skills/poteto-mode/SKILL.md` does not hardcode `grok-4.7-xhigh-fast` or `claude-opus-5-5-xhigh`.
3. **poteto-mode Task Defaults (`.agents/skills/poteto-mode/SKILL.md`)**:
   - Remove hardcoded slugs `grok-4.7-xhigh-fast` and `claude-opus-5-5-xhigh`. Read `models.yml` roles dynamically.
4. **Stale Copy & Prompt Fixes**:
   - `scripts/run_audit.py`: Remove default `grok-4.7` from docstring; replace hardcoded `gemini-3.8-flash-high` with resolved `{builder_model}` in prompt.
   - `.agents/skills/implement-ticket/SKILL.md` and `.agents/skills/orchestrate/SKILL.md`: Update Phase 4b tables and descriptions to dynamic `auditor` from `models.yml`.
5. **Concurrency & Retries (1 Retry, 1 Concurrency)**:
   - Update `maxRetries` from 2 to 1 in `.factory/config.json`, `.cursor/rules/factory.mdc`, `AGENTS.md`, `implement-ticket`, `orchestrate`, and agent files.
   - Update `maxConcurrency` from 3 to 1 in `.factory/config.json`, `factory.mdc`, `AGENTS.md`.
6. **Trim Always-On Context**:
   - Replace 32 KB `AGENTS.md` with a clean, high-signal ~2-3 KB stub.
   - Update `.agents/skills/orchestrate/SKILL.md` Step 0 so it does not read all 22 KB of `poteto-mode` on every run.
7. **Run Log Schema (`.factory/schemas/run.schema.json` & `scripts/run_log.py`)**:
   - Add `tokens`, `duration`, `attempt_count`, `stage` properties.
   - Support CLI arguments `--tokens`, `--duration`, `--attempt-count`, `--stage`.
   - Update `scripts/evaluate_run.py` to forward them.
8. **Automated Test Coverage**:
   - Author failing tests isolating each new invariant in `tests/test_risk_gated_audit.py` and `tests/test_models.py` before applying implementation changes (TDD Red Phase).
   - Ensure 100% of the entire test suite passes cleanly (Green Phase).

No questions, starting build.
