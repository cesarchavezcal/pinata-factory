# Plan Specification: Issue #238 (Component Discovery & Interface Planning)

## Architecture Overview

Deliver two specialized hub skills under `.agents/skills/`:
- **`component-discovery`**: Searches registry and codebase for reusable components, records candidates without auto-promotion, and prevents mechanical over-atomization.
- **`interface-planning`**: Deconstructs requirements into concrete UI blocks and composition plans without forcing Atomic Design labels or modifying code.

```mermaid
flowchart TD
    UserReq["User Feature / UI Request"] --> IE["interface-engineering\n(Orchestrator)"]
    IE --> IP["interface-planning"]
    IP -->|"Interface Plan\n(Blocks & States)"| CD["component-discovery"]
    CD -->|"Search Registry & Codebase"| Candidates["Candidate / Existing Components\n(Reuse -> Compose -> Extend -> Create)"]
    Candidates --> Composition["interface-composition\n(Next Step)"]
```

---

## 1. Skill Specifications

### Skill 1: `.agents/skills/component-discovery/SKILL.md`
- **Name**: `component-discovery`
- **Purpose**: Inspect the target project's component registry and codebase to locate existing components.
- **Key Invariants**:
  - Searches both the formal registry (`.factory/components.json` or `.factory/registry/`) and the raw codebase (`src/`, `components/`).
  - Identifies reusable components even if not formally registered.
  - Keeps promotion separate from discovery: records candidate components for future milestone promotion; never auto-promotes during discovery.
  - Anti-sprawl: does not mechanically extract or atomize every visual div or child element.
  - Applies **Reuse → Compose → Extend → Create** precedence.
  - Methodology linkage: references `docs/interface-engineering/methodology.md`.

### Skill 2: `.agents/skills/interface-planning/SKILL.md`
- **Name**: `interface-planning`
- **Purpose**: Translate user intent, customer journeys, and functional requirements into an actionable interface plan.
- **Key Invariants**:
  - Produces an actionable interface plan covering required blocks, layout, user interaction behaviors, and component needs.
  - Considers edge cases, loading states, empty states, and error boundaries.
  - Chooses composition levels without forcing rigid Atomic Design categories.
  - Boundary: owns the plan only; strictly forbidden from implementing code or approving canonical registry changes.
  - Methodology linkage: references `docs/interface-engineering/methodology.md`.

---

## 2. Test-Driven Development Plan

### Step 1 (Red):
Add test cases in `tests/test_interface_engineering_skills.py` asserting:
- Existence and size (< 5 KB) of `.agents/skills/component-discovery/SKILL.md` and `.agents/skills/interface-planning/SKILL.md`.
- `component-discovery` searches registry and codebase, enforces milestone separation (no auto-promotion), and rejects over-atomization.
- `interface-planning` generates actionable plans from intent/requirements without implementing components or approving registry changes, and uses Atomic Design as flexible reference.
- Both skills adhere to Reuse → Compose → Extend → Create and methodology references.

### Step 2 (Green):
Author `.agents/skills/component-discovery/SKILL.md` and `.agents/skills/interface-planning/SKILL.md`.

### Step 3 (Refactor & Evidence):
Run `python3 -m unittest discover tests` and record output in `artifacts/238/test-evidence.txt`.

---

## 3. Don't Touch Boundaries
- Do not remove `impeccable` or `design-director`.
- Do not store client project design assets in the hub.
- Do not edit `models.yml` or unrelated runner skills.
- Do not add `agent` label to issues.
- Never delete branches.
