# Plan: Issue #280 — Adopt Curated `pstack` Engineering Skills and Gated `/reframe`

## Problem Statement

Subzero currently installs only `poteto-mode` and `interrogate` from `cursor/plugins/pstack` at commit `0f77cd5dab1e006de02d6ad221d5620de026473a`. Both skills reference missing `pstack` siblings (`interrogate` delegates to `arena` and `in-your-own-words`; `poteto-mode` references `how`, `architect`, `blast-radius`, `unslop`, `benchmark-checklist`, and `show-me-your-work`), while vague issues lack conceptual reframing during intake/planning. Adopting the full ~60-skill `pstack` bundle would break Subzero's 5 Stage Agents, `models.yml` Gemini-only governance, `no-comments` (`SUBZERO004`), `mattpocock/skills`, and UI/motion stack.

## Solution & Scope (Approved Hybrid Phase 1 + 2 + Gated `/reframe`)

Adopt exactly 9 non-overlapping `cursor/plugins/pstack` skills (`arena`, `in-your-own-words`, `reframe`, `how`, `architect`, `blast-radius`, `unslop`, `benchmark-checklist`, `show-me-your-work`) into `.agents/skills/`, wire gated `/reframe` on the `brief` stop-path (capped to top 3–4 concepts) and primary on-demand in `planner`, wire the new workflows into `planner`, `work`, and `review` Stage Agents + thin skill launchers, and validate against all Subzero governance and linter gates.

## Reconnaissance Findings (Verified Seams & Constraints)

