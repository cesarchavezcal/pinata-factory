# Interface Engineering Methodology & Contracts

This document establishes the universal methodology, structural contracts, component schemas, and decision frameworks for the **Interface Engineering** skill system in the Subzero Agent Factory. It serves as the single source of truth for all nine specialized interface engineering skills: `interface-engineering`, `interface-init`, `interface-planning`, `component-discovery`, `interface-composition`, `component-evolution`, `design-system-governance`, `interface-validation`, and `interface-audit`.

---

## 1. Decision Order & Anti-Sprawl Rules

When implementing or evolving user interfaces, agents must adhere strictly to the following decision hierarchy:

$$\text{Reuse} \longrightarrow \text{Compose} \longrightarrow \text{Extend} \longrightarrow \text{Create}$$

1. **Reuse**: Check if an identical or functionally equivalent component already exists in the project registry or codebase. If an existing component meets the requirements, use it directly.
2. **Compose**: If no single component fulfills the need, assemble existing components into the desired structure before writing new primitives.
3. **Extend**: If an existing component covers 80%+ of the required behavior or visual structure, extend it via clean props, slots, or specialization without breaking existing consumers.
4. **Create**: Author a brand-new component *only* when the required pattern represents a genuinely novel abstraction or primitive not reasonably achieved through Reuse, Compose, or Extend.

### When to Avoid Creating a New Component
Creating a component has an ongoing maintenance cost. Agents must observe the following rules on **when not to create a new component**:
- **One-off layout containers**: Do not extract a component for a layout wrapper, section spacer, or grouping container used in exactly one screen.
- **Purely visual blocks**: Do not extract a visual block into a standalone component simply because it has border-radius, background padding, or a heading. Keep it inline in the page/view unless reuse is anticipated across multiple features.
- **Premature abstractions**: Do not invent components for theoretical future use cases. Adhere to the Rule of Three: abstract only when the pattern recurs three times.
- **Trivial element combinations**: A simple icon paired with a text label does not justify an isolated component unless it introduces distinct interactive behavior or state management.

---

## 2. Structural Hierarchy: Composition vs. Specialization

To maintain a clean architectural mental model, agents must strictly distinguish between **Composition** and **Specialization**.

```mermaid
classDiagram
    class CompositionExample {
        Dashboard
        DashboardToolbar
        SearchField
        FilterDropdown
    }
    class SpecializationExample {
        Button (Base)
        IconButton
        LoadingButton
        DestructiveButton
    }
```

### Composition (Containment / Assembly)
- **Definition**: A parent component incorporates, coordinates, or nests other distinct components to form a cohesive, higher-level interface structure.
- **Relationship**: *"Has-A"* or *"Contains-A"*.
- **Examples**:
  - `Dashboard` composes `DashboardToolbar`, `MetricsGrid`, and `ActivityFeed`.
  - `DashboardToolbar` composes `SearchField`, `DateRangePicker`, and `FilterDropdown`.
  - `ModalDialog` composes `ModalHeader`, `ModalBody`, and `ModalFooter`.

### Specialization (Polymorphism / Variants)
- **Definition**: A focused component that refines, constrains, or tailors a foundational base component for a specific semantic context, behavior, or visual variant.
- **Relationship**: *"Is-A-Specific-Kind-Of"*.
- **Examples**:
  - `Button` specializes into `IconButton`, `LoadingButton`, `DestructiveButton`, or `SplitButton`.
  - `InputField` specializes into `PasswordField`, `CurrencyInput`, or `SearchField`.
  - `Card` specializes into `MetricCard` or `ProfileCard`.

### Rejection of BEM as Hierarchy Model
BEM (Block, Element, Modifier) was designed for flat CSS class scoping, not component architecture. **Agents must reject BEM as a structural hierarchy model**.
- Do not model components as "blocks" with rigid "elements" that cannot exist independently.
- Prefer composition trees with typed interfaces and explicit child slots/render props.

---

## 3. Atomic Design as a Flexible Reference

Atomic Design (Atoms, Molecules, Organisms, Templates, Pages) provides a helpful conceptual vocabulary for classifying UI granularity, but **it is a flexible reference only, not a rigid taxonomy**.

- **Atoms**: Basic building blocks (buttons, inputs, icons, labels, token-driven primitives).
- **Molecules**: Small functional clusters of atoms acting together (search bar with submit icon, form label with tooltip).
- **Organisms**: Complex, distinct interface sections composed of molecules and atoms (global header, product grid, navigation sidebar).
- **Templates**: Page-level wireframe structures arranging organisms into layouts without real data.
- **Pages**: Concrete instances of templates populated with real data, route state, and edge case handlers.

### Pragmatic Guidelines
- Do not debate whether a component is an "atom" or a "molecule" when assigning boundaries. Focus on its purpose, interface contract, and dependencies.
- Never force an arbitrary folder structure mirroring Atomic Design levels if the host project organizes code by feature, route, or domain.

---

## 4. Separation of Discovery vs. Improvement

When auditing or onboarding an existing project (brownfield):
- **Keep discovery separate from improvement**: Document the current system first before proposing improvements.
- **Observe and Document First**: The agent must systematically discover, inventory, and document the current system *as it currently exists*, without editorializing.
- **Separation of Findings**: Current codebase state, existing components, and established patterns must be captured in factual reconnaissance records.
- **Proposed Improvements Stand Alone**: Recommendations (refactors, consolidation, missing tokens, accessibility remediations) must be presented in a clearly segregated section or artifact.
- **No Revisionist History**: Never represent new improvements, suggested abstractions, or proposed standardizations as if they were part of the original design system.

