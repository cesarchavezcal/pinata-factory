# Plan Specification: Issue #240 (Interface Validation & Design System Governance)

## Architecture Overview

Deliver two specialized hub skills under `.agents/skills/`:
- **`interface-validation`**: Multi-tier validation covering component-level behavior/a11y and interface-level layout/flows, delegating to project `verify-<app>` or logging `NOT RUN`.
- **`design-system-governance`**: Governs proposals for canonical registry, foundation, and token changes, enforcing human review and high-risk classification.

```mermaid
flowchart TD
    Build["Implemented / Composed Interface"] --> Val["interface-validation"]
    Val --> CompCheck["Component-Level Checks\n(States, A11y, Props)"]
    Val --> ViewCheck["Interface-Level Checks\n(Layout, Flows, Hierarchy)"]
    Val --> AppVerify{"verify-<app>\nPresent in Project?"}
    AppVerify -- Yes --> ExecVerify["Execute verify-<app>\nRecord Real Output"]
    AppVerify -- No --> NotRun["Log NOT RUN with reason\n(Never falsify checks)"]
    
    Change["Canonical / Registry / Foundation Change"] --> Gov["design-system-governance"]
    Gov --> Proposal["Branch/PR Proposal Workflow\n& Regression Verification"]
    Gov --> HighRisk["Classify as HIGH-RISK"]
    Gov --> Gate["Human Sign-Off Gate\n(Ship never auto-merges)"]
```

---

## 1. Skill Specifications

### Skill 1: `.agents/skills/interface-validation/SKILL.md`
- **Name**: `interface-validation`
- **Purpose**: Validate components and composed interfaces for visual quality, functionality, responsiveness, accessibility, and regressions.
- **Key Invariants**:
  - Defines two explicit validation levels:
    1. **Component-level**: behavior & interaction states, keyboard accessibility, variant & property coverage, responsive bounds, visual constraints.
    2. **Interface-level**: visual hierarchy & consistency, end-to-end flows, responsive layouts, composed accessibility, integration & regression.
  - Verification execution rule:
    - If a project `verify-<app>` skill exists, execute it and record runtime proof.
    - If absent, explicitly record `NOT RUN: no verify-<app> skill in target repo`.
    - Never claim a check passed without actual execution.
  - Links to `docs/interface-engineering/methodology.md`.

### Skill 2: `.agents/skills/design-system-governance/SKILL.md`
- **Name**: `design-system-governance`
- **Purpose**: Prepare and validate proposals for canonical registry, token, or foundation changes, enforcing human sign-off.
- **Key Invariants**:
  - Registry is product-specific, lives in project repo (e.g. `.factory/interface-manifest.json`).
  - Documented proposal and regression workflow for structural and behavioral changes (isolated in dedicated branches/PRs).
  - Canonical registry and foundation changes (colors, typography, spacing, core principles) strictly **require human approval**. AI proposes, never silently replaces.
  - Canonical / foundation changes are always **high-risk**. `Ship` never auto-merges them (`WAIT FOR CÉSAR`).
  - Links to `docs/interface-engineering/methodology.md`.

---

## 2. Test-Driven Development Plan

### Step 1 (Red):
Add test methods to `tests/test_interface_engineering_skills.py` asserting:
- Existence and size (< 5 KB) of `.agents/skills/interface-validation/SKILL.md` and `.agents/skills/design-system-governance/SKILL.md`.
- `interface-validation` covers component-level and interface-level validation tiers, delegates to `verify-<app>`, and records `NOT RUN` when absent.
- `design-system-governance` requires human approval for canonical/foundation changes, marks them high-risk (never auto-merged), and specifies structural/behavioral proposal and regression workflows.
- Both skills link to `docs/interface-engineering/methodology.md` and contain zero client design tokens.

### Step 2 (Green):
Author `.agents/skills/interface-validation/SKILL.md` and `.agents/skills/design-system-governance/SKILL.md`.

### Step 3 (Refactor & Evidence):
Run `python3 -m unittest discover tests` and record output in `artifacts/240/test-evidence.txt`.

---

## 3. Don't Touch Boundaries
- Do not remove `impeccable` or `design-director`.
- Do not store client project design assets in the hub.
- Do not edit `models.yml` or unrelated runner skills.
- Do not add `agent` label to issues.
- Never delete branches.
