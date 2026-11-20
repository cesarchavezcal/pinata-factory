# Context Scout Brief: Issue #269

## Systems and Boundaries
- **Target Repo**: Subzero Agent Factory hub repository
- **Subsystems**:
  - `models.allowed.yml`: Policy file defining whitelisted models for `builder`, `auditor`, `planner`, etc.
  - `models.yml`: Active mapping of role -> model slug.
  - `scripts/setup-models.sh`: Shell script offering interactive / CLI model assignment.
  - `scripts/validate_models.py`: Strict validator enforcing role presence, whitelisting, no hardcoded slugs outside whitelist, and `auditor != builder`.
  - `tests/test_models.py`: Unit tests validating configuration rules, CLI flags, interactive prompts, and allowed models.
  - New Component: `scripts/sync_orchestrator_models.py` to query live orchestrator capabilities via ACP/CLI fallback or tool output, filter active providers, and synchronize available models.

## Seams & Invariants
- `auditor != builder` invariant must never be compromised.
- Zero Cost principle: no API keys hardcoded or required in environment.
- Whitelist integrity: forbidden patterns (e.g. `argon`) remain rejected.
- Graceful degradation: If orchestrator tools/ACP cannot be contacted, fallback safely to existing `models.allowed.yml` with warning rather than crashing.
