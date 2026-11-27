# Pinata Factory's global UX and multi-role workflow

Pinata Factory is transitioning from a hybrid template and nested-hub repository into a globally installed, zero-terminal delivery engine (`~/.pinata-factory/`) paired with clean, standalone product repositories (`.factory.yml` + minimal `AGENTS.md`). It enables product managers, designers, and developers to install the Factory once, open any product repository directly in Antigravity, Claude, Codex, T3 Code, Conductor, or Paseo, and ship verified, independently audited pull requests across any phase without touching a terminal.

## Contents

| Artifact | Path | What it holds |
| :--- | :--- | :--- |
| Strategic Design Brief | [../✅_brief-pinata-factory-ux.md](../✅_brief-pinata-factory-ux.md) | Context, gap, opportunity, goals, constraints, guiding principles, testable bets, and Phase 1 scope |
| End-to-End User Journeys | [../✅_journey-pinata-factory-ux.md](../✅_journey-pinata-factory-ux.md) | Seven zero-terminal contributor stages, role/harness variations, interaction timing/reversibility rules, and multi-channel handoffs |
| Service & System Blueprint | [../✅_blueprint-pinata-factory-system.md](../✅_blueprint-pinata-factory-system.md) | Frontstage/backstage/support choreography, ecosystem dependencies, operational process rules, nine failure modes with recovery paths, and migration/scaling thresholds |
| 90-Skill Audit & Phased Roadmap | [../✅_global-factory-ux-and-skill-tiering.md](../✅_global-factory-ux-and-skill-tiering.md) | Exact 90-skill inventory (`41` global / `7` project-opt-in & legacy / `42` prune), `ship` lockfile bug, and 4-phase implementation sequence |
| Decision Log | [../✅_decision-log-pinata-factory-ux.md](../✅_decision-log-pinata-factory-ux.md) | Settled architectural, skill-tiering, model-preset, and ethical/safeguard decisions with rejected alternatives |

## How the pieces fit

Phase 1 has no custom GUI screens (custom web/desktop UI is deferred); every touchpoint below is a conversational or native-plugin state executed inside the contributor's existing AI harness.

| Touchpoint | Journey step | Blueprint touchpoint | States & recovery | Interaction & copy notes |
| :--- | :--- | :--- | :--- | :--- |
| First-Time Install | Step 1: 1-click plugin install (Antigravity/Claude) or 1-prompt chat bootstrap (Codex/wrappers) so non-technical users never open a terminal | Stage 1: Setup Engine syncs `~/.pinata-factory/`, links 3 core engines, selects model preset, verifies `gh` OAuth | Missing GitHub auth opens browser OAuth and resumes; missing runtime or denied permission pauses and resumes in place | Idempotent re-runs; plain-English readiness summary |
| Project Entry | Step 2: Open an existing repo directly or describe a new app in chat to avoid nested-git friction | Stage 2: Project Adapter reads `.factory.yml` (or auto-detects stack); Scaffolder creates clean standalone repo in `~/Projects/<app>` | Missing `.factory.yml` degrades to zero-config detection; remote creation failure continues locally | Max two clarifying questions for new project creation |
| Conversational Discovery | Step 3: Let PMs, Designers, and Developers explore ideas before creating tracker ceremony | Stage 3: `brief` + role skill lens (`reframe`, `domain-modeling`, `interface-*`); updates `CONTEXT.md` / `design.md` with zero code edits | Ambiguous scope pauses with one clear tradeoff; brainstorming ends cleanly with zero issues minted | One clarifying question at a time; plain numbered fallback when host lacks interactive cards |
| Plan & Issue Anchor | Step 4: Guarantee shared alignment and traceability before any code changes | Stage 3–4: Mints canonical `#219` GitHub issue on build confirmation; runs read-only `planner` (conditionally loading `interface-*` on UI repos) | Plan rejection revises in place with zero branches or code edits | Concise summary of changes, verification plan, and untouched scope |
| Isolated Build & Verify | Step 5: Execute TDD and runtime verification without mutating the user's main checkout | Stage 4: `WorktreeManager` creates sibling `~/.pinata-factory/worktrees/<repo>/<issue>`; `work` runs `tdd`, `poteto-mode`, and `verify-<app>` or `.factory.yml:verify_command` | Verification failure runs 1 bounded rework attempt; second failure pauses and preserves worktree | Milestone updates in chat; raw git commands stay behind line of visibility |
| Independent Review & Ship | Step 6: Enforce `auditor != builder` and risk-gated shipping regardless of contributor role | Stage 5: `review` runs on distinct preset model (`audit.json`); `ship` scores 5-dimension risk, checks 100% green CI, squash-merges without `--delete-branch` | Unavailable auditor stops cleanly (never self-approves); high-risk change pauses for explicit human approval with PR link | Zero comments posted to GitHub issues or PRs; all questions stay in chat |
| Resume & Global Update | Step 7: Preserve interrupted work and deliver Factory upgrades with zero per-repo sync PRs | Stage 6: Lifecycle Guard checks unfinished worktrees on open and runs non-blocking 24h release check | Update notices defer automatically mid-task; abandoned worktrees (>14d after merge/close) flag for one-click discard | Explicit confirmation required before running `factory update` or discarding a worktree |

## Left to the builder

- Implementation language, packaging format, and CLI internal structure behind `~/.pinata-factory/` (the CLI is an internal engine invoked by the agent/plugin, not a user-facing Phase 1 surface).
- Exact bootstrap prompt phrasing and error microcopy (may be refined with `/articulate` or `/fortify` during implementation).
- Exact file structure of native plugin manifests for Antigravity and Claude and symlink/fallback linking logic for Codex.
- Concrete GitHub epic decomposition and vertical sub-issue slicing (`plan-epic` / `to-tickets`) derived from the 4-phase roadmap in [../✅_global-factory-ux-and-skill-tiering.md](../✅_global-factory-ux-and-skill-tiering.md).

## Open questions

- Does `Codex` (and visual wrappers `T3 Code`, `Conductor`, `Paseo`) reliably discover symlinked directories inside `~/.codex/skills` and `~/.agents/skills`, or does it require copied/manifest-bundled skills? ([../✅_blueprint-pinata-factory-system.md](../✅_blueprint-pinata-factory-system.md))
