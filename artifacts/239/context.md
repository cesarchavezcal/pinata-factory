# Context Scout: Issue #239 (Interface Composition & Component Evolution)

## Objective
Author the specialized hub skills `.agents/skills/interface-composition/SKILL.md` and `.agents/skills/component-evolution/SKILL.md`. These constitute the interface assembly and component decision layer of the 9-skill Interface Engineering framework (part of Epic #235).

## Core Decisions & Boundary Seams
1. **`interface-composition` Skill**:
   - Implements planned interfaces by composing existing components at the appropriate abstraction levels.
   - Anti-sprawl rule: A visual block is often a composition of existing primitives and does not automatically become an extracted or registered component.
   - Rejects mechanical over-atomization of every child element.
2. **`component-evolution` Skill**:
   - Evaluates genuine UI gaps using the **Reuse → Compose → Extend → Create** decision order.
   - Strict analysis before Extend or Create: search registry and codebase; inspect implementations, variants, usages, and dependencies; compare purpose and visual behavior.
   - Explicit justification requirement: explain why reuse, composition, or extension is insufficient before proposing new components.
   - Surface architectural uncertainty and alternatives rather than silently creating components.
3. **Milestone-Based Promotion Invariant**:
   - During implementation, agents may flag candidate components for future milestone promotion.
   - **Never auto-promote**: Component promotion remains decoupled and milestone-gated.
4. **Hub vs Project Partition**:
   - Skills live in `.agents/skills/` in the hub.
   - All component implementations, registries, tokens, and manifests remain in client repositories.
