# Plan Specification: Issue #236 (Shared Vocabulary, Contracts & Decision Rules)

## Goal
Author the foundational methodology document in the Subzero hub (`docs/interface-engineering/methodology.md`) that defines the vocabulary, contracts, schemas, and decision rules governing all nine `interface-engineering` skills.

---

## 1. Required Architecture & Sections

The document `docs/interface-engineering/methodology.md` must be generic, reusable, and cover:

1. **Decision Order Invariant**:
   - Explicit evaluation sequence: **Reuse → Compose → Extend → Create**.
   - Clear anti-sprawl rules on when *not* to create a new component (e.g. one-off layouts, non-reusable containers, premature abstraction).
2. **Structural Modeling**:
   - Distinction between **Composition** (containment/usage: `Dashboard → DashboardToolbar → SearchField`) and **Specialization** (polymorphism/variants: `Button → IconButton / LoadingButton / DestructiveButton`).
   - Rejection of BEM as a structural hierarchy model.
3. **Atomic Design as Flexible Reference**:
   - Guidelines for Atoms, Molecules, Organisms, Templates, and Pages as reference heuristics, not rigid taxonomy buckets.
4. **Observation Discipline**:
   - Strict separation of **Discovery** (observing existing code/assets) from **Improvement** (proposing changes).
5. **Governance & Risk Protocol**:
   - Canonical registry, foundation, and token changes require explicit human sign-off.
   - Classification as `high-risk` (never auto-merged by `$ship`).
   - Defined proposal and regression workflow for structural/behavioral changes.
6. **Milestone-Based Component Promotion**:
   - Clear distinction between codebase discovery and formal registry promotion. Unregistered local components may be reused prior to formal promotion.
7. **Component Metadata Contract**:
   - Standard schema: name, level, purpose, when to use, when not to use, relationships, dependencies, behavior, variants, accessibility (a11y), responsive rules, examples, provenance.
   - Explicit definition of required vs. optional fields, documenting open questions rather than guessing.
8. **Hub vs. Project Boundary**:
   - Generic methodology lives in hub (`docs/interface-engineering/` and `.agents/skills/`).
   - Target project repository holds tokens, component registry, `design.md`, and project manifest (preferred in `.factory/` and `.agents/`, not `.ai/`).
9. **Project Manifest Schema Specification**:
   - Standard structure for `interface-manifest.json` capturing initialization status, methodology version, file paths, governance rules, and runtime validation hooks.

---

## 2. Test-Driven Development (TDD) Plan

### Step 1 (Red):
Author automated tests in `tests/test_interface_methodology.py` asserting:
- Existence of `docs/interface-engineering/methodology.md`.
- Presence of all required sections and key contracts:
  - Reuse → Compose → Extend → Create precedence.
  - Composition vs Specialization definitions with concrete examples.
  - Non-dogmatic Atomic Design principles.
  - Discovery vs Improvement separation.
  - High-risk governance and human approval requirements.
  - Milestone-based promotion rules.
  - Component metadata fields and project manifest structure.
- Absence of client/project-specific design data (e.g. pinata, hardcoded hex colors, project logos).

### Step 2 (Green):
Author `docs/interface-engineering/methodology.md` fulfilling all contract assertions.

### Step 3 (Refactor & Evidence):
Run `python3 -m unittest discover tests` to ensure 100% clean pass and record output in `artifacts/236/test-evidence.txt`.

---

## 3. Don't Touch Boundaries
- Do not modify or remove `impeccable` or `design-director`.
- Do not store client project design assets in the hub.
- Do not edit `models.yml` or unrelated runner skills.
- Do not add `agent` label to issues.
- Never delete branches.
