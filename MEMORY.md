# MEMORY.md — Subzero Factory Persistent Memory

This document is the persistent memory store for Subzero Agent Factory. It preserves active client context, architectural precedents, user preferences, and permanent negative invariants across session compactions.

---

## 1. Active Client Contexts & Architectural Truths

### Project: Piñata Studio (`pinata-website`)
* **Core Truth**: Founded by two product engineers with 10+ years of manual software craft (CSS, webpack, Postgres, production fire-fighting) who automated an agent factory over the last 18 months.
* **Mottos**:
  * *"We used to write code by hand. Now we run agents."*
  * *"Build scalable products for scalable markets."*
* **Current Phase**: Traction phase working with pilot partners at early cohort rates.
* **Delivery Flexibility**:
  * Option 1: Turnkey clean Git repository handover.
  * Option 2: Managed cloud hosting & maintenance.
* **Direct Line**: `cesarchavezcal@gmail.com` (César Chávez).
* **Aesthetic Standard**: Understated, minimal, typography-first craft (Polar / Fieldwork style). Zero agency card grids, zero 300-line multi-step forms.

---

## 2. Permanent Negative Invariants & Anti-Patterns (Banned Behaviors)

Every agent running in this factory MUST obey these negative constraints:

### 1. The "Template Inertia" Ban
* **The Failure**: Agent modifies a hero or header but leaves behind 300+ lines of legacy boilerplate (`<Services />`, `<Contact />` intake forms, generic marketing cards).
* **The Rule**: When the user requests a clean-slate, minimal, or new design concept, the agent is strictly forbidden from recycling legacy card components. Wipe the slate clean to only the whitelisted components.

### 2. Multi-Item Sequential Deconstruction Mandate
* **The Failure**: Agent attempts to build two distinct design concepts (e.g. Page A and Page B) in a single parallel turn, producing a smeared, confused hybrid.
* **The Rule**: Multi-page or multi-concept tasks must be deconstructed into sequential milestones (Deliver Phase 1: Page A $\to$ Verify $\to$ Deliver Phase 2: Page B).

### 3. Planning Hard Wall & "Assume Inquiry"
* **The Failure**: Agent interprets a reflective planning question ("did you add it to changelog?", "can we plan X?") as an authorization to make git commits or merge PRs.
* **The Rule**: Questions require factual reports, NEVER execution. In `/plan` mode, zero git mutations or file modifications are permitted without explicit imperative user commands (`"$orchestrate code"`, `"apply this"`).

### 4. Direct Commit & Push Ban on Main
* **The Rule**: Never commit directly to `main`. Every change must pass through a task card issue, isolated worktree, TDD test suite, PR, and squash merge.

---

## 3. Outer-Loop Memory Store Linkage

Subzero maintains an append-only JSONL friction log and pattern index in `.factory/memory/`:

* **`lessons.jsonl`** (`.factory/memory/lessons.jsonl`):
  Append-only log of atomic friction events recorded during post-mortems or evaluator runs.
* **`patterns.json`** (`.factory/memory/patterns.json`):
  Computed index mapping recurring failures (`<failureClass>::<targetSkill>`).
* **Repetition Threshold**:
  When any pattern reaches $\ge 3$ occurrences, `$factory-doctor` (or Routine Maker) flags it for an automated skill or rule evolution PR.
* **Concurrency Lock**:
  All updates to `.factory/memory/` acquire `.factory/memory/.memory.lock` via `fcntl.flock(LOCK_EX)` across all worktrees.
