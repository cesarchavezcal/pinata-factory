---
name: component-discovery
description: Searches project registry and codebase for reusable components, recording candidates for milestone promotion without auto-promotion or over-atomization.
---

# Component Discovery (`component-discovery`)

Inspects both the project's component registry and raw codebase to discover existing UI components and reusable primitives before building new interfaces.

Follows the contracts in [`docs/interface-engineering/methodology.md`](../../../docs/interface-engineering/methodology.md).

---

## 1. Operating Protocol & Precedence

When evaluating interface needs, adhere strictly to the decision hierarchy:

$$\text{Reuse} \longrightarrow \text{Compose} \longrightarrow \text{Extend} \longrightarrow \text{Create}$$

1. **Dual-Zone Inspection**:
   - **Registry Inspection**: Inspect formal project registry definitions (e.g. `.factory/components.json` or `.factory/registry/`) for declared primitives and variants.
   - **Codebase Inspection**: Search project source directories (`src/components/`, `app/components/`, etc.) for reusable components, including those not yet formally registered.
2. **Milestone Promotion Separation**:
   - Discovered codebase components may be reused immediately in features.
   - **Keeps promotion separate from discovery**: record promising components as candidates for later milestone promotion.
   - **Do not auto-promote**: Discovery does not automatically promote components to the canonical registry. Promotion requires proven multi-feature stability and explicit review.
3. **Anti-Sprawl & Rejection of Over-Atomization**:
   - **Do not mechanically extract every child element** into a separate component.
   - Avoid creating components for one-off layouts, purely visual wrappers, or trivial element combinations.

---

## 2. Discovery Output Contract

For each identified component, capture:
- **Identifier & Location**: Component name and file path.
- **Classification**: Registered canonical component vs. local codebase candidate.
- **Suitability**: Direct Reuse, Compose parent, or Extend target.
- **Gaps**: Missing props, variants, or behavior required by the interface plan.
