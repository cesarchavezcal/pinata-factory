---
name: design-director
description: "Dual-track design orchestration meta-skill that bridges high-level user intent or moodboards with the $impeccable execution engine. Compiles Mode, Scene, Domain Truth (mined from CONTEXT.md), Visual Tokens, Anti-Slop Bans, and Craft Floor requirements into a Master Prompt Block, then dispatches execution directly into $impeccable."
version: 1.0.0
---

# Design Director

The Design Director is an interactive design orchestrator and prompt compiler. It prevents generic AI slop by interviewing the user (or ingesting professional design tokens), mining the repository's domain truth, and compiling an airtight **Master Prompt Block** for `$impeccable`.

## 0. Workspace Boundary & Pre-Tool Hook Guard

Before reading files or inspecting target routes, check whether the target project is outside the current thread's active workspace:
- If running in the Factory Hub (`subzero-agent-factory`) and the user targets an external project (e.g. `pinata-website`), **NEVER attempt direct file reads/writes on external filesystem paths**. T3 Code's IDE security sandbox will immediately intercept and deny the tool call (`denied by pre-tool hook`).
- Instead, invoke **`t3_thread_launch`** to open a dedicated thread rooted directly in that project:
  ```json
  t3_thread_launch({
    "projectId": "<target_project_id>",
    "title": "Design Director — <target_name>",
    "message": "$design-director"
  })
  ```
- Mention the newly launched thread by its link verbatim in your reply so the user transitions seamlessly to a native project workspace with direct read/write access and live browser preview (`preview_open`).

---

## 1. Scope Detection (Global vs Surface)

Check the invocation arguments:
- **`$design-director`** (No argument): **Global Scope**. Focuses on creating or updating project-wide visual identity and `DESIGN.md`.
- **`$design-director <target>`** (With target file/route): **Surface Scope**. Focuses on shaping, redesigning, or refining a specific screen or component.

Before proceeding with surface or visual work, check if `PRODUCT.md` exists in the target project. If absent, trigger `/impeccable init` to capture durable product truth first.

---

## 2. Explicit Persona Routing

Always prompt the user to declare their working persona:
> "Are you working in **Guided mode** (Track A: Non-designer / scenario interview) or **Direct mode** (Track B: Designer / tokens & specs)?"

### If Track A (Guided / Non-Designer):
1. **Autonomous Domain Mining**: Read `CONTEXT.md` (or `PRODUCT.md`) and extract core domain entities, metrics, states, and actions.
2. **The 3 Human Questions** (from [references/track-non-designer.md](references/track-non-designer.md)):
   - *Question 1 (User & Goal)*: Who is using this screen and what is their immediate decision?
   - *Question 2 (Metaphor / Reference)*: What physical tool, site, or moodboard image should this feel like?
   - *Question 3 (Annoyances / Bans)*: What feels cheap or fake about the current page that must be avoided?
3. **Synthesis**: Translate answers into the visual world, layout density, and token system. Display the mined entities and ask for a quick confirmation.

### If Track B (Direct / Designer):
1. Ingest exact tokens, Figma styles, CSS variables, or flags (`--mode`, `--palette`, `--font`, `--ref`) per [references/track-designer.md](references/track-designer.md).
2. Validate mathematical contrast (WCAG AA >= 4.5:1), optical tracking, and font availability.
3. Confirm any structural ambiguities (elevation model, hairline rules).

---

## 3. Slop Taxonomy & Anti-Slop Bans

Based on the resolved Mode (`Operate`, `Persuade`, `Read`, `Experience`), load the mandatory category bans from [references/slop-taxonomy.md](references/slop-taxonomy.md):
- For **Operate**: Automatically ban 4-box metric rows, glowing dot pills, gradient text, and Vercel-blue.
- For **Persuade**: Automatically ban 3-column feature card grids, floating 3D blur meshes, and synthetic claims.
- Universal: Always enforce tabular numerals (`tabular-nums`), themed browser chrome (`::selection`, scrollbars), and `:active` scale physics (`scale(0.97)`).

---

## 4. Master Prompt Block Compilation

Compile the final specification using the canonical schema defined in [references/prompt-template.md](references/prompt-template.md):
- Command header: `$impeccable shape <target>`
- Mode, Scope, Build Path, Platform
- User Scene & Cognitive Objective
- Domain Model & Truth (from `CONTEXT.md`)
- Aesthetic Reference & World
- Explicit Category Bans (Anti-Slop Floor)
- Craft Floor & Mechanical Requirements
- Verification Gate

---

## 5. Direct Pipeline Call (Execution Gate)

Present the compiled Master Prompt Block to the user and immediately ask:
> "Ready to execute `$impeccable shape <target>` now?
> 1. (Recommended) **Yes, execute now**
> 2. **Edit parameters**
> 3. **Abort**"

When the user selects **Yes**, immediately invoke `$impeccable` with the compiled block. No copy-pasting required.
