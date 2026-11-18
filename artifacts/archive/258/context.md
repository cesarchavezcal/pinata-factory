# Context Scout: Issue #258 (ui-sdk Integration & Framework Adapter Gate)

## Objective
Equip the Subzero Agent Factory with `ui-sdk` as the canonical headless interaction foundation across `$interface-engineering` sub-skills (`interface-planning`, `interface-composition`, `component-evolution`), protected by a **Framework Adapter Gate** (to support React, non-React, and legacy `@base-ui`/`@radix-ui` setups) and an opportunistic **Progressive Migration Protocol**.

## Core Decisions & Boundary Seams
1. **Global Hub Skill Seam (`.agents/skills/ui-sdk/`)**:
   - Install Vercel Labs `ui-sdk` specification in the Hub so agents understand `createParts`, roving focus, focus trapping, popups, and live announcements natively.
2. **Framework Adapter Gate**:
   - Inspects target repository `package.json`.
   - In React apps: resolves `@ui-sdk/react`.
   - In non-React / vanilla apps: falls back to native WAI-ARIA semantic HTML.
3. **Progressive Migration Boundary (`pinata-website`)**:
   - Existing `@base-ui` primitives (`button.tsx`, `select.tsx`, `sheet.tsx`) remain functional and intact.
   - New primitives (such as `EmojiPicker`, `CommandMenu`) are authored in `ui-sdk`.
   - Existing primitives are migrated to `ui-sdk` only when a feature ticket actively modifies their behavior, preserving `cva` styling and prop interfaces.
