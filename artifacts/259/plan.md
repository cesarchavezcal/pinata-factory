# Plan Specification: Issue #259 (Issue-Anchor Hard Gate on $orchestrate Intake)

## Architecture Overview

This specification establishes an immutable gate at the very entrance of the Subzero Agent Factory pipeline. It eliminates "floating" executions where agents begin planning or coding without a tracking issue.

```mermaid
flowchart TD
    Prompt["$orchestrate <input>"] --> Parse{"Is <input> a valid\nIssue ID (#<N> or <N>)?"}
    
    Parse -->|Yes| Brief["$brief <N>"]
    
    Parse -->|No: Freeform Text / Idea| Halt["HALT: Rule 0 Hard Gate"]
    Halt --> Draft["Draft Issue Title, Body & Labels"]
    Draft --> Create["Execute: gh issue create"]
    Create --> Capture["Capture Output Issue ID (#<N>)"]
    Capture --> Brief
    
    Brief --> Plan["$planner <N>"]
    Plan --> Work["$work <N>"]
    Work --> Review["$review <N>"]
    Review --> Ship["$ship <N>"]
```

---

## 1. Tracer-Bullet Tickets

### Ticket 259.1: Codify Rule 0 (Issue-Anchor Hard Gate) in `orchestrate/SKILL.md`
- **Scope**:
  - Add **`Rule 0: Issue-Anchor Hard Gate`** as the premier invariant in `.agents/skills/orchestrate/SKILL.md`.
  - Document the required protocol:
    1. Parse argument for `#<N>` or numeric ID.
    2. If numeric ID is present: proceed directly to `$brief <N>`.
    3. If freeform text is provided: invoke `gh issue create` first, report the created issue URL, and bind the execution to the new issue ID.
    4. Forbid executing any downstream runner (`$brief`, `$planner`, `$work`) with floating or synthetic IDs.
- **Dependencies**: None.

### Ticket 259.2: Codify Enforcement in `$brief` and Pipeline Runners
- **Scope**:
  - Update `.agents/skills/brief/SKILL.md` and `.agents/skills/planner/SKILL.md` to mandate that an issue link and issue ID must exist before normalizing task cards.
  - Reject placeholder names or synthetic non-existent issue numbers.
- **Dependencies**: Ticket 259.1.

### Ticket 259.3: Add Automated Gate Tests
- **Scope**:
  - Create `tests/test_orchestrate_gate.py` to verify:
    - Valid issue numbers pass the gate.
    - Freeform text triggers the issue creation handler.
    - Absence of issue ID raises an explicit, actionable error.
- **Dependencies**: Ticket 259.2.

---

## 2. File Diff Plan

| Path | Change Type | Purpose |
| :--- | :--- | :--- |
| `.agents/skills/orchestrate/SKILL.md` | Modify | Add Rule 0: Issue-Anchor Hard Gate |
| `.agents/skills/brief/SKILL.md` | Modify | Mandate real issue ID in intake |
| `tests/test_orchestrate_gate.py` | Create | Unit tests validating intake gate behavior |

---

## 3. Test Plan & Acceptance Criteria

- `tests/test_orchestrate_gate.py` passes 100%.
- Full factory test suite passes cleanly via `python3 -m unittest discover tests`.
- Pipeline documentation clearly presents Rule 0 to all agent runners.
