---
name: component-evolution
description: Evaluates and resolves component gaps using Reuse -> Compose -> Extend -> Create precedence, requiring explicit justification, surfacing alternatives, and enforcing milestone-based promotion.
---

# Component Evolution

The `component-evolution` skill governs how component libraries grow, mutate, and adapt when interface requirements cannot be met with untouched existing components.

Methodology reference: `docs/interface-engineering/methodology.md`.

---

## Precedence Hierarchy

Always evaluate options strictly in this order:

1. **Reuse**: Use an existing component as-is if its semantics, accessibility, and visual properties match.
2. **Compose**: Combine multiple existing components or primitives with inline layout before altering components.
3. **Extend**: Add an optional prop, variant, or slot to an existing component only if it preserves backward compatibility and single responsibility.
4. **Create**: Design a new component only when no existing primitive can be adapted or composed cleanly.

---

## Core Invariants

1. **Thorough Search Before Modification**:
   Before deciding to extend or create, comprehensively inspect:
   - The component **registry** (e.g. `.factory/interface-manifest.json`).
   - The project **codebase** for uncataloged implementations, variants, usage patterns, and dependencies.
   - Purpose, accessibility roles, and visual behavior of existing primitives.

2. **Mandatory Explicit Justification**:
   - You must provide **explicit justification** detailing why reuse, composition, or extension was not chosen.
   - Explain the architectural impact and why existing primitives are fundamentally inadequate.

3. **Surface Uncertainty and Alternatives**:
   - Always present alternatives and document uncertainty rather than making silent structural additions.
   - When trade-offs between extending an existing component vs creating a specialized variant exist, list both options clearly.

4. **Milestone-Based Promotion Without Auto-Promotion**:
   - Component promotion into the official design system is strictly **milestone-based**.
   - **Do not auto-promote** candidates. Record candidate components in `.factory/interface-manifest.json` under `candidate_components`.
   - Promotion to the global registry requires human review or explicit governance approval during milestone reviews.

5. **Progressive Migration Protocol for Headless Primitives**:
   - In projects with existing headless libraries (e.g. `@base-ui` or `@radix-ui`), preserve existing primitives untouched during audits and routine work.
   - **Zero-Break Invariant**: Do not break existing imports or rewrite primitives wholesale.
   - **Opportunistic Migration**: Migrate an existing primitive to `@ui-sdk` only when a feature ticket actively modifies its interactive behavior or accessibility contract.
   - **Contract Preservation**: Maintain the existing exported component names, prop types, and styling hooks (`cva` variants, design tokens) so existing callers require zero changes.


---

## Evolution Decision Matrix

| Option | When to Choose | Requirements |
| :--- | :--- | :--- |
| **Reuse** | Existing component fulfills functional & visual intent | None (zero friction) |
| **Compose** | Requirements met by nesting/arranging existing primitives | Container styling only, no new component file |
| **Extend** | Sibling variant needed, does not break current consumers | Explicit justification, backwards compatibility |
| **Create** | Unique semantics, interaction model, or cross-screen utility | Explicit justification, alternatives analysis, candidate logging without auto-promotion |

---

## Hub Invariants
- This skill is a pure hub orchestrator skill. It contains zero client design tokens, colors, or project-specific styling.
