---
name: review
description: Fourth Stage Agent launcher ($review <issue>). Dispatches .agents/agents/review.md on models.yml:auditor to run verify-<app>, UI checks, review-pr, and interrogate while enforcing auditor != builder.
---

# Review Runner (`review`)

Thin launcher for Stage Agent [`.agents/agents/review.md`](../../agents/review.md). Independently verifies runtime behavior, UI layout, PR diffs, and adversarial audits on `auditor` from `models.yml`.

## Invocation

```bash
$review <issue>
$orchestrate <issue>
```

## Operating Protocol

1. **Model Role & Isolation**: Resolves `auditor` from `models.yml` and enforces `auditor != builder`.
2. **Evidence-Only**: Findings require concrete terminal command + output; never edit code to fix findings.

## Sequential Gates & Sub-Skills

| Stage / Skill | Purpose | When Loaded |
| :--- | :--- | :--- |
| **`verify-<app>`** | Target runtime verification | `resolve_verification_plan`: project `verify-<app>`, then `.factory.yml:verify_command`, then auto-detected test command; if all missing, record `NOT RUN: no verify-<app> skill in target repo and no verify_command` |
| **`break-ui`**, **`match`**, **`viewports`** | UI stress, visual parity, responsive checks | UI changes only |
| **`review-pr`** | PR review against task card | All PRs (`scripts/review_pr.py`) |
| **`interrogate`** | Adversarial audit resolving local `arena` and `in-your-own-words` on `models.yml:auditor` (`auditor != builder`) | `high-risk` PRs (`scripts/run_audit.py --issue <id>`) |

## Required Output Artifacts

- `<target_repo_root>/artifacts/<id>/verify.md`
- `<target_repo_root>/artifacts/<id>/audit.json`
