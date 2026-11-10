# AI Slop Taxonomy & Category Bans

This document catalogs recurring AI UI slop habits across each Impeccable mode, providing the corresponding strict bans to inject into the Master Prompt Block.

---

## 1. Mode: Operate (Dashboards, Editors, DevTools, Admin)

### Common AI Slop Habits:
- **The 4-Box Hero Metric Row**: 4 cards with an uppercase muted title, 32px bold number, and tiny percentage subtitle.
- **Translucent Pill Badges**: Low-contrast rounded pills with 10% opacity background and an 8px glowing colored dot.
- **The "Vercel / Tailwind Dark" Uniform**: `#090d16` canvas, `#111726` cards, `#1e293b` borders, and `#38bdf8` sky-blue accent.
- **Loose Spacing**: Massive 24px+ gaps and excessive padding that forces constant vertical scrolling.
- **Jittering Numbers**: Standard proportional numbers that jump horizontally when counters update.

### Mandatory Bans for Operate:
1. No 4-box hero metric cards with giant numbers and tiny labels.
2. No gradient text, glow effects, or background blur halos (`backdrop-filter` abuse).
3. No translucent pill badges with 10% opacity fills and decorative floating dots.
4. No generic Vercel/Tailwind slate-blue palette (`#0f172a` / `#38bdf8`).
5. No eyebrows or kicker labels above headings (headings must carry their own weight).
6. No emojis or Unicode glyphs as status icons (use sharp SVG or mechanical geometric indicators).
7. No animations on high-frequency / keyboard actions.

---

## 2. Mode: Persuade (Landing Pages, Marketing, Pricing)

### Common AI Slop Habits:
- **Floating 3D Blobs / Gradients**: Abstract colorful meshes floating behind headline text.
- **The 3-Column Feature Card Grid**: Icon inside a rounded colored square, bold feature name, generic 2-line description.
- **Invented Social Proof**: Dummy client logos or fake customer quote cards with stock avatars.
- **Eyebrow Addiction**: Small uppercase pill reading "NEW FEATURE" or "POWERFUL AI" above every heading.

### Mandatory Bans for Persuade:
1. No 3-column equal-width icon + title + description card grids.
2. No floating decorative gradient meshes, blur spheres, or ambient background halos.
3. No kicker/eyebrow badges above section headlines.
4. No fake client logos, synthetic testimonials, or unbacked percentage claims.
5. No training-data display faces (Fraunces, Playfair, Cormorant, Inter-as-display) without explicit brand justification.

---

## 3. Mode: Read (Docs, Guides, Changelogs, Articles)

### Common AI Slop Habits:
- **Unpadded Squeeze**: Low horizontal margins on wide screens causing 120ch+ line measures.
- **Low-Contrast Code Blocks**: Barely readable gray text on dark gray blocks.
- **Missing Wayfinding**: No on-this-page table of contents or sticky progress anchor.

### Mandatory Bans for Read:
1. No measure wider than 75ch for running prose.
2. No code blocks with contrast lower than 5.5:1.
3. No missing keyboard shortcuts (`/` for search, `Ctrl+K`).
4. No decorative card borders around simple document sections.

---

## 4. Universal House Bans (All Modes)

These apply across every surface without exception:
- **No `transition: all`**: Always specify exact properties (`transition: transform 160ms ease-out`).
- **No `scale(0)` animations**: Animate entry from `scale(0.95)` with opacity; nothing appears from an infinitesimal point.
- **No `ease-in` for UI animations**: Starts slow and feels sluggish; use `ease-out` with custom bezier curves.
- **No unstyled browser chrome**: Selection (`::selection`), scrollbars, and focus outlines must always be explicitly themed from the palette.
