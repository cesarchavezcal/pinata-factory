---
name: brief
description: Pre-prompt task-card normalization and clarifying inquiry phase before $orchestrate ($brief <issue>). Runs on cheap briefer model from models.yml, normalizes complete task cards, asks 3-4 questions on ambiguity, and persists .factory/briefs/<N>.md.
---

# Issue Briefer (`brief`)

Cheap pre-prompt phase that runs before `$orchestrate`, delivering the same prompt sharpening quality as interactive assistants while slashing token consumption. It ensures the expensive builder model receives a concise, complete task card and spends zero tokens re-planning.

---

## Invocation

```bash
$brief <issue>
# Or via CLI:
python3 scripts/brief.py --issue <issue_number>
```

---

## Operating Protocol

1. **Issue Anchor Requirement**: `$brief` requires a valid GitHub issue identifier (`<issue_number>`). If invoked with raw un-anchored text, halt and instruct the user or orchestrator to run `gh issue create` first.
2. **Cheap Model Role**: Runs on the configured `briefer` model role from `models.yml` (default `gemini-3.8-flash-low`). Model names are never hardcoded.
3. **Read Issue Context**: Reads only the issue (title, body, labels, issue link) and strictly necessary repo files.

3. **Structured Task Card Formulation**: Formulates or normalizes the issue into 6 mandatory sections:
   - **`## Goal`**: Concise statement of objective and end state.
   - **`## Done when (testable)`**: Specific, automated-testable acceptance criteria.
   - **`## Don't touch`**: Protected code, invariant architecture, or forbidden modifications.
   - **`## Edge cases`**: Boundary values, empty states, error handling, and concurrency risks.
   - **`## Test plan`**: Automated tests (unit, integration, regression) to prove correctness.
   - **`## Risk & Open questions`**: Risk tier (`low` or `high`) and open questions.
4. **Complete Task Card Fast-Path**: If the issue already has a complete task card (**Goal**, **Done when**, and **Don't touch** present and non-empty), `$brief` skips asking questions and immediately normalizes it into `.factory/briefs/<N>.md`.
5. **Incomplete / Ambiguous Stop Gate**: If anything critical is unclear or missing:
   - Identifies the ambiguities and formulates **3-4 concrete clarifying questions** at once.
   - **Stops execution immediately**. Never guesses, assumes, or improvises.
   - Presents the questions in the thread final message for César.
6. **Incorporate Clarifications**: When César supplies answers (via `--answers` or chat), `$brief` incorporates them directly into the task card, marks status complete, and updates `.factory/briefs/<N>.md`.
7. **Handoff to `$orchestrate`**:
   - `$orchestrate` consumes `.factory/briefs/<N>.md` as its sole prompt rather than full conversational history.
   - If `.factory/briefs/<N>.md` is missing, `$orchestrate` runs `$brief <issue>` first.
   - If the brief has unanswered questions, `$orchestrate` halts immediately.
   - The brief is reused for the 1 rework attempt; nothing is re-explained.
8. **Telemetry & Run Log**: Logs token usage and duration under `stage="brief"` to `.factory/runs/runs.jsonl`.

---

## Verification & Checks

Check whether a brief is complete and ready for `$orchestrate`:

```bash
python3 scripts/brief.py --issue <issue_number> --check
```
- Exits `0` if ready.
- Exits `1` (or `2`) if missing or contains unanswered questions.
