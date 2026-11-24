# Implementation Plan: Migrating to `pstack` Skills (Hybrid Architecture)

> **Status**: Approved for Build (Issue [#280](https://github.com/cesarchavezcal/subzero-agent-factory/issues/280)) — canonical Stage 2 spec in [`artifacts/280/plan.md`](../../artifacts/280/plan.md).

## Goal Description

Migrate Subzero Agent Factory's engineering execution and analysis skills onto a curated **`cursor/plugins/pstack`** skill layer—closing the broken dependencies inside `poteto-mode` and `interrogate` and adding 9 curated `pstack` engineering workflows (`arena`, `in-your-own-words`, `reframe`, `how`, `architect`, `blast-radius`, `unslop`, `benchmark-checklist`, `show-me-your-work`)—**without** breaking Subzero's governance, 5 Stage Agents, Gemini-only `models.yml`, or UI/design stack.

> [!IMPORTANT]
> **Why Hybrid Instead of a 100% Replacement?**
> Replacing Subzero's entire skill set with `pstack` would break 4 core invariants:
> 1. **Stage Agent Pipeline & Rule 0**: `pstack` has no concept of `brief -> planner -> work -> review -> ship`, issue anchoring, or `artifacts/<id>/` handoffs.
> 2. **Model & Audit Governance**: `pstack` assumes Cursor (`setup-pstack`, `cursor-team-kit`, `poteto-agent`), whereas Subzero enforces Gemini-only `models.yml` and `auditor != builder`.
> 3. **UI & Motion Craft**: `pstack` has zero frontend design/motion skills; Subzero relies on `interface-engineering`, `emilkowalski/skills`, and `raphaelsalaja/skills`.
> 4. **Token Budget**: Installing all ~50–60 `pstack` skills (including ~24 `principle-*` leaf skills) bloats every session's skill catalog.

---

## Architecture: What Migrates vs. What Stays

```mermaid
flowchart TD
    subgraph KEEP["Keep: Subzero Governance & UI Layers"]
        S1["Stage Agents: orchestrate, brief, planner, work, review, ship"]
        S2["Governance: models.yml, setup-models, factory-doctor, routine-maker, formal-verify, no-comments (SUBZERO004)"]
        S3["Frontend: interface-engineering, emilkowalski/skills, raphaelsalaja/skills"]
    end

    subgraph MIGRATE["Adopt from cursor/plugins/pstack"]
        P1["Phase 1 (Required Deps): arena, in-your-own-words"]
        P2["Phase 2 (Engineering Workflows): how, architect, reframe, blast-radius, unslop, benchmark-checklist, show-me-your-work"]
    end

    subgraph EXCLUDE["Exclude (Collisions / Cursor-Only)"]
        E1["setup-pstack, pstack/no-comments, reflect, create-skill, cursor-team-kit hooks"]
    end

    S1 --> P1
    S1 --> P2
```

---

## Approved Decisions (Issue #280)

1. **Migration Scope (Approved)**: **Hybrid Phase 1 + Phase 2** — adopt all 9 curated `pstack` skills (`arena`, `in-your-own-words`, `reframe`, `how`, `architect`, `blast-radius`, `unslop`, `benchmark-checklist`, `show-me-your-work`).
2. **`mattpocock/skills` Overlap (Approved)**: Keep `mattpocock/skills` (`wayfinder`, `grill-with-docs`, `domain-modeling`, `to-spec`, `to-tickets`, `tdd`) in `planner` and `work`, and wire `pstack`'s `reframe`, `how`, `architect` alongside them.
3. **Upstream SHA Pinning (Verified Seam)**:
   - Commit `0f77cd5dab1e006de02d6ad221d5620de026473a` does not include `reframe` (added in PR #1324 / refined in PR #1326) and leaves hardcoded model slugs in `how` and `architect`.
   - Upstream commit `9e278fe4d4ecd8bfe98b1b79bf4be662efb338cc` (matching `main` `ca782ed8b3c2c521cead8e1720d55c3a5dbf2347` under `pstack/`) includes all 9 curated skills and removes hardcoded slugs from `how` and `architect`.
   - Keep `poteto-mode` and `interrogate` pinned at `0f77cd5dab1e006de02d6ad221d5620de026473a` (preserving Subzero's customized `poteto-mode` and `tests/test_init_skills_pinning.py`) and pin the 9 new skills at `9e278fe4d4ecd8bfe98b1b79bf4be662efb338cc`.
4. **ADR 0001 Gate**: Edits to `.agents/skills/`, `.agents/agents/`, and `scripts/` are `high-risk` and require **`WAIT FOR CÉSAR`** (no auto-merge).

---

## Verified Seams & Proposed Changes

### 1. Issue Anchor, Skill Lockfile & Model-Slug Adaptation (`scripts/init.sh`, `skills-lock.json`, `.agents/skills/`)

#### [MODIFY] `scripts/init.sh` (`install_official_skills_fallback`, lines 66–70)
Keep `poteto-mode` and `interrogate` pinned at `0f77cd5dab1e006de02d6ad221d5620de026473a` and add the pinned `9e278fe4d4ecd8bfe98b1b79bf4be662efb338cc` install line for the 9 curated skills:
```bash
  npm_config_cache="$NPM_CACHE_DIR" npx -y skills add https://github.com/cursor/plugins/tree/0f77cd5dab1e006de02d6ad221d5620de026473a/pstack --skill poteto-mode interrogate -y
  npm_config_cache="$NPM_CACHE_DIR" npx -y skills add https://github.com/cursor/plugins/tree/9e278fe4d4ecd8bfe98b1b79bf4be662efb338cc/pstack --skill arena in-your-own-words reframe how architect blast-radius unslop benchmark-checklist show-me-your-work -y
```

#### [MODIFY] `skills-lock.json`
Add locked entries with `"source": "cursor/plugins"`, `"ref": "9e278fe4d4ecd8bfe98b1b79bf4be662efb338cc"`, `"sourceType": "github"`, `"skillPath": "pstack/skills/<name>/SKILL.md"`, and `computedHash` for each of the 9 new skills, while preserving existing `"ref"` fields on `poteto-mode`, `interrogate`, and `mattpocock/skills`.

#### [MODIFY] `.agents/skills/arena/SKILL.md` (Post-Install Subzero Adaptation)
Replace hardcoded `claude-*`/`gemini-*` model slugs and `~/.cursor/rules/pstack-models.mdc` in Phase A step 3 and Phase C with `models.yml` role lookup (`planner`/`builder`/`auditor`/`subagents`) enforcing Gemini-only models and `auditor != builder` (matching `.agents/skills/poteto-mode/SKILL.md`), so `scripts/validate_models.py:scan_for_hardcoded_slugs()` and `scripts/lint_factory.py` (`SUBZERO001`) pass.

---

### 2. `/reframe` Placement Analysis (`brief` vs. `planner`)

> [!IMPORTANT]
> **Why `/reframe` Should NOT Run Unconditionally in `brief`:**
> - **Model Tier Mismatch**: `brief` runs on `models.yml:briefer` (`flash` tier), whereas `planner` runs on `models.yml:planner` (`pro` / `xhigh` tier). Deep 8–12-term conceptual reframing benefits from `planner`, not `briefer`.
> - **Fast-Path Protection**: `brief` is a cheap pre-prompt normalizer designed to fast-path complete Task Cards. Running full `/reframe` on clear tickets adds noise and latency.
> - **Approved Wiring**:
>   - **In `.agents/agents/brief.md` + `.agents/skills/brief/SKILL.md` (Gated Stop-Path Only)**: Invoke `reframe` **only** when the ticket is incomplete/vague/contradictory (stop-gate path) or explicitly requested, capped to the **top 3–4 concepts** folded into `brief`'s 3–4 clarifying questions. Never run on complete fast-path cards (`scripts/brief.py` fast-path untouched).
>   - **In `.agents/agents/planner.md` + `.agents/skills/planner/SKILL.md` (Primary On-Demand)**: Load `reframe` on `models.yml:planner` before `grill-with-docs` / `domain-modeling` on fuzzy specs or epics.

---

### 3. Stage Agent & Thin Launcher Wiring (`.agents/agents/`, `.agents/skills/`)

- **`.agents/agents/brief.md` + `.agents/skills/brief/SKILL.md` (< 5 KB)**: Add `reframe` gated strictly to stop-path clarifying questions (top 3–4 concepts; bypassed on complete fast-path cards).
- **`.agents/agents/planner.md` + `.agents/skills/planner/SKILL.md` (< 5 KB)**: Wire `reframe`, `how`, and `architect` as on-demand recon/design skills alongside `wayfinder`, gated `grill-with-docs`, `domain-modeling`, `interface-engineering`, `to-spec`, and `to-tickets`.
- **`.agents/agents/work.md` + `.agents/skills/work/SKILL.md` (< 5 KB)**: Wire `blast-radius` and `unslop` (on-demand, plus optional `benchmark-checklist` / `show-me-your-work`) while keeping `tdd` first and preserving `no-comments` (`SUBZERO004`) as the authoritative comment-hygiene skill.
- **`.agents/agents/review.md` + `.agents/skills/review/SKILL.md` (< 5 KB)**: Wire `arena` and `in-your-own-words` locally alongside `interrogate` under `models.yml:auditor` (`auditor != builder`).
- **`SKILLS.md`, `SKILL-INDEX.md`, & `CHANGELOG.md`**: Catalog all 9 skills across Tier 2 / Tier 5 (`SKILLS.md`) and `B`/`C`/`D` (`SKILL-INDEX.md`) with valid `SKILL.md` links (`SUBZERO006`), and record the addition under `## [Unreleased]` via `scripts/update_changelog.py`.

---

## Verification Plan

### Automated Tests (`unittest` — note `pytest` is not installed; CI runs `python3 -m unittest discover tests`)
```bash
python3 scripts/validate-models.py
python3 scripts/lint_factory.py
python3 scripts/lint_factory.py --rules SUBZERO001,SUBZERO006,SUBZERO008 .agents SKILLS.md SKILL-INDEX.md
python3 -m unittest -v tests/test_init_skills_pinning.py tests/test_pstack_adoption.py tests/test_five_runners_pipeline.py tests/test_planner_runner.py tests/test_work_runner.py tests/test_review_runner.py tests/test_shared_rules_and_skill_index.py tests/test_lint_factory.py tests/test_models.py
python3 -m unittest discover tests
```

### Structural & Policy Checks
1. Verify every newly installed skill under `.agents/skills/<name>/SKILL.md` exists and has zero naming collisions with Subzero skills (`no-comments`, `ship`, `orchestrate`, `brief`, `planner`, `work`, `review`) and excludes colliding `pstack` skills (`setup-pstack`, `reflect`, `create-skill`, `cursor-team-kit`).
2. Verify `.agents/skills/*/SKILL.md` contains zero hardcoded Claude/GPT/Cursor/Gemini model slugs (`validate-models.py` + `SUBZERO001`).
3. Verify runner thin skill launchers stay `< 5 KB` (`test_five_runners_pipeline.py`) and new tests adhere to `SUBZERO007`.
4. Confirm PR is labeled `high-risk` (`WAIT FOR CÉSAR`) per ADR 0001.
