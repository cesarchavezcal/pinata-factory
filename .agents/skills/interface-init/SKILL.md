---
name: interface-init
description: Bootstraps interface engineering for a new or existing project incrementally, recording state in interface-manifest.json without overwriting existing assets.
---

# Interface Initialization (`interface-init`)

Bootstraps a project's interface engineering foundations, component registry, and verification harness. Supports greenfield and brownfield repositories with non-destructive, incremental initialization.

Follows the contracts in [`docs/interface-engineering/methodology.md`](../../../docs/interface-engineering/methodology.md).

---

## 1. Operating Protocol

### A. New Project (Greenfield)
1. **Understand Product & Requirements**: Analyze product purpose, target users, primary journeys, and platform constraints.
2. **Establish Foundations**: Scaffold initial brand foundations, color scales, typography, and spacing tokens in `.factory/design.md`.
3. **Initialize Registry**: Create an empty component registry structure (`.factory/components.json` or `.factory/registry/`) conforming to the component metadata contract.
4. **Configure Manifest**: Generate `.factory/interface-manifest.json` recording status, paths, and available validation tools.

### B. Existing Project (Brownfield)
1. **Discover & Observe**: Scan codebase, component folders, styles/Tailwind configurations, and existing rendered views.
2. **Reconstruct Without Silently Improving**:
   - Reconstruct current design foundations and component relationships **without silently improving them**.
   - Strictly keep factual discovery **separate from proposed improvements**. Document existing reality before recommending refactors.
3. **Non-Destructive Invariant**:
   - **Do not overwrite** or duplicate existing project knowledge, tokens, or custom structures.
   - Detect existing configuration files before creating new ones; preserve existing project decisions unless changes are explicitly approved.
4. **Record State**: Update `.factory/interface-manifest.json` with discovered asset locations and initialization milestones.

---

## 2. Incremental Adoption Invariant

- **Non-Blocking**: Missing tokens or incomplete registries do not block ongoing feature development.
- **Next Useful Step**: Propose only the next logical setup steps rather than forcing a comprehensive system overhaul.
- **Repository Seams**: Store all configuration in `.factory/` and `.agents/` within the target project repository. Do not introduce a separate `.ai/` directory by default.
