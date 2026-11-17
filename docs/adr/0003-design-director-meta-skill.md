# 0003: Dual-Track Design Director Meta-Skill for Impeccable Execution

## Status
Superseded by Epic #235 (`interface-engineering` system; see `docs/interface-engineering/methodology.md`)

## Context
While the `$impeccable` design suite provides high-craft UI generation and refinement capabilities, its extensive syntax, strict surface modes (Operate, Persuade, Read, Experience), craft floors, and anti-slop rules create significant cognitive overhead. Non-designers struggle to articulate token systems and avoid category ruts (resulting in generic AI slop), while experienced designers are slowed down by open-ended back-and-forth prompting. Furthermore, AI-generated interfaces frequently invent mock data instead of reflecting real repository domain truth.

## Decision
We introduce the **Design Director** meta-skill (`.agents/skills/design-director/`) to act as a structured compiler between user intent/moodboards and `$impeccable` execution.

Key architectural decisions:
1. **Dual-Trigger Scope**: Single skill entrypoint that auto-detects scope based on invocation:
   - `$design-director` (Global scope: establishes project identity and `DESIGN.md`).
   - `$design-director <target>` (Surface scope: shapes a specific screen/component).
2. **Explicit Persona Routing**: Always prompts the user to select between:
   - **Track A (Guided / Non-designer)**: Plain-English interview (goal, physical scene, analog metaphor/moodboard, pain points) translating responses into design tokens.
   - **Track B (Direct / Designer)**: High-speed ingestion of exact hex tokens, typographic stacks, scale steps, and interaction curves.
3. **Autonomous Domain Mining**: Reads `CONTEXT.md` to extract canonical entities, surfaces them in the confirmation summary, and injects real domain truth into the UI structure, completely banning placeholder mock data.
4. **Master Prompt Block Compilation**: Formats a comprehensive `$impeccable` invocation bundling Mode, User Scene, Domain Truth, Visual Tokens, Explicit Anti-Slop Bans, Craft Floor invariants, and Multi-Viewport Verification.
5. **Interactive Execution Gate**: Presents the compiled Master Prompt Block and immediately asks: `Ready to execute $impeccable now? [Yes / Edit / Abort]` for friction-free hand-off without copy-pasting.

## Consequences
- **Positive**: Eliminates AI slop consistently across all generated surfaces; enables non-designers to produce production-grade designs; accelerates experienced designers with token injection; anchors UI directly to repository domain reality.
- **Negative / Mitigations**: Adds an extra conversational turn before UI generation; mitigated by the Direct Pipeline Call allowing one-click execution confirmation.
