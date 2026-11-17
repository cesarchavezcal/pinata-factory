# Plan Specification: Issue #241 (Interface Audit Skill)

## Architecture Overview

Deliver the final specialized hub skill under `.agents/skills/interface-audit/`:
- **`interface-audit`**: Audits implementations and design systems across five core dimensions: duplication, inconsistencies, accessibility, responsiveness, and missing abstractions.
- Enforces strict separation: **document observed facts first**, then present **findings and proposed improvements separately**. Never present proposed improvements as if they were part of the original system.
- Serves as the backing skill for `/interface-audit`.

```mermaid
flowchart TD
    AuditReq["Audit Trigger\n(/interface-audit)"] --> AuditSkill["interface-audit"]
    AuditSkill --> Phase1["Phase 1: Document Current System\n(Observed Facts Only)"]
    Phase1 --> Dimensions{"Evaluate 5 Dimensions"}
    Dimensions --> D1["1. Duplication"]
    Dimensions --> D2["2. Inconsistencies"]
    Dimensions --> D3["3. Accessibility"]
    Dimensions --> D4["4. Responsiveness"]
    Dimensions --> D5["5. Missing Abstractions"]
    Dimensions --> Phase2["Phase 2: Findings & Proposed Improvements\n(Strictly Separated from Facts)"]
    Phase2 --> OutputReport["Audit Report\n(.factory/audits/ or console)"]
```

---

## 1. Skill Specifications

### `.agents/skills/interface-audit/SKILL.md`
- **Name**: `interface-audit`
- **Purpose**: Audits existing interfaces, components, or design systems for duplication, inconsistencies, accessibility issues, responsiveness problems, and missing abstractions.
- **Key Invariants**:
  - Covers all 5 evaluation dimensions:
    1. **Duplication**: Repeated inline styling, copy-pasted layout markup, duplicate component implementations.
    2. **Inconsistencies**: Token violations, mismatched padding/margins, diverging typography styles, irregular interaction states.
    3. **Accessibility**: Missing alt texts, low contrast ratios, keyboard traps, unannounced screen reader states, broken ARIA semantics.
    4. **Responsiveness**: Overflow, clipped containers, horizontal scrolling on narrow screens, touch targets < 44px.
    5. **Missing Abstractions**: Uncataloged reusable patterns, repeated complex layouts that should be promoted or composed cleanly.
  - **Discovery vs Improvement Separation**:
    - Step 1: Document current system facts.
    - Step 2: Separate findings and proposed improvements.
    - Never masquerade improvements as existing facts.
  - Methodology linkage: references `docs/interface-engineering/methodology.md`.
  - Pure hub skill containing zero client design tokens.

---

## 2. Test-Driven Development Plan

### Step 1 (Red):
Add test methods to `tests/test_interface_engineering_skills.py` asserting:
- Existence and size (< 5 KB) of `.agents/skills/interface-audit/SKILL.md`.
- `interface-audit` evaluates duplication, inconsistencies, accessibility, responsiveness, and missing abstractions.
- `interface-audit` enforces documenting current system first and keeping findings/proposed improvements strictly separated from observed facts.
- Links to `docs/interface-engineering/methodology.md` and contains zero client design tokens.

### Step 2 (Green):
Author `.agents/skills/interface-audit/SKILL.md`.

### Step 3 (Refactor & Evidence):
Run `python3 -m unittest discover tests` and record output in `artifacts/241/test-evidence.txt`.

---

## 3. Don't Touch Boundaries
- Do not remove `impeccable` or `design-director` (child #8).
- Do not store client project design assets in the hub.
- Do not edit `models.yml` or unrelated runner skills.
- Do not add `agent` label to issues.
- Never delete branches.
