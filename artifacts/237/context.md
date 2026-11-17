# Context Scout: Issue #237 (Interface Engineering Orchestrator & Interface Init)

## Objective
Author the top-level hub orchestrator `.agents/skills/interface-engineering/SKILL.md` and the initialization skill `.agents/skills/interface-init/SKILL.md`. These form the core entry point and project onboarding layer of the 9-skill Interface Engineering system (part of Epic #235).

## Core Decisions & Boundary Seams
1. **`interface-engineering` Orchestrator**:
   - Primary router for all frontend interface work.
   - Reads `interface-manifest.json` and project design assets.
   - Strictly enforces the **Token Efficiency Invariant**: loads *only* the specific specialized sub-skills needed for the task (never eagerly loading all 8 lifecycle sub-skills).
   - Coordinates planning, discovery, composition, evolution, validation, and governance.
   - Recommends setup or calls `interface-init` if project initialization is incomplete.
2. **`interface-init` Initialization Skill**:
   - Bootstraps new (greenfield) or existing (brownfield) projects incrementally.
   - **Greenfield**: Discovers intent, scaffolds foundations in project repo (`.factory/`, `.agents/`), configures manifest.
   - **Brownfield**: Discovers existing components and tokens without revisionist history (reconstructs facts first, separate from proposed improvements); does not overwrite existing assets.
   - **Incremental**: Never blocks development if some capabilities are missing; proposes next logical setup steps.
3. **Reference to Methodology**:
   - Explicitly links to and depends on `docs/interface-engineering/methodology.md`.
4. **Hub vs Project Partition**:
   - Both skills are generic and remain in the hub (`.agents/skills/`).
   - Zero project design tokens or client code stored in the hub.
