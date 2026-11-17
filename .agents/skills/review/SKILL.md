---
name: review
description: Fourth runner skill in the Subzero daily workflow ($review <issue>). Drives runtime verification (verify-<app>), UI layout checks (break-ui, match, viewports), PR code review (review-pr), and risk-gated adversarial interrogation (interrogate). Enforces auditor != builder.
---

# Review Runner (`review`)

The verification and audit runner for the Subzero Agent Factory. It independently validates the build output, runs required runtime and visual checks, reviews the pull request diff, and performs adversarial interrogation on high-risk changes using an independent `auditor` model.

---

## 1. Invocation

```bash
$review <issue>
# Or as part of the pipeline:
$orchestrate <issue>
```

---

## 2. Operating Protocol & Model Roles

1. **Model Resolution**:
   - Resolves the **`auditor`** role from `models.yml` (e.g. `gemini-3.8-flash-high`).
   - Helper sub-tasks and investigations utilize **`subagents`** from `models.yml`.
   - Model names are never hardcoded in this skill.
2. **Auditor Independence Invariant**:
   - **`auditor != builder`**: The builder model cannot review or audit its own code. An audit authored by the builder is strictly invalid.
3. **Evidence Requirement**:
   - Opinions without demonstration are rejected. Findings must be proven by concrete terminal executions (command + output).

---

## 3. Dynamic Sub-Skill Loading & Gates

`$review` coordinates four sequential verification gates, loading sub-skills lazily:

| Stage / Skill | Purpose | When Loaded / Evaluated |
| :--- | :--- | :--- |
| **`verify-<app>`** | Project runtime verification test | Mandatory first check: looks for `.agents/skills/verify-<app>/SKILL.md` in the target repo worktree. If missing, marks `NOT RUN: no verify-<app> skill in target repo` and halts (never falls back to a hub copy) |
| **`break-ui`** | Component stress testing with worst-case data | Loaded only for frontend / UI changes |
| **`match`** | Visual design fidelity inspection | Loaded only for UI changes against mockups |
| **`viewports`** | Multi-breakpoint responsive layout testing | Loaded only for responsive UI changes |
| **`review-pr`** | Autonomous PR code review against task card | Loaded for all PRs via `scripts/review_pr.py` |
| **`interrogate`** | Adversarial audit attempting to break PR diff | Loaded for `high-risk` PRs via `scripts/run_audit.py --issue <id>` |

---

## 4. Required Output Artifacts

Before concluding, `$review` must persist two discrete proof artifacts into `<target_repo_root>/artifacts/<id>/`:
1. **Runtime Verification Proof** (`artifacts/<id>/verify.md`):
   - Details test evidence, `verify-<app>` execution status, model synchronization, and conventions compliance.
2. **Adversarial Audit Record** (`artifacts/<id>/audit.json`):
   - Contains reviewer execution trace, executed commands, outputs, and findings list.
   - For low-risk PRs where interrogation is skipped, records `SKIPPED (low-risk PR)`.
   - For high-risk PRs, records verified findings or `"no verified findings"`.
