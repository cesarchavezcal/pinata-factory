# Pinata Factory Service & System Blueprint

## System overview

Pinata Factory is a globally installed, multi-harness delivery engine that lets product managers, designers, and developers install the Factory once (with zero terminal usage), open clean standalone product repositories in their preferred AI app (`Antigravity`, `Claude`, `Codex`, `T3 Code`, `Conductor`, or `Paseo`), and ship verified, independently audited pull requests. Strategic framing and user-facing flows live in [✅_brief-pinata-factory-ux.md](✅_brief-pinata-factory-ux.md) and [✅_journey-pinata-factory-ux.md](✅_journey-pinata-factory-ux.md).

Out of scope for Phase 1: a custom web or desktop frontend, hosted cloud runner infrastructure, and non-core stack skill packs beyond the 32 core skills and 9 custom `interface-*` skills.

## Service blueprint

```mermaid
flowchart TB
    subgraph Frontstage["Frontstage — Contributor in AI App (PM / Designer / Developer)"]
        F1["1. Install Plugin or Paste Prompt"]
        F2["2. Open or Request New Project"]
        F3["3. Frame Idea in Plain English"]
        F4["4. Approve Concise Plan"]
        F5["5. Review Milestones / PR Link"]
        F6["6. Resume or Confirm Update"]
        F1 --> F2 --> F3 --> F4 --> F5 --> F6
    end

    subgraph Backstage["Backstage — Hidden Behind Line of Visibility (Agent + ~/.pinata-factory/)"]
        B1["Setup Engine: sync ~/.pinata-factory/, link 3 engines, pick model preset"]
        B2["Project Adapter & Scaffolder: detect stack or write .factory.yml + AGENTS.md"]
        B3["Stage Orchestrator: brief -> planner (read-only) -> mint #N on commit"]
        B4["Worktree Manager: create sibling ~/.pinata-factory/worktrees/<repo>/<issue>"]
        B5["Stage Runner: work (TDD + verify) -> review (auditor != builder) -> ship (risk + CI)"]
        B6["Lifecycle Guard: 24h version check, resume detection, safe worktree cleanup"]
        B1 --> B2 --> B3 --> B4 --> B5 --> B6
    end

    subgraph Support["Support Infrastructure — Machine & External Services"]
        S1["3 Core Engines: ~/.gemini/skills, ~/.claude/skills, ~/.codex/skills (+ ~/.agents/skills)"]
        S2["3 Visual Wrappers: T3 Code, Conductor, Paseo (inherit Claude/Codex)"]
        S3["Local Git + Standalone Repos (~/Projects/<app>) + gh CLI OAuth Session"]
        S4["GitHub API (Issues, PRs, CI Checks, Releases) + Authenticated Model Providers"]
    end

    F1 -.->|"Line of interaction"| B1
    F2 -.-> B2
    F3 -.-> B3
    F4 -.-> B4
    F5 -.-> B5
    F6 -.-> B6

    B1 -.->|"Line of support"| S1
    B2 -.-> S3
    B3 -.-> S4
    B4 -.-> S3
    B5 -.-> S4
    B6 -.-> S1
```

### Lane Matrix

| Stage | Contributor (PM / Designer / Dev) | Backstage (`~/.pinata-factory/` + Stage Agents) | Support Tier |
| :--- | :--- | :--- | :--- |
| **1. Install** | Clicks plugin Install (Antigravity/Claude) or pastes 1-sentence bootstrap prompt (Codex/T3/Conductor/Paseo). *[Pain point: OS permission prompts]* | Syncs `~/.pinata-factory/`, symlinks 41 global skills to detected engines, selects model preset (`gemini`, `claude`, `codex`, or `hybrid`), checks `gh` auth. | Engine global skill dirs, GitHub browser OAuth, local Git/Python/Node runtime |
| **2. Project Entry** | Opens existing repo folder or describes a new app in chat. | Reads `.factory.yml` (or auto-detects stack zero-config); for new projects, runs `scaffold_project.py` into `~/Projects/<app>` with `.factory.yml` + 5-line `AGENTS.md`. | Local filesystem (`~/Projects/`), GitHub repo creation API |
| **3. Frame & Plan** | Shares goal, answers 1 question at a time, approves plan. | Runs `brief` + read-only `planner`; loads custom `interface-*` suite only if UI detected; mints canonical `#219` GitHub issue only when contributor commits to build. | GitHub Issues API, project `CONTEXT.md` / `design.md` |
| **4. Build & Verify** | Monitors milestone updates; never types git commands. | Creates sibling worktree at `~/.pinata-factory/worktrees/<repo>/<issue>`, runs `work` (`tdd` + `poteto-mode`), executes project `verify-<app>` or `.factory.yml:verify_command`. *[Pain point: missing local test env]* | Git worktrees (non-nested), local test runner, `git_identity.py` |
| **5. Review & Ship** | Receives auto-merge confirmation or approves high-risk PR link. | Dispatches `review` on distinct `auditor` model (`auditor != builder`), writes `audit.json`, runs `ship` (5-dimension merge risk + 100% green CI check + squash merge without `--delete-branch`). | Authenticated secondary model session, GitHub PR & CI Checks API |
| **6. Day-N Continuity** | Picks Resume/Discard on unfinished work; says *"Update the Factory"* when nudged. | Checks `~/.pinata-factory/worktrees/<repo>/` on session start; runs non-blocking 24h release check against `pinata-factory` repo; updates `~/.pinata-factory/` and re-verifies symlinks. | `~/.pinata-factory/state.json`, GitHub Releases / Git tags |

