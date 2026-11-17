# Context Scout: Issue #238 (Component Discovery & Interface Planning)

## Objective
Author the specialized hub skills `.agents/skills/component-discovery/SKILL.md` and `.agents/skills/interface-planning/SKILL.md`. These constitute the planning and component inventory layer of the 9-skill Interface Engineering system (part of Epic #235).

## Core Decisions & Boundary Seams
1. **`component-discovery` Skill**:
   - Inspects both project component registry (`.factory/components.json` or `.factory/registry/`) and raw project codebase (`src/`, `components/`, etc.).
   - Discovers reusable elements, even if not yet formally extracted or registered.
   - Enforces **Milestone-Based Promotion Separation**: candidate components are recorded for later promotion; they are *never* auto-promoted during discovery.
   - Anti-sprawl: does not mechanically extract or atomize every visual div or child element.
2. **`interface-planning` Skill**:
   - Translates user intent, product requirements, and user journeys into an actionable interface plan.
   - Identifies required screen sections, interactive blocks, layout structures, and states (loading, empty, error).
   - Chooses appropriate composition levels without forcing rigid Atomic Design taxonomy buckets.
   - Boundary: owns the interface plan only; strictly forbidden from independently implementing components or approving registry changes.
3. **Contracts & Methodology Alignment**:
   - Follows **Reuse → Compose → Extend → Create** precedence.
   - Explicitly links to `docs/interface-engineering/methodology.md`.
   - Token efficiency: skills load only on demand via the orchestrator.
4. **Hub vs Project Partition**:
   - Both skills are generic and live in the hub (`.agents/skills/`).
   - Zero project design tokens, registry items, or application code stored in the hub.
