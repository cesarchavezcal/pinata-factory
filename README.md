# Pinata Factory (`pinata-factory`)

Autonomous, zero-paid-API-key, Claude-free software factory template orchestrated with **T3 Code**, official **`mattpocock/skills`**, and official **`pstack` (`poteto-mode`)**, designed to work with an external issue dispatcher (**Grok Bot**).

> **Pinata Factory (`pinata-factory`)**
>
> * **Zero-Cost Invariant**: Strict zero-cost invariant (`"strictZeroCost": true`). Operates exclusively through signed-in model sessions (Gemini / Antigravity quota + Grok / Cursor free tiers) with zero paid API keys (`GEMINI_API_KEY`, `XAI_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY` are forbidden).
> * **Autonomous Precision**: Worktree-isolated execution, test-driven development (TDD), runtime verification, independent adversarial audits, and automated merge gates without human intervention.

---

## Quick Start

Pinata Factory operates primarily as an **External Core Factory (Hub-and-Spoke)** ([ADR 0002](docs/adr/0002-external-core-factory-architecture.md)): the Factory Hub orchestrates clean external **Target Projects (Spokes)** from the outside without duplicating scripts or factory boilerplate into client codebases.

### 1. Scaffolding & Initializing Target Projects (Recommended)

To create a new, clean target project configured for Pinata Factory:

**Via Agent Chat:**
```text
$orchestrate new <project-name>
```
The agent interactively discovers project purpose, recommends a framework (Next.js, Expo, Vite, Python, Rust, Go), generates a validated [`.factory.yml`](.factory.yml) adapter, installs project-source skills via `npx skills add`, provisions issue/PR templates, and bootstraps a public GitHub remote.

**Via CLI Tool:**
```bash
python3 scripts/scaffold_project.py   --name my-app   --framework nextjs   --github   --public
```

**Project Selection & Switching:**
```bash
# In agent chat:
$orchestrate select my-app

# Or via CLI:
python3 scripts/select_project.py --select my-app
```

Target projects remain clean and minimal, using [`.factory.yml`](.factory.yml) to define build/verify commands. The factory runs tasks in worktree isolation without repository bloat.

---

### 2. Factory Hub Bootstrapping & Legacy Template Init (`init.sh`)

When bootstrapping the Factory Hub checkout itself (or initializing an embedded working repo from this template):

> **Note on Visibility (GitHub Free):** The core template repository (`cesarchavezcal/pinata-factory`) is **PRIVATE**, but **all working repositories created from it MUST be PUBLIC** (`--public`) so GitHub Free enables branch protection (`ci` required status check) and `allow_auto_merge`.

```bash
# 1. Inside the factory checkout (or newly cloned template repository):
cd pinata-factory

# 2. Run the idempotent initialization script
./scripts/init.sh
```

*(Alternatively, inside an existing local checkout without a remote yet, run `./scripts/init.sh --create-repo <name>` to create the public GitHub repository and bootstrap it in one step.)*

[`./scripts/init.sh`](scripts/init.sh) is 100% idempotent and safe to re-run at any time without duplicate side effects. It executes 7 distinct steps:
1. Verifies required CLI tools (`git`, `gh` authenticated, `node`, `npx`).
2. Installs/restores all official skills pinned by commit SHA and hash in [`skills-lock.json`](skills-lock.json) into `.agents/skills/`.
3. Creates/updates GitHub repository labels (`agent`, `epic`, `deploy`, `bug`, etc.) via [`./scripts/setup-labels.sh`](scripts/setup-labels.sh).
4. Configures GitHub merge policy via `gh api PATCH` (`allow_auto_merge=true`, `allow_squash_merge=true`, `delete_branch_on_merge=false`) and **Branch protection on `main`** via `gh api PUT` with the required status check **`ci`**. If a repository is private on GitHub Free (`403 / upgrade`), it emits a clear, explicit warning instead of failing silently.
5. Checks optional Grok Bot webhook secrets (`GROK_WEBHOOK_URL`, `GROK_WEBHOOK_AUTH`) via interactive opt-in prompt `[y/N]`. Defaults to local factory mode (`$orchestrate`) with zero mandatory secrets.
6. Verifies or configures model choices: validates existing [`models.yml`](models.yml) using [`validate-models.py`](scripts/validate-models.py) against [`models.allowed.yml`](models.allowed.yml), or runs [`setup-models.sh`](scripts/setup-models.sh) if `models.yml` is missing.
7. Updates the project slug in [`.factory/config.json`](.factory/config.json) and prints the optional T3 Code project registration command.

See [`docs/setup.md`](docs/setup.md) for manual GitHub/Linear setup details and [`AGENTS.md`](AGENTS.md) for the complete agent operating contract.

### Legacy Template Sync (`sync-template.sh`)

For legacy self-contained repositories derived directly from the template before the Hub-and-Spoke architecture:

```bash
./scripts/sync-template.sh                          # Sync from `main` (default)
./scripts/sync-template.sh --ref <ref>              # Sync from a specific branch, tag, or SHA
./scripts/sync-template.sh --target /path/to/repo   # Sync another repo from a template checkout
./scripts/sync-template.sh --dry-run                # Print diff summary without creating a branch/PR
```

