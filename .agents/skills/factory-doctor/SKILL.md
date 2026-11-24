---
name: factory-doctor
description: "Grades factory health, scans agent transcripts, records incident retros into .factory/memory/, and drafts concrete skill edits under the HITL Delivery Gate. Use when asked to audit the factory, grade skills, record a retro, or diagnose why an agent failed."
---

# Factory Doctor (`factory-doctor`)

Autonomous quality auditor and retrospective engine for Pinata Factory. Grades agent runs, tracks recurring failure patterns, and synthesizes improvements to `.agents/skills/` and `AGENTS.md`.

---

## Command Routing Matrix

```
$factory-doctor [audit | retro | improve <skill>]
$orchestrate doctor [args]
```

| Invocations | Target Action | Underlying Mechanism |
| :--- | :--- | :--- |
| **`$factory-doctor`** or **`$factory-doctor audit`** | **Full Historical Audit** | Executes `scripts/factory_doctor.py` across local sessions. Computes GPA, efficiency, compliance, and highlights broken or unused skills. |
| **`$factory-doctor retro`** | **Thread Post-Mortem** | Inspects active conversation, extracts friction trace, prompts user for categorization, and appends to `.factory/memory/lessons.jsonl`. |
| **`$factory-doctor improve <skill>`** | **Skill Evolution Proposal** | Compiles lessons for target skill from `.factory/memory/patterns.json`, drafts concrete diff, and presents in chat under the **HITL Delivery Gate**. |

---

## Operating Invariants

### 1. Local Privacy Rule
All transcript parsing runs locally via deterministic Python (`scripts/factory_doctor.py`). Never dump raw transcripts to external LLMs. Pass only computed metrics, tool loop counts, and sanitized excerpt slices.

### 2. HITL Delivery Gate
While ordinary bug fixes and features can auto-merge, all self-evolution pull requests modifying `.agents/skills/` or `AGENTS.md` **STRICTLY REQUIRE HUMAN REVIEW AND EXPLICIT CONFIRMATION**.
- `$factory-doctor` MUST present proposed diffs in conversation first.
- NEVER open a GitHub PR for skill evolution without explicit user command (`"open the PR"`, `"apply this"`).

### 3. Repetition Threshold
Patterns must have $\ge 3$ recorded occurrences in `.factory/memory/patterns.json` before graduating into a permanent skill rewrite.

---

## Usage Walkthrough

### 1. Running an Audit
```bash
python3 scripts/factory_doctor.py --scan-dir .
```
Outputs factory health scorecard, GPA, tool loop detection, and plan-mode violations.

### 2. Recording a Retro
```bash
python3 scripts/record_retro.py --record-retro \
  --failure-class "procedure_violation" \
  --target-skill "orchestrate" \
  --summary "Agent executed commit during plan mode without authorization" \
  --session-id "$CONVERSATION_ID"
```

### 3. Checking Graduated Patterns
```bash
python3 scripts/record_retro.py --check-thresholds
```
