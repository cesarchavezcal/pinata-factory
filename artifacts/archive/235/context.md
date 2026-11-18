# Context Scout: Issue #235 (Interface Engineering Skill System)

## Objective
Architect a modular, tool-independent **interface-engineering** skill system for the Subzero hub that guides agents to plan, compose, validate, and evolve frontend interfaces from a product-specific design system and component registry. It establishes a disciplined **Reuse → Compose → Extend → Create** workflow, replacing the monolithic page-first and component-sprawl patterns of `impeccable` and `design-director`.

## Core Decisions & Boundary Seams
1. **Nine Modular Skills in Hub**:
   - Orchestrator: `interface-engineering` (lazy-loads only the skills required for a specific task).
   - Lifecycle sub-skills: `interface-init`, `interface-planning`, `component-discovery`, `interface-composition`, `component-evolution`, `design-system-governance`, `interface-validation`, `interface-audit`.
   - Generic code lives in `.agents/skills/<name>/` in the hub.
2. **Layering & Repository Seams**:
   - **Global Hub**: Skill definitions, orchestrator routing, methodology documentation, and test suites.
   - **Project Repository**: All project-specific design assets (tokens, component registry, `design.md`, manifest) stay in target projects (`.factory/`, `.agents/`), never in the hub.
3. **Execution & Validation Seams**:
   - `interface-validation` delegates directly to project `verify-<app>` when present; if missing, records `NOT RUN` with reason.
   - Entry points: `/interface-init`, `/interface-plan`, `/interface-audit` (or CLI/prompt equivalents).
4. **Governance & Risk Boundary**:
   - Canonical design-system and registry modifications require human sign-off and are classified as `high-risk` (never auto-merged by `$ship`).
5. **Migration Invariant**:
   - `impeccable` and `design-director` remain fully intact until children 1–7 are finished and all hub references are repointed in child #243.
