# Plan: Issue #291

No questions, starting build.

## Keep (41)
Read from `docs/planning/global-factory-ux-and-skill-tiering.md` Tier 1. Do not add or drop names.

Entry and orchestration: `orchestrate`, `brief`, `planner`, `work`, `review`, `ship`, `scaffold-project`, `select-project`, `setup-models`.

Planning and framing: `reframe`, `wayfinder`, `grill-with-docs`, `domain-modeling`, `to-spec`, `to-tickets`, `how`, `architect`, `arena`, `plan-epic`.

Build and code discipline: `tdd`, `poteto-mode`, `blast-radius`, `unslop`, `benchmark-checklist`, `show-me-your-work`, `no-comments`.

Review, ship, and health: `review-pr`, `interrogate`, `in-your-own-words`, `merge-risk`, `factory-doctor`, `verify-app`.

Interface suite: `interface-engineering`, `interface-init`, `interface-planning`, `interface-audit`, `interface-composition`, `interface-validation`, `component-discovery`, `component-evolution`, `design-system-governance`.

## Remove (49)
Tier 3 (42) plus César's 26 Nov answers for Tier 2: delete `ui-sdk`, `break-ui`, `match`, `viewports`, and `formal-verify` from this hub. Delete `implement-ticket` and `fix-bug` and point live routing at `orchestrate`.

`security-audit` is an untracked directory outside the 90-skill audit. Leave it on disk. The committed hub set is the 41 Tier 1 skills.

## Edits
- Delete those 49 directories under `.agents/skills/`.
- Remove their keys from `skills-lock.json`, and remove the `ship` key so reinstall cannot overwrite `.agents/skills/ship/SKILL.md`.
- Drop removed rows from `SKILLS.md` and `SKILL-INDEX.md`.
- `planner.md`: load the interface suite only when the brief or repo is UI work.
- `review.md`: if `break-ui`, `match`, or `viewports` are absent, record that and continue.
- Live routing in `.agents/rules/factory.md`, `docs/setup.md`, `.factory/config.json`, and `select-project` points feature and bug work at `orchestrate`.
- Do not rewrite historical changelog lines, archived plans, or `models.yml`.

## Verification
Count committed skill directories. Run the factory unit tests and `scripts/lint_factory.py`.
