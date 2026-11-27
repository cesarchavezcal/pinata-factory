# Plan: Issue #295 — Clean product repos, exploratory chat, retired template install

No questions, starting build.

**Parent epic**: #290 (this is the final `deploy` sub-issue). One plan. No new sub-issues.

**Risk**: high. This edits `AGENTS.md`, `.agents/rules/factory.md`, `.agents/agents/`, and `.agents/skills/`. **HITL Delivery Gate: merge verdict is `WAIT FOR CÉSAR`. Never auto-merge.**

**Grill**: not opened. `docs/planning/handoff-pinata-factory-ux/README.md` and `docs/planning/✅_decision-log-pinata-factory-ux.md` already settle the glossary notes. Codex symlink discovery stays an open handoff question and is out of scope here. Glossary terms are recorded below and in `CONTEXT.md`. No new ADR; the decision log already records the toolbelt tradeoff.

## Problem Statement

Product repositories are still created like template clones: `scaffold_framework_project` copies hub `.github/` templates and runs a bulk skill install, Rule 0 mints a GitHub issue before anyone can think out loud, and `AGENTS.md` / `.agents/rules/factory.md` / `.factory/config.json` / `scripts/init.sh` still tell contributors to `gh repo create --template cesarchavezcal/pinata-factory`. The README still leads with hub bootstrap and legacy template sync.

## Solution

A new product repo is a **Clean Product Repo** under `~/Projects/<app>` with `.factory.yml` and a 5-line `AGENTS.md`, registered in `~/.pinata-factory/projects.json`. **Exploratory chat** needs no issue. Planner and work mint a canonical #219 issue, then refuse application edits until that `#N` and an approved plan exist. Template cloning is hub maintenance only. The README leads with **zero-terminal** install across the **three engines and three wrappers**.

## User Stories

1. As a contributor starting a product, I want a standalone repo with only the factory contract files, so the repo is not a copy of the hub.
2. As a PM or designer, I want to frame an idea and update `CONTEXT.md` or `design.md` before any issue exists, so discovery does not create tracker ceremony.
3. As a contributor who says they are ready to build, I want the factory to mint a canonical issue and plan before any application edit, so traceability starts at the build boundary.
4. As a maintainer of the hub, I want `init.sh` and `sync-template.sh` to stay available for hub maintenance, so they are not the default way to create a product repo.
5. As a new contributor, I want the README to show the zero-terminal journey and the system blueprint, so I do not start from a template-clone quick start.
6. As César, I want this PR to wait for me, so edits to `AGENTS.md` and `.agents/` are not auto-merged, and I want the PR to close both #295 and #290.

## Glossary decisions

| Term | Decision |
| :--- | :--- |
| Global Factory | One machine-wide Pinata Factory install shared by every product repo. Not a per-repo template. |
| Clean Product Repo | Standalone git repo whose factory contract is `.factory.yml` plus a minimal `AGENTS.md`. |
| Zero-terminal | Harness chat is the front door. The CLI is not the product install. |
| Three engines and three wrappers | Engines: Antigravity, Claude, Codex. Wrappers: T3 Code, Conductor, Paseo. Wrappers inherit the engines. |
| Exploratory chat | Framing before an issue. May touch `CONTEXT.md` and `design.md`. Mints nothing. No application code. |
| Inner Factory Loop | Starts at an anchored `agent`-labeled issue. Exploratory chat is before the loop. |
| Brief | Stage 1 artifact `.factory/briefs/<N>.md` only. `docs/planning/✅_brief-pinata-factory-ux.md` is a design write-up, not a Brief. |

`CONTEXT.md` is updated with these terms. Model allowlist stays the #296 gemini/grok presets. Naming Claude as an install engine in the README does not allowlist Claude models.

## Implementation Decisions

### Slice 1 — Clean scaffold (no blockers)

`scripts/scaffold_project.py`:

