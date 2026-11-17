# Plan Specification: Issue #242 (Interface Engineering E2E Examples, Adaptation & Project Tests)

## Architecture Overview

Prove the complete `interface-engineering` system end-to-end without placing any client design tokens or project data into the hub repository.

```mermaid
flowchart TD
    User["User Trigger\n(/interface-init, /interface-plan, /interface-audit, or ordinary UI request)"] --> HubLayer["Hub Layer\n(.agents/skills/interface-*, docs/interface-engineering/)"]
    HubLayer --> EntryPoints["Entry Points & Rules\n(.cursor/rules/interface-engineering.mdc,\nSKILL.md docs)"]
    EntryPoints --> Adaptation["Adaptation Guide\n(docs/interface-engineering/adaptation.md)"]
    EntryPoints --> Examples["Canonical Examples\n(docs/interface-engineering/examples.md)"]
    HubLayer --> TestSuite["E2E Test Harness\n(tests/test_interface_engineering_e2e.py)"]
    TestSuite --> Greenfield["Test Case 1: Greenfield Project\n(New project init, manifest, zero hub data)"]
    TestSuite --> Brownfield["Test Case 2: Brownfield Project\n(pinata-website: discovery, fact vs improvement, verify-pinata -> NOT RUN)"]
```

---

## 1. File Artifact Deliverables

### A. Documentation & Examples (`docs/interface-engineering/examples.md`)
1. **New Project (Greenfield)**:
   - Initial invocation via `/interface-init` (or equivalent).
   - Generates `.factory/interface-manifest.json` and `.factory/design.md`.
   - Populates initial baseline tokens and empty/candidate component registry.
2. **Existing Project (Brownfield)**:
   - Initial invocation on established repository (e.g., `pinata-website`).
   - Discovery first: audits existing codebase (`src/components`, `styles`), catalogs facts.
   - Separate section for proposed improvements (fact vs improvement separation).
   - Creates `.factory/interface-manifest.json` pointing to existing design assets without overwriting them.
3. **Normal Feature Implementation**:
   - Everyday frontend request flowing through `interface-engineering`.
   - Evaluates Reuse -> Compose -> Extend -> Create.
   - Assembles composite without unnecessary component atomization.
   - Runs validation: checks `verify-<app>`, records `NOT RUN` if absent.

### B. Adaptation Guide (`docs/interface-engineering/adaptation.md`)
1. **Agent Environments**:
   - **T3 Code / Antigravity**: Native skill loading via `.agents/skills/interface-*`.
   - **Cursor**: `.cursor/rules/interface-engineering.mdc` binding `/interface-*` slash commands or prompt triggers.
   - **Claude Code**: Mapping skill instructions to Claude memory or `/custom-commands`.
   - **GitHub Copilot**: Workspace instructions and prompt conventions.
   - **CLI / Headless**: Equivalent invocations when slash commands are unavailable (`$orchestrate`, prompt prefixes, or script triggers).
2. **Frontend Stacks**:
   - **React / Next.js**: App Router, Tailwind/CSS Modules, component directories (`components/ui`).
   - **Vue / Nuxt**: Single File Components, Tailwind/UnoCSS.
   - **Svelte / SvelteKit**: Svelte runes/components.
   - **Mobile (SwiftUI / React Native & Expo)**: Native view hierarchy, design token bridging.

### C. User-Facing Entry Points
- Create `.cursor/rules/interface-engineering.mdc` providing:
  - `/interface-init`: Routes to `interface-init`
  - `/interface-plan`: Routes to `interface-planning`
  - `/interface-audit`: Routes to `interface-audit`
  - Ordinary UI requests: Routes to `interface-engineering`
- Document CLI and prompt equivalents across all skill files and adaptation docs.

### D. Automated Verification Suite (`tests/test_interface_engineering_e2e.py`)
- Test 1: Validate hub documentation files exist, are comprehensive, and contain zero client design tokens.
- Test 2: Greenfield workflow simulation — verifies `.factory/interface-manifest.json` and project assets are created in a project worktree without polluting the hub.
- Test 3: Brownfield workflow execution on `pinata-website` — verifies discovery of existing components, creates `.factory/interface-manifest.json` in `pinata-website`, handles `verify-pinata` check (verifying `NOT RUN: no verify-pinata skill in target repo` when absent), and keeps hub 100% free of client design data.
- Test 4: Entry points and adaptation mappings validation.

---

## 2. Test-Driven Development Plan

1. **Red**: Author tests in `tests/test_interface_engineering_e2e.py` testing documentation existence, entry points, greenfield workflow, and `pinata-website` brownfield workflow. Assert failures before creating docs/rules.
2. **Green**:
   - Create `docs/interface-engineering/examples.md`.
   - Create `docs/interface-engineering/adaptation.md`.
   - Create `.cursor/rules/interface-engineering.mdc`.
   - Implement test suite logic ensuring green pass.
3. **Refactor & Evidence**:
   - Run full unit and e2e test suite: `python3 -m unittest discover tests`.
   - Persist test execution log to `artifacts/242/test-evidence.txt`.

---

## 3. Don't Touch Boundaries
- Do not remove `impeccable` or `design-director` (child #8).
- Do not put project design data (registry, tokens, `design.md`, manifest) in the hub.
- Do not change `models.yml` or other runner skills beyond what this issue needs.
- Do not add `agent` label. Do not start T3.
- Do not comment on other issues or PRs.
- Never delete branches.
