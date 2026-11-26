# Decision Log — Pinata Factory Global UX

## 2026-11-25 — Global Toolbelt with Clean Product Repos over Per-Repo Templates and Nested Hub Worktrees

- **Decided by:** Project owner
- **Why:** Installing the Factory once in `~/.pinata-factory/` with a thin `.factory.yml` + 5-line `AGENTS.md` contract in standalone product repositories eliminates template-sync drift while avoiding nested git worktrees that break AI harness sandboxes and IDE git panels.
- **Rejected:** Full per-repo template installation (high upgrade drift and repo bloat) and mounting subproject worktrees inside a central Hub git repository (nested-git friction and poor onboarding for teammates).
- **Rests on:** Multi-harness usage across Antigravity, Claude, Codex, T3 Code, Conductor, and Paseo.

## 2026-11-25 — Zero-Terminal Phase 1 Onboarding via 3 Core Engines + 3 Inherited Wrappers

- **Decided by:** Project owner
- **Why:** Phase 1 must be usable by non-technical contributors (PMs and Designers) without opening a terminal; targeting the 3 core engines (Antigravity, Claude, Codex) via native plugins or a single pasted chat prompt automatically enables the 3 visual wrappers (T3 Code, Conductor, Paseo) that run those engines underneath.
- **Rejected:** CLI-first user onboarding (`npx pinata-factory setup`) as the Phase 1 front door and building a custom standalone web/desktop app before validating chat-native flows.
- **Rests on:** Two-developer team capacity and wrapper inheritance of Claude/Codex global skill directories.

## 2026-11-25 — Phase-Based Subagents with Open Role Skill Lenses

- **Decided by:** Project owner
- **Why:** Keeping subagents organized by execution phase (`brief -> planner -> work -> review -> ship`) preserves non-negotiable safety invariants (read-only planning, `auditor != builder`, risk-gated merge) while allowing PMs, Designers, and Developers to work in any phase through open skill lenses.
- **Rejected:** Role-based subagents (`pm-agent`, `designer-agent`, `dev-agent`), which would duplicate build/PR capabilities and break independent review separation.
- **Rests on:** Cross-functional contribution model where PMs and Designers can also write code.

## 2026-11-25 — Provider-Based Model Presets Replacing Gemini-Only Lock

- **Decided by:** Project owner
- **Why:** Contributors running inside Claude or Codex need authenticated session presets (`gemini`, `claude`, `codex`, or `hybrid`) that enforce `auditor != builder` using whatever provider(s) they already have, with zero paid API keys.
- **Rejected:** Keeping the legacy `disallowClaude: true` Gemini-only restriction in `models.yml`.
- **Rests on:** Multi-engine Phase 1 target (`Antigravity`, `Claude`, `Codex`).

## 2026-11-25 — 41 Bundled Global Skills (32 Core + 9 Custom `interface-*` Suite)

- **Decided by:** Project owner
- **Why:** Pruning 42 unreferenced/project-layer skills, moving 4 external UI/QA skills (`ui-sdk`, `break-ui`, `match`, `viewports`) and `formal-verify` to project-level opt-in, retiring legacy `implement-ticket`/`fix-bug`, and bundling only the 32 stack-agnostic core skills plus the 9 custom `interface-*` skills cuts global noise in half while keeping owner-built UI capabilities ready for frontend repos.
- **Rejected:** Shipping all 90 skills globally or bundling third-party UI/motion libraries (`emilkowalski`, `raphaelsalaja`) inside the core Factory.
- **Rests on:** Cross-reference audit of `.agents/agents/*.md`, `.agents/rules/*.md`, `AGENTS.md`, and `SKILL-INDEX.md`.

## 2026-11-25 — Consent, Reversibility, and Circuit-Breaker Safeguards

- **Decided by:** Project owner
- **Why:** Update notices appear at most once per 24 hours without urgency language and never apply mid-task; exploratory chat never creates issues or edits code without explicit confirmation to build; high-risk pull requests require explicit human approval; automated rework stops after one retry; and discarding an unfinished worktree or uninstalling the Factory uses the same plain-English chat channel as installing it.
- **Rejected:** Silent background self-updates during active runs, mandatory upfront issue creation before discovery, auto-merging high-risk changes, and unbounded retry loops.
- **Rests on:** Non-technical contributor safety and transparent reversibility across all chat harnesses.
