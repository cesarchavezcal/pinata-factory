# Context Scout: Issue #236 (Interface Methodology Document)

## Objective
Author the shared methodology documentation in the Subzero hub defining the vocabulary, contracts, schemas, and decision rules that govern the nine `interface-engineering` skills. It acts as the core specification layer consumed by future runner sub-skills without hardcoding any product-specific design assets in the hub.

## Core Decisions & Boundary Seams
1. **Location & Linkage**:
   - Primary document: `docs/interface-engineering/methodology.md`.
   - Referenced directly by `.agents/skills/interface-engineering/` and its sub-skills.
2. **Contracts & Decision Framework**:
   - Decision order: **Reuse → Compose → Extend → Create**. Explicit criteria on when *not* to build a new component.
   - Hierarchy model: Composition (structural containment) vs Specialization (variant/sub-typing). BEM rejected as a structural model.
   - Taxonomy: Atomic Design (atoms, molecules, organisms, templates, pages) utilized as a flexible reference guide, never a rigid dogma.
3. **Seams Between Discovery, Promotion & Governance**:
   - Discovery vs Improvement: Document as-is state before recommending changes.
   - Milestone-based promotion: Unregistered codebase components may be reused prior to canonical promotion.
   - High-Risk Governance: Registry, token, and foundation alterations require human authorization and trigger high-risk merge gating.
4. **Project vs Hub Partition**:
   - Hub holds generic logic and methodology.
   - Project repos hold token dictionaries, component registries, `design.md`, and manifest under `.factory/` and `.agents/` (never in the hub).
