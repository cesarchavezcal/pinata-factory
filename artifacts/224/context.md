# Context: Issue #224 — feat(runners): implement $ship runner skill

## Domain Truth & Architectural Directives
- **Subzero Architecture**: Issue #224 implements Phase 5 of the Five Runner Skills Architecture (Epic #216).
- **Core Role**: `$ship` is the fifth runner skill (`.agents/skills/ship/SKILL.md`), acting as the merge-risk scorer and deployment gatekeeper.
- **Model Resolution**: Resolves the `scorer` canonical role from `models.yml` (e.g. `gemini-3.8-flash-low`). Zero model names hardcoded in skill markdown.
- **Merge Risk Evaluation**: Consumes review artifacts and executes `python3 scripts/merge_risk.py --issue <id>` to score PRs across 5 dimensions: Alignment, Impact, Verification, Rollback, Error Detection.
- **Auto-Merge Invariant**: Auto-merges `low-risk` pull requests if and only if 100% of CI checks pass (zero failing, zero pending).
- **Governance Gate**: For `medium-risk` or `high-risk` PRs, `$ship` halts and emits `WAIT FOR CÉSAR`.
- **Branch Protection**: Never delete branches on PR merge (no `--delete-branch`).
- **File Size Constraint**: `.agents/skills/ship/SKILL.md` must be strictly under 5 KB.
