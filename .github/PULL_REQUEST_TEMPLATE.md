## Why

<!-- 1–3 sentences explaining the problem and approach. Link context or parent epic if applicable. -->

## What changed

<!-- Concise summary or diff-sketch of the modifications. -->

## How it was tested

> [!IMPORTANT]
> **PROOF RULE**: A step only counts if the PR links its proof file (e.g. `artifacts/<id>/verify.md` with screenshots or `artifacts/<id>/audit.json` with model name and verdict). No file means the step did not run and must NOT be claimed. If a step cannot run, record `NOT RUN: <reason>`.

- **Models Used**: `builder: <builder-model>`, `auditor: <auditor-model>`, `scorer: <scorer-model>` (read from `models.yml`)
- **PR Score**: `<score>/10 — <short reason>` (evaluated by T3 using scorer model, zero paid API keys)
- **Runtime Proof** (`exitCode: 0`): [verify.md](artifacts/<id>/verify.md)
```text
# verification command output
```
- **Audit Verdict**: [audit.json](artifacts/<id>/audit.json)
```text
verdict: PASS
```

Closes #<!-- number (never use Refs #N; for final deploy sub-issue of an epic, also add Closes #EPIC) -->

## Merge verdict

<!--
Explicit Merge verdict line, one of:
- AUTO-MERGE (low-risk + CI green + independent audit passed)
- WAIT FOR CÉSAR (high-risk or normal tier, with the reason)
- DO NOT MERGE (failing or missing checks)

The verdict is computed from classify_pr_risk.py output + CI + audit proof, not self-asserted by the builder. The builder may not mark its own work as reviewed. poteto-mode tests are not a review.
-->

- **Verdict**: <AUTO-MERGE | WAIT FOR CÉSAR (<reason>) | DO NOT MERGE (<reason>)>
- **Checks Run**:
  - <check / command>: <proof / exitCode>
- **Checks NOT RUN**:
  - <check>: NOT RUN: <reason>
- **Merge Order**: <PR stack merge order, e.g. PR #188 -> PR #189, or "None / direct on main">
