---
name: ship
description: Fifth runner skill in the Subzero daily workflow ($ship <issue>). Evaluates merge risk across 5 categories, verifies 100% green CI checks, and enforces the strict auto-merge gate for low-risk PRs or emits WAIT FOR CÉSAR for medium/high-risk PRs.
---

# Ship Runner (`ship`)

The release and merge-governance runner for the Subzero Agent Factory. It consumes verification and review artifacts, calculates a comprehensive 5-category merge risk score, verifies GitHub Actions CI checks, and enforces strict policy boundaries for autonomous merging.

---

## 1. Invocation

```bash
$ship <issue>
# Or as the concluding stage of the pipeline:
$orchestrate <issue>
```

---

## 2. Operating Protocol & Model Roles

1. **Model Resolution**:
   - Resolves the **`scorer`** canonical role from `models.yml` (e.g. `gemini-3.8-flash-low`).
   - Helper sub-tasks and background monitors utilize **`subagents`** from `models.yml`.
   - Specific model names must never be hardcoded in this skill.
2. **Deterministic Governance**:
   - Merge decisions are governed strictly by verifiable risk metrics and automated CI check states, not agent discretion or subjective evaluation.

---

## 3. Dynamic Sub-Skill Loading & Merge Risk Scoring

`$ship` coordinates merge-risk evaluation by executing `scripts/merge_risk.py` or loading the `merge-risk` sub-skill:

```bash
python3 scripts/merge_risk.py --issue <id>
```

The scoring framework evaluates five distinct dimensions:

| Dimension | Evaluation Criteria |
| :--- | :--- |
| **Alignment** | Verifies PR diff strictly matches task card scope, files, and requirements in `.factory/briefs/<N>.md`. |
| **Impact** | Analyzes blast radius, line churn, critical path modifications, and shared utility mutations. |
| **Verification** | Confirms runtime evidence (`artifacts/<id>/verify.md`) and auditor verdict (`artifacts/<id>/audit.json`). |
| **Rollback** | Evaluates ease of reversal, data migrations, breaking API changes, or schema mutations. |
| **Error Detection** | Assesses automated test coverage, regression guards, and error boundary handling. |

Based on the aggregate score, the PR is classified into:
- **`low-risk`**: Isolated changes, comprehensive tests, clean audit pass, zero breaking modifications.
- **`medium-risk`**: Non-trivial blast radius or incomplete test verification.
- **`high-risk`**: Core architecture changes, security boundaries, schema migrations, or failing audits.

---

## 4. Strict Auto-Merge Gate & Invariants

Autonomous merging is subject to uncompromising safety invariants:

1. **Low-Risk Requirement**:
   - Only pull requests classified as **`low-risk`** are eligible for autonomous merging.
2. **100% Green CI Checks**:
   - 100% of required and optional CI checks must pass (zero failing, zero pending).
   - This includes build, lint, unit tests, and non-test automation (e.g. `archive-artifacts`).
   - If any check is pending or running, wait or watch until complete. If any check fails, halt immediately.
3. **No Branch Deletion**:
   - Never delete branches on PR merge. Execute merge using `gh pr merge <pr_number> --squash` without `--delete-branch`.
4. **Human Gate (`WAIT FOR CÉSAR`)**:
   - If the PR is classified as **`medium-risk`** or **`high-risk`**, `$ship` must not merge.
   - It outputs the risk breakdown table, posts the scoring summary to the PR, and emits **`WAIT FOR CÉSAR`** for human authorization.

---

## 5. Required Output Artifacts

Before concluding, `$ship` must persist the evaluation output into `<target_repo_root>/artifacts/<id>/`:
- **Merge Risk Record** (`artifacts/<id>/merge-risk.json`):
  - Contains category-by-category scores, aggregate risk tier, CI check status snapshot, and final merge verdict (`AUTO_MERGED` or `WAIT_FOR_CESAR`).
