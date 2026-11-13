# Context Scout: Issue #196

## Target
Repository: `cesarchavezcal/subzero-agent-factory`
Issue: #196
Title: `feat(merge-verdict): add merge-risk scoring (alignment, impact, verification, rollback, monitoring)`
Labels: `enhancement`, `high-risk`

## Stacked PR Context
- Base branch: `feat/195-interrogate-audit` (PR #197)
- Working branch: `feat/196-merge-risk-scoring-2`
- Proof gitignore fix: Inherited from commit `2927dcd` on `feat/195-interrogate-audit`
- Prior worktree at `.factory/worktrees/196` left alone per instruction.

## Source Attribution & License
- Source: https://github.com/warpdotdev/common-skills/blob/main/.agents/skills/merge-risk/SKILL.md
- License: MIT, Copyright (c) 2026 Denver Technologies, Inc.
- Credits: Matt Pocock (/pr skill), Ben Holmes / Warp (/merge-risk)

## Architecture
- Category Weights: Impact 2x, Verification 2x, Rollback cost 1.5x, Error detection 1x, Alignment 1x
- Values: ⚠️ = 3, 👀 = 2, ✅ = 1
- Composite Score = Σ(verdict × weight) / Σ(weights)
- Thresholds: low < 1.5, medium 1.5–<2.25, high ≥ 2.25
- Auto-merge requires low merge-risk + no proven interrogate findings + green CI.
