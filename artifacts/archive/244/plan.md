# Plan: Issue #244 — docs: update Quick Start and init.sh for Hub-and-Spoke architecture

## 1. Goal
Update `README.md` and `scripts/init.sh` to accurately reflect the External Core Factory (Hub-and-Spoke) architecture (ADR 0002), project scaffolding (`$orchestrate new` / `scaffold_project.py`), multi-project selection (`$orchestrate select`), Gemini-only model configurations, and fix step numbering in `init.sh`.

## 2. Architecture & Design
- **Quick Start Dual-Track Structure**:
  1. **Primary Track: External Core Factory (Hub-and-Spoke)**:
     - Scaffolding new target projects using `$orchestrate new <name>` or `python3 scripts/scaffold_project.py`.
     - Selecting active projects using `$orchestrate select [<name>]`.
     - Explaining how `.factory.yml` configures target projects with zero factory boilerplate.
  2. **Secondary / Legacy Track: Hub Bootstrapping & Embedded Template Init**:
     - Bootstrapping the Factory Core Hub using `./scripts/init.sh`.
     - Accurately documenting what `init.sh` does (optional Grok Bot prompt, model validation vs setup).
     - Labeling `sync-template.sh` as legacy sync for embedded repositories.
- **Model Configuration Section Alignment**:
  - Update allowed models to match `models.allowed.yml` (strict Gemini-only quota: `gemini-4-hydrogen-high`, `gemini-4-hydrogen-medium`, `gemini-4-hydrogen-low`, `gemini-3.8-flash-high`, `gemini-3.8-flash-medium`, `gemini-3.8-flash-low`).
  - Update committed defaults to match `models.yml` (`builder`, `auditor`, `planner`, `epic_planner`, `subagents: gemini-3.8-flash-low`, `scorer: gemini-4-hydrogen-low`, `briefer: gemini-3.8-flash-low`).
- **`scripts/init.sh` Polish**:
  - Fix step counter logging from `[1/6]` through `[5/6]` to `[1/7]` through `[5/7]`, making all 7 steps cleanly numbered.

## 3. File Diff Plan
- `README.md`:
  - Present the Hub-and-Spoke project scaffolding flow first, with Hub bootstrap / template init second.
  - Update summary of `init.sh` to accurately reflect the Grok Bot prompt and model validation.
  - Update allowed models and actual committed defaults to strict Gemini-only.
- `scripts/init.sh`:
  - Change `[1/6]` to `[1/7]`, `[2/6]` to `[2/7]`, `[3/6]` to `[3/7]`, `[4/6]` to `[4/7]`, `[5/6]` to `[5/7]`.
- `CHANGELOG.md`:
  - Add entry under `## [Unreleased]`.

## 4. Edge Cases & Invariants
- `init.sh` syntax and execution must remain fully backwards-compatible.
- `python3 scripts/validate_models.py` must continue to pass cleanly.
- `python3 -m unittest discover tests` must pass 100%.

## 5. Test Plan
- Run `bash -n scripts/init.sh` to verify syntax.
- Run `python3 scripts/validate_models.py`.
- Run `python3 -m unittest discover tests`.
- Run `python3 scripts/validate_conventions.py` on commit and PR titles.
