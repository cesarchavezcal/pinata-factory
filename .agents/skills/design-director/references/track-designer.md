# Track B: Direct Flow (Designer / Design Engineer)

Track B is a high-speed accelerator for designers, design engineers, and experienced builders who know exactly what tokens, palettes, and typography they want.

---

## 1. High-Precision Ingestion

Track B bypasses the explanatory interview and directly accepts:
- **CLI Flags**: `--mode <mode> --ref <path/url> --palette "<hex1>,<hex2>,..." --font "<display>,<mono>" --density <compact|comfortable>`
- **Figma Token Export / CSS Variables**: JSON or CSS snippets declaring design tokens.
- **Direct Moodboard Crops**: Specific component crops or color swatches from `attachments/`.

---

## 2. Token Validation & Math

The Director immediately runs automated mathematical checks against the input:
1. **WCAG Contrast Check**:
   - Computes relative luminance ratio between supplied text and ground colors.
   - Flags any pairing below 4.5:1 (or 3:1 for large display text) and suggests the nearest passing shade.
2. **Type Stack Verification**:
   - Checks if declared fonts are web-safe, system-native, or require self-hosted `@font-face` declarations.
   - Refuses training-data default display faces (Fraunces, Playfair, Cormorant) unless explicitly confirmed.
3. **Corner & Radius Cohesion**:
   - Ensures consistent radius hierarchy (e.g. inner radius = outer radius - padding).

---

## 3. Targeted Calibration (Only for Ambiguities)

If tokens are provided without layout structure, the Director asks at most 1–2 technical calibration questions:
- *"Elevation model: 1px hairline wireframes (`border-hairline`) or multi-layer ambient drop-shadows?"*
- *"Build path: Code-led with HTML sketch or Comp-led with generated raster plates?"*

---

## 4. Master Prompt Block Synthesis & Pipeline Hand-off

The Director formats the Master Prompt Block with exact token values and asks:
> "Ready to execute `$impeccable shape <target>`? [Yes / Edit / Abort]"
