# Context Scout: Issue #260 (Programmatic Issue Generator & Runner Stage Guards)

## Objective
Eliminate procedural violations, premature code execution during `$plan`, and issue formatting drift when using Gemini models by moving governance out of markdown text and into **deterministic CLI code** (`scripts/create_issue.py`) and mechanical runner stage boundaries.

## Core Decisions & Boundary Seams
1. **Programmatic Issue Generator (`scripts/create_issue.py`)**:
   - Replaces freeform markdown assembly in `gh issue create`.
   - Requires `--title`, `--summary`, `--why`, `--plan`, `--done-when`, and `--dont-touch`.
   - Formats the GitHub issue body with mathematical precision to match [#219](https://github.com/cesarchavezcal/subzero-agent-factory/issues/219).
   - Generates the date and signature (`Requested by César, <Date>, America/Mexico_City.`) automatically.
2. **Mechanical Stage Guards**:
   - During `$plan`: runner strictly prohibits modifying files outside `artifacts/<id>/` and `.factory/briefs/`.
   - During `$work`: unlocks test-driven development and code modifications.
3. **Automated Testing Seam**:
   - `tests/test_create_issue.py` tests that missing flags raise explicit errors and valid flags output exact canonical markdown matching #219.
