# Architecture Design: Five Runner Skills Pattern

> **Status**: Approved for Planning (Issue #216)  
> **Author**: Subzero Agent Factory Architectural Governance  
> **Target Version**: Factory Core v3  

---

## 1. Executive Summary

The **Five Runner Skills Architecture** restructures the Subzero Agent Factory software development lifecycle from a large, monolithic prompt library into five discrete, narrowly-scoped runner skills:
1. **`$brief`**: Pre-prompt normalization and ambiguity resolution.
2. **`$planner`**: Spec synthesis, codebase reconnaissance, and vertical tracer-bullet slicing.
3. **`$work`**: Test-driven implementation and code construction.
4. **`$review`**: Independent verification, visual UI testing, and adversarial PR audit.
5. **`$ship`**: Merge-risk classification, CI status verification, and policy-driven merging.

Orchestrating these runners is a lightweight **`$orchestrate`** harness that calls each step sequentially. Every runner can also be invoked standalone by hand, allowing targeted step reruns (e.g. re-running only `$review` after addressing a review finding) without carrying previous execution tokens.

---

## 2. Motivation & Token Economics

### The Problem
The Subzero factory hub contains 67 skills and multiple agent personas. However, only ~23 of these skills are actively required during everyday engineering flows. Under the legacy design:
- Every invocation of `$orchestrate` loads broad sets of rules, multi-step subcommands, and referenced documentation into LLM context.
- Large skill sets (such as `poteto-mode` at ~250 KB, `AGENTS.md` at ~32 KB, and visual libraries) consume extensive context windows on every interaction.
- Chat history carries cumulative context across planning, implementation, and audit phases, leading to massive token costs and degraded model attention.

### The Solution: Modular Lazy Loading & File-Based Handoffs
- **Lean Runners**: Each runner skill definition is restricted to 2–4 KB, defining only its primary contract, the sub-skills it can load, and the conditions under which to load them.
- **Skill Index**: Replaces eager documentation loading with an on-demand `SKILL-INDEX.md` lookup table.
- **File-Based Handoffs**: Rather than passing full chat trajectories between stages, each runner writes a small, focused proof or handoff file. Subsequent stages read *only* that file:
  - `$brief` $\to$ `.factory/briefs/<N>.md`
  - `$planner` $\to$ `artifacts/<id>/plan.md` (and `context.md`)
  - `$work` $\to$ `artifacts/<id>/test-evidence.txt`
  - `$review` $\to$ `artifacts/<id>/verify.md` and `artifacts/<id>/audit.json`
  - `$ship` $\to$ `artifacts/<id>/merge-risk.json`

---

## 3. Core Architectural Decisions

1. **Brief Always Runs**: Every ticket passes through `$brief`. If the task card is already complete, `$brief` normalizes the format into `.factory/briefs/<N>.md` without generating questions.
2. **Strict Auto-Merge Invariant**: `$ship` auto-merges `low-risk` pull requests if and only if 100% of CI checks pass (zero failing, zero pending, including non-test checks such as `archive-artifacts`). Every other case requires César's manual sign-off (`WAIT FOR CÉSAR`).
3. **Strict Layer Boundary**: Project-specific skills live strictly inside target repositories (`<project>/.agents/skills/`), never in the central factory hub.
4. **Discrete Skills per Step**: No monolithic omnibus commands. Each step is an isolated skill in `.agents/skills/`.
5. **Thin Dispatcher**: `$orchestrate` is a thin coordinator calling runners in sequence; all runners remain independently runnable by hand.
6. **Pre-Brief Intake**: `select-project` remains a lightweight interactive pre-flight step before `$brief` when the target workspace or repo is ambiguous.
7. **Removal of `run-epic`**: Fully autonomous epic self-looping is decommissioned; César manages and dispatches epic sub-issues directly.
8. **Automated Design Direction**: `$planner` automatically loads and delegates to `interface-engineering` whenever an issue touches frontend UI, design systems, or visual redesigns.
9. **Hub Global Layer Ownership**: The Subzero hub maintains exclusive ownership over the global factory workflow layer.

---

## 4. Global vs. Project Layer Separation

```
┌────────────────────────────────────────────────────────────────────────┐
│                        GLOBAL HUB LAYER (.agents/skills/)              │
├────────────────────────────────────────────────────────────────────────┤
│ • Five Runners: brief, planner, work, review, ship                     │
│ • Orchestration: orchestrate (thin router), select-project             │
│ • Planning: wayfinder, to-spec, to-tickets, domain-modeling, plan-epic │
│ • Build Core: poteto-mode, tdd                                         │
│ • Review Core: break-ui, match, viewports, review-pr, interrogate      │
│ • Ship Core: merge-risk                                                │
│ • Design Meta-Skill: interface-engineering                             │
│ • Verification Template: verify-app (template only)                    │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ consumes / validates
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                   PROJECT TARGET LAYER (<repo>/.agents/skills/)         │
├────────────────────────────────────────────────────────────────────────┤
│ • Runtime Verification: verify-<app> (required per project)            │
│ • Visual / Design Craft: copy, color, defaults, icons,                 │
│   emil-design-eng, animate, choreograph, motion,                       │
│   animation-performance, mobile-native                                 │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 5. Detailed Specification of the Five Runners

| Runner | Role (`models.yml`) | Primary Responsibility | Dynamic Sub-Skills Loaded | Handoff Output |
| :--- | :--- | :--- | :--- | :--- |
| **`$brief`** | `briefer` | Normalizes task card, resolves ambiguity (max 3–4 questions), verifies scope constraints | `brief` | `.factory/briefs/<N>.md` |
| **`$planner`** | `planner` / `epic_planner` | Repo reconnaissance, spec synthesis, tracer-bullet sub-task decomposition | `wayfinder`, `to-spec`, `to-tickets`, `domain-modeling`, `interface-engineering` (UI only) | `artifacts/<id>/plan.md`<br>`artifacts/<id>/context.md` |
| **`$work`** | `builder` | Test-driven implementation (Red-Green-Refactor loop) | `tdd`, targeted `poteto-mode` pages, project visual skills (if UI) | `artifacts/<id>/test-evidence.txt` |
| **`$review`** | `auditor` | Proof verification, UI layout testing, independent PR review, adversarial audit | `verify-<app>`, `break-ui`, `match`, `viewports`, `review-pr`, `interrogate` (high-risk) | `artifacts/<id>/verify.md`<br>`artifacts/<id>/audit.json` |
| **`$ship`** | `scorer` | Merge-risk scoring (5 categories), CI verification, authorized auto-merge | `merge-risk` | `artifacts/<id>/merge-risk.json`<br>Merge Verdict |

---

## 6. Shared Rules & Skill Index Contracts

### A. Shared Rules (`docs/shared-rules.md`)
To eliminate duplicate policy text across runner skills, centralize common constraints in a shared document:
- **Identity & Concurrency**: Single thread per task execution; no multi-agent race conditions.
- **Model Resolution**: Runner files are forbidden from hardcoding model names. All model selections route strictly through role lookups in `models.yml`.
- **Merge Governance**: The 3-tier risk classification (`low-risk`, `normal`, `high-risk`) and conditions for auto-merge vs. human approval.
- **Verification Invariant**: Passing tests alone do not constitute approval. An audit requires verifiable commands and outputs.

### B. Skill Index (`SKILL-INDEX.md`)
Agents look up skills via a concise table:
```markdown
| Skill Name | Layer | Primary Role | When to Load |
| :--- | :--- | :--- | :--- |
| `wayfinder` | Global | Codebase scout | In Plan phase to locate relevant architecture and seams |
| `interface-engineering` | Global | Design orchestrator | In Plan phase when issue touches UI, layout, or styling |
| `tdd` | Global | Test discipline | In Work phase before modifying application code |
| `review-pr` | Global | Code review | In Review phase to review git diff against task card |
| `interrogate` | Global | Adversarial audit | In Review phase for high-risk changes (auditor != builder) |
```

---

## 7. Unused Skills Audit & Disposition Plan

Based on the audit of 32 non-runner skills in the hub:
- **Delete (13)**: Unused or redundant skills (`bots`, `avatar`, `improve-codebase-architecture`, `audit` [Raphael], `pr` [mattpocock], `ship` [Raphael], `grilling`, `scope`, `verify` [Raphael], etc.).
- **Archive (8)**: One-off or exploratory tooling (`gather`, `sketchbook`, `prototype`, `pick-ui-library`, `frames`, `lab`, `deconstruct`, `prose`, `rule`).
- **Move to Project Repo (7)**: Ecosystem-specific skills (`write-swift` to Swift repos, `animate-expo` to Expo apps, `ask-sonner` to apps using Sonner, `stageshow`, `apple-design`, `web-design-guidelines`, `alignment`).
- **Merge (2)**: `keyboard` $\to$ `web-design-guidelines`, `reuse` $\to$ `wayfinder`.
- **Keep as Standalone Commands (2)**: `factory-doctor` (system health diagnostic), `scaffold-project` (`$orchestrate new`).

*(All actions on these 32 skills remain paused until César issues direct execution instructions).*

---

## 8. Implementation Roadmap (Tracer Bullets)

1. **Phase 1: Foundation (Shared Rules & Skill Index)**
   - Author `docs/shared-rules.md` and `SKILL-INDEX.md`.
2. **Phase 2: Planning Runner (`$planner`)**
   - Implement `.agents/skills/planner/SKILL.md` with dynamic loading of `wayfinder`, `to-spec`, `to-tickets`, and automatic `interface-engineering` hook.
3. **Phase 3: Work Runner (`$work`)**
   - Implement `.agents/skills/work/SKILL.md` with `tdd` and on-demand `poteto-mode` page loading.
4. **Phase 4: Review Runner (`$review`)**
   - Implement `.agents/skills/review/SKILL.md` integrating `verify-<app>`, UI checks, `review-pr`, and high-risk `interrogate`.
5. **Phase 5: Ship Runner (`$ship`)**
   - Implement `.agents/skills/ship/SKILL.md` integrating `merge-risk` and green CI checks gate.
6. **Phase 6: Orchestrator Thinning & Decommissioning**
   - Refactor `$orchestrate` into a thin sequential runner wrapper.
   - Decommission `run-epic/SKILL.md`.
7. **Phase 7: Handoff & Pipeline Integration Testing**
   - Add automated test suites validating handoff file contracts and pipeline execution order.
