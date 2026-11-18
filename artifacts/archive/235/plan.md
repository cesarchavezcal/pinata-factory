# Plan Specification: Issue #235 (Interface Engineering Skill System)

## Architecture Overview

The `interface-engineering` skill system replaces the monolithic, page-first generation patterns of `impeccable` and `design-director` with a modular, 9-skill architecture embedded into the Subzero Agent Factory. It enforces a disciplined **Reuse → Compose → Extend → Create** lifecycle rooted in product-specific design systems and component registries.

```mermaid
flowchart TD
    subgraph Hub [Subzero Factory Hub - .agents/skills/]
        IE["interface-engineering\n(Orchestrator)"]
        Init["interface-init"]
        Plan["interface-planning"]
        Disc["component-discovery"]
        Comp["interface-composition"]
        Evol["component-evolution"]
        Gov["design-system-governance"]
        Val["interface-validation"]
        Audit["interface-audit"]
        
        IE --> Init
        IE --> Plan
        IE --> Disc
        IE --> Comp
        IE --> Evol
        IE --> Gov
        IE --> Val
        IE --> Audit
    end

    subgraph FactoryPipeline [Subzero 5-Runner Pipeline]
        Brief["$brief"] --> SPlan["$plan"]
        SPlan -->|"UI / Redesign Tickets"| IE
        SPlan --> SWork["$work"]
        SWork --> SReview["$review"]
        SReview --> SShip["$ship"]
    end

    subgraph ProjectRepo [Target Project Repository]
        Registry["Component Registry / Manifest\n(.factory/ / .agents/)"]
        DesignDoc["design.md & Design Tokens"]
        VerifyApp["verify-<app>\n(Runtime Proof)"]
    end

    Comp -.-> Registry
    Disc -.-> Registry
    Gov -.-> DesignDoc
    Val -.-> VerifyApp
```

---

## 1. Modular Skill System Architecture

The system consists of 9 distinct skills under `.agents/skills/<name>/`:

| Skill | Role & Responsibility | Invariants & Seams |
| :--- | :--- | :--- |
| **`interface-engineering`** | Top-level orchestrator. Dispatches tasks to specific sub-skills based on intent. | Only loads the sub-skills needed for the specific task (strict token efficiency). |
| **`interface-init`** | Project initialization (new or existing projects). Scaffolds or inventories design assets. | Incremental; never overwrites existing project assets. Documents existing systems before proposing improvements. |
| **`interface-planning`** | Translates product requirements and user intent into actionable interface plans. | Considers viewports, states (loading, empty, error), and component reuse candidates. |
| **`component-discovery`** | Searches the project registry and codebase for reusable components. | Strict precedence: **Reuse → Compose → Extend → Create**. Distinguishes composition from specialization. Supports Atomic Design levels. |
| **`interface-composition`** | Guides interface assembly using established components and design tokens. | Frontend-first; does NOT mechanically atomize every visual block into standalone components. |
| **`component-evolution`** | Governs component promotion and refactoring. | Component promotion is milestone-based and decoupled from exploratory discovery. |
| **`design-system-governance`** | Governs canonical changes to design tokens, foundations, and registries. | Changes require explicit human approval and are classified as **`high-risk`** (never auto-merged by `$ship`). |
| **`interface-validation`** | Validates component-level and screen-level fidelity, accessibility, and behavior. | Reuses project `verify-<app>` when present. If missing, records `NOT RUN` with clear justification. |
| **`interface-audit`** | Audits implementations for duplication, inconsistencies, accessibility, and responsiveness. | Keeps discovery separate from improvement; documents facts first before proposing fixes. |

---

## 2. Factory Pipeline Integration

