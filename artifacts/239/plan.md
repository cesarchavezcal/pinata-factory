# Plan Specification: Issue #239 (Interface Composition & Component Evolution)

## Architecture Overview

Deliver two specialized hub skills under `.agents/skills/`:
- **`interface-composition`**: Assembles user interfaces by composing existing components without over-atomizing or turning every block into a component.
- **`component-evolution`**: Governs decisions when gaps arise, enforcing Reuse → Compose → Extend → Create with mandatory justification before extending or creating.

```mermaid
flowchart TD
    Plan["Interface Plan\n(interface-planning)"] --> Comp["interface-composition"]
    Comp --> CheckGap{"Component Gap\nEncountered?"}
    CheckGap -- No --> Assemble["Assemble Screen\n(Inline composition)"]
    CheckGap -- Yes --> Evol["component-evolution"]
    Evol --> Precedence{"Reuse -> Compose ->\nExtend -> Create"}
    Precedence -- Extend / Create --> Justify["Explicit Justification\n& Alternatives Analysis"]
    Justify --> Candidate["Record Promotion Candidate\n(No Auto-Promotion)"]
```

---

## 1. Skill Specifications

### Skill 1: `.agents/skills/interface-composition/SKILL.md`
- **Name**: `interface-composition`
- **Purpose**: Implement the planned interface by composing existing components at the right abstraction levels.
- **Key Invariants**:
  - Implements interfaces from existing building blocks and registered primitives.
  - A visual block may be a composition of existing components and does not automatically become an extracted or registered component.
  - Does not mechanically atomize or extract every child element.
  - Follows Reuse → Compose → Extend → Create precedence.
  - Methodology linkage: references `docs/interface-engineering/methodology.md`.

### Skill 2: `.agents/skills/component-evolution/SKILL.md`
- **Name**: `component-evolution`
- **Purpose**: When a genuine gap exists, decide whether to reuse, compose, extend an existing component, or create a new component.
- **Key Invariants**:
  - Applies **Reuse → Compose → Extend → Create** precedence.
  - Before extending or creating: searches registry and codebase; inspects implementations, variants, usage, and dependencies; compares purpose and visual behavior.
  - Requires explicit justification explaining why reuse, composition, or extension is not enough.
  - Surfaces uncertainty and alternatives instead of silently making architectural decisions.
  - Keeps component promotion milestone-based: records candidates without auto-promotion.
  - Methodology linkage: references `docs/interface-engineering/methodology.md`.

---

## 2. Test-Driven Development Plan

### Step 1 (Red):
Add test methods to `tests/test_interface_engineering_skills.py` asserting:
- Existence and size (< 5 KB) of `.agents/skills/interface-composition/SKILL.md` and `.agents/skills/component-evolution/SKILL.md`.
- `interface-composition` composes from existing blocks and prevents creating a component for every block / avoids over-atomization.
- `component-evolution` enforces Reuse → Compose → Extend → Create, requires explicit justification before creating/extending, and keeps promotion milestone-based without auto-promotion.
- Both skills link to `docs/interface-engineering/methodology.md` and contain zero client design tokens.

### Step 2 (Green):
Author `.agents/skills/interface-composition/SKILL.md` and `.agents/skills/component-evolution/SKILL.md`.

### Step 3 (Refactor & Evidence):
Run `python3 -m unittest discover tests` and record output in `artifacts/239/test-evidence.txt`.

---

## 3. Don't Touch Boundaries
- Do not remove `impeccable` or `design-director`.
- Do not store client project design assets in the hub.
- Do not edit `models.yml` or unrelated runner skills.
- Do not add `agent` label to issues.
- Never delete branches.
