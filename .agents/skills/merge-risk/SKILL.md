---
name: merge-risk
description: Use when assessing the risk of merging a PR across alignment, impact, verification, rollback cost, and error detection.
metadata:
  source: "https://github.com/warpdotdev/common-skills/blob/main/.agents/skills/merge-risk/SKILL.md"
  license: "MIT"
  copyright: "Copyright (c) 2026 Denver Technologies, Inc."
  credits:
    skill: pr
    author: Matt Pocock
    url: "https://github.com/mattpocock/skills/blob/main/skills/engineering/pr/SKILL.md"
    published_by: "Ben Holmes / Warp (https://x.com/BHolmesDev/status/2118807366250721741, https://www.warp.dev/merge-risk)"
---

# Merge Risk (`merge-risk`)

Evaluate and score the risk of merging a PR across five categories into an overall rating of **low**, **medium**, or **high**.

## Attribution & License

- **Source**: [Warp Common Skills (`merge-risk`)](https://github.com/warpdotdev/common-skills/blob/main/.agents/skills/merge-risk/SKILL.md)
- **License**: MIT License
- **Copyright**: Copyright (c) 2026 Denver Technologies, Inc.
- **Credit**: The skill credits Matt Pocock's [`/pr` skill](https://github.com/mattpocock/skills/blob/main/skills/engineering/pr/SKILL.md) and was published by Ben Holmes / Warp.
- **Permission Notice**: Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files, to deal in the Software without restriction, subject to the MIT conditions.

---

## Output Format

```markdown
**Merge risk: <low | medium | high>**

**Alignment:** <poor ⚠️ | decent 👀 | good ✅>
- <bullet list of gaps or details>

**Impact:** <large ⚠️ | medium 👀 | small ✅>
- <bullet list of blast radius or sensitive paths touched>

**Verification:** <poor ⚠️ | decent 👀 | good ✅>
- <bullet list of verified behaviors, test evidence, or missing verification>

**Rollback cost:** <high ⚠️ | medium 👀 | low ✅>
- <bullet list of reversibility, two-way doors vs one-way doors>

**Error detection:** <poor ⚠️ | decent 👀 | good ✅ | N/A ✅>
- <bullet list of error handling, observability, or monitoring>
```

---

## Categories & Verdicts

1. **Alignment (poor ⚠️ / decent 👀 / good ✅):**
   - Code aligns with the description and source issue.
   - Behavior assumptions and drive-bys must be documented.

2. **Impact (large ⚠️ / medium 👀 / small ✅):**
   - Scope is contained and away from sensitive code paths.
   - Consider blast radius: potential impact or scope of the changes introduced by this PR (e.g. layout shift, breakages for consumers, API contract changes).
   - Sensitive areas carry outsized risk regardless of diff size: auth, permissions, payments, PII, secrets, data migrations, dependency bumps, and infra or config changes. Flag any that are touched, and call out anything that widens access, weakens validation, or logs sensitive data.

3. **Verification (poor ⚠️ / decent 👀 / good ✅):**
   - Behavior is verified with proof.
   - Changes to the user experience **need** end-to-end proof as screenshots, recordings, or interactive walkthroughs. Changes that could meaningfully affect performance **need** profiling. Prefer before-and-after evidence.
   - Edge cases must be tested or documented when they aren't.
   - Consumes findings from prior review steps (e.g. `$interrogate` audit and `review-pr`). If review/audit steps were NOT RUN or missing proof, verification is poor (⚠️).

4. **Rollback cost (high ⚠️ / medium 👀 / low ✅):**
   - The code is reversible once merged.
   - Two-way doors vs. one-way doors: you can walk back through two-way doors, but not one-way doors.
   - Cheap rollback = lower risk. Destructive actions, schema changes, or hard-to-reverse decisions are one-way doors (high rollback cost).

5. **Error detection (poor ⚠️ / decent 👀 / good ✅ / N/A ✅):**
   - If applicable, critical flows should be monitored or detectable.
   - If this breaks in production, will someone find out before users report it?
   - Look for swallowed errors, silent failures, or fallbacks that hide breakage.

---

## Scoring System

Generate a composite risk score for merging the PR on a scale of **low**, **medium**, or **high**.

### Numerical Verdict Values:
- ⚠️ = 3 (poor / large / high)
- 👀 = 2 (decent / medium / medium)
- ✅ = 1 (good / small / low / N/A)

### Weights:
- **Impact**: 2x
- **Verification**: 2x
- **Rollback cost**: 1.5x
- **Error detection**: 1x
- **Alignment**: 1x

Total weights sum: $2 + 2 + 1.5 + 1 + 1 = 7.5$.

$$\text{Score} = \frac{\sum(\text{verdict value} \times \text{weight})}{\sum \text{weights}}$$

### Rating Scale:
- **low**: $\text{Score} < 1.5$
- **medium**: $1.5 \le \text{Score} < 2.25$
- **high**: $\text{Score} \ge 2.25$

*Keep the numerical score and its calculations internal; output the overall low/medium/high rating and the five category verdicts.*

---

## Integration with $orchestrate Merge Verdict

In the factory pipeline, `merge-risk` runs **last** in the review sequence:
1. **Build**: `poteto-mode` (TDD)
2. **Review**: `interrogate` adversarial audit (#195) + `review-pr`
3. **merge-risk**: grades the PR using step 2 results
4. **Merge verdict**:
   - `merge-risk: low` + green CI + independent audit passed (no proven findings) $\to$ **AUTO-MERGE**
   - `merge-risk: medium` or `high` $\to$ **WAIT FOR CÉSAR**
   - Proven interrogate findings, failing CI, or missing/NOT RUN checks $\to$ **DO NOT MERGE** (never treat missing merge-risk as low).
