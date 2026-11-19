# Architecture Context: Issue #267

## Targeted Systems & Boundaries
- `models.allowed.yml`: Master whitelist of allowed model slugs.
- `models.yml`: Single source of truth for runtime role mappings (`builder`, `auditor`, `planner`, `epic_planner`, `subagents`, `scorer`, `briefer`).
- `scripts/validate_models.py`: Configuration and codebase validator.
- `scripts/setup-models.sh`: Guided CLI / interactive setup script.
- `tests/test_models.py`: Verification suite enforcing model configuration rules.

## Core Invariants
1. `auditor != builder` hard invariant holds across all providers.
2. `models.yml` and `models.allowed.yml` are the only locations permitted to contain model slug identifiers.
3. Code outside `models.yml` / `models.allowed.yml` must not hardcode model slugs.
