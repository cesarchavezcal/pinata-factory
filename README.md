# Pinata Factory (`pinata-factory`)

One **Global Factory** install on the machine, shared by every product repo. Each app is a **Clean Product Repo**: a standalone git checkout whose factory contract is `.factory.yml` plus a 5-line `AGENTS.md`. The front door is **zero-terminal**. Harness chat is how you install, frame, and ship. The CLI is hub maintenance, not the product install.

**Three engines and three wrappers.** Engines: Antigravity, Claude, and Codex. Wrappers: T3 Code, Conductor, and Paseo. Wrappers inherit the engines. Naming Claude as an install engine does not allowlist Claude models.

Zero paid API keys (`strictZeroCost: true`). Work runs on signed-in sessions only. `GEMINI_API_KEY`, `XAI_API_KEY`, `OPENAI_API_KEY`, and `ANTHROPIC_API_KEY` stay forbidden.

A scaffold lands at `~/Projects/<app>`, writes `.factory.yml` and the 5-line `AGENTS.md`, copies no `.github/` templates, and installs no skill pack. It registers the repo in `~/.pinata-factory/projects.json`. A repo that has no `.factory.yml` still degrades to zero-config detection in `scripts/project_adapter.py`. Install once through `scripts/global_factory_setup.py`. Task worktrees live at `~/.pinata-factory/worktrees/<repo>/<issue>`.

## Contributor journey

Seven screens, one paragraph each. Branches, recovery, and failure modes live in [`docs/planning/✅_journey-pinata-factory-ux.md`](docs/planning/✅_journey-pinata-factory-ux.md).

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

1. **Install once.** Paste the setup prompt from [`share/pinata-factory/BOOTSTRAP.md`](share/pinata-factory/BOOTSTRAP.md) into chat. The agent runs `scripts/global_factory_setup.py`, copies the bundled skills into `~/.pinata-factory/`, links the engines it finds, and writes the Antigravity and Claude plugin manifests. It keeps the saved model preset (`gemini`, `grok`, or `gemini-grok`) and confirms readiness in one message.

   From a clone of this repo, the same install is a command. It does not modify the current directory:

   ```bash
   ./scripts/factory setup
   ```

   That links `~/.local/bin/factory`. If that directory is not on `PATH`, the command prints `export PATH="$HOME/.local/bin:$PATH"`. From any project after that:

   ```bash
   factory setup
   factory update
   ```

   `factory update` fast-forwards this hub checkout and refreshes `~/.pinata-factory/`. A product repo stays unchanged. A dirty hub checkout stops the update.

   Inside a product repo, `factory use` writes a missing `.factory.yml` and a missing 5-line `AGENTS.md`, then registers that path in `~/.pinata-factory/projects.json`. It leaves an existing contract in place and copies no skills.

   ```bash
   factory use
   ```
2. **Choose or create a project.** Opening an existing folder starts the session. Starting from scratch asks at most two questions (name and app type) and creates `~/Projects/<app>` with `.factory.yml` and a 5-line `AGENTS.md`. A repo with no `.factory.yml` uses zero-config stack detection and keeps going.
3. **Frame the idea.** PM framing, designer ideation, and `CONTEXT.md` or `design.md` updates are exploratory chat. They mint no issue and edit no application code. A developer who already has `#N` skips ahead to planning.
4. **Anchor and plan.** "Ready to build" mints a canonical #219 issue, then `planner` stays read-only until the plan is approved. Rejecting the plan revises the plan. It does not open a code branch.
5. **Build and verify.** Approved work runs test-first in an isolated worktree at `~/.pinata-factory/worktrees/<repo>/<issue>` and checks `.factory.yml` `verify_command`, or a project-local `verify-<app>` skill when one exists. One automatic rework is allowed. The open checkout stays untouched.
6. **Review and ship.** A different auditor model reviews the diff. Low- and normal-risk changes with green CI squash-merge and keep the branch. High-risk changes wait for a person. The pull request link is the handoff.
7. **Resume or update.** Reopening a project with unfinished work offers resume or start fresh. A newer Global Factory release is a one-line notice, not a per-repo template sync. Mid-task notices wait until the task ends. The exact replies are `Update the Factory`, `Resume my unfinished task`, `Discard my unfinished task`, and `Uninstall the Factory`.

