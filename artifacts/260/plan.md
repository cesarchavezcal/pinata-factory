# Plan Specification: Issue #260 (Programmatic Issue Generator & Runner Stage Guards)

## Architecture Overview

To prevent Gemini models from skipping procedural gates or generating malformed issue formats, we introduce mechanical code guardrails into the Subzero Factory Hub.

```mermaid
flowchart TD
    subgraph IssueCreation [Programmatic Issue Generation]
        Agent["Agent / Runner"] --> RunCLI["python3 scripts/create_issue.py ..."]
        RunCLI --> ValidateRequired{"Are all 5 sections\npresent & non-empty?\n(Summary, Why, Plan, Done when, Don't touch)"}
        ValidateRequired -->|No| Reject["Exit 1: Show missing sections"]
        ValidateRequired -->|Yes| FormatCanon["Format identical to #219\n(Auto-add Date & America/Mexico_City signature)"]
        FormatCanon --> ExecGH["Execute: gh issue create"]
        ExecGH --> Anchor["Return Issue #<N> Anchor"]
    end

    subgraph RunnerGates [Mechanical Stage Boundary Guards]
        Anchor --> Brief["$brief <N>"]
        Brief --> Plan["$plan <N>"]
        Plan --> CheckEdits{"Stage == PLAN\nAny application files modified?"}
        CheckEdits -->|Yes| HaltPlan["FAIL: Rule 0 Code Modification Violation"]
        CheckEdits -->|No| Work["$work <N> (Permits TDD & code construction)"]
        Work --> Review["$review <N>"]
        Review --> Ship["$ship <N>"]
    end
```

---

## 1. Tracer-Bullet Tickets

### Ticket 260.1: Programmatic Issue Generator CLI (`scripts/create_issue.py`)
- **Scope**:
  - Implement `scripts/create_issue.py` with arguments:
    - `--title`: Short summary (e.g., `feat: ...`)
    - `--summary`: Opening narrative paragraph
    - `--why`: Context, findings, problems in main, related issues
    - `--plan`: Numbered implementation steps
    - `--done-when`: Checkbox criteria (or multiline string converted to `[ ]`)
    - `--dont-touch`: Boundaries, non-goals, security invariants
    - `--open-questions`: Unresolved points (defaults to `None`)
    - `--labels`: Comma-separated labels (defaults to `enhancement,normal`)
    - `--dry-run`: Output formatted body to stdout without running `gh`
  - Automatically appends: `Requested by César, <Date>, America/Mexico_City.`
  - Validates that all required fields are non-empty; exits with code 1 otherwise.
- **Dependencies**: None.

### Ticket 260.2: Mechanical Stage Boundary Guards in Runner
- **Scope**:
  - Update `scripts/factory_runner.py` to enforce that when stage is `plan`, any attempt to commit or touch non-artifact files aborts execution with an explicit stage-boundary error.
  - Codify this invariant across `.agents/skills/plan/SKILL.md` and `.agents/skills/planner/SKILL.md`.
- **Dependencies**: Ticket 260.1.

### Ticket 260.3: Automated Test Suite (`tests/test_create_issue.py`)
- **Scope**:
  - Create unit tests covering:
    - Missing required argument validation (exits code 1).
    - Correct formatting of multiline fields into standard markdown.
    - Exact section header matching (`## Why`, `## Plan`, `## Done when`, `## Don't touch`, `## Open question`).
    - Mocked `gh issue create` subprocess execution.
- **Dependencies**: Ticket 260.1.

---

## 2. File Diff Plan

| Path | Change Type | Purpose |
| :--- | :--- | :--- |
| `scripts/create_issue.py` | Create | Deterministic issue generator CLI matching #219 |
| `.agents/skills/orchestrate/SKILL.md` | Modify | Document programmatic issue creation via `create_issue.py` |
| `.agents/skills/plan/SKILL.md` | Modify | Emphasize mechanical read-only stage guard |
| `tests/test_create_issue.py` | Create | Unit tests validating issue generation logic |

---

## 3. Test Plan & Acceptance Criteria

- `python3 -m unittest tests/test_create_issue.py` passes 100%.
- Running `python3 scripts/create_issue.py --dry-run` with valid inputs outputs markdown identical in structure to #219.
- Full factory test suite passes cleanly via `python3 -m unittest discover tests`.
- Zero code modifications occur during `$plan`.
