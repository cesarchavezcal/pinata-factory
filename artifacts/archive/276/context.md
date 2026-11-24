# Context: Issue #276 (chore(docs): synchronize factory documentation and memory stores with PR 275 hardening)

- **Issue**: [#276](https://github.com/cesarchavezcal/subzero-agent-factory/issues/276)
- **Target Repo**: `cesarchavezcal/subzero-agent-factory` (Hub)
- **Risk Tier**: `high-risk` (Modifies `AGENTS.md` per ADR 0001 HITL Delivery Gate)
- **Models**:
  - `builder`: `gemini-4-neon-medium` (from `models.yml`)
  - `auditor`: `gemini-4-neon-high` (from `models.yml`)
  - `scorer`: `gemini-4-hydrogen-low` (from `models.yml`)
- **Key Files**:
  - `CHANGELOG.md`
  - `README.md`
  - `AGENTS.md`
  - `.factory/memory/lessons.jsonl`
- **Invariants**:
  - Strict Rule 0: bound to #276.
  - Zero AI attribution / Co-Authored-By trailers.
  - Zero issue / PR comments.
  - Never delete branches (`--delete-branch` forbidden).