## Service blueprint

What the contributor sees, what the agent does, and what the machine depends on. The lane matrix and nine failure modes live in [`docs/planning/✅_blueprint-pinata-factory-system.md`](docs/planning/✅_blueprint-pinata-factory-system.md).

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
        B1["Setup Engine: sync ~/.pinata-factory/, link engines, preset gemini | grok | gemini-grok"]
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

The setup engine and the worktree manager are shipped. Install links the engines it finds and stores a preset of `gemini`, `grok`, or `gemini-grok`. Task worktrees are created at `~/.pinata-factory/worktrees/<repo>/<issue>`.

## Quick Start

### Create a Clean Product Repo

In chat: `$select-project new <project-name>`. At most two questions: name and app type.

```bash
python3 scripts/scaffold_project.py --name my-app --framework nextjs
```

The repo is `~/Projects/my-app` with `.factory.yml` and a 5-line `AGENTS.md`, registered in `~/.pinata-factory/projects.json`.

Switch projects with `$select-project` or `python3 scripts/select_project.py --select my-app`.

### Exploratory chat, then mint

Exploratory chat needs no issue. It may update `CONTEXT.md` or `design.md` and it mints nothing. Entering `$planner` or `$work` without `#N` mints a canonical issue with `scripts/create_issue.py` and anchors that `#N` before planning. `$brief` runs only after the mint and writes `.factory/briefs/<N>.md`. Application edits wait until that `#N` exists and `artifacts/<id>/plan.md` is approved. `scripts/brief.py` and `scripts/factory_runner.py` still require `#N`.

### Hub maintenance

`./scripts/init.sh` bootstraps this hub checkout (tools, locked skills, labels, public-repo merge settings, branch protection on `main`). `./scripts/sync-template.sh` syncs managed hub files from `.factory/template-sync.json`. Neither script is how you create a product repo.

```bash
./scripts/init.sh
./scripts/sync-template.sh
./scripts/sync-template.sh --dry-run
```

See [`docs/setup.md`](docs/setup.md) and [`AGENTS.md`](AGENTS.md).

---

## Workflow Overview

The Pinata Factory software development lifecycle is structured into **Five Standalone Runner Skills** coordinated sequentially by **`$orchestrate`** or executable individually by hand. Work state passes exclusively through discrete file artifacts:

```
$brief ──▶ $planner ──▶ $work ──▶ $review ──▶ $ship
```

| Runner | Role (`models.yml`) | Primary Responsibility | Input Contract | Produced Proof Artifact |
| :--- | :--- | :--- | :--- | :--- |
| **[`$brief`](.agents/skills/brief/SKILL.md)** | `briefer` | Normalizes task card, resolves ambiguity (max 3–4 questions) | Issue / Request | `.factory/briefs/<N>.md` |
| **[`$planner`](.agents/skills/planner/SKILL.md)** | `planner` / `epic_planner` | Spec synthesis, codebase scout (`wayfinder`), UI design direction | `.factory/briefs/<N>.md` | `<target_repo_root>/artifacts/<id>/plan.md`<br>`artifacts/<id>/context.md` |
| **[`$work`](.agents/skills/work/SKILL.md)** | `builder` | Test-driven implementation (`tdd` + on-demand `poteto-mode` pages) | `plan.md` | `artifacts/<id>/test-evidence.txt` |
| **[`$review`](.agents/skills/review/SKILL.md)** | `auditor` | Runtime proof (`verify-<app>`), UI stress tests, adversarial audit | PR diff + test evidence | `artifacts/<id>/verify.md`<br>`artifacts/<id>/audit.json` |
| **[`$ship`](.agents/skills/ship/SKILL.md)** | `scorer` | 5-dimension merge-risk scoring and 100% green CI auto-merge gate | Verification proofs | `artifacts/<id>/merge-risk.json` |

