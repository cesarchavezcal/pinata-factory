# Changelog

All notable changes to Pinata Factory will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed
- Point the global installer skill-list test at the renamed Tier 1 planning doc ([#306](https://github.com/cesarchavezcal/pinata-factory/issues/306)).
- Keep the global host install scoreable without naming a forbidden model.
- Keep project-layer skill names in the index and stop the init fallback from reinstalling the removed grilling skill ([#291](https://github.com/cesarchavezcal/pinata-factory/issues/291)).
- Close audit proof, unverified findings, T3 prompt-echo, and merge verdict bypasses ([#201](https://github.com/cesarchavezcal/subzero-agent-factory/issues/201)).
- Move verify-pinata out of hub to target repo and add generic vs project-specific skill placement rule ([#193](https://github.com/cesarchavezcal/subzero-agent-factory/issues/193)).
- Fix `scripts/factory_doctor.py` reading tool-call arguments from `args` (with `arguments` fallback) to eliminate false loops ([#191](https://github.com/cesarchavezcal/subzero-agent-factory/issues/191)).
- Resolve real session UUID folder names instead of `.system_generated` in `scripts/factory_doctor.py` ([#191](https://github.com/cesarchavezcal/subzero-agent-factory/issues/191)).
- Prevent double-counting transcripts in `find_transcripts` when compact and full versions exist ([#191](https://github.com/cesarchavezcal/subzero-agent-factory/issues/191)).
- Reset `in_plan_mode` after planning phase completes so implementation writes are not flagged as violations ([#191](https://github.com/cesarchavezcal/subzero-agent-factory/issues/191)).
- Ensure `python3 scripts/evaluate_run.py --help` works without `PYTHONPATH=.` ([#191](https://github.com/cesarchavezcal/subzero-agent-factory/issues/191)).

### Changed
- Describe the shipped global install and external worktrees in the README how-to ([#306](https://github.com/cesarchavezcal/pinata-factory/issues/306)).
- Clean product repos are scaffolded with a factory contract instead of a hub template clone, and exploratory chat can frame work before an issue is minted ([#295](https://github.com/cesarchavezcal/pinata-factory/issues/295)).
- Prune the hub to the 41 Tier 1 skills, drop the ship lockfile collision, and route feature and bug work through orchestrate ([#291](https://github.com/cesarchavezcal/pinata-factory/issues/291)).
- Rename project and repository references from subzero-agent-factory to pinata-factory ([#282](https://github.com/cesarchavezcal/pinata-factory/issues/282)).
- Clean allowlist, single-source config, and enforce role safety (poteto PR 2 of 9) ([#278](https://github.com/cesarchavezcal/subzero-agent-factory/issues/278)).
- Migrate routine-maker and factory/interface-engineering rules to .agents/ and retire .cursor directory ([#273](https://github.com/cesarchavezcal/subzero-agent-factory/issues/273)).
- Rename $plan runner skill to $planner to eliminate verb collisions with plan mode ([#255](https://github.com/cesarchavezcal/subzero-agent-factory/issues/255)).
- Repoint $plan, $work, $orchestrate, $select-project, SKILL-INDEX.md, and documentation to interface-engineering ([#243](https://github.com/cesarchavezcal/subzero-agent-factory/issues/243)).

### Removed
- Remove obsolete impeccable and design-director skill trees, unused cursor agents, and lockfile entries ([#243](https://github.com/cesarchavezcal/subzero-agent-factory/issues/243)).

### Added
- Add factory use to write a product-repo contract and register the repo ([#310](https://github.com/cesarchavezcal/pinata-factory/issues/310)).
- Add factory setup and factory update commands that refresh the machine-wide install ([#308](https://github.com/cesarchavezcal/pinata-factory/issues/308)).
- Keep task worktrees outside any git repo, stop CLI exit from deleting them, and wire remote mirrors plus verification fallback ([#293](https://github.com/cesarchavezcal/pinata-factory/issues/293)).
- Add scripts/global_factory_setup.py so Pinata Factory can be installed once from a chat prompt without a terminal ([#294](https://github.com/cesarchavezcal/pinata-factory/issues/294)).
- Land the Pinata Factory UX handoff in docs/planning so #291 can read the 41-skill and 42-skill lists ([#299](https://github.com/cesarchavezcal/pinata-factory/issues/299)).
- Add switchable gemini, grok, and gemini-grok model templates with optional advisory extra_review ([#296](https://github.com/cesarchavezcal/pinata-factory/issues/296)).
- Adopt 9 curated pstack engineering skills and gated /reframe across Stage Agents ([#280](https://github.com/cesarchavezcal/subzero-agent-factory/issues/280)).
- Formal-Verify and no-comments generic hub skills, Subzero factory linter (SUBZERO001-SUBZERO009), and TLA+ smoke verification in CI ([#275](https://github.com/cesarchavezcal/subzero-agent-factory/pull/275)).
- Hardened all 7 Stage Agent definitions in `.agents/agents/` with verbose working rules, negative constraints, and strict tool boundaries ([#275](https://github.com/cesarchavezcal/subzero-agent-factory/pull/275)).
- Canonical 6-part TaskCard schema and Pure Planning Invariant entries in CONTEXT.md ([#275](https://github.com/cesarchavezcal/subzero-agent-factory/pull/275)).
- Automated regression test and CI validation for executable bit enforcement on factory scripts ([#275](https://github.com/cesarchavezcal/subzero-agent-factory/pull/275)).
- Migrate orchestrate and five runners to .agents/agents/*.md with thin skill launchers and integrate grill-with-docs ([#271](https://github.com/cesarchavezcal/subzero-agent-factory/issues/271)).
- Easy model switching via roles, models.yml, and guided setup-models ([#219](https://github.com/cesarchavezcal/subzero-agent-factory/issues/219)).
- Enforce Rule 0 Issue-Anchor hard gate on $orchestrate and $brief intake to prevent unanchored prompt drift ([#259](https://github.com/cesarchavezcal/subzero-agent-factory/issues/259)).
- Integrate ui-sdk skill into interface-engineering and component evolution pipeline ([#258](https://github.com/cesarchavezcal/subzero-agent-factory/issues/258)).
- Synchronize remote default branch on project selection intake in `scripts/select_project.py` with `--pull`/`--no-pull` flags ([#254](https://github.com/cesarchavezcal/subzero-agent-factory/issues/254)).
- Programmatic issue generation and runner stage guards for Gemini models ([#260](https://github.com/cesarchavezcal/subzero-agent-factory/issues/260)).
- Author interface-engineering end-to-end examples, multi-stack adaptation guide, and entry points with project test coverage ([#242](https://github.com/cesarchavezcal/subzero-agent-factory/issues/242)).
- Author interface-audit skill for multidimensional interface audits with strict discovery-first separation ([#241](https://github.com/cesarchavezcal/subzero-agent-factory/issues/241)).
- Update Quick Start to Hub-and-Spoke architecture, document project scaffolding and selection, and fix init.sh step indexing ([#244](https://github.com/cesarchavezcal/subzero-agent-factory/issues/244)).
- Author interface-validation and design-system-governance skills for multi-tier validation and human-gated design system changes ([#240](https://github.com/cesarchavezcal/subzero-agent-factory/issues/240)).
- Author interface-composition and component-evolution skills for pragmatic layout assembly and component gap governance ([#239](https://github.com/cesarchavezcal/subzero-agent-factory/issues/239)).
- Author component-discovery and interface-planning skills for registry/codebase component search and journey deconstruction ([#238](https://github.com/cesarchavezcal/subzero-agent-factory/issues/238)).
- Author interface-engineering orchestrator and interface-init skills with selective loading and greenfield/brownfield support ([#237](https://github.com/cesarchavezcal/subzero-agent-factory/issues/237)).
- Author shared interface engineering methodology and contracts document (`docs/interface-engineering/methodology.md`) defining vocabulary, decision rules, and schemas ([#236](https://github.com/cesarchavezcal/subzero-agent-factory/issues/236)).
- Deliver Five Runner Skills Architecture ($brief -> $plan -> $work -> $review -> $ship), thin $orchestrate coordinator, central shared rules, and skill index ([#216](https://github.com/cesarchavezcal/subzero-agent-factory/issues/216)).
- Add comprehensive integration tests for the five runner skills pipeline and handoff contracts ([#226](https://github.com/cesarchavezcal/subzero-agent-factory/issues/226)).
- Implement standalone $ship runner skill with merge-risk scoring and strict auto-merge gate ([#224](https://github.com/cesarchavezcal/subzero-agent-factory/issues/224)).
- Implement standalone $review runner skill with runtime verification and risk-gated audit ([#223](https://github.com/cesarchavezcal/subzero-agent-factory/issues/223)).
- Implement standalone $work runner skill with tdd and targeted poteto-mode loading ([#222](https://github.com/cesarchavezcal/subzero-agent-factory/issues/222)).
- Implement standalone $plan runner skill with deferred sub-skill loading ([#221](https://github.com/cesarchavezcal/subzero-agent-factory/issues/221)).
- Author shared rules file and central skill index for the five runner skills architecture ([#220](https://github.com/cesarchavezcal/subzero-agent-factory/issues/220)).
- Add cheap $brief pre-prompt phase before $orchestrate ([#214](https://github.com/cesarchavezcal/subzero-agent-factory/issues/214)).
- Auto-archive merged artifacts/<id>/ into artifacts/archive/<id>/ via post-merge workflow and pre-flight sweep ([#209](https://github.com/cesarchavezcal/subzero-agent-factory/issues/209)).
- Route plan and build artifacts to target project repository and carry planning artifacts into worktrees ([#208](https://github.com/cesarchavezcal/subzero-agent-factory/issues/208)).
- Persist context.md and plan.md in artifacts/<id>/ during $orchestrate plan and enable wayfinder, to-spec, and to-tickets skills ([#203](https://github.com/cesarchavezcal/subzero-agent-factory/issues/203)).
- Consolidate docs/pages-setup.md into docs/setup.md, trim setup duplication, and fix README/dashboard links ([#204](https://github.com/cesarchavezcal/subzero-agent-factory/issues/204)).
- Add merge-risk scoring (alignment, impact, verification, rollback, monitoring) to merge verdict ([#196](https://github.com/cesarchavezcal/subzero-agent-factory/issues/196)).
- Run pstack interrogate skill as independent Phase 4b adversarial audit ([#195](https://github.com/cesarchavezcal/subzero-agent-factory/issues/195)).
- Auto-sync and auto-close parent epics upon sub-issue PR merge when all checklist sub-issues are closed ([#191](https://github.com/cesarchavezcal/subzero-agent-factory/issues/191)).

### Changed
- Refactor $orchestrate into thin five-runner pipeline dispatcher and decommission legacy run-epic skill ([#225](https://github.com/cesarchavezcal/subzero-agent-factory/issues/225)).
- Cut token usage — risk-gated audit, 1 retry, models.yml as single source, Gemini-only models ([#213](https://github.com/cesarchavezcal/subzero-agent-factory/issues/213)).
- Switch factory Gemini roles to Gemini 4 Hydrogen (builder/planners `gemini-4-hydrogen-high`, scorer `gemini-4-hydrogen-low`), remove hardcoded Grok defaults, and configure auditor as `gemini-3.8-flash-high` ([#198](https://github.com/cesarchavezcal/subzero-agent-factory/issues/198)).
- Fix doc and code drift from factory briefing (fallback models, stale reviewer setup links, repo rename, daemon dry-run flag) ([#180](https://github.com/cesarchavezcal/subzero-agent-factory/issues/180)).
- Wire project selection intake, workspace boundary guards, and active project fallback into runner and documentation ([#150](https://github.com/cesarchavezcal/subzero-agent-factory/issues/150)).
- Implement interactive project selector module, skill, and workspace boundary guard ([#149](https://github.com/cesarchavezcal/subzero-agent-factory/issues/149)).
- Implement project registry and discovery engine with schema validation and fallback scanning ([#148](https://github.com/cesarchavezcal/subzero-agent-factory/issues/148)).
### Fixed
- Sync .github issue templates to pinata-website and standardize issues #30-#34 ([#139](https://github.com/cesarchavezcal/subzero-agent-factory/issues/139)).
### Added
- Enforce explicit Merge verdict in final reports and PR bodies computed from risk classification, CI, and audit proof ([#189](https://github.com/cesarchavezcal/subzero-agent-factory/issues/189)).
- Add verify-pinata skill and final-report step checklist ([#185](https://github.com/cesarchavezcal/subzero-agent-factory/issues/185)).
- Add CI proof-file gate and separate grok-4.7 audit thread ([#184](https://github.com/cesarchavezcal/subzero-agent-factory/issues/184)).
- Hard-require poteto/verify steps, proof-linked PRs, and one auditor rule ([#183](https://github.com/cesarchavezcal/subzero-agent-factory/issues/183)).
- Create factory-doctor skill and orchestrator routing ([#172](https://github.com/cesarchavezcal/subzero-agent-factory/issues/172)).
- Implement atomic retro memory store and pattern indexer in .factory/memory/ ([#171](https://github.com/cesarchavezcal/subzero-agent-factory/issues/171)).
- Implement CLI collector and deterministic transcript scorer ([#170](https://github.com/cesarchavezcal/subzero-agent-factory/issues/170)).
- Wire SKILLS.md and MEMORY.md into AGENTS.md intake loop ([#169](https://github.com/cesarchavezcal/subzero-agent-factory/issues/169)).
- Establish canonical factory MEMORY.md system and .factory/memory/ directory ([#168](https://github.com/cesarchavezcal/subzero-agent-factory/issues/168)).
- Create canonical factory SKILLS.md knowledge catalog ([#167](https://github.com/cesarchavezcal/subzero-agent-factory/issues/167)).
- Enshrine plan-mode-read-only, interactive-grill-protocol, and assume-inquiry invariants ([#166](https://github.com/cesarchavezcal/subzero-agent-factory/issues/166)).
- Enshrine orchestrate-plan-to-production hard gate invariant ([#161](https://github.com/cesarchavezcal/subzero-agent-factory/issues/161), [#162](https://github.com/cesarchavezcal/subzero-agent-factory/pull/162)).
- Enshrine orchestrate-preflight-grill scoping gate invariant ([#163](https://github.com/cesarchavezcal/subzero-agent-factory/issues/163), [#164](https://github.com/cesarchavezcal/subzero-agent-factory/pull/164)).
- Target repository changelog recording and remote push verification ([#157](https://github.com/cesarchavezcal/subzero-agent-factory/issues/157)).
- Adapt project selector and design director for in-workspace staging ([#156](https://github.com/cesarchavezcal/subzero-agent-factory/issues/156)).
- In-workspace staging path and git isolation in factory runner ([#155](https://github.com/cesarchavezcal/subzero-agent-factory/issues/155)).
- Add design-director meta-skill for dual-track impeccable prompt orchestration ([#145](https://github.com/cesarchavezcal/subzero-agent-factory/issues/145)).
- Document scaffold template provisioning and outer-loop self-improvement in README.md.
- Formalize outer-loop retrospective evaluator rule and mandate Task Card schema in plan-epic ([#140](https://github.com/cesarchavezcal/subzero-agent-factory/issues/140)).
- Provision GitHub issue and PR templates during project scaffolding ([#138](https://github.com/cesarchavezcal/subzero-agent-factory/issues/138)).
- Configure model settings for Gemini, Grok, and Cursor models (cursor-small) ([#135](https://github.com/cesarchavezcal/subzero-agent-factory/issues/135), [#136](https://github.com/cesarchavezcal/subzero-agent-factory/pull/136)).
- Interactive wizard orchestrator skill ( new) and documentation ([#131](https://github.com/cesarchavezcal/subzero-agent-factory/issues/131)).
- Automated github repo bootstrap, labels, and webhook wiring for project scaffolding ([#130](https://github.com/cesarchavezcal/subzero-agent-factory/issues/130)).
- Framework CLI runner, project-source skills installer, and .factory.yml generator ([#129](https://github.com/cesarchavezcal/subzero-agent-factory/issues/129)).
- Make Grok Bot webhook dispatch optional and decouple default agent label from issue templates ([#126](https://github.com/cesarchavezcal/subzero-agent-factory/issues/126)).
- Rebrand and rename template repository to subzero-agent-factory (Codename: Subzero) ([#124](https://github.com/cesarchavezcal/subzero-agent-factory/issues/124)).
- Install Impeccable UI/UX skill and automate changelog updates on PR merge in $orchestrate ([#122](https://github.com/cesarchavezcal/subzero-agent-factory/issues/122), [#123](https://github.com/cesarchavezcal/subzero-agent-factory/pull/123)).
- Adopted [Conventional Branch](https://conventionalbranch.org/) specification (`scripts/validate_conventions.py`), establishing `<type>/<issue>-<description>` branch naming alongside Conventional Commits and standardized PR titles ([#94](https://github.com/cesarchavezcal/subzero-agent-factory/issues/94)).
- Added test suite `tests/test_conventional_branch.py` verifying branch prefixes, character rules, commit formatting, and PR titles.
- Enforced branch and PR title validation in `.github/workflows/ci.yml`.
- Free text request intake for `$run-epic` (`scripts/find_or_create_issue.py`), enabling execution from natural language prompts with automated matching, task card generation, and duplicate prevention via hidden idempotency markers ([#89](https://github.com/cesarchavezcal/subzero-agent-factory/issues/89)).
- Unit test suite `tests/test_find_or_create_issue.py` verifying matching precedence, unclear request rejection, task card validation, and duplicate avoidance.
- Updated `.agents/skills/run-epic/SKILL.md`, `AGENTS.md`, and `docs/setup.md` with documented dry-run walkthroughs and intake rules.

## [2026-11-05] — Factory Overhaul & Autonomous Governance

### Added

#### Task Card Ingestion & Validation
- Added structured YAML task card template (`.github/ISSUE_TEMPLATE/task-card.yml`) enforcing mandatory `Goal`, `Done when`, and `Don't touch` fields ([#37](https://github.com/cesarchavezcal/subzero-agent-factory/pull/37)).
- Enforced task card validation across `AGENTS.md` and autonomous agent skills ([#44](https://github.com/cesarchavezcal/subzero-agent-factory/pull/44)).

#### Run Log System & Audit Trail
- Defined run log JSON schema (`.factory/schemas/run.schema.json`) with `.gitattributes` union merge strategy for parallel branch safe appending ([#47](https://github.com/cesarchavezcal/subzero-agent-factory/pull/47)).
- Implemented concurrency-safe append helper `scripts/run_log.py` using `fcntl.flock` on `.factory/runs/.runs.lock` ([#47](https://github.com/cesarchavezcal/subzero-agent-factory/pull/47)).
- Wired run log recording into agent lifecycle and documented in `AGENTS.md` ([#49](https://github.com/cesarchavezcal/subzero-agent-factory/pull/49)).
- Expanded run log schema to record autonomous PR review outcomes, review rounds, and reviewer models ([#79](https://github.com/cesarchavezcal/subzero-agent-factory/pull/79)).

#### Three-Tier Risk Merge Policy & PR Classifier
- Built diff risk classifier script `scripts/classify_pr_risk.py` with unit tests evaluating lines changed and protected paths ([#48](https://github.com/cesarchavezcal/subzero-agent-factory/pull/48)).
- Added CI workflow `.github/workflows/risk-classifier.yml` for automatic `low-risk`, `normal`, and `high-risk` labeling ([#50](https://github.com/cesarchavezcal/subzero-agent-factory/pull/50)).
- Documented merge rules and branch protection setup in `docs/merge-policy.md` ([#52](https://github.com/cesarchavezcal/subzero-agent-factory/pull/52)).
- Refined high-risk classification criteria and test coverage for security and infrastructure protection ([#77](https://github.com/cesarchavezcal/subzero-agent-factory/pull/77)).

#### Autonomous Epic Runner
- Created `$run-epic` orchestrator skill (`.agents/skills/run-epic/SKILL.md`) to run entire initiatives sequentially without Grok Bot ([#51](https://github.com/cesarchavezcal/subzero-agent-factory/pull/51)).
- Integrated manual routing in `AGENTS.md`, `docs/setup.md`, and CI verification ([#53](https://github.com/cesarchavezcal/subzero-agent-factory/pull/53)).

#### PR Template Standardization
- Enforced concise 4-section PR template (`## Why`, `## What changed`, `## How it was tested`, `Closes #N`) in `.github/PULL_REQUEST_TEMPLATE.md` ([#54](https://github.com/cesarchavezcal/subzero-agent-factory/pull/54)).
- Strictly prohibited `Refs #` directives across PR templates and agent skills to ensure automatic issue closing upon merge ([#55](https://github.com/cesarchavezcal/subzero-agent-factory/pull/55)).

#### T3 PR Scorer
- Added `scorer` model role (`gemini-3.8-flash-low`) to `models.yml` and `models.allowed.yml` with setup script validation ([#62](https://github.com/cesarchavezcal/subzero-agent-factory/pull/62)).
- Implemented zero-paid-API-key PR diff scoring module `scripts/score_pr.py` integrating score rationale into PR bodies and run logs ([#75](https://github.com/cesarchavezcal/subzero-agent-factory/pull/75)).
- Added CI workflow `.github/workflows/verify-run-log.yml` to validate run log formatting on pull requests ([#85](https://github.com/cesarchavezcal/subzero-agent-factory/pull/85)).

#### Factory Analytics Dashboard
- Created run log parser and metric calculation engine in `scripts/generate_dashboard.py` calculating throughput, failure rates, intervention frequencies, and average scores ([#63](https://github.com/cesarchavezcal/subzero-agent-factory/pull/63)).
- Deployed responsive static HTML/JS dashboard at `docs/index.html` with GitHub Pages setup instructions ([#73](https://github.com/cesarchavezcal/subzero-agent-factory/pull/73)).

#### Autonomous PR Reviewer Agent
- Created `review-pr` skill and automated review submission script `scripts/submit_review.py` supporting autonomous `APPROVE` or `REQUEST_CHANGES` verdicts ([#78](https://github.com/cesarchavezcal/subzero-agent-factory/pull/78)).
- Integrated autonomous review gates into `implement-ticket`, `fix-bug`, and `run-epic` execution loops ([#80](https://github.com/cesarchavezcal/subzero-agent-factory/pull/80)).
- Documented branch ruleset and GitHub App configuration in `docs/merge-policy.md` ([#81](https://github.com/cesarchavezcal/subzero-agent-factory/pull/81)).

#### Design, Motion & Animation Skills Integration
- Pinned and normalized upstream skill permissions in `skills-lock.json` ([#74](https://github.com/cesarchavezcal/subzero-agent-factory/pull/74)).
- Documented UI/UX, motion, and animation skills across lifecycle phases in `AGENTS.md` ([#76](https://github.com/cesarchavezcal/subzero-agent-factory/pull/76)).
- Mandated `break-ui` and visual parity checks in Phase 4a runtime verification playbooks ([#82](https://github.com/cesarchavezcal/subzero-agent-factory/pull/82)).
- Configured Grok auditor instructions for restraint and animation audits in Phase 4b ([#84](https://github.com/cesarchavezcal/subzero-agent-factory/pull/84)).
