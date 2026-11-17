# Interface Engineering: End-to-End Walkthrough Examples

This document demonstrates the canonical end-to-end execution of the `interface-engineering` skill system across three representative scenarios:
1. **New Project (Greenfield)**: Initializing design infrastructure from scratch.
2. **Existing Project (Brownfield)**: Onboarding an established application (`pinata-website`) without losing or rewriting existing design assets.
3. **Normal Feature Implementation**: Everyday product feature development adhering to the `Reuse -> Compose -> Extend -> Create` precedence and validation gates.

---

## Example 1: New Project (Greenfield Initialization)

### Scenario
An engineer kicks off a brand-new Next.js application (`shop-nexus`). The codebase has no existing design system documentation, component registry, or manifest.

### 1. Invocation
The user triggers initialization via the user-facing entry point:
```bash
/interface-init
```
*(Equivalent without slash command: `$orchestrate interface-init` or prompt `"Initialize interface engineering for this project"`)*

### 2. Orchestration & Skill Selection
`interface-engineering` identifies this as an uninitialized repository and dispatches `interface-init`:
1. Inspects root and detects modern React / Next.js setup.
2. Scans for existing design assets: confirms zero existing manifests or component registries.
3. Creates target project metadata in the project's own `.factory/` directory:
   - Target project path: `.factory/interface-manifest.json`
   - Target design documentation: `.factory/design.md`
   - Target component registry: `.factory/components.json`

### 3. Generated Project Manifest (`.factory/interface-manifest.json`)
```json
{
  "$schema": "https://subzero.factory/schemas/interface-manifest.json",
  "version": "1.0.0",
  "methodology_version": "1.0.0",
  "status": "initialized",
  "project": "shop-nexus",
  "paths": {
    "design_system_doc": ".factory/design.md",
    "component_registry": ".factory/components.json",
    "tokens": "src/styles/tokens.css"
  },
  "governance": {
    "human_approval_required": true,
    "high_risk_foundations": true,
    "promotion_threshold": 3
  },
  "validation": {
    "verify_skill": "verify-shop-nexus",
    "ci_check_name": "ui-verify",
    "supported_viewports": ["mobile", "tablet", "desktop"]
  }
}
```

### 4. Non-Destructive Invariant
- All files are created exclusively inside `shop-nexus/.factory/`.
- **Zero client tokens or files are written to the Global Factory Hub.**

---

## Example 2: Existing Project (Brownfield Onboarding: `pinata-website`)

### Scenario
Onboarding an active, existing production project: `pinata-website` (Next.js, Tailwind CSS, Radix / shadcn primitives in `src/components/ui/`).

### 1. Invocation
```bash
/interface-init
```

### 2. Discovery First Protocol (Fact vs. Improvement Separation)
`interface-init` loads `component-discovery` and executes discovery *before* suggesting any changes:

#### Phase A: Document Current System (Factual Inventory)
The agent scans `src/components/`, `src/styles/`, and `DESIGN.md` in `pinata-website`:
- **Existing Primitives**: Discovers `Button`, `Dialog`, `Input`, `Card` under `src/components/ui/`.
- **Existing Tokens**: Documents existing color palette and typography in `DESIGN.md` without editing or replacing it.
- **Existing Styles**: Identifies Tailwind configuration in `tailwind.config.ts`.

#### Phase B: Propose Improvements Separately
Rather than rewriting existing components, the agent logs factual discovery into `.factory/components.json` and outputs proposed improvements in a distinct, isolated section:
- *Proposed Enhancement*: Consider promoting recurring multi-card pricing grid into a candidate composite once used across 3+ pages.
- *Fact vs Improvement Invariant*: Never represent new suggestions as part of the existing design system.

### 3. Resulting Manifest (`pinata-website/.factory/interface-manifest.json`)
```json
{
  "$schema": "https://subzero.factory/schemas/interface-manifest.json",
  "version": "1.0.0",
  "status": "initialized",
  "project": "pinata-website",
  "paths": {
    "design_system_doc": "DESIGN.md",
    "component_registry": "components.json",
    "tokens": "src/app/globals.css"
  },
  "governance": {
    "human_approval_required": true,
    "high_risk_foundations": true,
    "promotion_threshold": 3
  },
  "validation": {
    "verify_skill": "verify-pinata",
    "ci_check_name": "build",
    "supported_viewports": ["mobile", "desktop"]
  }
}
```

### 4. Validation Handling
When `verify-pinata` is present, it is executed. When absent, the system explicitly records:
`NOT RUN: no verify-pinata skill in target repo`
and halts verification gracefully without claiming tests passed.

---

## Example 3: Normal Feature Implementation

### Scenario
The product team requests a new feature: *"Add a Search and Category Filter Toolbar to the Catalog screen"*.

### 1. Invocation & Routing
The user submits the standard request:
```
Add search and category filter toolbar to the catalog view
```
Because the project is already initialized, the request automatically routes through `interface-engineering`. The user does not invoke specialized skills manually.

### 2. Execution Flow

```mermaid
flowchart TD
    UserReq["User: Add Search Toolbar"] --> IE["interface-engineering"]
    IE --> Plan["interface-planning"]
    Plan --> Disc["component-discovery\n(Search registry & codebase)"]
    Disc --> Decision{"Precedence Order\nReuse -> Compose -> Extend -> Create"}
    Decision -->|"Reuse Found"| R1["Reuse: SearchField & DropdownMenu"]
    Decision -->|"Composition Required"| C1["interface-composition\n(Assemble CatalogToolbar composite)"]
    C1 --> Evol["component-evolution\n(Record CatalogToolbar as local candidate)"]
    Evol --> Val["interface-validation\n(Component & Interface Checks)"]
    Val --> Review["$review\n(verify-<app> execution or NOT RUN)"]
```

#### Step 1: Planning (`interface-planning`)
- Translates user intent into an interface plan.
- Identifies needed controls: text input for keyword search, dropdown menu for categories, and layout bar.
- Refers to Atomic Design conceptual reference: composed organism from existing atoms.

#### Step 2: Discovery & Precedence (`component-discovery` & `component-evolution`)
- Checks registry (`.factory/components.json`) and codebase (`src/components/`):
  1. **Reuse**: `Input` with search icon (`SearchField`) already exists in `src/components/ui/input.tsx`.
  2. **Reuse**: `DropdownMenu` exists in `src/components/ui/dropdown-menu.tsx`.
  3. **Compose**: Assembles `CatalogToolbar` combining `SearchField` and `DropdownMenu`.
  4. **Do Not Create Trivial Primitives**: Avoids creating a brand new button or input primitive.
  5. **Anti-Over-Atomization**: Does not extract one-off layout flex wrappers into separate global components.

#### Step 3: Screen Assembly (`interface-composition`)
- Writes clean composite component in the feature directory (`src/features/catalog/CatalogToolbar.tsx`).
- Marks component status in local notes as `local` (not auto-promoted to global registry until milestone threshold >= 3).

#### Step 4: Verification & Validation (`interface-validation`)
- Runs component-level checks (keyboard navigation, focus visible, placeholder contrast).
- Runs interface-level checks (responsive wrapping on mobile viewports).
- Checks target repo for `verify-<app>`:
  - If `verify-<app>` exists: runs verification suite.
  - If `verify-<app>` is absent: logs `NOT RUN: no verify-<app> skill in target repo`.

---

## 4. Summary of Invariants
- **Hub Isolation**: All manifests, registries, and design notes remain in the target project repo (`.factory/`). Hub remains 100% clean.
- **Entry Points**: Transparent transition between `/interface-*` bootstrapping and automated routing during standard feature work.