1. **Upstream Pinning Constraint (`0f77cd5...` vs `9e278fe4...`)**:
   - `0f77cd5dab1e006de02d6ad221d5620de026473a` contains 8 of the 9 skills (`arena`, `in-your-own-words`, `how`, `architect`, `blast-radius`, `unslop`, `benchmark-checklist`, `show-me-your-work`) and **does not contain `reframe`** (added in PR #1324 / refined in PR #1326). At `0f77cd5...`, `how` and `architect` also contain hardcoded `grok-4.7-xhigh-fast` and `claude-opus-5-5-xhigh` slugs.
   - Commit `9e278fe4d4ecd8bfe98b1b79bf4be662efb338cc` (matching `main` `ca782ed8b3c2c521cead8e1720d55c3a5dbf2347` under `pstack/`) includes **all 9 skills** and removes hardcoded model slugs from `how/SKILL.md` and `architect/SKILL.md`.
   - **Seam Decision**: Keep `poteto-mode` and `interrogate` pinned at `0f77cd5dab1e006de02d6ad221d5620de026473a` in `scripts/init.sh` and `skills-lock.json` (preserving Subzero's customized `poteto-mode` and `tests/test_init_skills_pinning.py`) and add a second pinned install line in `scripts/init.sh` for the 9 new skills at `9e278fe4d4ecd8bfe98b1b79bf4be662efb338cc` (matching the existing two-SHA precedent for `mattpocock/skills` in `scripts/init.sh:67-68`).
2. **Hardcoded Model Slug Gate (`SUBZERO001` & `scripts/validate_models.py`)**:
   - `8` of the `9` skills at `9e278fe4...` (`in-your-own-words`, `reframe`, `how`, `architect`, `blast-radius`, `unslop`, `benchmark-checklist`, `show-me-your-work`) pass `lint_factory.py` (`SUBZERO001`–`SUBZERO009`) and `validate_models.py:scan_for_hardcoded_slugs()` cleanly.
   - `arena/SKILL.md` (Phase A step 3 and Phase C) contains `claude-fable-5-2-high`, `claude-opus-5-5-high-fast`, `gemini-4-neon-xhigh`, and `~/.cursor/rules/pstack-models.mdc`. Like `.agents/skills/poteto-mode/SKILL.md` (adapted in `#213`), `.agents/skills/arena/SKILL.md` must be adapted locally after installation to resolve runner/judge roles from `models.yml` (`planner`/`builder`/`auditor`/`subagents`) enforcing Gemini-only models and `auditor != builder`.
   - `show-me-your-work` includes `references/decision-log-template.tsv` and `scripts/log.sh` alongside `SKILL.md`; cross-review in Subzero uses `models.yml:auditor` distinct from `models.yml:builder`.
3. **Read-Only `CONTEXT.md` Check (`grill-with-docs`)**:
   - Cross-referenced `CONTEXT.md` read-only: zero contradictions with `Stage Agent`, `Pure Planning Invariant`, `Task Card`, `Model Role`, or `HITL Delivery Gate`.
   - Per `grill-with-docs` rules keeping `CONTEXT.md` free of implementation inventory, the 9 external skill names belong in `SKILLS.md` and `SKILL-INDEX.md` rather than `CONTEXT.md`.
4. **Test Runner & `SUBZERO007` Constraint**:
   - `pytest` is not installed in this environment; CI (`ci.yml:252`) runs `python3 -m unittest discover tests`.
   - New tests in `tests/` must verify YAML frontmatter, file existence, lockfile/init SHA pinning, and linter/validator execution rather than prose-pinning `assertIn` assertions on `.md` bodies (`SUBZERO007`).

## Implementation Plan (Exact Seams & Changes)

### 1. Pin & Install the 9 `pstack` Skills (`scripts/init.sh`, `skills-lock.json`, `.agents/skills/`)
- **Run installer** (during `$work`):
  `npx -y skills add https://github.com/cursor/plugins/tree/9e278fe4d4ecd8bfe98b1b79bf4be662efb338cc/pstack --skill arena in-your-own-words reframe how architect blast-radius unslop benchmark-checklist show-me-your-work -y`
- **Verify `skills-lock.json`**:
  - Ensure all 9 entries exist under `"skills"` with `"source": "cursor/plugins"`, `"ref": "9e278fe4d4ecd8bfe98b1b79bf4be662efb338cc"`, `"sourceType": "github"`, `"skillPath": "pstack/skills/<name>/SKILL.md"`, and `"computedHash"`.
  - Ensure `poteto-mode` and `interrogate` preserve `"ref": "0f77cd5dab1e006de02d6ad221d5620de026473a"`, and `mattpocock/skills` entries preserve their existing `"ref"` SHAs (restore `"ref"` fields if `npx skills add` strips them).
- **Update `scripts/init.sh` (`install_official_skills_fallback`, lines 66–70)**:
  - Keep line 69 pinning `poteto-mode interrogate` at `0f77cd5dab1e006de02d6ad221d5620de026473a`.
  - Add line 70 pinning `arena in-your-own-words reframe how architect blast-radius unslop benchmark-checklist show-me-your-work` at `9e278fe4d4ecd8bfe98b1b79bf4be662efb338cc`.
- **Adapt `.agents/skills/arena/SKILL.md`**:
  - Replace hardcoded `claude-*`/`gemini-*` model slugs and `~/.cursor/rules/pstack-models.mdc` in Phase A.3 and Phase C with `models.yml` role resolution (`builder`, `planner`, `auditor`, `subagents`) enforcing Gemini-only selection and `auditor != builder` for cross-judging.
  - Ensure `show-me-your-work/scripts/log.sh` retains executable permissions.

### 2. Wire Gated `/reframe` into `brief` (`.agents/agents/brief.md`, `.agents/skills/brief/SKILL.md`)
- **`.agents/agents/brief.md`**:
  - Add `reframe` to frontmatter `skills:` list.
  - Update `## Operating Protocol` step 5 (`Fast-Path vs. Stop Gate`):
    - **Fast-Path**: Complete task cards (`Goal`, `Done when`, `Don't touch`, zero `CONTEXT.md` contradictions) bypass `reframe` completely and normalize immediately via `python3 scripts/brief.py --issue <N>`.
    - **Stop-Gate Path Only**: When the task card is incomplete/vague/contradictory (or `/reframe` is explicitly requested), invoke `reframe` scoped strictly to the **top 3–4 concepts** folded directly into the 3–4 clarifying questions before saving `.factory/briefs/<N>.md` as `Awaiting César's response` and stopping.
- **`.agents/skills/brief/SKILL.md`** (< 5 KB):
  - Mirror the stop-path-only gated `reframe` rule in step 5 to stay synchronized with `.agents/agents/brief.md` (ADR 0004).
- **Do not touch `scripts/brief.py`**: keep deterministic fast-path normalization and `tests/test_brief_phase.py` unchanged.

### 3. Wire On-Demand Skills into `planner`, `work`, and `review`
- **`.agents/agents/planner.md` & `.agents/skills/planner/SKILL.md`** (< 5 KB):
  - Add `reframe`, `how`, and `architect` to frontmatter `skills:` and `## Dynamic Sub-Skill Loading`:
    - `reframe`: Primary on-demand before `grill-with-docs` / `domain-modeling` on fuzzy specs, epics (`epic_planner`), or explicit `/reframe` requests (runs on `models.yml:planner` `xhigh`).
    - `how`: On-demand read-only subsystem architecture walkthrough before changing code.
    - `architect`: On-demand interface/module shape sketching for boundary-crossing changes (`arena` for contested designs).
  - Preserve `wayfinder`, gated `grill-with-docs`, `domain-modeling`, `interface-engineering`, `to-spec`, `to-tickets`, and Pure Planning Invariant.
- **`.agents/agents/work.md` & `.agents/skills/work/SKILL.md`** (< 5 KB):
  - Add `blast-radius` and `unslop` to frontmatter `skills:` and `## Operating Protocol` step 3 (`Sub-Skill Loading`) strictly on-demand (and note `benchmark-checklist` for perf measurements and `show-me-your-work` for multi-phase decision trails).
  - Keep `tdd` first, keep `poteto-mode` playbook loading on-demand, and explicitly preserve Subzero's `no-comments` (`SUBZERO004`) as the authoritative comment-hygiene skill.
- **`.agents/agents/review.md` & `.agents/skills/review/SKILL.md`** (< 5 KB):
  - Add `arena` and `in-your-own-words` to frontmatter `skills:` and document under `interrogate` that `interrogate` resolves `arena` and `in-your-own-words` locally on `models.yml:auditor` (`auditor != builder`).

### 4. Catalog & Changelog (`SKILLS.md`, `SKILL-INDEX.md`, `CHANGELOG.md`)
- **`SKILLS.md`**:
  - Under **Tier 2: Discovery, Scoping & Product Modeling**, add `reframe`, `how`, `architect`, `in-your-own-words` with valid `[SKILL.md](.agents/skills/<name>/SKILL.md)` links.
  - Under **Tier 5: Code Construction, TDD & Verification**, add `arena`, `blast-radius`, `unslop`, `benchmark-checklist`, `show-me-your-work` with valid `[SKILL.md](.agents/skills/<name>/SKILL.md)` links, noting `no-comments` remains authoritative (`SUBZERO004`).
- **`SKILL-INDEX.md`**:
  - Add the 9 skills to sections `B. Core Planning Skills` (`reframe`, `how`, `architect`), `C. Core Build Skills` (`blast-radius`, `unslop`, `benchmark-checklist`, `show-me-your-work`), and `D. Core Review & Audit Skills` (`arena`, `in-your-own-words`), preserving all existing assertions in `tests/test_shared_rules_and_skill_index.py`.
- **`CHANGELOG.md`**:
  - Insert entry under `## [Unreleased]` -> `### Added` via `python3 scripts/update_changelog.py --type feat --issue 280 --summary "Adopt 9 curated pstack engineering skills and gated /reframe across Stage Agents"`.

### 5. Automated Tests (`tests/test_init_skills_pinning.py`, `tests/test_pstack_adoption.py`)
- **`tests/test_init_skills_pinning.py`**:
  - Extend assertions to verify all 9 newly adopted `pstack` skills in `skills-lock.json` pin a 40-char SHA `ref` (`9e278fe4d4ecd8bfe98b1b79bf4be662efb338cc`) matching `scripts/init.sh`, zero floating `tree/main` URLs, and all 9 `SKILL.md` files exist on disk.
- **`tests/test_pstack_adoption.py`** (structural / `SUBZERO007`-compliant):
  - Verify all 9 installed `SKILL.md` files exist with YAML `name` matching directory name (`show-me-your-work/scripts/log.sh` + `references/decision-log-template.tsv` present).
  - Verify excluded colliding skills (`setup-pstack`, `reflect`, `create-skill`, `cursor-team-kit`) are absent and Subzero skills (`no-comments`, `ship`, `orchestrate`, `brief`, `planner`, `work`, `review`, `tdd`, `wayfinder`, `grill-with-docs`, `interface-engineering`) remain intact.
  - Parse YAML frontmatter of `.agents/agents/{brief,planner,work,review}.md` via `yaml.safe_load` to verify exact `skills:` wiring (`reframe` on `brief`; `reframe`, `how`, `architect` on `planner`; `blast-radius`, `unslop` on `work`; `arena`, `in-your-own-words`, `interrogate` on `review`) and verify runner `SKILL.md` files stay `< 5 KB`.
  - Run `validate_models.scan_for_hardcoded_slugs` / `lint_factory.run_lint` (`SUBZERO001`, `SUBZERO006`, `SUBZERO008`) on `.agents/`, `SKILLS.md`, and `SKILL-INDEX.md`.

## Out of Scope / Don't Touch
- Do not modify `models.yml` or alter Gemini-only / `auditor != builder` invariants.
- Do not install colliding `pstack` skills (`setup-pstack`, `pstack/no-comments`, `reflect`, `create-skill`, `cursor-team-kit` hooks).
- Do not remove or replace `mattpocock/skills`, `interface-engineering`, `emilkowalski/skills`, or `raphaelsalaja/skills`.
- Do not overwrite `.agents/skills/poteto-mode/` (keep Subzero's customized `0f77cd5...` copy).
- Do not auto-merge (ADR 0001: `WAIT FOR CÉSAR`), never use `--delete-branch`, never post issue/PR comments.

## Verification Plan (to record in `artifacts/280/test-evidence.txt`)
1. `python3 scripts/validate-models.py`
2. `python3 scripts/lint_factory.py`
3. `python3 scripts/lint_factory.py --rules SUBZERO001,SUBZERO006,SUBZERO008 .agents SKILLS.md SKILL-INDEX.md`
4. `python3 -m unittest -v tests/test_init_skills_pinning.py tests/test_pstack_adoption.py tests/test_five_runners_pipeline.py tests/test_planner_runner.py tests/test_work_runner.py tests/test_review_runner.py tests/test_shared_rules_and_skill_index.py tests/test_lint_factory.py tests/test_models.py`
5. `python3 -m unittest discover tests` (note: pre-existing macOS `/tmp` vs `/private/tmp` symlink discrepancy in `test_complete_issue_normalizes_without_questions` when `TMPDIR` is under `/tmp/...` should be noted if triggered by runner environment).
