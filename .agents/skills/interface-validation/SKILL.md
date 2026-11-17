---
name: interface-validation
description: Validates components and composed interfaces across visual quality, functionality, responsiveness, accessibility, and regressions, integrating with project verify-<app> scripts.
---

# Interface Validation

The `interface-validation` skill verifies that individual components and composed interfaces meet visual, behavioral, accessibility, and regression standards.

Methodology reference: `docs/interface-engineering/methodology.md`.

---

## Validation Tiers

Validation operates on two distinct levels:

### 1. Component-Level Validation
Focuses on the isolated atom or molecule:
- **Behavior & Interaction States**: Default, hover, pressed/active, focus-visible, disabled, loading, and error states.
- **Keyboard & Accessibility (a11y)**: Proper ARIA roles, keyboard navigation (Tab/Shift-Tab, Enter, Space, Escape), focus management, visible focus rings, and screen-reader accessible names.
- **Variant & Property Coverage**: Testing all declared props, style variants, edge-case props (e.g. extreme lengths, empty strings, missing icons), and slots.
- **Responsive Bounds & Visual Constraints**: Wrapping behavior, truncation, text overflow, and container constraints.

### 2. Interface-Level Validation
Focuses on composed screens, views, and workflows:
- **Visual Hierarchy & Consistency**: Consistent spatial rhythms, typography scales, alignment, and semantic color usage across the view.
- **Functional Flows & Journeys**: End-to-end user actions (form completion, step navigation, modal dialog lifecycles, error toasts).
- **Responsive Layouts**: Breakpoint transitions across mobile, tablet, and desktop widths without layout breakage or clipping.
- **Composed Accessibility**: Page-level heading hierarchies (H1 -> H2 -> H3), skip links, landmark regions, and modal focus trapping.
- **Integration & Regression Verification**: Ensuring newly composed elements do not disrupt surrounding views or global navigation.

---

## Automated Execution and Proof Rules

```mermaid
flowchart TD
    Run["Trigger Interface Validation"] --> CheckTool{"verify-<app>\nPresent in Target Repo?"}
    CheckTool -- Yes --> Exec["Execute verify-<app>\n(e.g., verify-pinata)"]
    Exec --> Record["Record runtime proof in verify.md\n& test-evidence.txt"]
    CheckTool -- No --> LogNotRun["Record 'NOT RUN: no verify-<app> skill'\nwith explicit reason"]
    LogNotRun --> Guard["Do NOT claim check passed"]
```

1. **Verify Tool Delegation**:
   - Skills provide design and architectural reasoning; automated checks provide deterministic enforcement.
   - Reuse a project `verify-<app>` skill (for example `verify-pinata`) whenever one exists in the target project.
2. **Strict Verification Integrity**:
   - If a project verification skill is absent, explicitly record `NOT RUN: no verify-<app> skill in target repo` in the verification report.
   - **Do not claim a check passed** unless it actually ran and real output is available. Never synthesize or fake test results.

---

## Hub Invariants
- Pure hub skill containing zero client design tokens, hex codes, or project-specific assertions.
