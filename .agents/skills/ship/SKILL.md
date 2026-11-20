---
name: ship
description: Fifth Stage Agent launcher ($ship <issue>). Dispatches .agents/agents/ship.md on models.yml:scorer to compute 5-dimension merge risk, verify 100% green CI, and enforce low-risk auto-merge vs WAIT FOR CÉSAR.
---

# Ship Runner (`ship`)

Thin launcher for Stage Agent [`.agents/agents/ship.md`](../../agents/ship.md). Evaluates merge risk on `scorer` from `models.yml` and enforces strict CI and branch governance.

## Invocation

```bash
$ship <issue>
$orchestrate <issue>
```

## Operating Protocol

1. **Model Role**: Resolves `scorer` from `models.yml`.
2. **5-Category Risk Scoring**: Runs `python3 scripts/merge_risk.py --issue <id>` (`merge-risk`) evaluating `Alignment`, `Impact`, `Verification`, `Rollback`, and `Error Detection`.
3. **Strict Auto-Merge Gate**:
   - **`low-risk`** + 100% green CI (zero failing, zero pending): squash-merge via `gh pr merge <pr_number> --squash` (never pass `--delete-branch`).
   - **`medium-risk` / `high-risk`**: Never auto-merge; emit **`WAIT FOR CÉSAR`**.

## Required Output Artifact

- `<target_repo_root>/artifacts/<id>/merge-risk.json`
