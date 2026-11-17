# Context Scout: Issue #242

## Objective
Prove the `interface-engineering` system end-to-end, authoring comprehensive hub documentation and examples for a new project, an existing project, and a normal feature implementation, providing the user-facing entry points `/interface-init`, `/interface-plan`, and `/interface-audit`, documenting adaptation across agent environments and frontend stacks, and executing automated workflow validation tests against both a new project and `pinata-website` (recording `NOT RUN` when `verify-pinata` is absent) with zero client project design data added to the hub.

## Current Repository State
- All 9 interface engineering skills exist under `.agents/skills/`:
  - `interface-engineering` (orchestrator)
  - `interface-init`
  - `component-discovery`
  - `interface-planning`
  - `interface-composition`
  - `component-evolution`
  - `design-system-governance`
  - `interface-validation`
  - `interface-audit`
- Methodology doc exists at `docs/interface-engineering/methodology.md`.
- Target project `pinata-website` exists at `/Users/cesaradalbertochavezcalderon/Personal/pinata-website` with `.factory/` and `.agents/` present, but no `verify-pinata` skill.
- Unit tests in `tests/test_interface_engineering_skills.py` currently validate skill contracts (11 tests).

## Target Changes
1. Author `docs/interface-engineering/examples.md`:
   - Walkthrough for a new project (greenfield initialization and manifest).
   - Walkthrough for an existing project (brownfield discovery, fact vs improvement separation, manifest).
   - Walkthrough for a normal feature implementation (Reuse -> Compose -> Extend -> Create, component evolution, verification).
2. Author `docs/interface-engineering/adaptation.md`:
   - Adaptation to different agent environments (T3 Code, Cursor, Claude Code, GitHub Copilot, CLI/headless).
   - Explains slash command equivalents (`/interface-init`, `/interface-plan`, `/interface-audit`) when slash commands are unsupported (prompt prefixes, CLI invocation, system prompt directives).
   - Adaptation across frontend stacks (React/Next.js, Vue/Nuxt, SvelteKit, SwiftUI, React Native/Expo, static HTML/Tailwind).
3. Provide user-facing entry points:
   - Provide `.cursor/rules/interface-engineering.mdc` binding `/interface-init`, `/interface-plan`, and `/interface-audit`, routing ordinary frontend work to `interface-engineering`.
   - Update `interface-engineering` and sub-skills to clearly expose these entry points.
4. Add automated end-to-end workflow test suite in `tests/test_interface_engineering_e2e.py`:
   - Tests workflow execution on a fresh/new project directory.
   - Tests workflow execution on `pinata-website`, validating discovery, manifest generation, and `NOT RUN` when `verify-pinata` is absent.
   - Asserts zero project design data leaked into the hub.
5. Update `CHANGELOG.md` under `[Unreleased] -> Added`.