---

1. **Intake & Dispatch Routing (`agent`, `bug`, `epic` labels)**:
   - **Local / Manual Execution**: You can run any issue or initiative directly inside T3 Code / Cursor via **`$orchestrate <#N>`** (full pipeline) or run any runner standalone (`$brief`, `$planner`, `$work`, `$review`, `$ship`) without needing external webhooks or bots.
   - **Rule 0 (exploratory chat, then mint)**: Exploratory chat needs no issue and mints nothing. Entering `$planner` or `$work` without `#N` mints a canonical #219 issue via `python3 scripts/create_issue.py` and anchors it before planning. `$brief` runs only after that mint. Application edits wait for `#N` and an approved `artifacts/<id>/plan.md`. `scripts/brief.py` and `scripts/factory_runner.py` stay `#N`-only.
   - **Target Remote Synchronization**: On project intake (`$orchestrate select <project>` or `python3 scripts/select_project.py --select <project>`), the factory automatically fetches and fast-forwards the target repository's default branch (`--pull`, default: `true`; opt-out via `--no-pull`), preventing branch drift.
   - **Interface Engineering with UI-SDK**: The `interface-engineering` suite integrates `@ui-sdk/react` primitives and the `ui-sdk` skill for accessible, headless component composition.
   - **Optional Grok Bot Dispatch**: When using an external Grok Bot queue listener, label an issue with **`agent`**. [`.github/workflows/notify-grok.yml`](.github/workflows/notify-grok.yml) triggers on `issues` (`types: [labeled]`) when `github.event.label.name == 'agent'` and passes the full event payload to `GROK_WEBHOOK_URL`. If secrets are absent or the webhook returns a 4xx/5xx error, it emits a non-fatal warning so CI remains green.
   - **Double-Fire Prevention**: Triggering strictly on `labeled` for `agent` eliminates duplicate webhook runs when issues are created with initial template labels. Concurrency per issue (`cancel-in-progress: false`) ensures reliable sequential delivery.
   - **Unified Manual Entry Point (`$orchestrate`)**: Manual runs in T3 Code use **[`$orchestrate`](.agents/skills/orchestrate/SKILL.md)**:
     - **`$orchestrate <#N>`**: Full sequential pipeline execution (`$brief -> $planner -> $work -> $review -> $ship`).
     - **`$orchestrate plan <#N | query>`**: Planning-only epic decomposition into vertical sub-issues with mandatory Task Card structure.
     - **`$orchestrate bug <#N | query>`**: Defect repair workflow with TDD reproduction gate.
     - **`$orchestrate code <#N | query>`**: Single feature ticket delivery.
     - **`$orchestrate select [<name>]`**: Interactive project intake and switcher via `ask_question`, persisting session state in `.factory/active_project.json` and enforcing workspace boundary routing.
     - **`$select-project new [<name>]`**: Creates a Clean Product Repo under `~/Projects/<app>` with `.factory.yml` and a 5-line `AGENTS.md`, then registers it in `~/.pinata-factory/projects.json`. No bulk skill install and no copied `.github/` templates.
     - *(The five runner commands `$brief`, `$planner`, `$work`, `$review`, `$ship` can also be executed standalone).*