- **Hook Point in `$plan`**:
  - In [`.agents/skills/plan/SKILL.md`](file:///Users/cesaradalbertochavezcalderon/Personal/grok-bot-agent-factory/.agents/skills/plan/SKILL.md), the automatic design hook currently pointing to `design-director` is updated to invoke `interface-engineering` on UI or redesign tickets.
- **Entry Points**:
  - User-facing commands or prompt triggers: `/interface-init`, `/interface-plan`, and `/interface-audit` (with documented prompt/CLI equivalents for non-slash environments).
  - Ordinary UI tasks flow transparently through `$plan` -> `interface-engineering`.
- **Merge Risk Policy**:
  - Any PR touching canonical design-system foundations, tokens, or registries is classified as `high-risk`. `$ship` will emit `WAIT FOR CÉSAR` and never auto-merge.

---

## 3. Sub-Issue Decomposition & Sequential Execution Plan

The epic is decomposed into 8 vertical tracer-bullet sub-issues (already registered on GitHub):

```mermaid
flowchart TD
    I236["#236: feat(interface): shared vocabulary, contracts and decision rules"] --> I237["#237: feat(interface): interface-engineering orchestrator and interface-init"]
    I237 --> I238["#238: feat(interface): component-discovery and interface-planning"]
    I238 --> I239["#239: feat(interface): interface-composition and component-evolution"]
    I239 --> I240["#240: feat(interface): interface-validation and design-system-governance"]
    I240 --> I241["#241: feat(interface): interface-audit"]
    I241 --> I242["#242: feat(interface): end-to-end examples and project tests"]
    I242 --> I243["#243: feat(interface): migrate off impeccable and design-director (deploy)"]
```

### Sub-Issue 1: [#236](https://github.com/cesarchavezcal/subzero-agent-factory/issues/236) — Shared Vocabulary, Contracts and Decision Rules
- **Deliverable**: Central methodology documentation in `docs/interface-engineering/` establishing the system contracts, component schema, token references, and decision trees.
- **Verification**: Document review and consistency validation across Subzero guidelines.

### Sub-Issue 2: [#237](https://github.com/cesarchavezcal/subzero-agent-factory/issues/237) — `interface-engineering` Orchestrator and `interface-init`
- **Deliverable**: Author `.agents/skills/interface-engineering/SKILL.md` and `.agents/skills/interface-init/SKILL.md`.
- **Key Invariants**: Lazy loading of sub-skills; non-destructive incremental initialization for greenfield and brownfield projects.

### Sub-Issue 3: [#238](https://github.com/cesarchavezcal/subzero-agent-factory/issues/238) — `component-discovery` and `interface-planning`
- **Deliverable**: Author `.agents/skills/component-discovery/SKILL.md` and `.agents/skills/interface-planning/SKILL.md`.
- **Key Invariants**: Enforce Reuse → Compose → Extend → Create ordering; distinguish composition from specialization.

### Sub-Issue 4: [#239](https://github.com/cesarchavezcal/subzero-agent-factory/issues/239) — `interface-composition` and `component-evolution`
- **Deliverable**: Author `.agents/skills/interface-composition/SKILL.md` and `.agents/skills/component-evolution/SKILL.md`.
- **Key Invariants**: Anti-sprawl guidelines; milestone-based component promotion criteria.

### Sub-Issue 5: [#240](https://github.com/cesarchavezcal/subzero-agent-factory/issues/240) — `interface-validation` and `design-system-governance`
- **Deliverable**: Author `.agents/skills/interface-validation/SKILL.md` and `.agents/skills/design-system-governance/SKILL.md`.
- **Key Invariants**: Delegate to `verify-<app>` or record `NOT RUN`; mandate human approval and `high-risk` classification for canonical foundation changes.

### Sub-Issue 6: [#241](https://github.com/cesarchavezcal/subzero-agent-factory/issues/241) — `interface-audit`
- **Deliverable**: Author `.agents/skills/interface-audit/SKILL.md`.
- **Key Invariants**: Clear separation of factual discovery from proposed improvements.

### Sub-Issue 7: [#242](https://github.com/cesarchavezcal/subzero-agent-factory/issues/242) — End-to-End Examples and Project Tests
- **Deliverable**: Integration tests and documentation verifying new project workflow and existing project workflow against `pinata-website`.
- **Key Invariants**: Zero project design assets committed to the hub; verification passes with `verify-pinata`.

### Sub-Issue 8: [#243](https://github.com/cesarchavezcal/subzero-agent-factory/issues/243) — Migrate off `impeccable` and `design-director` (`deploy`)
- **Deliverable**: Update `$plan` and repoint all references across hub skills, indices, and docs to `interface-engineering`. Delete `.agents/skills/impeccable/` and `.agents/skills/design-director/`.
- **Key Invariants**: Blocked by 1–7. Closes #243 and #235.

---

## 4. File Modification Plan

### To Create (Hub)
- `docs/interface-engineering/README.md` (Shared contracts and vocabulary)
- `.agents/skills/interface-engineering/SKILL.md`
- `.agents/skills/interface-init/SKILL.md`
- `.agents/skills/interface-planning/SKILL.md`
- `.agents/skills/component-discovery/SKILL.md`
- `.agents/skills/interface-composition/SKILL.md`
- `.agents/skills/component-evolution/SKILL.md`
- `.agents/skills/design-system-governance/SKILL.md`
- `.agents/skills/interface-validation/SKILL.md`
- `.agents/skills/interface-audit/SKILL.md`
- `tests/test_interface_engineering_skills.py`

### To Update (Child 8)
- `.agents/skills/plan/SKILL.md` (Update UI hook to call `interface-engineering`)
- `SKILL-INDEX.md` (Register new skills; remove old)
- `docs/shared-rules.md` (Update references)

### To Delete (Child 8 only)
- `.agents/skills/impeccable/`
- `.agents/skills/design-director/`

---

## 5. Edge Cases & Risk Mitigation

1. **Brownfield Project Ingestion**:
   - `interface-init` must scan existing component structures without overwriting custom conventions or design files.
2. **Missing Project Verification Harness**:
   - When target repo lacks `verify-<app>`, `interface-validation` records `NOT RUN` with an explicit notice, preventing false verification claims.
3. **Component Proliferation / Over-Atomization**:
   - Rules prevent treating every visual div or container as a distinct component. Composition within the screen is preferred unless reusability across multiple boundaries is proven.
4. **Token & Design System Governance Drift**:
   - Foundation token modifications require human review; PR classification rules enforce `high-risk` tagging so automated ships cannot merge unapproved design tokens.

---

## 6. Test & Verification Plan

1. **Static & Schema Conformance**:
   - Unit tests verifying that all 9 skills adhere to the Subzero skill schema, define explicit inputs/outputs, and stay under the token size guidelines.
2. **Orchestrator Selection Logic**:
   - Unit tests confirming `interface-engineering` loads only task-specific sub-skills without pulling the full set.
3. **End-to-End Workflow Validation**:
   - Greenfield simulation: test `/interface-init` -> `/interface-plan` on a mock project.
   - Brownfield simulation: run audit and discovery against `pinata-website` verifying `verify-pinata` integration.
4. **Final Regression Suite**:
   - 100% pass across all existing unit and integration tests (`python3 -m unittest discover tests`).
