---
name: design-system-governance
description: Governs changes to canonical design tokens, foundation primitives, and component registries, enforcing proposal workflows, regression checks, and human sign-off.
---

# Design System Governance

The `design-system-governance` skill regulates alterations to canonical design tokens, foundational primitives, and the project component registry.

Methodology reference: `docs/interface-engineering/methodology.md`.

---

## Core Invariants

1. **Product-Specific Registry**:
   - The design system registry is product-specific (not a universal organization-wide monolith) and lives in the target project repo (under `.factory/interface-manifest.json` or `.factory/registry/`).

2. **Categorization of Changes**:
   - **Compatible Changes**: Additive, non-breaking changes (such as new optional props or local compositions) may follow the standard feature workflow.
   - **Structural or Behavioral Changes**: Modifications that change existing prop contracts, default styling, DOM layout, or component lifecycle must be isolated in a dedicated branch or PR.

3. **Mandatory Proposal & Regression Workflow**:
   For any structural, behavioral, or registry mutation:
   - **Proposal**: Document the change rationale, affected consumers, and alternative solutions.
   - **Audit**: Identify all screens and components that consume the altered primitive.
   - **Regression Verification**: Execute automated regression test suites and visual checks to ensure backwards compatibility across all consumers.

4. **Human Approval for Canonical & Foundation Changes**:
   - Changes to canonical registry entries, design tokens, and foundation elements (core color palette, typography scale, spacing grids, layout primitives) strictly **require human approval**.
   - AI may propose structural or foundation updates, but must never silently replace or overwrite them.

5. **Strict High-Risk Classification**:
   - All canonical registry and design system foundation changes are classified as **high-risk**.
   - The `Ship` runner **must never auto-merge** canonical registry or foundation changes. They require human review (`WAIT FOR CÉSAR`).

---

## Governance Decision Flow

```mermaid
flowchart TD
    Change["Proposed Design System Change"] --> Classify{"Is it Canonical / Foundation\nor Breaking Behavior?"}
    Classify -- No (Additive/Local) --> Standard["Standard Review Workflow"]
    Classify -- Yes --> Proposal["Draft Structured Proposal\n& Audit Downstream Consumers"]
    Proposal --> Regression["Run Full Regression Workflow"]
    Regression --> HighRisk["Tag as HIGH-RISK"]
    HighRisk --> HumanGate["Human Sign-Off Gate\n(Ship never auto-merges)"]
```

---

## Hub Invariants
- Pure hub skill containing zero client design tokens, hex codes, or project-specific assertions.
