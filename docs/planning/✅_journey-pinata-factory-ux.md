# Pinata Factory End-to-End User Journeys

## Problem Statement

Design the end-to-end, zero-terminal user experience for installing Pinata Factory once, creating or opening clean product repositories, delivering work across any role (PM, Designer, Developer), and keeping the Factory updated across six AI harnesses—starting at a contributor's first interaction with an AI app and ending at a verified, risk-gated merge (and ongoing updates). Why this matters and the strategic constraints it serves are established in [✅_brief-pinata-factory-ux.md](✅_brief-pinata-factory-ux.md).

## User Context & Variations

- **Non-technical contributor (PM, Designer, Founder):** Never opens a terminal, never sees git worktree paths or branch commands, and starts in plain English. All git, GitHub issue formatting, and worktree isolation happen invisibly behind conversational checkpoints.
- **Technical contributor (Developer):** Can use the exact same conversational flow or accelerate with direct shortcuts (naming an issue `#N`, invoking `$orchestrate`, or triggering a specific stage like `$review #42`).
- **Native plugin host (Antigravity, Claude):** Installs and updates via a 1-click plugin/marketplace action; native approval cards appear inline when permissions are needed.
- **Chat-bootstrap & visual wrapper host (Codex, T3 Code, Conductor, Paseo):** Installs via a single pasted setup prompt in chat; all choices and confirmations render as plain numbered text so no step depends on IDE-specific UI widgets.
- **New project vs. existing repository:** New projects pass through a lightweight 2-question scaffold step that creates a clean standalone repo with `.factory.yml` and a 5-line `AGENTS.md`; existing repositories skip scaffolding and run zero-config stack detection on first open.
- **Exploratory conversation vs. committed delivery:** Brainstorming and discovery never force a GitHub issue upfront; an issue is only minted once the contributor confirms they want to move into planning and implementation.
- **Returning or interrupted contributor:** Leaving mid-flow preserves the isolated task worktree and planning artifacts; re-entering the project surfaces a resume prompt before starting new work.

## Screen-by-Screen Flow

```mermaid
flowchart LR
    S1["1. Install Once"] --> S2["2. Open or Create Project"]
    S2 --> S3["3. Frame Idea in Chat"]
    S3 -->|"Just exploring"| Done1["Stop (Notes Saved)"]
    S3 -->|"Ready to build"| S4["4. Anchor & Plan (Read-Only)"]
    S4 --> S5["5. Isolated Build & Verify"]
    S5 --> S6["6. Independent Review & Ship"]
    S6 -->|"Low/Normal Risk + Green CI"| Done2["Auto-Merged"]
    S6 -->|"High Risk"| Gate["Pause for Human Approval"]
    Done2 --> S7["7. Resume / Update (Day N)"]
```

### 1. First-Time Install (Once per Machine)
This step exists to get any contributor from zero to a working Factory without touching a terminal. In Antigravity or Claude, the contributor clicks **Install** on the Pinata Factory plugin; in Codex, T3 Code, Conductor, or Paseo, they paste one plain-English setup prompt into chat. Behind the scenes, the agent installs `~/.pinata-factory/`, links the 41 global skills to every detected engine (`Antigravity`, `Claude`, `Codex`), auto-selects a model preset (`gemini`, `claude`, `codex`, or `hybrid`) matching their active session, and confirms readiness with a single summary message.

- **Branch — GitHub not signed in:** The agent opens GitHub browser OAuth directly from the chat flow and pauses until sign-in completes, then resumes automatically.
- **Recovery — Missing local dependency or denied permission:** The agent explains in one sentence what is needed (for example, granting workspace access or completing a one-click installer), saves setup progress, and resumes from the failed check on the next message rather than restarting.

### 2. Choose or Create a Project
This step exists to anchor the session to a clean, standalone product repository with zero nested-git confusion. A returning contributor simply opens any existing project folder in their AI app; a contributor starting from scratch says in plain English what they want to build (for example, *"Create a new invoicing web app"*). The agent asks at most two clarifying questions (project name and app type), creates a clean standalone repository with only `.factory.yml` and a minimal `AGENTS.md`, and confirms the project is ready.

- **Branch — Existing repository with no `.factory.yml`:** The Factory detects the stack and test/verify command automatically and proceeds immediately, offering to save a minimal `.factory.yml` only if custom settings are needed.
- **Recovery — Repository name collision or remote creation failure:** The agent offers an alternative name or continues locally and defers GitHub remote creation until the contributor is ready.

### 3. Frame & Clarify (Conversational Entry)
This step exists so PMs, Designers, and Developers can think out loud without being blocked by issue-tracker ceremony. The contributor describes what they want in their own words—a product idea, a UI redesign, or a bug—and the agent activates the matching skill lens (`reframe`/`domain-modeling`, `interface-*`, or debugging) while asking at most one clarifying question at a time. When scope crystallizes, the contributor either ends the session with updated docs (`CONTEXT.md` or `design.md`) or confirms they are ready to build.

- **Branch — Developer with an existing issue (`#N`):** Skips open discovery and jumps straight to anchoring and planning `#N`.
- **Recovery — Ambiguous or conflicting requirements:** The agent pauses, states the specific tradeoff in plain language, and waits for a decision before moving forward.

