# Context Scout: Issue #282 (`cesarchavezcal/subzero-agent-factory`)

- **Goal**: Rebrand project & repo references from `subzero-agent-factory` / **Subzero Agent Factory** (`Subzero`) to **Pinata Factory** (`pinata-factory`), keeping GitHub repo rename post-merge under the HITL Delivery Gate.
- **Resolved Decisions**:
  - Brand & slug: **Pinata Factory** (`pinata-factory`), domain URI `https://pinata.factory/schemas/interface-manifest.json`.
  - Rename timing: PR merges first (`WAIT FOR CÉSAR`); post-merge runbook runs `gh repo rename pinata-factory` + `git remote set-url origin`.
  - Out of scope: External Grok Bot dispatcher & spoke repositories.
- **Inventory (`git grep -ni "subzero"`)**: 159 tracked files (+ untracked `.factory/briefs/282.md`):
  - **65 active files** (61 to update across root docs/configs, `.factory/`, `.agents/`, `.github/`, `docs/`, `scripts/`, `tests/`; 4 rule-ID-only files).
  - **94 historical files to preserve**: `.factory/briefs/` (30), `artifacts/archive/` (54), `artifacts/poteto-hardening/` (6), prior `docs/planning/` plans (4), plus `docs/adr/`, `.factory/runs/`, `.factory/memory/`, and past `CHANGELOG.md` entries.
- **Key Seams & Risks**:
  - Preserve `SUBZERO001`–`SUBZERO009` rule IDs in `scripts/lint_factory.py` as stable CLI/JSON contracts; update surrounding prose only.
  - Replace `README.md` `Subzero Cost` / `Cold Autonomous Precision` puns with `Zero-Cost Invariant` / `Autonomous Precision`.
  - Apply `CONTEXT.md` update during `$work` (not during `$planner`).
  - Keep new tests `SUBZERO007`-compliant (test Python/JSON/HTML/CLI contracts, never regex-pin `*.md`), and pass `ruff` + `mypy --strict`.
  - High-risk PR (`AGENTS.md`, `.agents/`, `.factory/`, `.github/workflows/`, `scripts/`) -> `WAIT FOR CÉSAR`.
