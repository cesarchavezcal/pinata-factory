---
trigger: always_on
description: Interface Engineering entry points (/interface-init, /interface-plan, /interface-audit) and lifecycle orchestration rules.
---

# Interface Engineering Rules & Entry Points

This repository uses the `interface-engineering` skill system for all frontend interface work.

## User-Facing Entry Points

When the user enters one of these entry points, invoke the corresponding specialized skill:

| Entry Point | Skill | Trigger Description |
| :--- | :--- | :--- |
| **`/interface-init`** | `interface-init` | Initialize or onboard a project (greenfield or brownfield). Generates or updates `.factory/interface-manifest.json` without overwriting existing assets. Documents current system facts before proposing improvements. |
| **`/interface-plan`** | `interface-planning` | Translate user requirements into an actionable interface plan without writing implementation code. Enforces `Reuse -> Compose -> Extend -> Create`. |
| **`/interface-audit`** | `interface-audit` | Audit an interface across 5 dimensions: duplication, inconsistencies, accessibility, responsiveness, and missing abstractions. Documents current facts first, then outputs proposed improvements separately. |

## Ordinary Frontend Requests

Once a project has an initialized `.factory/interface-manifest.json`:
- Ordinary frontend requests automatically route to **`interface-engineering`**.
- The user does **not** need to manually invoke specialized skills.
- The `interface-engineering` orchestrator dynamically loads only the sub-skills needed for the task (token-efficient routing).

## Architectural Invariants
1. **Decision Precedence**: Strictly enforce `Reuse -> Compose -> Extend -> Create`. Check registry and codebase before authoring new primitives.
2. **Anti-Over-Atomization**: Do not turn every one-off layout wrapper or visual block into an extracted component.
3. **Hub Isolation**: All project design tokens, manifests, component registries, and documentation (`design.md`) must reside in the target project repository under `.factory/` or `.agents/`. Zero client design data may be committed to the factory hub.
4. **Verification Gate**: Reuse `verify-<app>` when present in the target repository. If absent, record `NOT RUN: no verify-<app> skill in target repo`.
