# CONTEXT.md

Canonical glossary and domain model for `pinata-factory` (**Pinata Factory**). Implementation details, scratchpads, and execution specs belong elsewhere.

---

### Destination
The end-state of this initiative: an **Automated Self-Improvement Outer Loop** that inspects past agent execution traces, isolates recurring friction and quality failures, and proposes reviewed pull requests to evolve skills (`.agents/skills/`) and agent operating rules (`AGENTS.md`).

---

### Core Glossary

#### Global Factory
One machine-wide Pinata Factory install shared by every product repo. Not a per-repo template.

#### Clean Product Repo
Standalone git repo whose factory contract is `.factory.yml` plus a minimal `AGENTS.md`.

#### Zero-terminal
Harness chat is the front door. The CLI is not the product install.

#### Three engines and three wrappers
Engines: Antigravity, Claude, Codex. Wrappers: T3 Code, Conductor, Paseo. Wrappers inherit the engines. Naming Claude as an install engine does not allowlist Claude models.

#### Exploratory chat
Framing before an issue. May touch `CONTEXT.md` and `design.md`. Mints nothing. No application code.

#### Inner Factory Loop
The operational task-execution cycle that starts at an anchored `agent`-labeled issue, briefs, plans, builds test-first, verifies runtime behavior, interrogates with an independent auditor, and squash-merges to `main`. Exploratory chat is before the loop.

#### Brief
Stage 1 artifact `.factory/briefs/<N>.md` only. `docs/planning/✅_brief-pinata-factory-ux.md` is a design write-up, not a Brief.

#### Orchestrator
The root coordination layer (`orchestrate`) that validates issue anchoring and sequentially delegates work across **Stage Agents** via discrete handoff artifacts.

#### Stage Agent
An isolated lifecycle executor (`brief`, `planner`, `work`, `review`, `ship`) with explicit scope, tool permissions, and handoff outputs. _Avoid_: Referring to a Stage Agent strictly by its Model Role noun (e.g., calling `review` "the interrogator").

#### Pure Planning Invariant
The strict architectural boundary where `$planner` is permitted to create or modify only planning artifacts under `docs/planning/`, `<target_repo_root>/artifacts/<id>/`, `CONTEXT.md`, and `docs/adr/`. All application code modifications, modifying shell commands, and git commits are strictly prohibited.

#### Task Card
The canonical issue representation in the factory, structured strictly with: `## Goal`, `## Why`, `## Plan`, `## Done when`, `## Don't touch`, `## Open questions`, and a Mexico City timestamp signature. Prevents producer/consumer schema drift across `create_issue`, `brief`, `planner`, and `review`.

#### Model Role
A capability slot (`briefer`, `planner`, `epic_planner`, `builder`, `auditor`, `scorer`, `subagents`, plus optional non-gating advisory `extra_review`) mapped to a concrete model configuration to separate execution authority from model choice.

#### Model Template
A named preset (`gemini`, `grok`, or `gemini-grok` in `models.templates.yml`) that maps **Model Roles** to allowlisted models for on-demand switching.

#### Self-Improvement Outer Loop
The asynchronous evaluative cycle operating outside the inner factory loop that reviews completed work-items, scores session transcripts against quality rubrics, accumulates lessons, and synthesizes improvements to the factory's skill library.

#### Lesson
An atomic record of a friction point, rework cause, tool-call failure, or rubric violation extracted from an inner factory loop execution trace.

#### Memory Store
The durable repository (located in `.factory/memory/`) consisting of an append-only JSONL log (`lessons.jsonl`) and a computed pattern index (`patterns.json`).

#### Pattern Index
The indexed grouping of active lessons mapped by composite key `<failureClass>::<targetSkill>`, tracking repetition counts and threshold readiness.

#### Dedicated Memory Lockfile
The persistent lockfile (`.factory/memory/.memory.lock`) acquired via POSIX `fcntl.flock(LOCK_EX)` across all concurrent git worktrees (`git rev-parse --git-common-dir`), preventing inode-replacement race conditions during atomic file updates.

#### Composite Pattern Key
The canonical identifier format `<failureClass>::<targetSkill>` used to group atomic lessons into actionable patterns.

#### Graduated Pattern
A recurring failure pattern that has met or exceeded the repetition threshold, been synthesized into an improvement pull request by the Routine Maker, and marked resolved upon merge.

#### Repetition Threshold
The minimum number of independent occurrences of a categorized failure class (default: 3) required before the factory graduates lessons into an actionable modification.

#### Routine Maker (Skill Improver)
The meta-agent in the outer loop that analyzes repeated lessons once the repetition threshold is breached and drafts a focused pull request targeting the relevant skill or operating rule. Powered by the configured `builder` model from `models.yml`.

#### Evaluator
The meta-agent in the outer loop that inspects completed work-item runs and extracts structured lessons against the quality rubrics. Powered by the configured independent `auditor` model from `models.yml`.

#### Dual-Tier Evaluation Surface
The ingestion contract for the evaluator: primarily ingesting repo-native artifacts (`.factory/work-items/<id>.json`, git diffs, CI results, audit logs in `artifacts/`), with optional support for deep harness session transcripts (`transcript.jsonl`) when available.

#### Quality Rubrics
The standardized scoring criteria applied to completed runs:
1. **Rework Frequency**: Escalation attempts during Phase 4a (runtime verification) or Phase 4b (Grok audit).
2. **Diff Economy**: Focus and conciseness of the diff relative to the ticket scope (absence of unwanted churn or scope creep).
3. **Test Seam Integrity**: Meaningful behavior verification without redundant tests or excessive mock isolation.
4. **Execution Efficiency**: Absence of looping tool-calls or repetitive shell failures (scored when deep transcripts are provided).

#### Receipt of Causality
A mandatory, structured section within any self-improvement PR linking the proposed skill or prompt change directly to the accumulated lessons, work-item IDs, and failure rubrics that necessitated the modification.

#### HITL Delivery Gate
The strict safety boundary dictating that while ordinary feature and bugfix PRs can auto-merge upon passing CI and independent Grok audit, all self-evolution pull requests modifying `.agents/skills/`, `.agents/agents/`, or `AGENTS.md` require human review and explicit manual merge.

#### Interface Engineering
The modular, 9-skill architecture embedded in Pinata Factory that guides agents to plan, compose, validate, and evolve frontend interfaces from product-specific design systems and component registries, enforcing the disciplined `Reuse -> Compose -> Extend -> Create` lifecycle.

