# Context: #295

Clean product-repo scaffold, exploratory chat before an issue anchor, retire per-repo `--template` install, and README journeys. Final deploy sub-issue of epic #290.

## Glossary (settled; no grill)

Handoff and the 2026-11-25 decision log already answer the brief's glossary notes. No new ADR.

- **Global Factory**: one machine-wide install shared by every product repo.
- **Clean Product Repo**: standalone repo; factory contract is `.factory.yml` plus a minimal `AGENTS.md`.
- **Zero-terminal**: harness chat is the front door.
- **Three engines and three wrappers**: Antigravity, Claude, Codex; T3 Code, Conductor, Paseo inherit them.
- **Exploratory chat**: no issue and no application edits. Mint a canonical #219 issue only when entering planner or work. Code edits still need `#N` and an approved plan.
- The UX design write-up is not the Stage 1 **Brief** (`.factory/briefs/<N>.md`).

## Seams

`scaffold_framework_project` in `scripts/scaffold_project.py`. Rule 0 prose in `AGENTS.md`, `.agents/rules/factory.md`, and orchestrate/brief/planner/work. Drop `repository.templateRepo` from `.factory/config.json`. Keep `scripts/init.sh` and `scripts/sync-template.sh` as hub maintenance. Do not change `project_adapter.py`.

Merge verdict: WAIT FOR CÉSAR. PR closes #295 and #290.
