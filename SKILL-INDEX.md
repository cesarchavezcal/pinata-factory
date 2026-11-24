# Subzero Skill Index (`SKILL-INDEX.md`)

This index catalogs active skills across the **Subzero Agent Factory**. Agents must consult this index to load only the specific skill required for a given lifecycle stage, avoiding eager loading of large folders or documents (`AGENTS.md`, `SKILLS.md`, `poteto-mode`).

---

## 1. Global Hub Layer (`.agents/agents/` & `.agents/skills/`)

Stage Agents (`.agents/agents/*.md`) and thin launcher / helper skills (`.agents/skills/`) residing in the central factory hub that govern the engineering pipeline across all projects.

### A. Stage Agents (`.agents/agents/`) & Thin Launchers (`.agents/skills/`)
| Stage Agent | Model Role | Purpose | When Loaded |
| :--- | :--- | :--- | :--- |
| **`brief`** | `briefer` | Pre-prompt normalization, read-only `CONTEXT.md` check, clarifying inquiry | On every request to produce `.factory/briefs/<N>.md` |
| **`planner`** | `planner` / `epic_planner` | Architecture reconnaissance, gated `grill-with-docs`, spec synthesis, and slicing | In planning phase to produce `plan.md` |
| **`work`** | `builder` | Test-driven code construction (Red-Green-Refactor) | In build phase after plan approval |
| **`review`** | `auditor` | Independent verification, UI checks, and adversarial audit | In review phase after build completes |
| **`ship`** | `scorer` | Merge-risk scoring and policy-compliant merge execution | In final stage to evaluate risk and merge |
| **`orchestrate`** | Coordinator | Parent Stage Agent delegating the five Stage Agents in isolated child contexts | Default high-level entrypoint (root session) |

### B. Core Planning Skills
| Skill Name | Category | Primary Purpose | When to Load |
| :--- | :--- | :--- | :--- |
| **`wayfinder`** | Planning | Maps codebase architecture, modules, and seams | In Plan step before synthesizing spec |
| **`grill-with-docs`** | Planning | Challenges plan against `CONTEXT.md`, code, and ADRs one question at a time | Gated in `planner` when domain ambiguities, epics, or `/grill-with-docs` apply |
| **`to-spec`** | Planning | Synthesizes conversation and recon into testable spec | In Plan step to write `artifacts/<id>/plan.md` |
| **`to-tickets`** | Planning | Decomposes spec into vertical tracer-bullet sub-issues | In Plan step when decomposing an epic |
| **`domain-modeling`** | Planning | Builds and aligns domain models and project glossary | In Plan step for complex domain logic |
| **`plan-epic`** | Planning | Epic decomposition engine with label verification gate | When planning initiative epics |
| **`reframe`** | Planning | Surfaces expert domain concepts and reframes fuzzy problem statements | Gated stop-path in `brief` (top 3–4 concepts) and primary on-demand in `planner` |
| **`how`** | Planning | Read-only subsystem architecture and ownership walkthrough | On-demand in `planner` before changing subsystem boundaries |
| **`architect`** | Planning | Sketches competing module shapes, types, and boundaries before implementation | On-demand in `planner` for boundary-crossing designs |

### C. Core Build Skills
| Skill Name | Category | Primary Purpose | When to Load |
| :--- | :--- | :--- | :--- |
| **`tdd`** | Build | Test-driven development (failing test first) | In Work step before touching application code |
| **`poteto-mode`** | Build | Production-grade software development playbooks | In Work step for specific task patterns (load pages on-demand) |
| **`no-comments`** | Build | Strips redundant comments and encodes constraints in types, assertions, and linters | Authoritative comment-hygiene check in Work/Review before commit or PR review |
| **`formal-verify`** | Verification | TLA+/TLC state-machine models paired with failing bug-replay configs | When building or verifying concurrent/stateful/gate logic |
| **`blast-radius`** | Build | Finds non-obvious downstream breakage and proves safety by running code | On-demand in `work` for risky or cross-cutting diffs |
| **`unslop`** | Build | Strips AI writing tells from replies and prose | On-demand in `work` (keep `no-comments` authoritative for `SUBZERO004`) |
| **`benchmark-checklist`** | Verification | Vets performance baselines, limiters, and repeatability before reporting numbers | On-demand in `work` when measuring perf or benchmarks |
| **`show-me-your-work`** | Build | Records append-only TSV decision trail (`scripts/log.sh`) | On-demand in `work` for long or multi-phase runs |

