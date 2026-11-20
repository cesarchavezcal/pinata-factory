# Plan Specification: Issue #269 — Wire setup-models to Live Orchestrator Capabilities

## 1. Goal
Connect the guided model setup system (`$setup-models` and `scripts/setup-models.sh`) to dynamic orchestrator capabilities in T3 Code so users can view and select all active, enabled models instead of an artificial static subset.

## 2. Architecture & Design
1. **Capabilities Sync Script (`scripts/sync_orchestrator_models.py`)**:
   - Supports:
     - Reading JSON from stdin or file (when called from agent or test).
     - Calling ACP CLI via `T3_ACP_MCP_NODE` / `acp-mcp-call orchestrator_capabilities '{}'`.
   - Extracts active providers where `canRunChildTask: true` (e.g. `antigravity`, `grok`, `cursor`).
   - Maps models:
     - Antigravity: `gemini-4-hydrogen`, `gemini-3.8-flash`, `gemini-4-neon`, `claude-opus-5-5`, `claude-sonnet-5-5`, `gpt-oss-120b-medium`, expanding `thinking_level: ["low", "medium", "high"]` into `-low`, `-medium`, `-high` slugs where applicable.
     - Grok: `grok-4.7`, `grok-4.7-build-fast`, `grok-4.6`, `grok-4.5`.
     - Cursor: `grok-4.7`, `grok-4.6`, `composer-2.5`, `gemini-4-hydrogen`, `gemini-4-neon`, `gemini-4-carbon`, `claude-fable-5-2`.
   - Filters out forbidden slugs (e.g. `argon`).
   - Updates `models.allowed.yml` preserving existing entries.
   - Outputs updated list.

2. **Integration in `scripts/setup-models.sh`**:
   - Add `--from-orchestrator` flag.
   - If `--from-orchestrator` is passed or `T3_ACP_MCP_NODE` is present in interactive mode:
     - Run `python3 scripts/sync_orchestrator_models.py --sync` before presenting selections.
   - Present the full list of allowed models without artificial cutoffs.

3. **Skill Instructions (`.agents/skills/setup-models/SKILL.md`)**:
   - Update instructions to note dynamic query of `orchestrator_capabilities` when run by an agent.

4. **Testing (`tests/test_models.py`)**:
   - Test `sync_orchestrator_models.py` with mock orchestrator output.
   - Verify disabled providers (e.g. `codex`, `opencode`) are omitted.
   - Verify forbidden patterns (e.g. `argon`) are excluded.
   - Verify fallback behavior when orchestrator is unavailable.
   - Verify `scripts/validate_models.py` passes with newly discovered models.

## 3. Acceptance Criteria
- [ ] `scripts/sync_orchestrator_models.py` parses orchestrator capabilities and extracts enabled models.
- [ ] `setup-models.sh` supports `--from-orchestrator` and integrates seamlessly.
- [ ] Invariant `auditor != builder` enforced.
- [ ] Zero Cost and zero hardcoded slugs outside whitelist enforced.
- [ ] 100% test pass on `tests/test_models.py`.