---

## 5. Governance, Risk & Approval Workflows

Changes to a design system impact every downstream consumer. Therefore, governance is enforced deterministically:

### Canonical Registry and Foundation Changes
- **Scope**: Changes to core color palettes, typography scales, spacing tokens, base primitives, or canonical component registry definitions.
- **Human Approval Invariant**: AI agents may propose modifications or additions, but canonical foundation changes **strictly require explicit human approval**.
- **Merge Risk Tier**: Canonical foundation and registry modifications are classified as **`high-risk`**.
- **Ship Policy**: `$ship` will **never auto-merge** high-risk design system changes; it will pause and emit `WAIT FOR CÉSAR`.

### Component Proposal and Regression Workflow
For structural or behavioral updates to existing components:
1. **Proposal Document**: State the justification, breaking changes (if any), prop delta, and affected call sites.
2. **Backward Compatibility**: Preserve existing prop contracts where possible. Use deprecation notices for phased migrations.
3. **Regression Guard**: Run component visual and unit tests. If project verification harness `verify-<app>` is available, it must execute cleanly before review.

---

## 6. Milestone-Based Component Promotion

Component discovery and component promotion are distinct lifecycle phases. Component promotion is milestone-based and separate from discovery.

- **Early Codebase Reuse**: Codebase components may be reused before they are formally registered. Early reuse can occur before promotion to the global library.
- **Promotion Threshold**: A component qualifies for formal registry promotion only after proving stability, multi-feature utility (typically 3+ occurrences), and compliance with metadata contracts.
- **Decoupled Discovery**: Discovering an existing component does not automatically mandate promoting it to the global library.

---

## 7. Component Metadata Contract

When documenting or registering components, projects maintain a metadata record with the following schema:

| Metadata Field | Type | Required / Optional | Description |
| :--- | :--- | :--- | :--- |
| `name` | String | **Required** | PascalCase component identifier (e.g. `SearchField`). |
| `level` | String | **Required** | Conceptual tier: `primitive`, `composite`, `section`, `screen`. |
| `purpose` | String | **Required** | Concise description of component function and role. |
| `when_to_use` | List[String] | **Required** | Specific scenarios and use cases where this component applies. |
| `when_not_to_use` | List[String] | **Required** | Explicit scenarios where alternative components should be chosen. |
| `relationships` | Object | **Required** | Structure declaring composition (`contains`, `used_by`) and specialization (`specializes`, `variants`). |
| `dependencies` | List[String] | **Required** | External packages, internal utilities, or sub-components required. |
| `behavior` | String | Optional | Interaction states, animations, keyboard shortcuts, or focus management. |
| `variants` | List[Object] | **Required** | Declared visual and semantic variants (e.g. `size`, `intent`, `hierarchy`). |
| `a11y` | Object | Optional | ARIA roles, keyboard navigation semantics, contrast guarantees. |
| `responsive_rules` | String | Optional | Breakpoint behavior, drawer-to-modal transformations, mobile adaptations. |
| `examples` | List[String] | Optional | Code snippets illustrating canonical usage. |
| `provenance` | Object | **Required** | Origin path (`src/...`), authoring milestone, and promotion status (`local`, `candidate`, `promoted`). |

> [!NOTE]
> Detailed validation criteria for optional fields (e.g. strict automated accessibility audits vs. manual declarations) remain open decisions to be adapted per target repository stack.

---

## 8. Repository Partition: Hub vs. Project Layer

To prevent configuration pollution and keep the core hub lightweight:

### Global Factory Hub Layer
- **Location**: `.agents/skills/interface-*` and `docs/interface-engineering/`.
- **Contents**: Generic orchestrator, lifecycle sub-skills, methodology contracts, schemas, and test suites.
- **Rule**: Strictly zero client-specific design tokens, asset files, component code, or brand colors in the hub.

### Target Project Repository Layer
- **Location**: Prefer existing project directories: `.factory/` and `.agents/`, not a new `.ai/` folder by default.
- **Contents**:
  - `design.md`: Core brand principles, typography, spacing, and color palettes.
  - Component Registry / Manifest: Detailed component catalog adhering to the metadata contract.
  - Runtime Verification: Project-specific `verify-<app>` skill.

---

## 9. Project Manifest Specification (`interface-manifest.json`)

Each target project configured for interface engineering maintains an `interface-manifest.json` under `.factory/` (or project root).

```json
{
  "$schema": "https://subzero.factory/schemas/interface-manifest.json",
  "version": "1.0.0",
  "methodology_version": "1.0.0",
  "status": "initialized",
  "paths": {
    "design_system_doc": ".factory/design.md",
    "component_registry": ".factory/components.json",
    "tokens": "src/styles/tokens.json"
  },
  "governance": {
    "human_approval_required": true,
    "high_risk_foundations": true,
    "promotion_threshold": 3
  },
  "validation": {
    "verify_skill": "verify-pinata",
    "ci_check_name": "ui-verify",
    "supported_viewports": ["mobile", "tablet", "desktop"]
  }
}
```

This manifest provides immediate, zero-guesswork context for `$planner`, `interface-engineering`, and `$work` across all Subzero runs.
