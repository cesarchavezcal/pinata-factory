# SKILLS.md — Pinata Factory Skill Catalog

This document is the canonical index and composition guide for all skills installed in `.agents/skills/`.

---

## 1. Skill Taxonomy (5 Functional Tiers)

### Tier 1: Core Orchestrators & Workflows
Top-level entry points for driving issues, bug fixes, planning, scaffolding, and multi-step initiatives.

| Skill | Path | Description | When to Use |
| :--- | :--- | :--- | :--- |
| **`orchestrate`** | [SKILL.md](.agents/skills/orchestrate/SKILL.md) | Unified top-level orchestrator interface coordinating the five runners in sequence. | The default command for any user engineering request. |
| **`brief`** | [SKILL.md](.agents/skills/brief/SKILL.md) | Pre-prompt task card normalization and clarifying questions (`briefer` role). | Pre-flight before every planning or build session. |
| **`planner`** | [SKILL.md](.agents/skills/planner/SKILL.md) | Spec synthesis, codebase reconnaissance, and vertical slicing (`plan.md`). | Architecture planning and ticket specification. |
| **`work`** | [SKILL.md](.agents/skills/work/SKILL.md) | Test-driven implementation and code construction (`tdd` + `poteto-mode`). | Code construction and bug fixing. |
| **`review`** | [SKILL.md](.agents/skills/review/SKILL.md) | Independent runtime verification, UI layout testing, and adversarial PR audit. | Code review and independent quality gating. |
| **`ship`** | [SKILL.md](.agents/skills/ship/SKILL.md) | 5-category merge-risk scoring and 100% green CI auto-merge gate. | PR merge decision and deployment release. |
| **`plan-epic`** | [SKILL.md](.agents/skills/plan-epic/SKILL.md) | Planning-only orchestrator skill for decomposing epics into vertical sub-issues. | When decomposing high-level initiatives into tracer-bullet task cards. |
| **`scaffold-project`** | [SKILL.md](.agents/skills/scaffold-project/SKILL.md) | Project intake wizard for bootstrapping new public GitHub repositories from CLI templates. | Bootstrapping a new Next.js, Expo, or node project connected to Pinata Factory. |
| **`select-project`** | [SKILL.md](.agents/skills/select-project/SKILL.md) | Interactive project intake selector managing `.factory/active_project.json`, worktrees, and greenfield project scaffolding (`$select-project new`). | When switching target projects or creating new projects in multi-repo workspaces. |
| **`factory-doctor`** | [SKILL.md](.agents/skills/factory-doctor/SKILL.md) | Factory quality health auditor, post-mortem retro logger, and HITL skill evolution engine. | Auditing factory GPA, logging incident retros, or drafting skill improvements. |

---

### Tier 2: Discovery, Scoping & Product Modeling
Tools for stress-testing requirements, challenging scope, modeling entities, and extracting clean specifications.

| Skill | Path | Description | When to Use |
| :--- | :--- | :--- | :--- |
| **`grill-with-docs`** | [SKILL.md](.agents/skills/grill-with-docs/SKILL.md) | Relentless interactive interrogation asking ONE question at a time to align plans with `CONTEXT.md`. | Mandatory during interactive `$orchestrate plan` sessions. |
| **`domain-modeling`** | [SKILL.md](.agents/skills/domain-modeling/SKILL.md) | Builds and sharpens the project's domain model, terminology glossary, and ADRs. | Refining domain language or recording architecture decisions. |
| **`to-spec`** | [SKILL.md](.agents/skills/to-spec/SKILL.md) | Converts conversational intent into structured specifications with data schemas and edge cases. | Moving from discussion to written architectural specification. |
| **`to-tickets`** | [SKILL.md](.agents/skills/to-tickets/SKILL.md) | Decomposes technical specifications into vertical, testable task cards adhering to factory schema. | Slicing a spec into GitHub/Linear issues. |
| **`wayfinder`** | [SKILL.md](.agents/skills/wayfinder/SKILL.md) | Codebase exploration and orientation tool locating existing abstractions and dependencies. | Exploring unfamiliar repos before planning or building. |
| **`reframe`** | [SKILL.md](.agents/skills/reframe/SKILL.md) | Teaches domain terms from neighboring fields and rewrites vague problem descriptions. | Gated stop-path clarifying questions in `brief` (top 3–4 concepts) and primary on-demand in `planner`. |
| **`how`** | [SKILL.md](.agents/skills/how/SKILL.md) | Read-only subsystem architecture walkthrough explaining runtime flow and ownership. | Exploring how an unfamiliar subsystem works before changing boundaries. |
| **`architect`** | [SKILL.md](.agents/skills/architect/SKILL.md) | Sketches types, signatures, and module boundaries across competing shapes before coding. | Non-trivial interface design (`arena` for contested designs). |
| **`in-your-own-words`** | [SKILL.md](.agents/skills/in-your-own-words/SKILL.md) | Restates user goals and problem framing concisely before implementation or interrogation. | Framing intent during `interrogate` or pre-change alignment. |

