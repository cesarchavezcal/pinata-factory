# Plan Specification: Issue #195

## Goal
Implement Phase 4b launch path for $orchestrate running the pstack `interrogate` skill as an adversarial multi-model review after poteto-mode builds, with grok-4.7 as auditor (differs from builder gemini-3.8-flash-high).

## Architecture & Data Flow
1. **Model Configuration**:
   - `models.yml`: builder (`gemini-3.8-flash-high`), auditor (`grok-4.7`).
   - Strict invariant: `auditor != builder` (builder must not self-audit).
2. **Reviewer Agent Capability Guard**:
   - Check if environment can spawn subagents / reviewer agents.
   - If reviewer agents cannot start (e.g. subagent spawning disabled or model unavailable), audit is explicitly marked `NOT RUN: <exact reason>`, never faked.
3. **Execution Path (RUN)**:
   - Configures pstack `interrogate reviewers: grok-4.7`.
   - Adversaries attempt to break the PR diff.
   - A finding counts only when proven by a real run (command + output).
   - Reports findings and never fixes.
   - Proof artifact `artifacts/<id>/audit.json` saved with command + output per verified finding, or "no verified findings".
4. **Merge Verdict Enforcement**:
   - `compute_merge_verdict` in `scripts/classify_pr_risk.py` counts audit as RUN only when `audit_proof_artifact` physically exists.
   - Low-risk tier requires green CI + independent audit proof to AUTO-MERGE.
   - High-risk tier requires César approval (WAIT FOR CÉSAR).
