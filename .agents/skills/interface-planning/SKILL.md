---
name: interface-planning
description: Translates user intent, journeys, and requirements into an actionable interface plan without implementing components or approving registry changes.
---

# Interface Planning (`interface-planning`)

Translates high-level user intent, customer journeys, and functional requirements into an actionable interface plan, establishing layout blocks, interaction behaviors, and component requirements.

Follows the contracts in [`docs/interface-engineering/methodology.md`](../../../docs/interface-engineering/methodology.md).

---

## 1. Operating Protocol

1. **Deconstruct Requirements & Journeys**:
   - Parse user intent, user flows, and product requirements into visual regions and interaction states.
   - Map out critical UI states: loading, empty state, active interaction, and error handling.
2. **Actionable Interface Plan Formulation**:
   - Define concrete layout containers, surface hierarchy, and responsive layout behavior.
   - Identify required components and map them against **Reuse → Compose → Extend → Create**.
   - **Interactive Component Planning (`ui-sdk` Part Schema)**:
     - Apply the **Framework Adapter Gate** (check `package.json` for React/Next.js -> `@ui-sdk/react`, Vue -> `@ui-sdk/vue`, Svelte -> `@ui-sdk/svelte`, or native ARIA/semantic HTML).
     - Decompose interactive widgets (menus, dialogs, selects, command palettes) into canonical **`ui-sdk` Part Schemas**: `Root`, `Trigger`, `Content`, `Item`, `Search`, `Indicator`, `Announcer`.
     - Follow the **Progressive Migration Protocol**: preserve existing `@base-ui` or `@radix-ui` primitives; plan migration to `ui-sdk` only when actively touching component behavior.
3. **Flexible Composition Modeling**:
   - Choose appropriate composition levels without forcing rigid Atomic Design categories.
   - Treat Atomic Design as a flexible reference only, not a mandatory taxonomy or folder structure.
4. **Pure Planning Boundary**:
   - **Does not independently implement components**: Implementation is handled downstream by `interface-composition` or `$work`.
   - **Does not approve registry changes**: Canonical design system or foundation updates require human review and governance.

---

## 2. Interface Plan Deliverable Schema

An actionable interface plan produced by this skill includes:
- **Surface & Layout Hierarchy**: Structural sections and responsive adaptations.
- **State Handling Matrix**: Initial, loading, empty, success, and error UI presentations.
- **Interactive Component Anatomy**: Breakdown of interactive widgets into `ui-sdk` Part Schemas and framework adapter targets.
- **Component Requirements**: Candidate components to discover in registry or codebase via `component-discovery`.
- **Open Boundaries**: Explicit edge cases requiring user confirmation.