### 4. Anchor & Plan (Pure Planning Gate)
This step exists to guarantee shared alignment before a single line of application code changes. Once the contributor confirms they want to build, the Factory silently creates or links the canonical GitHub issue (`#N`), runs `planner` in read-only mode, and returns a short plain-English plan covering what will change, how it will be verified, and what stays untouched. Approving the plan moves the flow into isolated execution.

- **Branch — Project has a UI surface:** `planner` automatically loads the bundled custom `interface-*` suite to enforce component reuse and design consistency; backend/CLI projects skip UI skills completely.
- **Recovery — Contributor rejects or narrows the plan:** The agent revises the plan in place with zero code changes and zero orphan branches created.

### 5. Isolated Build & Verification
This step exists to execute changes safely without ever disturbing the contributor's main workspace. Behind the scenes, the Factory creates a sibling worktree at `~/.pinata-factory/worktrees/<repo>/<issue>`, runs test-driven implementation (`work`), and verifies the result using `.factory.yml:verify_command` (or a project-local `verify-<app>` skill when present). The contributor sees concise milestone updates in chat and never interacts with git commands or worktree paths.

- **Branch — Verification fails:** The Factory performs one bounded automatic rework attempt using the builder/planner model.
- **Recovery — Still failing after one rework attempt:** Execution pauses cleanly, preserves the worktree so no work is lost, and reports the exact blocker in plain language with a choice to provide guidance or abandon the branch.

### 6. Independent Review & Risk-Gated Ship
This step exists to enforce quality and safety regardless of whether a PM, Designer, or Developer initiated the change. A distinct auditor model (`auditor != builder`, selected from the user's preset) reviews the diff and verification proof, then `ship` scores merge risk and checks CI status. Low- and normal-risk PRs with green CI squash-merge automatically (never deleting branches) and post a concise completion summary with the PR link in chat.

- **Branch — High-risk change:** Never auto-merges; pauses with a plain-English risk breakdown and a direct PR link for explicit human approval.
- **Recovery — Auditor requests changes or CI fails:** Returns to a single bounded rework cycle; if unresolved, pauses and surfaces the exact review findings for human direction.

### 7. Resume & Global Update (Day-N Continuity)
This step exists to handle real-world interruptions and keep every contributor on the latest Factory without per-repo sync PRs. When a contributor re-opens a project that has an unfinished worktree, the agent opens with a single-line choice to resume the active task or start fresh. Separately, once every 24 hours, a non-blocking check surfaces a one-line notice when a newer global Factory release is available; replying *"Update the Factory"* updates `~/.pinata-factory/` and refreshes all harness links immediately.

- **Branch — Update notice appears mid-task:** Deferred automatically until the active task finishes so updates never disrupt work in progress.
- **Recovery — Interrupted or abandoned task worktree:** Contributors can say *"Discard my unfinished task"* at any time to clean up the worktree safely without affecting `main`.

## Interaction Specifications

| Moment | System Change | Timing & Reversibility |
| :--- | :--- | :--- |
| First-time install prompt or plugin click | Syncs `~/.pinata-factory/`, links skills into detected engines, sets model preset | Runs once; re-running is idempotent and non-destructive |
| GitHub sign-in needed | Opens browser OAuth window and holds chat state | Resumes immediately on auth completion; user can cancel without losing local setup |
| Clarifying questions in discovery | Presents one question at a time in plain text (or native card if supported) | Immediate inline validation; user can change any earlier answer before planning |
| Plan approval | Mints/links issue `#N` and transitions from read-only `planner` to `work` | Reversible until approved; after approval, all code changes stay isolated in a separate worktree (main branch untouched) |
| Build / verification failure | Runs at most 1 automatic rework attempt, then pauses | Worktree is preserved on pause; user can resume, guide, or discard with one reply |
| High-risk ship gate | Blocks auto-merge and displays risk summary + PR link | Requires explicit human approval; low-risk squash-merge preserves branch history (`--delete-branch` never used) |
| Global update notice | Displays a single non-blocking notice line at session start (max once per 24h) | Never auto-applies mid-task; user triggers update explicitly and previous release remains rollback-capable |

## Multi-Channel Map

| Handoff | From -> To | State Persisted Across Transition |
| :--- | :--- | :--- |
| GitHub authentication | AI Chat Harness -> Browser OAuth -> AI Chat Harness | Authenticated `gh` session token and active setup step resume point |
| Issue & PR creation | AI Chat Harness -> GitHub (Issue `#N` / PR) -> AI Chat Harness | Issue number `#N`, branch name, verification proof, audit verdict, and PR URL (zero comments posted to GitHub; all questions stay in chat) |
| Isolated task execution | Product Repo (`~/Projects/<app>`) -> Sibling Worktree (`~/.pinata-factory/worktrees/<repo>/<issue>`) | Planning artifacts, branch commits, and test evidence stay bound to `#N` without mutating the user's open main checkout |
| Cross-harness continuity | Any Engine/Wrapper (e.g., Antigravity) -> Another (e.g., Claude / T3 / Conductor / Paseo) | `.factory.yml`, `CONTEXT.md`, `design.md`, global `~/.pinata-factory/` skills, and active worktree state remain readable identically across tools |

## Open Questions

- None for the user-facing flow itself. Detailed system dependencies, symlink/plugin packaging mechanics, and failure-mode recovery across the 3 engines belong to `/blueprint`; exact error/loading/empty state inventories belong to `/fortify`; and final microcopy for the 1-prompt bootstrap and chat checkpoints belongs to `/articulate`.
