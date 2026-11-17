# Plan Specification: Issue #216 (Five Runner Skills Architecture)

## Architecture Overview

Shrink the Subzero daily workflow into five lightweight, discrete runner skills:
```mermaid
flowchart LR
    A["$brief\n(briefer)"] -->|".factory/briefs/<N>.md"| B["$plan\n(planner/epic_planner)"]
    B -->|"artifacts/<id>/plan.md"| C["$work\n(builder)"]
    C -->|"artifacts/<id>/test-evidence.txt"| D["$review\n(auditor)"]
    D -->|"artifacts/<id>/verify.md\naudit.json"| E["$ship\n(scorer)"]
    E -->|"artifacts/<id>/merge-risk.json"| F["Merge / Verdict"]
```

Each runner is a compact skill (~2–4 KB) that defers sub-skill loading until execution time and communicates with subsequent stages strictly through persistent handoff files rather than chat history.

---

## 1. The Five Runners

### Runner 1: `$brief`
- **Location**: `.agents/skills/brief/SKILL.md` (Already scaffolded via #214)
- **Model Role**: `briefer` from `models.yml` (default `gemini-3.8-flash-low`)
- **Execution Contract**:
  - Always runs on every ticket request.
  - Normalizes issue into a standardized Subzero task card (Goal, Done when, Don't touch, Edge cases, Test plan).
  - If complete: writes `.factory/briefs/<N>.md` with no questions.
  - If incomplete: asks at most 3–4 questions at once and halts execution (`python3 scripts/brief.py --issue <N>`).
- **Handoff Output**: `.factory/briefs/<N>.md`

### Runner 2: `$plan`
- **Location**: `.agents/skills/plan/SKILL.md`
- **Model Role**: `planner` for tickets, `epic_planner` for epics from `models.yml`
- **Execution Contract**:
  - Consumes only `.factory/briefs/<N>.md` as input.
  - Reads `shared-rules.md` and consults `SKILL-INDEX.md`.
  - Sub-skills loaded on-demand:
    - Always loads `wayfinder` for codebase navigation and reconnaissance.
    - Loads `to-spec` and `to-tickets` for spec synthesis and slicing.
    - Automatically loads `design-director` for UI or redesign tickets.
  - Produces reconnaissance brief (`artifacts/<id>/context.md`) and plan specification (`artifacts/<id>/plan.md`).
  - Pure planning: strictly zero application code edits.
- **Handoff Output**: `artifacts/<id>/plan.md`

### Runner 3: `$work`
- **Location**: `.agents/skills/work/SKILL.md`
- **Model Role**: `builder` from `models.yml`
- **Execution Contract**:
  - Consumes only `artifacts/<id>/plan.md`.
  - Loads `tdd` and executes test-driven red-green-refactor loop.
  - Loads targeted pages of `poteto-mode` as needed (never the entire 250 KB folder).
  - Loads project-level design skills (`impeccable`, `copy`, `color`, `motion`) only when instructed by the plan.
  - Runs local tests to verification. Does NOT merge.
- **Handoff Output**: `artifacts/<id>/test-evidence.txt`

### Runner 4: `$review`
- **Location**: `.agents/skills/review/SKILL.md`
- **Model Role**: `auditor` from `models.yml` (`auditor != builder` rule strictly enforced)
- **Execution Contract**:
  - Loads project verification skill `verify-<app>` (if absent, marks `NOT RUN: no verify-<app> in target repo`).
  - For UI changes, loads visual verification skills (`break-ui`, `match`, `viewports`).
  - Runs autonomous reviewer gate (`scripts/review_pr.py`).
  - For `high-risk` PRs, launches adversarial interrogation (`scripts/run_audit.py --issue <id>`) with independent auditor model.
- **Handoff Output**: `artifacts/<id>/verify.md` and `artifacts/<id>/audit.json`

### Runner 5: `$ship`
- **Location**: `.agents/skills/ship/SKILL.md`
- **Model Role**: `scorer` from `models.yml`
- **Execution Contract**:
  - Consumes review and audit proof artifacts.
  - Executes merge-risk classification and scoring (`python3 scripts/merge_risk.py --issue <id>`).
  - Enforces Subzero Merge Policy:
    - Auto-merges `low-risk` PRs if and only if 100% of checks pass (zero failing, zero pending, including non-test checks).
    - Emits `WAIT FOR CÉSAR` on `medium-risk` or `high-risk`.
    - Emits `DO NOT MERGE` on failing or pending checks.
- **Handoff Output**: `artifacts/<id>/merge-risk.json` and explicit merge verdict line.

---

## 2. Thin `$orchestrate` Harness

- **Location**: `.agents/skills/orchestrate/SKILL.md`
- **Role**: Lightweight pipeline dispatcher that coordinates the 5 runner skills in sequence:
  ```bash
  $brief <#N> -> $plan <#N> -> $work <#N> -> $review <#N> -> $ship <#N>
  ```
- **Key Invariants**:
  - Each runner can be executed manually and independently (`$brief 216`, `$plan 216`, etc.).
  - Failed steps can be rerun in isolation without restarting preceding stages.
  - Legacy `run-epic` command is removed; César oversees epic decompositions directly.

---

## 3. Shared Rules & Skill Index

1. **Shared Rules File** (`docs/shared-rules.md` / `.factory/rules/shared-rules.md`):
   - Centralizes merge policy, risk classification, branch protection, single-thread discipline, and `models.yml` pointers.
   - Prevents duplication of invariant text across runner skill files.
2. **Skill Index** (`SKILL-INDEX.md`):
   - Structured registry: `[Skill Name | Layer (Global/Project) | Purpose | When to Load]`.
   - Eliminates eager preloading of large documentation (`AGENTS.md`, `SKILLS.md`, `poteto-mode`).

---

## 4. Child Tasks (Tracer Bullets)

The following 7 sub-issues have been created in GitHub and verified under the `plan-epic` label gate (100% `agent`, final only `deploy`):

1. **#220 — `feat(runners): author shared rules file and skill index`**
   - Labels: `agent`, `feature`
   - Goal: Author `docs/shared-rules.md` and `SKILL-INDEX.md` with unit tests in `tests/test_shared_rules_and_skill_index.py`.
2. **#221 — `feat(runners): implement $plan runner skill`**
   - Labels: `agent`, `feature`
   - Goal: Author `.agents/skills/plan/SKILL.md` with deferred loading of `wayfinder`, `to-spec`, `to-tickets`, and automatic `design-director` hook.
3. **#222 — `feat(runners): implement $work runner skill`**
   - Labels: `agent`, `feature`
   - Goal: Author `.agents/skills/work/SKILL.md` with streamlined `tdd` and on-demand `poteto-mode` page loading.
4. **#223 — `feat(runners): implement $review runner skill`**
   - Labels: `agent`, `feature`
   - Goal: Author `.agents/skills/review/SKILL.md` integrating `verify-<app>`, UI review sub-skills, and risk-gated `interrogate`.
5. **#224 — `feat(runners): implement $ship runner skill`**
   - Labels: `agent`, `feature`
   - Goal: Author `.agents/skills/ship/SKILL.md` wiring `merge-risk`, CI green gate, and strict auto-merge logic.
6. **#225 — `feat(runners): refactor thin $orchestrate harness and remove run-epic`**
   - Labels: `agent`, `feature`
   - Goal: Refactor `orchestrate/SKILL.md` into thin sequential dispatcher; delete `run-epic/SKILL.md`.
7. **#226 — `test(runners): verify handoff contracts and pipeline integration`** (`deploy`)
   - Labels: `agent`, `feature`, `deploy`
   - Goal: Comprehensive unit and workflow tests in `tests/test_five_runners_pipeline.py` verifying handoff files and sequential runner execution. Final deploy sub-issue closing #216.

---

## 5. Unused Skills Disposition (Pending César's Final Decision)

The 32 candidates identified in Issue #216 remain paused until César explicitly commands deletions or moves:
- **Delete Candidates (13)**: `bots`, `avatar`, `improve-codebase-architecture`, `audit` (Raphael), `pr` (mattpocock), `ship` (Raphael), `grilling`, `scope`, `verify` (Raphael), etc.
- **Archive Candidates (8)**: `gather`, `sketchbook`, `prototype`, `pick-ui-library`, `frames`, `lab`, `deconstruct`, `prose`, `rule`.
- **Project Move Candidates (7)**: `write-swift`, `animate-expo`, `ask-sonner`, `stageshow`, `apple-design`, `web-design-guidelines`, `alignment`.
- **Merge Candidates (2)**: `keyboard` -> `web-design-guidelines`, `reuse` -> `wayfinder`.
- **Keep as Separate Commands (2)**: `factory-doctor`, `scaffold-project`.
