# Plan Specification: Issue #243 (Migrate off impeccable and design-director)

## Architecture Overview

Complete the final child (#8) of Epic #235 by migrating all hub references off `impeccable` and `design-director`, repointing `$plan` and other runners to `interface-engineering`, deleting the obsolete skill trees, and enforcing the high-risk release gate.

```mermaid
flowchart TD
    Phase1["Phase 1: Repoint All References\n($plan, $work, $orchestrate, $select-project,\nSKILL-INDEX.md, SKILLS.md, skills-lock.json, docs)"] --> Phase2["Phase 2: Delete Obsolete Trees\n(.agents/skills/impeccable/,\n.agents/skills/design-director/,\n.cursor/agents/impeccable-*.md)"]
    Phase2 --> Phase3["Phase 3: Update Test Suites\n(test_plan_runner.py, test_shared_rules_and_skill_index.py,\ndelete test_design_director_skill.py)"]
    Phase3 --> Phase4["Phase 4: Verification & Interrogation\n(400+ unit tests green, validate_models, audit.json)"]
    Phase4 --> Phase5["Phase 5: High-Risk Ship Gate\n(Score high-risk, emit WAIT FOR CÉSAR, never auto-merge)"]
```

---

## 1. Concrete File Modifications

### A. Repoint Runners and Skills
1. **`.agents/skills/plan/SKILL.md`**:
   - Description: Replace `design-director` with `interface-engineering`.
   - Dynamic Sub-Skill Loading table: Replace `design-director` row with `interface-engineering` (loaded automatically when the brief touches UI, styling, or redesigns).
2. **`.agents/skills/orchestrate/SKILL.md`**:
   - Line 21: Replace `Auto-loads design-director for UI.` with `Auto-loads interface-engineering for UI.`
3. **`.agents/skills/work/SKILL.md`**:
   - Dynamic Sub-Skill Loading table: Update `Project Design Skills` examples to reference `interface-engineering` instead of `impeccable`.
4. **`.agents/skills/select-project/SKILL.md`**:
   - Repoint references from `$design-director` / `$impeccable` to `interface-engineering` / `/interface-init`.

### B. Repoint Catalogs & Lockfile
1. **`SKILL-INDEX.md`**:
   - Remove `design-director` from Global Hub Layer; add `interface-engineering`.
   - Remove `impeccable` from Project Layer.
2. **`SKILLS.md`**:
   - Remove `design-director` and `impeccable` from Tier 3; add `interface-engineering`.
3. **`skills-lock.json`**:
   - Remove `impeccable` lock entry.

### C. Update Documentation
1. **`docs/five-runners-design.md`**:
   - Repoint design meta-skill references from `design-director` to `interface-engineering`.
2. **`docs/external-factory-guide.md`**:
   - Repoint `$design-director`, `$impeccable` references to `interface-engineering`.
3. **`docs/adr/0003-design-director-meta-skill.md`**:
   - Add status note: `Status: Superseded by Epic #235 (interface-engineering)`.

### D. Skill Tree Deletions
- Remove directory `.agents/skills/impeccable/`
- Remove directory `.agents/skills/design-director/`
- Remove `.cursor/agents/impeccable-asset-producer.md`
- Remove `.cursor/agents/impeccable-documenter.md`
- Remove `.cursor/agents/impeccable-finish-reviewer.md`
- Remove `.cursor/agents/impeccable-manual-edit-applier.md`

### E. Test Suite Updates
1. **`tests/test_plan_runner.py`**:
   - Update expected sub-skills list to replace `design-director` with `interface-engineering`.
2. **`tests/test_shared_rules_and_skill_index.py`**:
   - Update expected core skills list to replace `design-director` with `interface-engineering`.
   - Update expected project skills list to remove `impeccable`.
3. **`tests/test_design_director_skill.py`**:
   - Delete obsolete test file.

---

## 2. Test-Driven Development Plan

1. **Red**: Update `tests/test_plan_runner.py` and `tests/test_shared_rules_and_skill_index.py` asserting `interface-engineering` presence and absence of `impeccable`/`design-director`. Confirm failing state before edits.
2. **Green**:
   - Apply edits to skills, indexes, lockfile, docs.
   - Delete obsolete skill folders and cursor agents.
   - Remove `test_design_director_skill.py`.
   - Confirm test suite passes cleanly.
3. **Refactor & Evidence**:
   - Run complete test suite: `python3 -m unittest discover tests`.
   - Save terminal output to `artifacts/243/test-evidence.txt`.

---

## 3. High-Risk Release Gate (`WAIT FOR CÉSAR`)
- Issue #243 carries the `high-risk` label and removes widely referenced skills.
- Merge-risk evaluation will score or classify as `high-risk`.
- The Ship stage MUST NOT auto-merge this PR.
- Final verdict requirement: **`WAIT FOR CÉSAR`**.
