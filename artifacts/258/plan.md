# Plan Specification: Issue #258 (ui-sdk Integration & Framework Adapter Gate)

## Architecture Overview

This specification integrates `ui-sdk` into Subzero's 9-skill `interface-engineering` lifecycle, enabling agents to plan, compose, validate, and evolve accessible interactive primitives with structured part anatomy.

```mermaid
flowchart TD
    subgraph Hub [Subzero Factory Hub - .agents/skills/]
        IE["interface-engineering\n(Central Router)"]
        UISDK["ui-sdk (Global Skill)\nHeadless interaction anatomy"]
        Plan["interface-planning\nDeconstructs into ui-sdk Parts"]
        Comp["interface-composition\nWraps parts in design tokens & CSS"]
        Evol["component-evolution\nProgressive migration of primitives"]
        Meth["docs/interface-engineering/methodology.md\nFramework Adapter Gate & Migration Rules"]

        IE --> Plan
        IE --> Comp
        IE --> Evol
        Plan -.-> UISDK
        Comp -.-> UISDK
        Evol -.-> UISDK
    end

    subgraph TargetProjects [Subprojects (e.g. pinata-website)]
        ReactSub["React Subproject\n(Next.js + Tailwind)"]
        LegacyPrim["Existing Primitives\n(@base-ui / cva)"]
        NewPrim["New Primitives\n(@ui-sdk/react + Tailwind)"]
        
        Comp --> NewPrim
        Evol -->|Behavior Update| LegacyPrim
    end
```

---

## 1. Tracer-Bullet Tickets

### Ticket 258.1: Install Global `ui-sdk` Skill in Hub
- **Scope**:
  - Install `.agents/skills/ui-sdk/SKILL.md` with complete documentation on `@ui-sdk/core` and `@ui-sdk/react` primitives:
    - Roving tabindex & grid traversal
    - Focus trapping & modal sheets/dialogs
    - Popups, positioning, and dismiss behavior
    - `aria-live` screen reader announcements
- **Dependencies**: None.

### Ticket 258.2: Methodology Update (Framework Adapter Gate & Progressive Migration)
- **Scope**:
  - Update `docs/interface-engineering/methodology.md` with:
    - Section on **Framework Adapter Gate** (React detection vs. non-React fallbacks).
    - Section on **Progressive Migration Protocol** (preserving existing `@base-ui` or `@radix-ui` primitives, migrating opportunistically when updating behavior).
    - Canonical `ui-sdk` Part Schema (`Root`, `Trigger`, `Content`, `Item`, `Search`, `Indicator`, `Announcer`).
- **Dependencies**: Ticket 258.1.

### Ticket 258.3: Sub-Skill Integration (`interface-planning`, `interface-composition`, `component-evolution`)
- **Scope**:
  - Update `.agents/skills/interface-planning/SKILL.md` to instruct agents to plan interactive widgets using `ui-sdk` part schemas.
  - Update `.agents/skills/interface-composition/SKILL.md` to compose `ui-sdk` headless parts with target project design tokens.
  - Update `.agents/skills/component-evolution/SKILL.md` to document the progressive migration workflow.
- **Dependencies**: Ticket 258.2.

### Ticket 258.4: Verification & E2E Test Suite
- **Scope**:
  - Update `tests/test_interface_engineering_e2e.py` to assert:
    - `ui-sdk` skill is discoverable in Hub.
    - Methodology documents the Framework Adapter Gate.
    - React subproject inspection correctly identifies `@ui-sdk/react`.
- **Dependencies**: Ticket 258.3.

---

## 2. File Diff Plan

| Path | Change Type | Purpose |
| :--- | :--- | :--- |
| `.agents/skills/ui-sdk/SKILL.md` | Create | Global `ui-sdk` reference skill |
| `docs/interface-engineering/methodology.md` | Modify | Add Framework Adapter Gate & Progressive Migration rules |
| `.agents/skills/interface-planning/SKILL.md` | Modify | Decompose interactive UI into `ui-sdk` parts |
| `.agents/skills/interface-composition/SKILL.md` | Modify | Compose `ui-sdk` parts with design tokens |
| `.agents/skills/component-evolution/SKILL.md` | Modify | Progressive primitive migration guidelines |
| `tests/test_interface_engineering_e2e.py` | Modify | Add verification tests for `ui-sdk` integration |

---

## 3. Test Plan & Acceptance

- `python3 -m unittest tests/test_interface_engineering_e2e.py` passes 100%.
- All 9 interface engineering skills pass skill validation and YAML frontmatter checks.
- Zero breaking changes to `pinata-website` existing `@base-ui` components.
