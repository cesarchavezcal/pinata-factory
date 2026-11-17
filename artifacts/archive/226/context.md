# Context: Issue #226 — test(runners): verify handoff contracts and pipeline integration

## Domain Truth & Architectural Directives
- **Subzero Architecture**: Issue #226 is the final deploy sub-issue of Epic #216 (Five Runner Skills Architecture).
- **Core Role**: Validates the complete pipeline integration and file handoff contracts across all 5 runner skills (`brief`, `plan`, `work`, `review`, `ship`) and the thin orchestrator harness (`orchestrate`).
- **Handoff Chain**:
  1. `$brief` $\to$ `.factory/briefs/<N>.md`
  2. `$plan` $\to$ `artifacts/<id>/plan.md` & `artifacts/<id>/context.md`
  3. `$work` $\to$ `artifacts/<id>/test-evidence.txt`
  4. `$review` $\to$ `artifacts/<id>/verify.md` & `artifacts/<id>/audit.json`
  5. `$ship` $\to$ `artifacts/<id>/merge-risk.json`
- **Deploy Trigger**: Issue #226 carries the `deploy` label, closing both #226 and Epic #216 upon merge.
