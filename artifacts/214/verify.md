# Runtime Verification: Issue #214

## 1. Unit & Regression Test Evidence
- Command: `python3 -m unittest discover -s tests -p "test_*.py"`
- Evidence: [test-evidence.txt](test-evidence.txt)
- Result: 395 tests ran in 38.831s, OK (0 failures, 0 errors).
- New Test Coverage: `tests/test_brief_phase.py` (12 tests covering `briefer` role in models.yml and validation, complete issue task card normalization, incomplete issue asking 3-4 questions and stopping, incorporating answers, orchestrate reading valid brief, orchestrate failing on open questions, brief telemetry logging to runs.jsonl, and skill/docs verification).

## 2. Models Configuration & Synchronization
- Command: `python3 scripts/validate_models.py`
- Result: exitCode 0
- Models configuration:
  - builder: gemini-4-hydrogen-high
  - auditor: gemini-3.8-flash-high
  - planner: gemini-4-hydrogen-high
  - epic_planner: gemini-4-hydrogen-high
  - subagents: gemini-3.8-flash-low
  - scorer: gemini-4-hydrogen-low
  - briefer: gemini-3.8-flash-low

## 3. Phase 4a Runtime Verification
- Status: `NOT RUN: no verify-<app> skill in target repo`
- Reason: The factory core hub does not contain a project-specific `verify-<app>` skill (generic template `verify-app` is maintained for client projects).

## 4. Phase 4b Interrogate Audit
- Status: `PASS`
- Audit proof: [audit.json](audit.json)
- Auditor model: `gemini-3.8-flash-high`

## 5. Conventions Validation
- Branch: `feat/214-brief-pre-prompt` (conforms to conventional branch standards)
- Commit: `feat(brief): add cheap $brief pre-prompt phase before $orchestrate (#214)`