> **Line of visibility:** Hides `~/.pinata-factory/` internals, engine symlink wiring, git worktree paths, branch creation, issue `#219` formatting, `models.yml` preset resolution, and `git_identity.py` account switching from PMs, Designers, and Developers so every contributor interacts solely through plain-English chat and clean product repositories.

## Ecosystem & dependencies

| Component | Relies On | Failure Mode When Unavailable |
| :--- | :--- | :--- |
| Global skill discovery | Engine global skill directories (`~/.gemini/skills`, `~/.claude/skills`, `~/.codex/skills`, `~/.agents/skills`) | **Symlink / Discovery Mismatch** |
| Zero-terminal GitHub auth | Local `gh` CLI + browser OAuth flow | **Unauthenticated GitHub Session** |
| Model preset & `auditor != builder` | Authenticated provider sessions (Gemini, Claude, or OpenAI/Codex) | **Single-Model or Unavailable-Model Block** |
| Isolated task execution | Local `git` worktree support + sibling directory `~/.pinata-factory/worktrees/` | **Worktree Creation or Cleanup Failure** |
| Zero-config project verification | Project `verify-<app>` skill OR `.factory.yml:verify_command` + local runtime | **Missing or Failing Verification Command** |
| Automated shipping | GitHub CI (`ci` required check) + branch protection + `gh pr merge --squash` | **CI Failure or High-Risk Merge Hold** |
| Visual wrappers (`T3 Code`, `Conductor`, `Paseo`) | Underlying `Claude` or `Codex` engine installation | **Wrapper Engine Not Linked** |
| Global Factory updates | Network access to `cesarchavezcal/pinata-factory` repository/releases | **Offline or Mid-Task Update Deferral** |

### Structural Safeguards (Anti-Pattern Prevention)
- **No silent mid-task mutation:** The 24-hour update check is strictly read-only and rate-limited (max 1 notice per 24h); updates only execute on explicit user confirmation between tasks so active runs are never disrupted.
- **Bounded rework circuit breaker:** Automated build/review rework is hard-capped at `maxRetries: 1` to prevent infinite token burn or unmonitored retry loops.
- **Hub-push contamination guard:** Every worktree validates `remote.origin.url` before pushing so product commits can never accidentally push to `cesarchavezcal/pinata-factory`.
- **Symmetric opt-out:** Discarding an unfinished worktree or uninstalling the Factory requires the exact same channel (one plain-English chat request) as installing it.

## Process architecture

Operational rules that cannot be expressed in the lane figures alone:

