# Track A: Guided Flow (Non-Designer)

Track A is the conversational design partner for engineers, product leads, and non-designers who want exceptional craft without having to speak design jargon.

---

## 1. Domain Mining Protocol

Before asking any questions, the skill executes autonomous domain mining:
1. Reads `CONTEXT.md` (or `PRODUCT.md` if available).
2. Isolates the core domain entities, states, actions, and metrics.
3. Maps these entities to the requested surface.
4. Prepares a candidate list to confirm with the user.

---

## 2. The 3 Human Questions

The Director asks the user these 3 questions, one at a time or in a compact structured modal:

### Question 1: User & Scenario
> "Who is sitting in front of this screen, and what is the single most important decision or action they need to make?"
- *Translates to*: **Mode** (`Operate`, `Persuade`, `Read`, `Experience`), **User Scene**, and **Cognitive Objective**.

### Question 2: Analog Metaphor / Reference
> "What is a real-world machine, tool, website, or vibe you want this to feel like? (e.g. 'Linear', 'Bloomberg terminal', 'audio mixing console', 'clean Swiss poster', or drop a screenshot into `attachments/`)"
- *Translates to*: **Aesthetic Reference & World**, color roles (canvas, surface, accent), hairline rules, and corner radius language.

### Question 3: Current Annoyances / What to Avoid
> "What feels cheap, annoying, or broken about the current version (or what do you hate seeing in AI-generated sites)?"
- *Translates to*: **Explicit Category Bans** and layout structural decisions (e.g. replacing cards with tables).

---

## 3. Translation Matrix

| Non-Designer Response | Director Translation |
| :--- | :--- |
| "I want to see everything at once without scrolling." | Layout: Split-rail high density; 32px top status strip; 65/35 dual pane. |
| "The numbers jump and shake when they update." | Typography: `font-variant-numeric: tabular-nums; font-feature-settings: 'tnum'`. |
| "Buttons feel like dead plastic." | Interaction: `transform: scale(0.97)` on `:active` with 120ms cubic bezier. |
| "I like dark mode but hate the neon purple/cyan look." | Palette: Matte charcoal `#0a0b0d` with restricted semantic amber/emerald signals. |
| "It's an internal tool for our devs." | Mode: `Operate`. Bans decorative glassmorphism, floating cards, and animated transitions. |

---

## 4. Synthesis & Confirmation Gate

Once answered:
1. Display a plain-English 3-line summary:
   - **Visual World chosen**: [e.g. Industrial Avionics Telemetry]
   - **Key Entities mapped**: [e.g. POSIX Memory Lock, Grok-4.7 Evaluator, Run Ledger]
   - **Slop Banned**: [e.g. 4-box metric row, glowing dots, cyan accents]
2. Present the compiled Master Prompt Block.
3. Ask the Direct Pipeline Call question:
   > "Ready to execute `$impeccable shape <target>`? [Yes / Edit / Abort]"
