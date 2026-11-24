# Plan Specification: Issue #282 — Rename Project & Repository to Pinata Factory (`pinata-factory`)

**Issue**: [#282](https://github.com/cesarchavezcal/subzero-agent-factory/issues/282)
**Status**: Ready for Build (`$work`)
**Risk Tier**: `high-risk` (touches `AGENTS.md`, `.agents/`, `.factory/`, `.github/workflows/ci.yml`, `scripts/` -> HITL Delivery Gate -> `WAIT FOR CÉSAR`)

---

## Problem Statement

The autonomous factory hub repository still identifies itself as `subzero-agent-factory` (**Subzero Agent Factory**, codename **Subzero**) across root operating contracts, `.factory/` configuration and schemas, `.agents/` rules/agents/skills, `.github/` templates and workflows, `docs/` guides and the GitHub Pages dashboard, Python/Bash automation `scripts/`, and `tests/`. Carrying stale project names and repository slugs creates drift across scaffolding, template sync, project selection, changelog generation, and operational dashboards.

## Solution

Rebrand all active in-repo identity references from `subzero-agent-factory` / **Subzero Agent Factory** (**Subzero**) to **`pinata-factory`** / **Pinata Factory** in one cohesive PR (`Closes #282`), while preserving historical provenance (`docs/adr/`, past `CHANGELOG.md` entries, `.factory/briefs/`, `.factory/runs/`, `.factory/memory/`, archived artifacts, and past planning docs) and stable CLI linter rule codes (`SUBZERO001`–`SUBZERO009`). Keep the live GitHub repository slug unchanged until **after** César reviews and merges the PR under the HITL Delivery Gate, then execute the post-merge runbook (`gh repo rename pinata-factory` + `git remote set-url origin`).

---

## Resolved Decisions (All Open Questions Closed)

1. **Display Name & Slug**: **Pinata Factory** (`pinata-factory`), schema domain `https://pinata.factory/schemas/interface-manifest.json`, GitHub slug `cesarchavezcal/pinata-factory`.
2. **GitHub Rename Timing**: **After PR merge**. Do not rename the GitHub repository mid-PR; follow the post-merge runbook after `WAIT FOR CÉSAR` approval and squash merge.
3. **External Dispatcher & Spoke Repos**: **Out of scope** for `#282`.
4. **`CONTEXT.md` Timing**: Included verbatim below and applied during **`$work`** (not mutated during `$planner`) so every rename edit lands cleanly in the implementation PR.

---

## Replacement Rules & Special Cases

Apply semantic replacements rather than blind global search-and-replace:

| Source Pattern | Target Replacement | Notes |
| :--- | :--- | :--- |
| `cesarchavezcal/subzero-agent-factory` | `cesarchavezcal/pinata-factory` | GitHub owner/repo slug and URLs across active configs, scripts, docs, dashboard, schemas, tests |
| `subzero-agent-factory` | `pinata-factory` | Local cache path, project registry ID, Hub selector strings, `init.sh` app slug check, audit prompt, docs |
| `Subzero Agent Factory (Codename: Subzero)` / `Codename: Subzero` | `Pinata Factory` / `Pinata Factory (\`pinata-factory\`)` | Drop legacy `Codename: Subzero` subtitle |
| `Subzero Agent Factory` / `Subzero` (prose/brand) | `Pinata Factory` | Avoid "the Pinata Factory" awkward articles where clean; use `Pinata Factory` directly |
| `https://subzero.factory/schemas/interface-manifest.json` | `https://pinata.factory/schemas/interface-manifest.json` | Schema URI in `docs/interface-engineering/` and `tests/test_interface_engineering_e2e.py` |
| `README.md` lines 7–8 (`Subzero Cost`, `Cold Autonomous Precision`) | `Zero-Cost Invariant`, `Autonomous Precision` | Replace ice-themed puns with direct technical terminology; never write "Pinata Factory Cost" |
| `SUBZERO001`–`SUBZERO009` rule IDs | **Preserve unchanged** | Stable CLI `--rules`, JSON `rule_id`, and `scripts/lint_factory.py` internal contract; update surrounding prose only (`Pinata Factory structural linter`, `Keep Pinata Factory's no-comments (SUBZERO004)`) |
| `Grok Bot Agent Factory` legacy headers | **Leave out of scope** | Pre-Subzero legacy comments in untouched files (`models.yml:1`, `models.allowed.yml:1`, etc.) are excluded to avoid noisy churn on protected model files |

---

## Reconnaissance Inventory (`git grep -ni "subzero"`)

Full repository audit identified **159 tracked files** (plus untracked `.factory/briefs/282.md`): **65 active files** (61 requiring edits + 4 rule-ID-only files) and **94 historical files** to preserve untouched.

### A. Active Files to Update (61 Files)

#### 1. Root Docs & Operating Contracts (7 Files)
| File | Exact Changes |
| :--- | :--- |
| `AGENTS.md` | Line 1: `# AGENTS.md — Subzero Agent Factory (Codename: Subzero)` -> `# AGENTS.md — Pinata Factory (\`pinata-factory\`)`. |
| `CONTEXT.md` | **Apply in `$work` (do not edit during `$planner`)**:<br>- Line 3: `Canonical glossary and domain model for \`subzero-agent-factory\` (Codename: **Subzero**). Implementation details, scratchpads, and execution specs belong elsewhere.` -> `Canonical glossary and domain model for \`pinata-factory\` (**Pinata Factory**). Implementation details, scratchpads, and execution specs belong elsewhere.`<br>- Line 79: `embedded in the Subzero Agent Factory that guides agents` -> `embedded in Pinata Factory that guides agents`. |
| `MEMORY.md` | Line 1: `Subzero Factory Persistent Memory` -> `Pinata Factory Persistent Memory`.<br>Line 3: `Subzero Agent Factory.` -> `Pinata Factory.`.<br>Line 46: `Subzero maintains` -> `Pinata Factory maintains`. |
| `README.md` | Line 1: `# Subzero Agent Factory (Codename: Subzero)` -> `# Pinata Factory (\`pinata-factory\`)`.<br>Line 5: `> **Codename: Subzero**` -> `> **Pinata Factory (\`pinata-factory\`)**`.<br>Line 7: `* **Subzero Cost**:` -> `* **Zero-Cost Invariant**:`.<br>Line 8: `* **Cold Autonomous Precision**:` -> `* **Autonomous Precision**:`.<br>Line 14: `Subzero operates primarily` -> `Pinata Factory operates primarily`.<br>Line 18: `configured for Subzero:` -> `configured for Pinata Factory:`.<br>Line 48: `cesarchavezcal/subzero-agent-factory` -> `cesarchavezcal/pinata-factory`.<br>Line 52: `cd subzero-agent-factory` -> `cd pinata-factory`.<br>Line 99: `The Subzero Agent Factory software development lifecycle` -> `The Pinata Factory software development lifecycle`.<br>Line 174: `Subzero hardens autonomous workflows` -> `Pinata Factory hardens autonomous workflows`.<br>Lines 176 & 254: preserve `SUBZERO001`–`SUBZERO009`. |
| `SKILL-INDEX.md` | Line 1: `# Subzero Skill Index (\`SKILL-INDEX.md\`)` -> `# Pinata Factory Skill Index (\`SKILL-INDEX.md\`)`.<br>Line 3: `**Subzero Agent Factory**` -> `**Pinata Factory**`.<br>Line 42: preserve `SUBZERO004`. |
| `SKILLS.md` | Line 1: `# SKILLS.md — Subzero Agent Factory Skill Catalog` -> `# SKILLS.md — Pinata Factory Skill Catalog`.<br>Line 23: `connected to Subzero.` -> `connected to Pinata Factory.`.<br>Lines 85 & 88: preserve `SUBZERO004`. |
| `CHANGELOG.md` | Line 3: `Subzero Agent Factory` -> `Pinata Factory`.<br>Preserve lines 11–155 (historical entries). Append `#282` entry under `## [Unreleased]` via `python3 scripts/update_changelog.py --summary "Rename project and repository references from subzero-agent-factory to pinata-factory" --type chore --issue 282 --repo cesarchavezcal/pinata-factory`. |

#### 2. `.factory/` Configs & Schemas (7 Files)
| File | Exact Changes |
| :--- | :--- |
| `.factory/config.json` | Line 8: `"templateRepo": "cesarchavezcal/subzero-agent-factory"` -> `"templateRepo": "cesarchavezcal/pinata-factory"`. |
| `.factory/template-sync.json` | Line 2: `"templateRepo": "cesarchavezcal/subzero-agent-factory"` -> `"templateRepo": "cesarchavezcal/pinata-factory"`. |
| `.factory/projects.json` | Lines 4–8: update `"id"` to `"cesarchavezcal-pinata-factory"`, `"name"` to `"Pinata Factory"`, `"path"` to `"/Users/cesaradalbertochavezcalderon/Personal/pinata-factory"`, `"repo_url"` to `"https://github.com/cesarchavezcal/pinata-factory.git"`, `"repo_slug"` to `"cesarchavezcal/pinata-factory"`. |
| `.factory/schemas/lesson.schema.json` | Line 3: `$id` `cesarchavezcal/subzero-agent-factory` -> `cesarchavezcal/pinata-factory`. |
| `.factory/schemas/patterns.schema.json` | Line 3: `$id` `cesarchavezcal/subzero-agent-factory` -> `cesarchavezcal/pinata-factory`. |
| `.factory/schemas/projects-registry.schema.json` | Line 4: `in Subzero Agent Factory` -> `in Pinata Factory`. |
| `.factory/schemas/run.schema.json` | Line 3: `$id` `cesarchavezcal/subzero-agent-factory` -> `cesarchavezcal/pinata-factory`. |

#### 3. `.agents/` Agents, Rules & Skills (10 Files + 3 Rule-ID-Only Preserved)
| File | Exact Changes |
| :--- | :--- |
| `.agents/agents/orchestrate.md` | Lines 3, 22: `Subzero Agent Factory` -> `Pinata Factory`. |
| `.agents/agents/routine-maker.md` | Line 19: `the Subzero Agent Factory` -> `Pinata Factory`. |
| `.agents/agents/work.md` | Line 32: `Keep Subzero's **`no-comments`** (`SUBZERO004`)` -> `Keep Pinata Factory's **`no-comments`** (`SUBZERO004`)` (keep `SUBZERO004`). |
| `.agents/rules/factory.md` | Line 3: `Subzero Agent Factory (Subzero)` -> `Pinata Factory (\`pinata-factory\`)`.<br>Line 6: `# Subzero Agent Factory Rules (Codename: Subzero)` -> `# Pinata Factory Rules`.<br>Line 8: `**Subzero Agent Factory**` -> `**Pinata Factory**`.<br>Line 20: `cesarchavezcal/subzero-agent-factory` -> `cesarchavezcal/pinata-factory`. |
| `.agents/skills/factory-doctor/SKILL.md` | Line 8: `for Subzero.` -> `for Pinata Factory.`. |
| `.agents/skills/interface-engineering/SKILL.md` | Line 8: `in the Subzero Agent Factory.` -> `in Pinata Factory.`. |
| `.agents/skills/plan-epic/SKILL.md` | Line 66: `Subzero Task Card schema:` -> `Pinata Factory Task Card schema:`. |
| `.agents/skills/scaffold-project/SKILL.md` | Lines 8, 46, 60: `the Subzero Agent Factory` / `Subzero's` -> `Pinata Factory` / `Pinata Factory's`. |
| `.agents/skills/select-project/SKILL.md` | Lines 14, 26, 41: `subzero-agent-factory` -> `pinata-factory`. |
| `.agents/skills/setup-models/SKILL.md` | Lines 3, 8: `Subzero Agent Factory` / `the Subzero Agent Factory` -> `Pinata Factory`. |
| *Rule-ID-only (no prose changes)* | `.agents/skills/formal-verify/SKILL.md` (`SUBZERO001`), `.agents/skills/no-comments/SKILL.md` (`SUBZERO004`), `.agents/skills/work/SKILL.md` (`SUBZERO004`). |

#### 4. `.github/` Templates & Workflows (3 Files)
| File | Exact Changes |
| :--- | :--- |
| `.github/ISSUE_TEMPLATE/bug.yml` | Line 9: `### Subzero Agent Factory — Bug Ingestion` -> `### Pinata Factory — Bug Ingestion`. |
| `.github/ISSUE_TEMPLATE/task-card.yml` | Line 9: `### Subzero Agent Factory — Task Card Ingestion` -> `### Pinata Factory — Task Card Ingestion`. |
| `.github/workflows/ci.yml` | Line 116: `- name: Run Ruff, strict Mypy, and Subzero Factory Linter` -> `- name: Run Ruff, strict Mypy, and Pinata Factory Linter` (keep job/check name `ci` untouched). |

#### 5. `docs/` Guides & Dashboard (8 Files)
| File | Exact Changes |
| :--- | :--- |
| `docs/external-factory-guide.md` | Line 86: `Subzero maintains` -> `Pinata Factory maintains`. |
| `docs/five-runners-design.md` | Lines 4, 11, 25, 52: `Subzero Agent Factory` / `Subzero factory hub` / `Subzero hub` -> `Pinata Factory` / `Pinata Factory hub`. |
| `docs/index.html` | Line 6: `<title>Pinata Factory — Operational Dashboard</title>`.<br>Line 222: `<h1>Pinata Factory</h1>`.<br>Line 223: `<p>pinata-factory • Operational Performance & Run Metrics</p>`.<br>Line 308: `Pinata Factory` + `https://github.com/cesarchavezcal/pinata-factory` links.<br>Line 319: `'https://raw.githubusercontent.com/cesarchavezcal/pinata-factory/main/.factory/runs/runs.jsonl'`. |
| `docs/interface-engineering/examples.md` | Lines 34, 90: `https://subzero.factory/schemas/interface-manifest.json` -> `https://pinata.factory/schemas/interface-manifest.json`. |
| `docs/interface-engineering/methodology.md` | Lines 3, 196, 202: `the Subzero Agent Factory` / `Subzero runs` / `Subzero target projects` -> `Pinata Factory` / `Pinata Factory runs` / `Pinata Factory target projects`.<br>Line 174: `https://pinata.factory/schemas/interface-manifest.json`. |
| `docs/merge-policy.md` | Line 3: `**Subzero Agent Factory**` -> `**Pinata Factory**`. |
| `docs/setup.md` | Lines 3, 146: `cesarchavezcal/subzero-agent-factory` -> `cesarchavezcal/pinata-factory`. |
| `docs/shared-rules.md` | Lines 3, 47: `**Subzero Agent Factory**` / `Subzero 3-tier` -> `**Pinata Factory**` / `Pinata Factory 3-tier`. |

#### 6. `scripts/` Tooling (13 Files)
| File | Exact Changes |
| :--- | :--- |
| `scripts/brief.py` | Line 239: default fallback URL `https://github.com/cesarchavezcal/pinata-factory/issues/{issue_num}`. |
| `scripts/create_issue.py` | Lines 2, 172: `Subzero Agent Factory` / `Subzero` -> `Pinata Factory`. |
| `scripts/factory_doctor.py` | Lines 3, 164, 190: `Subzero` / `Subzero Factory Doctor` -> `Pinata Factory` / `Pinata Factory Doctor`. |
| `scripts/factory_runner.py` | Line 313: `hub_slug: str = "cesarchavezcal/pinata-factory"`. |
| `scripts/init.sh` | Line 64: `/tmp/pinata-factory-npm-cache`.<br>Lines 108, 138, 177, 179: `cesarchavezcal/pinata-factory`.<br>Line 267: `appSlug !== "pinata-factory"`. |
| `scripts/lint_factory.py` | Line 2 docstring & line 971 argparse description -> `Pinata Factory`. **Preserve** `SUBZERO001`–`SUBZERO009` rule IDs, `RULES`, `PR1_CI_ACTIVE_RULES`, and `_check_subzero001`–`_check_subzero009`. |
| `scripts/projects_registry.py` | Line 326: `Subzero Agent Factory` -> `Pinata Factory`. |
| `scripts/record_retro.py` | Lines 3, 136: `Subzero` / `Subzero Retro Memory Store` -> `Pinata Factory` / `Pinata Factory Retro Memory Store`. |
| `scripts/run_audit.py` | Line 186: `on subzero-agent-factory.` -> `on pinata-factory.`. |
| `scripts/scaffold_project.py` | Lines 260, 408: `Subzero factory_daemon.py` / `Subzero Agent Factory.` -> `Pinata Factory factory_daemon.py` / `Pinata Factory.`. |
| `scripts/select_project.py` | Lines 35, 37, 47, 71: `subzero-agent-factory` -> `pinata-factory`; `cesarchavezcal/subzero-agent-factory` -> `cesarchavezcal/pinata-factory`. |
| `scripts/sync-template.sh` | Lines 3, 20, 181: `cesarchavezcal/subzero-agent-factory` -> `cesarchavezcal/pinata-factory`. |
| `scripts/update_changelog.py` | Lines 2, 76: `Pinata Factory`, fallback `cesarchavezcal/pinata-factory`. |

#### 7. `tests/` Fixtures & Assertions (13 Files + `test_lint_factory.py` Preserved)
| File | Exact Changes |
| :--- | :--- |
| `tests/simulate_outer_loop.py` | Lines 47, 64, 81: `cesarchavezcal/pinata-factory`. |
| `tests/test_brief_phase.py` | Lines 99, 129, 157: `cesarchavezcal/pinata-factory`; add contract test verifying omitted `url` defaults to `https://github.com/cesarchavezcal/pinata-factory/issues/<N>`. |
| `tests/test_create_issue.py` | Lines 109, 113: `cesarchavezcal/pinata-factory`. |
| `tests/test_dashboard_page.py` | Line 23 comment -> `Pinata Factory branding`; line 25 -> `self.assertIn("Pinata Factory — Operational Dashboard", html)`; assert `cesarchavezcal/pinata-factory` links & `runs.jsonl` raw URL. |
| `tests/test_evaluate_run.py` | Lines 29, 58: `cesarchavezcal/pinata-factory`. |
| `tests/test_evaluator.py` | Lines 27, 50, 81, 136: `cesarchavezcal/pinata-factory`. |
| `tests/test_factory_runner.py` | Line 147: `https://github.com/cesarchavezcal/pinata-factory.git` (asserting Hub push rejection). |
| `tests/test_interface_engineering_e2e.py` | Line 87: `https://pinata.factory/schemas/interface-manifest.json`. |
| `tests/test_memory_store.py` | Line 43: `cesarchavezcal/pinata-factory`. |
| `tests/test_notify_grok.py` | Line 117: `cesarchavezcal/pinata-factory#42`. |
| `tests/test_pstack_adoption.py` | Line 33: `PRESERVED_FACTORY_SKILLS`; line 120: `test_excluded_colliding_skills_absent_and_factory_skills_preserved`; line 130: `Preserved Pinata Factory skill`; line 213/219: rename `subzero006_violations` -> `link_violations` (keep `SUBZERO001`..`SUBZERO008` rule IDs). |
| `tests/test_select_project.py` | Lines 98, 125: `Path("/Users/test/Personal/pinata-factory")`; assert `FACTORY_HUB_PROJECT` / `format_project_options` / `parse_selected_option` resolve `pinata-factory`. |
| `tests/test_update_changelog.py` | Lines 39, 46, 47, 106: `cesarchavezcal/pinata-factory`; test `get_repo_slug()` fallback returns `cesarchavezcal/pinata-factory` in a non-git temp dir. |
| `tests/test_lint_factory.py` | Preserve `SUBZERO001`–`SUBZERO009` rule checks cleanly. |

---

### B. Historical / Don't Touch Files to Preserve

- `docs/adr/*` (ADRs `0001`–`0004` preserve original architectural history).
- `CHANGELOG.md` past release entries (`## [2026-11-05]` and already-landed historical `#37..#280` links under `## [Unreleased]`).
- `.factory/briefs/*` (`214.md`–`282.md`).
- `.factory/runs/runs.jsonl`, `.factory/memory/lessons.jsonl`, `.factory/memory/patterns.json`.
- `artifacts/archive/*` (54 matched files) and `artifacts/poteto-hardening/*` (6 matched files).
- Prior planning records: `docs/planning/poteto_hardening_plan.md`, `docs/planning/pstack_migration_plan.md`, `docs/planning/✅_audit_agents_definitions_plan.md`, `docs/planning/✅_docs_and_memory_alignment_plan.md`.
- `models.yml` and `models.allowed.yml` (protected model registries; zero model or role changes).
- Stable linter rule IDs `SUBZERO001`–`SUBZERO009` (no breaking CLI/JSON rule-code rename).
- External Grok Bot dispatcher configs outside this repository and separate spoke repositories (out of scope).

---

## Implementation & Testing Seams (TDD Plan)

### 1. Test Seam Constraints (`SUBZERO007` & CI Compliance)
- **Zero Markdown Prose-Pinning**: Per `SUBZERO007` in `scripts/lint_factory.py`, new or modified unit tests in `tests/` must **never** read `*.md` files to assert prose strings via `assertIn`/`assertRegex`. All new assertions must exercise executable Python functions (`verify_push_destination`, `parse_selected_option`, `get_repo_slug`, `generate_brief`), JSON config/schema files (`.factory/config.json`, `.factory/template-sync.json`, `.factory/projects.json`, `.factory/schemas/*.schema.json`), or `docs/index.html` (`test_dashboard_page.py`).
- **Runner Size Invariant**: Keep `.agents/skills/{brief,planner,work,review,ship}/SKILL.md` `< 5120` bytes and `orchestrate/SKILL.md` `< 6144` bytes (`tests/test_five_runners_pipeline.py`).
- **Strict Typing & Lint**: `scripts/lint_factory.py` and `tests/test_lint_factory.py` must stay green under `ruff check` and `mypy --strict --explicit-package-bases` (`.github/workflows/ci.yml`).
- **Executable Bits**: Preserve `+x` permissions on all executable scripts (`scripts/init.sh`, `scripts/sync-template.sh`, `scripts/lint_factory.py`, etc.).

### 2. Red -> Green TDD Sequence for `$work`
1. **Red (Update Assertions + Add New Identity Contract Tests First)**:
   - Update existing test expectations (`test_dashboard_page.py`, `test_factory_runner.py`, `test_select_project.py`, `test_update_changelog.py`, `test_pstack_adoption.py`, `test_interface_engineering_e2e.py`, plus URL fixtures in `test_brief_phase.py`, `test_create_issue.py`, `test_evaluate_run.py`, `test_evaluator.py`, `test_memory_store.py`, `test_notify_grok.py`, `simulate_outer_loop.py`).
   - Add targeted contract tests (e.g., in `test_select_project.py`, `test_update_changelog.py`, `test_brief_phase.py`, `test_dashboard_page.py`, and `.factory/*.json` config/schema assertions in `test_projects_registry.py` or `test_sync_template.py`) that fail against the pre-rename `subzero-agent-factory` code/configs.
   - Run `python3 -m unittest tests/test_dashboard_page.py tests/test_factory_runner.py tests/test_select_project.py tests/test_update_changelog.py tests/test_brief_phase.py` and observe expected Red failures before modifying implementation/config files.
2. **Green (Apply Categorized Renames Across Active Files)**:
   - Apply exact updates to root docs (`AGENTS.md`, `CONTEXT.md`, `MEMORY.md`, `README.md`, `SKILL-INDEX.md`, `SKILLS.md`, `CHANGELOG.md` line 3), `.factory/`, `.agents/`, `.github/`, `docs/`, and `scripts/`.
   - Append `#282` changelog entry via `python3 scripts/update_changelog.py --summary "Rename project and repository references from subzero-agent-factory to pinata-factory" --type chore --issue 282 --repo cesarchavezcal/pinata-factory`.
3. **Full Verification Suite**:
   - `python3 -m unittest discover tests` (primary CI test command)
   - `pytest` (if available in env, or `python3 -m pytest`)
   - `ruff check scripts/lint_factory.py tests/test_lint_factory.py tests/test_formal_smoke.py`
   - `mypy --strict --explicit-package-bases scripts/lint_factory.py tests/test_lint_factory.py tests/test_formal_smoke.py`
   - `python3 scripts/lint_factory.py` and `python3 scripts/lint_factory.py --rules SUBZERO001,SUBZERO004,SUBZERO006,SUBZERO007,SUBZERO008`
   - `python3 scripts/validate_models.py`
   - `python3 scripts/score_pr.py --check-model`
   - `python3 scripts/run_log.py validate`
   - `bash -n scripts/init.sh && bash -n scripts/sync-template.sh`
   - `python3 scripts/brief.py --issue 282 --check`
   - **Zero-Stale-Reference Audit**:
     Run `git grep -ni "subzero" -- ':!docs/adr/' ':!.factory/briefs/' ':!.factory/runs/' ':!.factory/memory/' ':!artifacts/' ':!docs/planning/'` (plus check untracked files) and verify **every** remaining match is strictly either:
     1. A preserved historical entry line in `CHANGELOG.md` (lines 11–155), OR
     2. A stable `SUBZERO001`–`SUBZERO009` linter rule ID (or internal `_check_subzero001..009` / `test_subzero*` symbol).

---

## HITL Delivery Gate & Post-Merge Runbook

Because PR `#282` modifies `AGENTS.md`, `.agents/`, `.factory/`, `.github/workflows/ci.yml`, and `scripts/`, `scripts/classify_pr_risk.py` classifies it as **`high-risk`** under ADR 0001:
- PR body must use `.github/PULL_REQUEST_TEMPLATE.md` (`## Why`, `## What changed`, `## How it was tested`, `Closes #282`), zero `Refs #N`, and explicit verdict **`WAIT FOR CÉSAR`** (no auto-merge, no `--delete-branch`, no PR/issue comments).

### Post-Merge Runbook (Executed Manually After PR Merge)
1. Rename the GitHub repository (preserving **PRIVATE** template visibility):
   ```bash
   gh repo rename pinata-factory -R cesarchavezcal/subzero-agent-factory --yes
   ```
2. Update local git `origin` remote URL across active hub clones:
   ```bash
   git remote set-url origin https://github.com/cesarchavezcal/pinata-factory.git
   git fetch origin
   ```
3. Verify GitHub Pages (`https://github.com/cesarchavezcal/pinata-factory/settings/pages`) renders `docs/index.html` cleanly from `main`.
4. *(Out of scope for `#282`, handled separately if needed)*: Update external Grok Bot dispatcher config and downstream spoke `.factory/template-sync.json` files when ready.