2. **Workflow & Agent-Run Rules (Plan-Then-Build & GitHub Account)**:
   - **Plan-Then-Build**: Every issue thread starts with a short plan in the thread (files, tests, verification). If there is ANY open question, ask it in the thread and stop without editing files. Wait for human answer, then build. If NO questions, write `"No questions, starting build"` and continue to the build in the same run (no waiting for a separate build message). Epics stay planning-only: create `agent` sub-issues, no build. Keep all existing gates (PR with `Closes #N`, Grok audit, squash-merge only when `ci` is green AND audit passes, deploy only for `deploy` sub-issue).
   - **GitHub Account Rule (`cesarchavezcal`)**: Every commit, push, and PR uses `cesarchavezcal`. Check `gh auth status` first; switch with `gh auth switch --user cesarchavezcal` if needed, and switch back to the earlier account when done. Keep git email `cesarchavezcal@gmail.com` via `includeIf`, never changing the global git email.
3. **Communication Discipline**:
   - **Never comment on GitHub/Linear issues or PRs**.
   - If clarification or reproduction guidance is needed for César, the agent stops immediately and writes the questions in the **thread final message**. The external dispatcher (**Grok Bot**) relays it to César.
4. **Planning (`mattpocock/skills`)**:
   - Uses official skills pinned in [`skills-lock.json`](skills-lock.json): [`wayfinder`](.agents/skills/wayfinder/SKILL.md), [`grill-with-docs`](.agents/skills/grill-with-docs/SKILL.md), [`grilling`](.agents/skills/grilling/SKILL.md), [`domain-modeling`](.agents/skills/domain-modeling/SKILL.md), [`to-spec`](.agents/skills/to-spec/SKILL.md), [`to-tickets`](.agents/skills/to-tickets/SKILL.md), and [`tdd`](.agents/skills/tdd/SKILL.md).
5. **Build & Merge (`pstack` `poteto-mode` · `Autopilot-full`)**:
   - Follows official [`poteto-mode`](.agents/skills/poteto-mode/SKILL.md) under the [`Autopilot-full`](.agents/skills/poteto-mode/playbooks/autopilot-full.md) playbook + [`tdd`](.agents/skills/tdd/SKILL.md).
   - Every PR body uses `Closes #N` (never `Refs #N`). For epics, the final deploy sub-issue PR also includes `Closes #EPIC`.
   - Merges via **squash merge** (`gh pr merge <PR_NUMBER> --squash` without `--delete-branch`) only when **`ci` is green** AND **independent verification + Grok audit** pass. Branches are never deleted.
6. **Outer-Loop Retrospectives & Self-Improvement ([ADR 0001](docs/adr/0001-hitl-delivery-gate-for-skill-evolution.md))**:
   - **Outer-Loop Evaluator ([`scripts/evaluator.py`](scripts/evaluator.py))**: Post-run quality evaluator extracting structured lessons into the atomic Memory Store (`.factory/memory/lessons.jsonl`). Evaluates against quality rubrics: `rework_frequency`, `reproduction_failure`, `diff_economy`, `template_integrity` (verifying `.github/ISSUE_TEMPLATE/` and `PULL_REQUEST_TEMPLATE.md` via `--project-path`), and `task_card_schema_drift` (enforcing `Goal`, `Requirements`, `Done when`, and `Don't touch` sections).
   - **Routine Maker ([`scripts/routine_maker.py`](scripts/routine_maker.py))**: Aggregates recurring patterns across worktrees. When failure patterns hit the repetition threshold (default: 3), generates a mandatory **Receipt of Causality** and proposes focused skill evolution PRs for human approval (auto-merge strictly prohibited).

---

## Model Configuration & Setup (`models.yml`)

The template lets users pick their models at setup via [`./scripts/setup-models.sh`](scripts/setup-models.sh) (or `./scripts/setup-models`). Choices are stored in [`models.yml`](models.yml) at the repo root:

- **`builder`**: Implementation, testing, and bug fixing.
- **`auditor`**: Independent adversarial code interrogation. **Must differ from builder**.
- **`planner`**: Architecture discovery, spec generation, and grilling.
- **`epic_planner`**: Initiative epic breakdown into vertical sub-issues.
- **`subagents`**: Auxiliary subagents and background workers.
- **`scorer`**: PR diff quality scoring.
- **`briefer`**: Cheap pre-prompt issue normalization and clarifying questions.

