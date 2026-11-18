---
name: interface-engineering
description: Top-level orchestrator and normal entry point for frontend interface work. Reads interface-manifest.json and loads only the specialized skills needed for the task.
---

# Interface Engineering (`interface-engineering`)

The central router and lifecycle orchestrator for frontend interface tasks in the Subzero Agent Factory. It guides agents to plan, compose, validate, and evolve UI from a product-specific design system and component registry.

Follows the contracts in [`docs/interface-engineering/methodology.md`](../../../docs/interface-engineering/methodology.md).

---

## 1. Operating Protocol & Token Efficiency Invariant

1. **Selective Sub-Skill Loading (Token Rule)**:
   - `$interface-engineering` **selects only the skills a task needs**.
   - It is strictly forbidden from eagerly loading all specialized interface skills at once.
2. **Context Inspection**:
   - Inspects target repository root for `.factory/interface-manifest.json` and design documentation (`.factory/design.md`).
   - If uninitialized or partially configured, invokes or directs the user to `interface-init`.

---

## 2. Dynamic Dispatch Routing

Map the active user request or task card to the minimal required sub-skills:

| Intent / Request Type | Sub-Skills Loaded | Primary Objective |
| :--- | :--- | :--- |
| **Project Setup / Onboarding** | `interface-init` | Bootstrap manifest, scan existing components or scaffold new foundations. |
| **Requirements & Feature Slicing** | `interface-planning` | Deconstruct user journeys into UI states, viewports, and component plans. |
| **Component Search & Inventory** | `component-discovery` | Search registry and codebase using **Reuse → Compose → Extend → Create**. |
| **Screen Assembly / Implementation** | `interface-composition` | Assemble UI from verified components; avoid mechanical over-atomization. |
| **Refactoring & Component Promotion** | `component-evolution` | Promote reusable feature code to canonical registry based on milestones. |
| **Design Tokens & Foundation Updates** | `design-system-governance` | Enforce human sign-off; classify changes as high-risk (never auto-merge). |
| **Runtime & Accessibility Testing** | `interface-validation` | Validate component fidelity and delegate to `verify-<app>` (or record `NOT RUN`). |
| **Inconsistency & Redundancy Review** | `interface-audit` | Factual discovery of code smells and divergence, separate from improvements. |

---

## 3. Entry Points & Invariants

- **Invoked via**: `$planner` on UI tickets, slash commands (`/interface-plan`, `/interface-audit`), or explicit request.
- **Project Boundary**: All design tokens, component registries, manifests, and runtime checks remain in target project repositories (`.factory/` and `.agents/`), never in the hub.
- **Never Guess**: If project manifest is missing required paths, pause and request setup via `interface-init`.
