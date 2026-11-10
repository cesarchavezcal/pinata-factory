# Master Prompt Block Specification

The Master Prompt Block is the compiled deliverable of the `design-director` skill. It formats all required constraints into a single, unambiguous invocation for `$impeccable`.

## Canonical Schema

```markdown
$impeccable shape <target-file-or-surface>

Mode: <Operate | Persuade | Read | Experience>
Scope: <Redesign | Build | Extend>
Build Path: <Code-led | Comp-led>
Platform: <Web | iOS | Android | Adaptive> (<Primary resolution>, responsive floor <min resolution>)

Scene:
- User: <Role / persona interacting with this surface>
- Environment: <Lighting, display type, viewing distance, distraction level>
- Cognitive Objective: <Primary decision to make in under N seconds>

Domain Model & Truth (from CONTEXT.md):
- <Entity 1>: <Real fields, states, actions>
- <Entity 2>: <Real metrics, constraints, relationships>
- <Entity 3>: <Active status indicators, failure rubrics>

Aesthetic Reference & World:
- Reference: <Name of physical artifact, design system, URL, or image path>
- Ground Palette: <Canvas hex>, <Surface-1 hex>, <Elevated surface hex>
- Hairline Boundaries: <Strict border width, border color, corner radius language>
- Semantic Signals (Restricted): <OK color>, <Warning color>, <Danger color>, <Active color>
- Typography: <Display face / tracking>, <Body face>, <Monospace / tabular figure requirements>

Explicit Category Bans (Anti-Slop Floor):
1. <Ban 1: specific to chosen mode>
2. <Ban 2: generic template cliché to reject>
3. <Ban 3: decorative halo / backdrop blur abuse>
4. <Ban 4: color default ban (e.g. Vercel-cyan)>
5. <Ban 5: layout template scaffold ban (e.g. 4-box metric row)>
6. <Ban 6: typography / icon ban (e.g. emojis as status icons)>
7. <Ban 7: interaction ban (e.g. animations on high-frequency actions)>

Craft Floor & Mechanical Requirements:
1. Data Density & Layout: <Exact layout structure, rails, split percentages>
2. Typographic Rules:
   - Body & data measure: strict tabular figures on all numbers/durations (`font-variant-numeric: tabular-nums`).
   - Display/heading tracking: `<tracking>`, line-height: `<line-height>`.
   - Text contrast: Body text >= 4.5:1, secondary muted labels >= 3:1 (tinted from ground hue).
3. Browser Surface Theming:
   - `::selection` styled with palette accent.
   - Custom slim scrollbars (`::-webkit-scrollbar` 6px width).
   - Custom focus-visible rings (`offset 2px`).
4. Physical Interaction & Motion:
   - Button press feedback: `transform: scale(0.97)` on `:active` with `120ms cubic-bezier(0.23, 1, 0.32, 1)`.
   - Transitions: max 150ms ease-out; zero layout shifts on page load.
5. Production Readiness:
   - Explicit zero-state and active-state styling.
   - Text truncation with tooltips on long strings.

Verification Gate:
- Pass contrast audit (WCAG AA).
- Verify zero overflow at target desktop and mobile breakpoints.
- Ensure all numbers remain aligned when telemetry updates dynamically.
```