### Allowed Models List (`models.allowed.yml`)
The setup script and CI checks only permit models declared in [`models.allowed.yml`](models.allowed.yml) (Gemini-only quota; zero paid API keys). Roles are mapped to allowed models in [`models.yml`](models.yml). Run `$setup-models` or `./scripts/setup-models.sh` to configure them.

### Strict Invariants
- **Auditor Must Differ from Builder**: The script refuses identical models, and CI check fails on it.
- **Model Not Available Rule**: If a configured model is unavailable, the factory **stops immediately and informs the user**. No fallback models, no retries.
- **Zero Paid API Keys**: Never requires paid keys (`GEMINI_API_KEY`, `XAI_API_KEY`, `CURSOR_API_KEY`, `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`).
- **100% Claude & GPT Free**: Never routes to Claude or GPT models (`disallowClaude: true`).
- **Zero Argon Usage**: Argon models are completely retired.

---

## Formal Verification & Structural Linting

Pinata Factory hardens autonomous workflows against recurring mistakes along the `/poteto-mode` ladder:
- **TLA+ / TLC Formal Models (`formal/`)**: Mathematical state-machine models checked in CI via Java 17 Temurin and TLC v1.7.4. Every model is paired with a failing `*_bug_replay.cfg` negative test proving historical failure modes are caught.
- **Factory Linter (`scripts/lint_factory.py`)**: Actionable linter enforcing rules `SUBZERO001` through `SUBZERO009` across code, configuration, agent definitions, and documentation.
- **Generic Hub Skill**: Structural comment hygiene ([`.agents/skills/no-comments/SKILL.md`](.agents/skills/no-comments/SKILL.md)). Formal models stay in `formal/` and run in CI.

---

## Repository Structure

