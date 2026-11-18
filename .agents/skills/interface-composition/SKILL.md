---
name: interface-composition
description: Assembles screens and views by composing existing components at the appropriate abstraction level without over-atomizing or extracting every visual block into a standalone component.
---

# Interface Composition

The `interface-composition` skill governs assembling screens, views, and containers using existing building blocks and registered primitives, keeping abstractions clean and pragmatic.

Methodology reference: `docs/interface-engineering/methodology.md`.

---

## Core Invariants

1. **Precedence Hierarchy**:
   Strictly follows **Reuse -> Compose -> Extend -> Create**. Composition is preferred over extending or creating new components whenever existing primitives can satisfy the layout and interaction requirements.

2. **Compose from Existing Building Blocks**:
   Screens and views are constructed by composing existing components, primitives, and standard design tokens cataloged in the target project's `.factory/interface-manifest.json` or component registry.

3. **Avoid Over-Atomization (Pragmatic Abstraction)**:
   - **Not every visual block is a component**: A visual block is often just an inline layout or composition of existing components and does not automatically become an extracted or registered component.
   - **Do not mechanically extract or atomize**: Avoid extracting arbitrary single-use sections into micro-components unless there is clear multi-screen reuse or distinct state isolation needed.
   - Keep page-specific layouts, grids, and wrappers co-located with their screen definitions.

4. **Handling Component Gaps**:
   If an existing component almost fits but lacks a needed variant, or if a primitive does not exist:
   - Do not silently fork or create one-off detached primitives inline.
   - Hand off to `component-evolution` to evaluate whether to extend, compose further, or record a creation candidate.

---

## Composition Workflow

```mermaid
flowchart TD
    Plan["Interface Plan"] --> Identify["Identify Primitives & Containers"]
    Identify --> CheckAvail{"Available in\nRegistry/Codebase?"}
    CheckAvail -- Yes --> Assemble["Assemble Layout Inline\n(Compose existing building blocks)"]
    Assemble --> OverAtomize{"Is every block\na component?"}
    OverAtomize -- Yes --> Flatten["Flatten: Keep inline\n(Do not mechanically extract)"]
    OverAtomize -- No --> Done["Completed Composition"]
    CheckAvail -- No --> Gap["Hand off to component-evolution"]
```

### 1. Identify Existing Primitives
Inspect the project registry (e.g., `.factory/interface-manifest.json` or UI directory) for atoms, molecules, or base primitives (buttons, inputs, cards, dialogs, typography tokens).

### 2. Assemble Layout Inline
Compose components using standard flex/grid containers. Ensure layout-level styles (margins, positioning) belong to the composition container, not hardcoded into the reusable primitives.

### 3. Headless Interaction Assembly (`ui-sdk` + Design Tokens)
When composing interactive components (dropdowns, dialogs, sheets, menus, popups):
- Resolve headless primitives via the **Framework Adapter Gate** (e.g. `@ui-sdk/react/*` for React/Next.js subprojects).
- Wrap headless `ui-sdk` parts (`Root`, `Trigger`, `Content`, `Item`, `Search`, `Indicator`, `Announcer`) with host project design tokens and utility classes (such as brand tokens, cards, status badges, and typography scales).
- Apply styling via `data-slot` and interactive state selectors (`data-open`, `data-pressed`, `data-selected`, `data-focus-visible`) rather than inline CSS or state flags.
- Follow the **Progressive Migration Protocol**: leave existing `@base-ui` or `@radix-ui` primitives intact unless the active ticket explicitly updates their behavior.

### 4. Guard Against Over-Atomization
Before extracting any sub-layout into a dedicated file or component, ask:
- Will this block be reused in at least 2 distinct screens?
- Does it encapsulate self-contained state or complex behavioral lifecycle?
If the answer is no, keep it inline as a composition. Do not mechanically atomize or extract.

---


## Hub Invariants
- This skill is a pure hub orchestrator skill. It contains zero client design tokens, colors, or project-specific styling.