```bash
./scripts/sync-template.sh                          # Sync from `main` (default)
./scripts/sync-template.sh --ref <ref>              # Sync from a specific branch, tag, or SHA
./scripts/sync-template.sh --target /path/to/repo   # Sync another repo from a template checkout
./scripts/sync-template.sh --dry-run                # Print diff summary without creating a branch/PR
```

- **First-Time Sync Ready**: If the target repo does not yet have `.factory/template-sync.json`, the script fetches the manifest from the template ref via `gh` auth, uses it to drive the sync, and includes `.factory/template-sync.json` in the synced files.
- **Remote Target (`--target <path>`)**: Can be run from a template checkout against another local repo; both the dirty-tree guard and the template self-guard apply to the target repo rather than the script location.
- **Explicit Manifest ([`.factory/template-sync.json`](.factory/template-sync.json))**: Syncs only managed factory paths (`.factory/template-sync.json`, `.github/workflows/*`, `.github/ISSUE_TEMPLATE/*`, `.github/PULL_REQUEST_TEMPLATE.md`, `scripts/*`, `.agents/agents/*`, `.agents/rules/*`, `.agents/skills/*`, `AGENTS.md`, `skills-lock.json`, `.factory/work-item.schema.json`, `.factory/WORK-ITEM.example.json`) and never touches application code or `.factory/config.json`.
- **Idempotent**: Prints a diff summary and creates no branch or PR when nothing changed.
- **Version Tracking ([`.factory/template-version`](.factory/template-version))**: Records the synced 40-character template commit SHA.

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
   - **Rule 0 (Issue-Anchor Hard Gate)**: Every `$orchestrate` and `$brief` invocation **must be bound to an explicit GitHub issue identifier** (`#<N>` or `<N>`). Invoking with freeform text or an unanchored idea halts immediately. Run `python3 scripts/create_issue.py` (which enforces 100% #219 canonical Task Card structure) to provision the issue on GitHub before running runners.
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
     - **`$orchestrate new [<name>]`**: Interactive project scaffolding wizard that discovers purpose, recommends framework, installs `find-skills` into project source via `npx skills add`, generates valid `.factory.yml`, provisions `.github/ISSUE_TEMPLATE/` and `.github/PULL_REQUEST_TEMPLATE.md` to guarantee Task Card schema adherence, and bootstraps a public GitHub remote.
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
The setup script and CI checks only permit models declared in [`models.allowed.yml`](models.allowed.yml). Presets are `gemini` (default), `claude`, `codex`, and `hybrid`. Roles are mapped to allowed models in [`models.yml`](models.yml). Run `$setup-models`, `./scripts/setup-models.sh --template <name>`, or `./scripts/setup-models.sh --detect` to configure them. Detection reads session directories only and never requires paid API keys.

### Strict Invariants
- **Auditor Must Differ from Builder**: The script refuses identical models, and CI check fails on it.
- **Model Not Available Rule**: If a configured model is unavailable, the factory **stops immediately and informs the user**. No fallback models, no retries.
- **Zero Paid API Keys**: Never requires paid keys (`GEMINI_API_KEY`, `XAI_API_KEY`, `CURSOR_API_KEY`, `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`).
- **Provider presets**: `gemini`, `claude`, `codex`, and `hybrid` use authenticated sessions. The legacy Gemini-only lock is retired (`disallowClaude: false`). Argon, Cursor, and legacy API model ids stay prohibited.
- **Zero Argon Usage**: Argon models are completely retired.

---

## Formal Verification & Structural Linting

Pinata Factory hardens autonomous workflows against recurring mistakes along the `/poteto-mode` ladder:
- **TLA+ / TLC Formal Models (`formal/`)**: Mathematical state-machine models checked in CI via Java 17 Temurin and TLC v1.7.4. Every model is paired with a failing `*_bug_replay.cfg` negative test proving historical failure modes are caught.
- **Factory Linter (`scripts/lint_factory.py`)**: Actionable linter enforcing rules `SUBZERO001` through `SUBZERO009` across code, configuration, agent definitions, and documentation.
- **Generic Hub Skills**: Reusable hub skills for formal verification ([`.agents/skills/formal-verify/SKILL.md`](.agents/skills/formal-verify/SKILL.md)) and structural comment hygiene ([`.agents/skills/no-comments/SKILL.md`](.agents/skills/no-comments/SKILL.md)).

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
│   ├── ui-sdk/                                  # Accessible component composition with ui-sdk
│   ├── select-project/                          # Interactive project intake & remote sync
│   ├── scaffold-project/                        # Greenfield project scaffolding wizard
│   ├── factory-doctor/                          # Factory health audit & transcript retros
│   ├── wayfinder/
│   ├── grill-with-docs/
│   ├── grilling/
│   ├── domain-modeling/
│   ├── to-spec/
│   ├── to-tickets/
│   ├── tdd/
│   ├── poteto-mode/
│   ├── formal-verify/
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
│   ├── init.sh                                  # Idempotent `template init` bootstrap script
│   ├── lint_factory.py                          # Factory linter enforcing SUBZERO001–SUBZERO009
│   ├── memory_store.py                          # Process-safe memory store client with flock
│   ├── merge_risk.py                            # 5-dimension merge risk scorer
│   ├── projects_registry.py                     # Target projects discovery & registry engine
│   ├── routine_maker.py                         # Synthesizes patterns into skill PRs
│   ├── scaffold_project.py                      # Scaffolds projects, installs skills, provisions .github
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