- `scaffold_framework_project`: when `destination_parent` is omitted, use `Path.home() / "Projects"`. `main()` `--dir` default becomes that same path (stop defaulting to `.`).
- Refuse the run when `target_dir` resolves inside `ROOT_DIR` (the factory checkout). Raise before creating directories, copying anything, or calling `install_project_skills` / `sync_project_templates`. A scaffold aimed at the hub must not nest a product checkout in the hub.
- Still run the framework CLI and still write `.factory.yml` through `generate_factory_config` (validated by `validate_adapter_config`).
- Write this 5-line `AGENTS.md` into the new repo (blank lines count):

```text
# AGENTS.md

This repository is a Clean Product Repo. Pinata Factory runs from the Global Factory, not from files copied into this repo.

Domain language belongs in `CONTEXT.md`. Design intent belongs in `design.md`.
```

- Do not call `install_project_skills` or `sync_project_templates` from `scaffold_framework_project`. Leave both functions in the module so hub-maintenance callers and their direct unit tests still work. They are not the default product path.
- After the directory and contract files exist, register with `projects_registry.add_project(target_dir, registry_path=Path.home() / ".pinata-factory" / "projects.json", name=project_name)`. Add a `registry_path` argument on `scaffold_framework_project` so tests can point at a temp file. `dry_run=True` writes neither the repo files nor the registry.
- Do not change `detect_framework` or `load_project_adapter`. `add_project` may keep calling `detect_framework` as it does today.

`.agents/skills/scaffold-project/SKILL.md`: default location `~/Projects/<app>`; contract files are `.factory.yml` and the 5-line `AGENTS.md`; remove the automatic `npx skills add` step and the automatic `.github/` template copy; registration target is `~/.pinata-factory/projects.json`. At most two clarifying questions (name and app type), matching the journey.

`.agents/skills/select-project/SKILL.md` Path C only: drop "Project Skills Installation" from the automatic 5-step list, and point registration at `~/.pinata-factory/projects.json` instead of `.factory/projects.json`.

### Slice 2 — Exploratory chat, then anchor (after slice 1 only because both touch operating rules; the scaffold code does not block this)

Same Rule 0 text in `AGENTS.md` (critical invariants item 1) and `.agents/rules/factory.md` (critical invariants item 1):

- **Exploratory chat** (PM framing, Designer ideation, `CONTEXT.md` / `design.md`) proceeds with no issue id and mints nothing. No application code.
- Entering `$planner` or `$work` without `#N` auto-mints a canonical #219 issue via `scripts/create_issue.py` (`--title`, `--summary`, `--why`, `--plan`, `--done-when`, `--dont-touch`, `--open-questions`, Mexico City signature) and anchors that `#N` before continuing.
- The Stage 1 **Brief** still requires `#N`. Run `$brief` only after the mint. `scripts/brief.py` (`main`, `--issue` required, `Rule 0 Violation` exit) and `scripts/factory_runner.py` (`parse_args` `--issue` required, `run_cli` unanchored return) stay strict. Exploratory chat must not call them.
- Application code edits are refused until that `#N` exists and `artifacts/<id>/plan.md` is approved. `$planner` still writes zero application code.

Mirror that split in:

- `.agents/agents/orchestrate.md` Rule 0 and `.agents/skills/orchestrate/SKILL.md` section "STEP 0" item 1. Freeform text is exploratory, not an immediate `create_issue.py`.
- `.agents/agents/brief.md` and `.agents/skills/brief/SKILL.md`: `$brief` is the normalizer for an existing `#N`, not the discovery chat.
- `.agents/agents/planner.md` and `.agents/skills/planner/SKILL.md`: missing `#N` means mint, then plan. Still zero application code and zero commits.
- `.agents/agents/work.md` and `.agents/skills/work/SKILL.md`: refuse edits when `#N` is missing or `plan.md` is missing. Minting is not approval to code.

`tests/test_orchestrate_gate.py`: replace the single halt status. `validate_orchestrate_input` (or a renamed `classify_factory_entry`) returns:

- `ANCHORED` when the prompt is `#N`, `N`, or `issue/N` (keep the three existing anchored tests).
- `MINT_AND_ANCHOR` when the prompt is a planner/work handoff with no id (`$planner`, `$work`, `ready to build`). Action is `scripts/create_issue.py`. No application edits until a plan exists.
- `EXPLORATORY` for other freeform text (`the brief`, empty string, `integrate ui-sdk into interface-engineering`). No `gh issue create`. Update the three tests that currently expect `HALT_UNANCHORED`.

Do not loosen `tests/test_brief_phase.py` or `tests/test_factory_runner.py` Rule 0 failures. Those CLIs stay anchored.

### Slice 3 — Retire template install (blocked by slice 2 only where both edit `factory.md`)

`.agents/rules/factory.md` section "0. Working Repository Creation & Bootstrap": replace the `--template cesarchavezcal/pinata-factory` mandate. New product repos come from `scaffold_project.py` / `$select-project new` under `~/Projects/<app>`. `./scripts/init.sh` bootstraps the hub checkout only. Public remotes stay the default when a remote is created (`workingRepoVisibility` remains `public`); that is not template cloning.

`AGENTS.md`: add the same product-repo sentence next to Rule 0 so the operating contract cannot be read as "clone the template." Do not edit the model-allowlist paragraph (Claude/GPT prohibition for **models** stays).

`.factory/config.json`: remove `repository.templateRepo`. Keep `repository.workingRepoVisibility`.

`scripts/init.sh`: replace the `gh repo create <name> --public --template cesarchavezcal/pinata-factory --clone` instructions (the echoes around the missing-origin hint, the public-repo hint, and the private-template warning) with a deprecation line that points at `python3 scripts/scaffold_project.py` / `$select-project new` and `~/Projects/<app>`. Keep the hub init steps.

`scripts/sync-template.sh`: header comment only. State that the script is hub-only maintenance and is not the default product-repo install. Do not change sync behavior. Leave `.factory/template-sync.json` `templateRepo` in place so hub sync still has a source.

`tests/test_projects_registry.py` `test_root_registry_and_configs_use_pinata_factory_identity`: assert `"templateRepo" not in config_data["repository"]`. Keep the `template-sync.json` assertion.

`README.md` Quick Start: stop leading with template init and the duplicated `sync-template.sh` block. Move `init.sh` and `sync-template.sh` under a "Hub maintenance" heading. Update the Rule 0 paragraph (today: every `$orchestrate` and `$brief` must already have `#N`) to the exploratory-then-mint split.

### Slice 4 — README journeys and completed-doc prefix (after slices 1–3, same PR)

Rewrite the top of `README.md` from the planning docs, without claiming the Phase 2 installer or Phase 3 worktree move already shipped:

- Opening: **Global Factory** plus **Clean Product Repo**, **zero-terminal**, **three engines and three wrappers**. Keep the zero-paid-API-key invariant. Do not say the factory is "Claude-free" as the product identity. Do not say Claude models are allowlisted.
- Adapt the contributor flowchart from `docs/planning/✅_journey-pinata-factory-ux.md` ("Screen-by-Screen Flow") and the service blueprint from `docs/planning/✅_blueprint-pinata-factory-system.md` ("Service blueprint"). Shorten the seven journey steps to one paragraph each. Point at those docs for the full failure modes.
- State the scaffold contract: `~/Projects/<app>`, `.factory.yml`, 5-line `AGENTS.md`, no copied `.github/` templates, no bulk skill install, registry at `~/.pinata-factory/projects.json`. Missing `.factory.yml` still degrades to `project_adapter.py` zero-config detection (do not reimplement it).

After the README matches those docs, prefix the completed UX planning docs with `✅_` and fix links that cite the old names, including links inside `docs/planning/handoff-pinata-factory-ux/README.md`:

- `docs/planning/✅_journey-pinata-factory-ux.md`
- `docs/planning/✅_blueprint-pinata-factory-system.md`
- `docs/planning/✅_brief-pinata-factory-ux.md`
- `docs/planning/✅_global-factory-ux-and-skill-tiering.md`
- `docs/planning/✅_decision-log-pinata-factory-ux.md`
- this file, `docs/planning/✅_295-clean-product-repo.md`