---

### Tier 3: Design Direction & Visual Polish
High-craft frontend aesthetics, typography, color palettes, and component design systems.

| Skill | Path | Description | When to Use |
| :--- | :--- | :--- | :--- |
| **`interface-engineering`** | [SKILL.md](.agents/skills/interface-engineering/SKILL.md) | Autonomous interface engineering orchestrator selecting specialized UI skills (init, planning, discovery, composition, evolution, validation, audit). | Coordinating frontend architecture, UI components, and design systems. Loaded only for UI repos, with `interface-init`, `interface-planning`, `interface-audit`, `interface-composition`, `interface-validation`, `component-discovery`, `component-evolution`, and `design-system-governance`. |

---

### Tier 4: Code Construction, TDD & Verification
Rock-solid software delivery, automated testing, security audits, and pull request review gates.

| Skill | Path | Description | When to Use |
| :--- | :--- | :--- | :--- |
| **`poteto-mode`** | [SKILL.md](.agents/skills/poteto-mode/SKILL.md) | Official pstack harness execution engine: red-green TDD build loop, verification, and audit. | Standard execution engine inside `orchestrate`. |
| **`tdd`** | [SKILL.md](.agents/skills/tdd/SKILL.md) | Test-Driven Development discipline: writing failing assertions first before writing code. | Building new backend endpoints, utilities, or state stores. |
| **`no-comments`** | [SKILL.md](.agents/skills/no-comments/SKILL.md) | Comment hygiene enforcing `/no-comments` and encoding constraints in types, linters, and assertions. | Authoritative comment-hygiene skill before commit or review (`SUBZERO004`). |
| **`arena`** | [SKILL.md](.agents/skills/arena/SKILL.md) | Parallel multi-candidate design/code bakeoff with `models.yml:auditor` cross-judging (`auditor != builder`) and grafting. | Contested designs or `interrogate` fan-out runs. |
| **`blast-radius`** | [SKILL.md](.agents/skills/blast-radius/SKILL.md) | Finds non-obvious downstream breakage beyond grep and proves safety via executable checks. | Before finalizing risky or cross-cutting code changes. |
| **`unslop`** | [SKILL.md](.agents/skills/unslop/SKILL.md) | Removes AI writing tells from replies and prose while preserving `no-comments` (`SUBZERO004`) as authoritative for code comments. | Polishing replies, specs, and docs on-demand. |
| **`benchmark-checklist`** | [SKILL.md](.agents/skills/benchmark-checklist/SKILL.md) | Seven-question audit (limiters, tuning, error rates, repeatability, end-to-end share) for perf measurements. | Whenever running benchmarks or reporting speedups/regressions. |
| **`show-me-your-work`** | [SKILL.md](.agents/skills/show-me-your-work/SKILL.md) | Append-only TSV decision trail (`scripts/log.sh`) with transcript audit and `auditor` cross-review. | Long, multi-phase, or unattended execution runs. |
| **`review-pr`** | [SKILL.md](.agents/skills/review-pr/SKILL.md) | Autonomous reviewer agent inspecting diffs, task cards, and test evidence for sign-off. | PR gate before squash merge. |
| **`verify-app`** | [SKILL.md](.agents/skills/verify-app/SKILL.md) | Project-specific verification harness driving actual UI surfaces and capturing proof. | Project runtime health check. |

---

## 2. Standard Composition Recipes

### Recipe A: Full Feature Delivery (Tracer Bullet)
```
$orchestrate code <#N | request>
  ├── 1. Intake: wayfinder + grill-with-docs (verify architecture & domain)
  ├── 2. Build: poteto-mode TDD (write failing test -> implement code -> green)
  ├── 3. Verify: verify-app (run app locally, confirm behavior)
  ├── 4. Audit: Grok independent audit (Phase 4b)
  └── 5. Gate: review-pr -> squash merge on green CI
```

### Recipe B: Frontend Redesign / Brand Overhaul
```
$orchestrate <redesign request>
  ├── 1. Planning: interface-engineering (/interface-init + interface-planning)
  ├── 2. Discovery & Composition: component-discovery + interface-composition
  ├── 3. Validation: interface-validation + interface-audit
  └── 4. Delivery: isolated worktree -> TDD verify -> PR -> squash merge
```

### Recipe C: Factory Self-Diagnosis & Retrospective
```
$factory-doctor [audit | retro | improve]
  ├── 1. Collect: Deterministic Python parser (transcript.jsonl + .factory/runs/)
  ├── 2. Score: 4 rubrics (Efficiency, Compliance, Diff Economy, Coverage)
  ├── 3. Log: Append friction to .factory/memory/lessons.jsonl
  └── 4. Propose: Draft skill/rule diff in chat under HITL Gate
```
