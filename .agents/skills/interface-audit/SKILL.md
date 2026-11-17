---
name: interface-audit
description: Audits an existing interface implementation or design system across duplication, inconsistencies, accessibility, responsiveness, and missing abstractions, keeping discovery strictly separate from proposed improvements.
---

# Interface Audit

The `interface-audit` skill inspects an existing codebase, component library, or user interface to identify structural weaknesses, visual divergence, and missing abstractions.

It is the backing skill for the `/interface-audit` entry point.

Methodology reference: `docs/interface-engineering/methodology.md`.

---

## Core Principle: Discovery First, Improvements Second

To maintain architectural integrity, an audit must **document the current system first** before proposing changes:

1. **Document Current System Facts**: Record existing primitives, tokens, layout patterns, and dependencies exactly as they are observed.
2. **Separated Findings and Improvements**: Present findings and proposed improvements in a distinct section.
3. **Never Conflate Facts with Improvements**: Do not present new improvements as if they were part of the original system architecture.

---

## The 5 Audit Dimensions

```mermaid
flowchart TD
    AuditReq["Run /interface-audit"] --> Phase1["Phase 1: Document Observed System Facts"]
    Phase1 --> Eval{"Evaluate 5 Dimensions"}
    Eval --> D1["1. Duplication\n(Redundant code, clone components)"]
    Eval --> D2["2. Inconsistencies\n(Spacing, colors, typography drifts)"]
    Eval --> D3["3. Accessibility\n(Contrast, ARIA, keyboard navigation)"]
    Eval --> D4["4. Responsiveness\n(Breakpoints, wrapping, tap targets)"]
    Eval --> D5["5. Missing Abstractions\n(Repeated patterns needing promotion)"]
    Eval --> Phase2["Phase 2: Structured Findings & Recommendations"]
```

### 1. Duplication
- **Redundant Components**: Multiple components serving essentially identical roles (e.g. `PrimaryButton`, `ActionButton`, `SubmitBtn`).
- **Inline Styling**: Repeated hardcoded flex/grid arrangements that duplicate layout structures.
- **Detached Variants**: Sibling variations created via copy-paste rather than prop extensions.

### 2. Inconsistencies
- **Visual Token Drifts**: Deviations from design token scales (e.g. ad-hoc hex colors, arbitrary border radii, random margin values).
- **Typography Scale**: Inconsistent line heights, font sizes, or font weights across equivalent heading levels.
- **Interaction Feedback**: Uneven hover, active, or focus-visible treatments across interactive elements.

### 3. Accessibility (a11y)
- **Contrast Compliance**: Insufficient contrast between foreground text/icons and backgrounds (WCAG AA standards).
- **Keyboard Navigation**: Missing focus indicators, broken tab sequence, or keyboard traps in overlays.
- **Semantic Structure**: Missing ARIA landmarks, broken heading hierarchies (e.g. skipping H2 to H4), and unlabeled interactive controls.

### 4. Responsiveness
- **Layout Collisions**: Content clipping, unexpected text wrapping, or horizontal scrolling on viewport reduction.
- **Touch Ergonomics**: Interactive targets smaller than 44x44px or insufficient spacing between adjacent links.
- **Container Constraints**: Fixed widths that fail across diverse device form factors.

### 5. Missing Abstractions
- **Repeated Layout Motifs**: Multi-element groupings (e.g. avatar + status badge + name) repeated across multiple screens without a shared compound component.
- **Uncataloged Primitives**: Codebase components that should be cataloged in `.factory/interface-manifest.json` as candidate components for milestone promotion.

---

## Orchestrator Sub-Skill Delegation

When executing `/interface-audit`, the skill selectively delegates:
- **`component-discovery`**: To locate components across registry and codebase.
- **`interface-validation`**: To execute automated component-level or interface-level checks.

Only load specialized sub-skills when specifically required by the task scope.

---

## Hub Invariants
- This skill is a pure hub orchestrator skill. It contains zero client design tokens, hex codes, or project-specific styling.