Do not prefix the handoff directory itself. Do not rewrite historical changelog lines or archived plans.

Record the user-facing change with `scripts/update_changelog.py` under `## [Unreleased]` before the implementation commit.

## Testing Decisions

Test external behavior. Prior art: `tests/test_scaffold_project.py`, `tests/test_orchestrate_gate.py`, `tests/test_projects_registry.py`.

Slice 1, in `tests/test_scaffold_project.py`:

- `test_scaffold_framework_project_runs_cli`: keep the `.factory.yml` assertion. Assert `AGENTS.md` equals the 5-line text. Assert `.github/` does not exist. Assert no `subprocess` command starts with `npx` and contains `skills`.
- New test: omitted destination parent resolves under `Path.home() / "Projects"` (patch `Path.home`).
- New test: `destination_parent` inside the factory `ROOT_DIR` raises and leaves the hub tree without a nested product checkout.
- New test: a successful scaffold calls `add_project` (or writes the temp registry) with the project path and name. `dry_run` does not create `~/.pinata-factory/projects.json`.
- Keep `test_sync_project_templates_*` and `test_install_project_skills_*` as direct-function tests.

Slice 2: the three freeform cases in `tests/test_orchestrate_gate.py` expect `EXPLORATORY`. Add one `MINT_AND_ANCHOR` case. Anchored cases stay.

Slice 3: `tests/test_projects_registry.py` as above. `tests/test_sync_template.py` should still pass with the header-only deprecation (it asserts `templateRepo` on the synced manifest, not on `config.json`).

Commands:

```bash
python3 scripts/lint_factory.py
python3 -m unittest tests.test_scaffold_project tests.test_orchestrate_gate tests.test_brief_phase tests.test_factory_runner tests.test_projects_registry tests.test_sync_template
python3 -m unittest discover -s tests
```

Doc check (no new test harness): README contains the zero-terminal install, the clean product repo contract, both adapted Mermaid diagrams, and the exploratory-then-mint rule. Completed planning docs listed above carry the `✅_` prefix. PR body contains `Closes #295` and `Closes #290`. No issue or PR comments.

## Don't touch

- `scripts/project_adapter.py` (`detect_framework`, `load_project_adapter`, zero-config when `.factory.yml` is missing).
- `--delete-branch` on merge. `delivery.deleteBranchOnMerge` stays false.
- GitHub issue or PR comments. Questions stay in the thread final message.
- Application code edits with no anchored `#N` and no approved plan. `$planner` still cannot commit or edit application code.
- Auto-merge. This PR modifies `.agents/` and `AGENTS.md`. Verdict is `WAIT FOR CÉSAR`.
- `models.yml`, `models.allowed.yml`, `models.templates.yml`, and the model-allowlist prohibition in `AGENTS.md`.
- Phase 2 installer/plugin manifests, Phase 3 `WorktreeManager` path and `factory_runner.py` wiring, and skill pruning (#291).
- Deleting `scripts/init.sh` or `scripts/sync-template.sh`.
- New sub-issues. #295 is the only implementation issue.

## Out of Scope

- Whether Codex discovers symlinked skill directories (handoff open question).
- A custom web or desktop app.
- Changing `scripts/brief.py` or `scripts/factory_runner.py` to accept freeform prompts.
- Provider presets named `claude` or `codex`.

## PR

Use `.github/PULL_REQUEST_TEMPLATE.md`:

- `## Why`
- `## What changed`
- `## How it was tested` (lint, unit tests, scaffold smoke, rule check, doc check, models from `models.yml`)
- `Closes #295`
- `Closes #290`

Squash-merge only after César approves. Never pass `--delete-branch`.

## Further Notes

Wayfinder found no remaining decision fog for this deploy issue, so no wayfinder map and no child tickets. `to-tickets` slices live in this plan only.
