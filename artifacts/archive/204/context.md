# Context Scout: Issue #204

- **Issue**: #204 `feat: audit and consolidate docs folder: merge pages-setup.md into setup.md, trim duplication, and fix README links`
- **Requester**: César (2026-11-13)
- **Target Scope**: Option A selected by César:
  1. Consolidate `docs/pages-setup.md` into `docs/setup.md` and remove `docs/pages-setup.md`.
  2. Trim duplicated workflow/merge-policy text in `docs/setup.md` while keeping canonical references to `README.md`, `docs/merge-policy.md`, and `docs/external-factory-guide.md`.
  3. Update `docs/index.html` header `<title>` to `Subzero Agent Factory — Operational Dashboard` and footer link from `pages-setup.md` to `setup.md`.
  4. Fix broken ADR 0001 link in `README.md` (`docs/adr/0001-hitl-delivery-gate-for-skill-evolution.md`) and update the `docs/` directory tree in `README.md`.
  5. Update `tests/test_dashboard_page.py` to assert GitHub Pages setup in `docs/setup.md` and verify `docs/pages-setup.md` is removed.
- **Key Invariants**:
  - Preserve all required content checked by `tests/test_reviewer_setup_docs.py` and `tests/test_run_epic_skill.py`.
  - Record verification status in `artifacts/204/verify.md` (`NOT RUN: no verify-<app> skill in target repo` per César's Rule 2026-11-13).
  - Run independent adversarial audit via `scripts/run_audit.py --issue 204`.
