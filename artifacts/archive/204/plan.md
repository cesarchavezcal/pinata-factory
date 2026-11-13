# Implementation Plan: Issue #204

## 1. Goal
Consolidate the `docs/` folder by merging `docs/pages-setup.md` into `docs/setup.md`, trimming duplicated sections in `docs/setup.md`, and fixing broken links and header/tree drift in `README.md` and `docs/index.html`.

## 2. Files to Modify / Delete
1. **Delete `docs/pages-setup.md`**:
   - Fold its GitHub Pages deployment instructions and security invariants into Section 9 of `docs/setup.md`.
2. **Update `docs/setup.md`**:
   - Trim verbose duplicated sections that repeat `README.md` and `docs/merge-policy.md`, while preserving all essential setup commands (`./scripts/setup-labels.sh`, `./scripts/setup-models.sh`, `GROK_WEBHOOK_URL`, `gh api PATCH`/`PUT` for auto-merge and `main` branch protection with `required_pull_request_reviews: null` and `ci` status check, Reviewer Agent Inspection & Merge Gate, `$run-epic` Anti-Clash & Idempotency summary, and `cesarchavezcal` identity rules).
   - Add a clear pointer to `docs/external-factory-guide.md` for Hub-and-Spoke operation (ADR 0002) and mark `sync-template.sh` as legacy template-sync.
   - Add the consolidated **GitHub Pages Dashboard Setup** section (`Deploy from a branch`, `main`, `/docs`, and the note that César does this by hand in repo settings).
3. **Update `docs/index.html`**:
   - Change `<title>` from `Grok Bot Agent Factory — Operational Dashboard` to `Subzero Agent Factory — Operational Dashboard`.
   - Update footer link from `<a href="pages-setup.md">Pages Setup Guide</a>` to `<a href="setup.md#github-pages-dashboard-setup">Pages Setup Guide</a>`.
4. **Update `README.md`**:
   - Fix broken link on line 89 from `docs/adr/0001-two-tier-memory-and-outer-loop.md` to `docs/adr/0001-hitl-delivery-gate-for-skill-evolution.md`.
   - Update the `docs/` section of the Repository Structure tree to accurately list `adr/`, `external-factory-guide.md`, `index.html`, `merge-policy.md`, `metrics.js`, and `setup.md`.
5. **Update `tests/test_dashboard_page.py`**:
   - Update `self.setup_docs` from `docs/pages-setup.md` to `docs/setup.md`.
   - Add an assertion that `docs/pages-setup.md` no longer exists as a redundant standalone file.
6. **Update `CHANGELOG.md`**:
   - Record the change under `## [Unreleased]` via `scripts/update_changelog.py`.

## 3. Verification & Proof Artifacts
- **TDD (`artifacts/204/test-evidence.txt`)**: Run `tests/test_dashboard_page.py`, `tests/test_reviewer_setup_docs.py`, `tests/test_run_epic_skill.py`, `tests/test_scaffold_orchestrator.py`, and full `unittest discover tests`.
- **Runtime Verification (`artifacts/204/verify.md`)**: Marked `NOT RUN: no verify-<app> skill in target repo` (target is the factory hub).
- **Adversarial Audit (`artifacts/204/audit.json`)**: Run `python3 scripts/run_audit.py --issue 204` (`auditor: gemini-3.8-flash-high`).