```text
.
├── AGENTS.md                                    # Agent operating contract & pipeline rules
├── README.md                                    # Overview & quick start
├── models.allowed.yml                           # Allowed model list for the template
├── models.yml                                   # Configured roles to model mappings
├── skills-lock.json                             # Locked official skills (mattpocock/skills + pstack)
├── .agents/
│   ├── agents/                                  # Stage Agents (orchestrate, brief, planner, work, review, ship, routine-maker)
│   ├── rules/                                   # Always-on factory & interface-engineering rules
│   └── skills/                                  # Official skills + thin Stage Agent launchers + interface engineering
│   ├── orchestrate/                             # Unified top-level orchestrator interface
│   ├── brief/                                   # Stage 1: Pre-prompt task card normalization
│   ├── planner/                                 # Stage 2: Spec synthesis & codebase scout
│   ├── work/                                    # Stage 3: Test-driven implementation (tdd)
│   ├── review/                                  # Stage 4: Independent verification & audit
│   ├── ship/                                    # Stage 5: Merge-risk scoring & release gate
│   ├── interface-engineering/                   # Frontend architecture & component evolution
│   ├── select-project/                          # Interactive project intake & remote sync
│   ├── scaffold-project/                        # Greenfield project scaffolding wizard
│   ├── factory-doctor/                          # Factory health audit & transcript retros
│   ├── wayfinder/
│   ├── grill-with-docs/
│   ├── domain-modeling/
│   ├── to-spec/
│   ├── to-tickets/
│   ├── tdd/
│   ├── poteto-mode/
│   ├── no-comments/
│   └── verify-app/
├── formal/
│   ├── SmokeExample.tla                         # Baseline TLA+ model specification
│   ├── SmokeExample.cfg                         # Valid TLC model configuration
│   └── SmokeBugReplay.cfg                       # Bug-replay negative configuration (TLC exit 12)
├── .factory/
│   ├── config.json                              # Generic factory & model routing configuration
│   ├── template-sync.json                       # Explicit manifest of managed template sync paths
│   ├── template-version                         # Synced template commit SHA
│   ├── schemas/                                 # Schemas (lesson.schema.json, patterns.schema.json)
│   ├── work-item.schema.json                    # Work-item JSON schema
│   ├── WORK-ITEM.example.json                   # Work-item example
│   ├── memory/                                  # Persistent memory store (lessons.jsonl, patterns.json)
│   └── work-items/.gitkeep                      # Runtime work-items directory
├── .github/
│   ├── ISSUE_TEMPLATE/                          # Issue forms (bug.yml, feature.md, config.yml)
│   ├── PULL_REQUEST_TEMPLATE.md                 # Generic PR receipt template
│   └── workflows/
│       ├── ci.yml                               # Generic CI workflow (stable check name: `ci`)
│       ├── evaluate-run.yml                     # Outer loop post-merge evaluation workflow
│       └── notify-grok.yml                      # Dispatches `agent`-labeled issues to Grok Bot webhook
├── docs/
│   ├── adr/                                     # Architecture Decision Records (ADRs 0001–0003)
│   ├── external-factory-guide.md                # Hub-and-Spoke CLI runner, adapter & daemon guide
│   ├── index.html                               # Static GitHub Pages operational dashboard
│   ├── merge-policy.md                          # Three-tier PR risk classification & merge policy
│   ├── metrics.js                               # Run log parser and metric calculation engine
│   └── setup.md                                 # Setup, models, branch protection, Pages & sync guide
├── scripts/
│   ├── brief.py                                 # $brief CLI runner with task-card normalization
│   ├── classify_pr_risk.py                      # Three-tier PR diff risk classifier
│   ├── create_issue.py                          # Programmatic issue generator (Rule 0 / #219)
│   ├── evaluate_run.py                          # Post-merge evaluation runner
│   ├── evaluator.py                             # Lesson extraction against quality rubrics
│   ├── factory_daemon.py                        # Autonomous daemon listener for agent issues
│   ├── factory_doctor.py                        # Factory diagnostic & retro recorder
│   ├── factory_runner.py                        # External core worktree runner & stage guards
│   ├── find_or_create_issue.py                  # Issue search and fallback creator
│   ├── init.sh                                  # Hub checkout bootstrap (not product-repo install)
│   ├── lint_factory.py                          # Factory linter enforcing SUBZERO001–SUBZERO009
│   ├── memory_store.py                          # Process-safe memory store client with flock
│   ├── merge_risk.py                            # 5-dimension merge risk scorer
│   ├── projects_registry.py                     # Target projects discovery & registry engine
│   ├── routine_maker.py                         # Synthesizes patterns into skill PRs
│   ├── scaffold_project.py                      # Clean Product Repo: .factory.yml + 5-line AGENTS.md
│   ├── score_pr.py                              # Zero-paid-API PR diff scorer (1-10)
│   ├── select_project.py                        # Project switcher with remote default branch sync
│   ├── setup-labels.sh                          # Idempotent GitHub labels script (+ Linear note)
│   ├── setup-models.sh                          # Model setup script (writes models.yml)
│   ├── setup-models                             # Executable symlink to setup-models.sh
│   ├── sync-template.sh                         # Idempotent upstream template sync & PR script
│   ├── update_changelog.py                      # Atomic CHANGELOG.md maintenance helper
│   ├── validate_conventions.py                  # Validates branch, commit, and PR title conventions
│   ├── validate_models.py                       # Validates models.yml against models.allowed.yml
│   └── validate-models.py                       # Executable symlink to validate_models.py
└── tests/
    ├── test_evaluate_run.py                     # Tests for post-merge PR evaluation
    ├── test_evaluator.py                        # Tests for lesson extraction and rubrics
    ├── test_memory_store.py                     # Tests for atomic appending and locking
    ├── test_models.py                           # Tests for models.yml validation & CLI setup
    ├── test_notify_grok.py                      # Tests for webhook payload & duplicate prevention
    └── test_routine_maker.py                    # Tests for Receipt of Causality generation
```