### D. Core Review & Audit Skills
| Skill Name | Category | Primary Purpose | When to Load |
| :--- | :--- | :--- | :--- |
| **`review-pr`** | Review | Autonomous code reviewer checking git diff against task card | In Review step for all pull requests |
| **`break-ui`** | Review | Stress-tests UI components with worst-case data | In Review step for frontend UI changes |
| **`match`** | Review | Compares UI implementation against visual design references | In Review step for design-fidelity checks |
| **`viewports`** | Review | Tests responsive layouts across device breakpoints | In Review step for responsive UI changes |
| **`interrogate`** | Review | Adversarial audit attempting to break PR diff | In Review step for `high-risk` changes |
| **`arena`** | Review | Parallel multi-candidate bakeoff and `models.yml:auditor` cross-judging (`auditor != builder`) | In `review` (`interrogate` fan-out) or contested designs |
| **`in-your-own-words`** | Review | Restates user goals and problem framing concisely | In `review` (`interrogate` intent framing) |

### E. Ship & Intake Skills
| Skill Name | Category | Primary Purpose | When to Load |
| :--- | :--- | :--- | :--- |
| **`merge-risk`** | Ship | Scores PR across 5 risk dimensions (1x–2x weights) | In Ship step to calculate merge readiness |
| **`interface-engineering`** | Frontend Meta | Autonomous interface engineering orchestrator selecting specialized UI skills | In Plan/Work steps for UI tickets |
| **`select-project`** | Intake | Interactively discovers and selects active target workspace | Pre-brief when target repository is ambiguous |
| **`setup-models`** | Config | Guided model configuration, role mapping, and agent sync | When switching factory models or reconfiguring roles |
| **`verify-app`** | Template | Starter template for project runtime verification | Reference only when initializing a new repo |

---

## 2. Project Layer (`<project>/.agents/skills/`)

Skills residing strictly inside target project repositories. **Never move or copy project skills back into the central hub.**

| Skill Name | Category | Primary Purpose | When to Load |
| :--- | :--- | :--- | :--- |
| **`verify-<app>`** | Verification | Project-specific runtime verification test suite | In Review step (required in target repo) |
| **`copy`** | UX Copy | Short, plain interface copy in Title Case | In Work step when writing UI labels |
| **`color`** | Design | Contrast ratios, dark mode palettes, semantic tokens | In Work step when adjusting palettes |
| **`defaults`** | UI Defaults | House defaults for focus, surfaces, forms, hotkeys | In Work step when building controls |
| **`icons`** | Graphics | Custom project SVG icon creation and morphing | In Work step when missing icons |
| **`emil-design-eng`**| UI Polish | Interaction polish and micro-interaction details | In Work step for UI polish passes |
| **`animate`** | Motion | Motion design, timing curves, and exit transitions | In Work step for web animations |
| **`motion`** | Motion | House motion curves, springs, reduced-motion fallbacks | In Work step for standard UI motion |
| **`animation-performance`** | Performance | Compositor-only properties, frame budget auditing | In Work/Review step if jank is detected |
| **`mobile-native`** | Mobile | Native mobile feel (tap highlights, safe areas, 100vh) | In Work step for mobile web surfaces |

---

## 3. On-Demand Loading Guidelines

1. **Check the Index First**: Read this index to identify the single skill needed for your current task.
2. **Never Eager-Load Large Folders**: Do not load the full `poteto-mode/` folder (~250 KB) or `AGENTS.md` (~32 KB) upfront.
3. **Discrete Handoffs**: Pass results to subsequent steps through files, not by carrying conversation history.
