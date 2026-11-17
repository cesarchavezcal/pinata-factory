# Plan Specification: Issue #237 (Interface Engineering Orchestrator & Interface Init)

## Architecture Overview

Deliver the first two skills of the 9-skill Interface Engineering framework under `.agents/skills/`:
- **`interface-engineering`**: The central coordinator and selective loader.
- **`interface-init`**: The greenfield and brownfield bootstrapping skill.

```mermaid
flowchart TD
    UserReq["User Request\n(UI / Frontend Feature)"] --> IE["interface-engineering\n(Orchestrator)"]
    IE --> ManifestCheck{"interface-manifest.json\nPresent?"}
    ManifestCheck -- No / Incomplete --> Init["interface-init\n(New or Existing Project)"]
    ManifestCheck -- Yes --> Router{"Task Type?"}
    Router -- "Planning" --> Plan["interface-planning"]
    Router -- "Component Search" --> Disc["component-discovery"]
    Router -- "Building / Assembly" --> Comp["interface-composition"]
    Router -- "Refactoring / Promoting" --> Evol["component-evolution"]
    Router -- "Foundation Changes" --> Gov["design-system-governance"]
    Router -- "Fidelity & Testing" --> Val["interface-validation"]
    Router -- "System Analysis" --> Audit["interface-audit"]
```

---

## 1. Skill Specifications

### Skill 1: `.agents/skills/interface-engineering/SKILL.md`
- **Name**: `interface-engineering`
- **Purpose**: Normal entry point for frontend interface work. Coordinates the lifecycle without eager-loading all sub-skills.
- **Token Efficiency Invariant**: Maps incoming tasks to the minimal subset of skills required.
- **Initialization Gate**: Inspects `.factory/interface-manifest.json`. If missing or partially configured, invokes `interface-init` or prompts next steps.
- **Methodology Dependency**: Explicitly references `docs/interface-engineering/methodology.md`.

### Skill 2: `.agents/skills/interface-init/SKILL.md`
- **Name**: `interface-init`
- **Purpose**: Bootstrap new or existing projects incrementally.
- **Greenfield Workflow**:
  - Understand product requirements and constraints.
  - Establish initial foundations in `.factory/design.md`.
  - Scaffold initial `.factory/interface-manifest.json`.
- **Brownfield Workflow**:
  - Reconstruct current foundations from codebase.
  - **Fact vs. Improvement Separation**: Document existing state as factual baseline before proposing improvements.
  - Preserve existing decisions; never overwrite without approval.
- **Incremental Workflow**:
  - Propose next useful setup steps without blocking ongoing feature development.

---

## 2. Test-Driven Development Plan

### Step 1 (Red):
Author `tests/test_interface_engineering_skills.py` validating:
- Existence of `.agents/skills/interface-engineering/SKILL.md` and `.agents/skills/interface-init/SKILL.md`.
- File size (< 5 KB per skill).
- Selective loading / token rule assertion in orchestrator.
- Support for new and existing projects, and incremental non-destructive behavior in `interface-init`.
- Distinct separation of factual discovery from improvement proposals.
- Reference to `docs/interface-engineering/methodology.md`.
- Zero client/project-specific design tokens in either skill file.

### Step 2 (Green):
Author `.agents/skills/interface-engineering/SKILL.md` and `.agents/skills/interface-init/SKILL.md`.

### Step 3 (Refactor & Evidence):
Execute `python3 -m unittest discover tests` and record output in `artifacts/237/test-evidence.txt`.

---

## 3. Don't Touch Boundaries
- Do not remove `impeccable` or `design-director`.
- Do not store client project design assets in the hub.
- Do not edit `models.yml` or unrelated runner skills.
- Do not add `agent` label to issues.
- Never delete branches.