1. **Two-Layer Skill Precedence:** Every engine resolves skills from Global (`~/.pinata-factory/skills/`, 41 skills: 32 core + 9 custom `interface-*`) and Project-local (`<project>/.agents/skills/`). On name collision, project-local overrides global. Any skill listed in `.factory.yml:exclude_skills` is skipped for that project. `interface-*` skills load conditionally only when the project contains a frontend/UI surface.
2. **Model Preset Resolution (`auditor != builder`):** Setup inspects active authenticated providers and writes a preset (`gemini`, `claude`, `codex`, or `hybrid`) into `~/.pinata-factory/models.yml`. Every preset must assign a distinct model tier or provider to `auditor` vs. `builder`. If a configured model becomes unavailable, execution stops immediately and informs the user (no silent fallback).
3. **Exploratory vs. Committed Anchoring (Rule 0 Evolution):** Freeform discovery (`brief` / brainstorming / `CONTEXT.md` / `design.md` discussion) is allowed without an issue ID and may never edit application code. Transitioning to `planner` or `work` automatically mints or binds a canonical `#219` GitHub issue before any worktree or code change is created.
4. **Verification Fallback Order:** Phase 4a checks `<project>/.agents/skills/verify-<app>/SKILL.md` first. If absent, it executes `.factory.yml:verify_command` (or auto-detected test command from `project_adapter.py`). Only if neither exists does it record `NOT RUN` and request a verification command.
5. **Worktree Persistence Policy:** CLI/agent-created task worktrees persist across turns until explicitly merged or discarded (no `atexit` auto-deletion). Worktree overlay metadata (if any) is written to `.git/info/exclude` inside the worktree so `git status` remains clean.
6. **Git Identity Isolation:** Before any commit, push, or `gh` write operation, `git_identity.py` verifies the configured repository identity (defaulting to the user's authenticated account or `.factory.yml:github_user`) and restores any prior session switch afterward.

## State & failure analysis

### System States & Transitions
- **Uninitialized** -> *trigger: plugin install or 1-prompt bootstrap* -> **Ready (Global Installed)**
- **Ready** -> *trigger: open repo / scaffold project* -> **Project Active (Exploratory)**
- **Project Active (Exploratory)** -> *trigger: user approves build* -> **Anchored & Executing (Worktree Live)**
- **Anchored & Executing** -> *trigger: verification pass + audit pass + green CI + low/normal risk* -> **Shipped (Worktree Cleaned)**
- **Anchored & Executing** -> *trigger: high-risk score OR rework limit (1) reached* -> **Paused (Awaiting Human Decision)**
- **Ready / Project Active** -> *trigger: 24h check detects new release + user confirms* -> **Updating** -> **Ready**

### Failure Modes, Blast Radius & Recovery

| Failure Mode | User Impact | Blast Radius | Recovery Path & Graceful Degradation |
| :--- | :--- | :--- | :--- |
| **Symlink / Discovery Mismatch** | Harness does not recognize Factory skills after install | Single harness on user's machine | Setup falls back from symlinks to copied/bundled plugin manifest for that engine and verifies discovery with a readback check; other linked harnesses remain unaffected. |
| **Unauthenticated GitHub Session** | Cannot create remote repo, issue, or PR | Remote GitHub actions only | Agent opens browser OAuth flow and pauses setup/delivery cleanly. Local discovery, planning, and TDD work degrade gracefully offline until sign-in completes. |
| **Single-Model or Unavailable-Model Block** | Cannot run independent `review` stage | Review & auto-merge gate | Stops cleanly with a plain-English explanation (never silently falls back or lets builder self-approve). User can switch preset or approve manually on GitHub. |
| **Worktree Creation or Cleanup Failure** | Isolated build cannot start (e.g., locked branch or stale worktree path) | Single task (`#N`) | Runs `git worktree prune`, checks branch collision, and proposes a fresh branch suffix; user's main repository checkout is never modified. |
| **Missing or Failing Verification Command** | Build completes but cannot prove runtime health | Single task (`#N`) | Executes 1 bounded rework attempt; if still failing or no command exists, pauses with exact output and asks the user to confirm or supply a verify command. |
| **CI Failure or High-Risk Merge Hold** | PR does not auto-merge | Single PR | Preserves worktree and PR; posts plain-English risk summary + PR link in chat and waits for explicit human approval (`WAIT FOR HUMAN`). |
| **Wrapper Engine Not Linked** | T3 Code / Conductor / Paseo opens project without Factory skills | Single wrapper app | Setup inspects which underlying engine (Claude or Codex) the wrapper uses and links that engine's global skills directory; user restarts the thread. |
| **Offline or Mid-Task Update Deferral** | User misses an update while offline or mid-build | Zero impact on active work | Version check times out silently (<= 2s) offline and defers notices during active tasks; Factory continues running on the installed local version. |
| **Abandoned / Orphaned Worktree & Session Cleanup** | Stale worktrees accumulate when a user closes their AI app and never returns | Local disk space in `~/.pinata-factory/worktrees/` | On next project open, agent detects unfinished worktrees and offers **Resume** or **Discard**. Worktrees untouched for >14 days with a merged/closed PR are flagged for one-click cleanup; active unmerged worktrees are never auto-deleted without consent. |

## Scalability & evolution

### Migration Path (Current Repo -> Global Factory)
1. **Prune & Clean (Phase 1):** Remove the 42 unreferenced/project-layer skills, move 4 external UI/QA skills to project-level, retire `implement-ticket` and `fix-bug`, and fix the `ship` lockfile collision (`90 -> 41` bundled skills).
2. **Decouple Worktrees & Runner:** Relocate `WorktreeManager` from `<hub>/.factory/worktrees/` to `~/.pinata-factory/worktrees/`, remove the CLI `atexit` deletion bug, and wire `project_adapter.py`, `skills_resolver.py`, and `git_identity.py`.
3. **Package & Link Engines:** Add provider-based model presets (`models.yml`), build the zero-terminal installer/updater targeting `Antigravity`, `Claude`, and `Codex` (inheriting `T3 Code`, `Conductor`, and `Paseo`), and retire legacy `--template` rules.

### Scaling Thresholds
- **2–5 contributors (Phase 1):** Local `~/.pinata-factory/` + GitHub PRs/CI is sufficient with zero server infrastructure.
- **10+ contributors / heavy non-technical adoption (Phase 2+):** Local runtime dependencies (`git`, `gh`, `node`/`python`) become the primary onboarding bottleneck; this is the inflection point to introduce a hosted cloud runner or packaged desktop installer so non-technical users need zero local dev runtimes.

## Open questions

- None for the system blueprint itself. Concrete engineering validation of global symlink discovery in `Codex` vs. native plugin packaging in `Antigravity` and `Claude` should be run as the first technical spike in Phase 2, and exact error/loading/empty-state UX copy belongs to `/fortify` and `/articulate`.
