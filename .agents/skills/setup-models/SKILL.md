---
name: setup-models
description: Guided model configuration skill for Subzero Agent Factory ($setup-models). Interactively queries available models, assigns roles by cost and need (auditor != builder), asks for confirmation, writes models.yml, and regenerates agent frontmatter.
---

# Guided Model Setup (`setup-models`)

The generic model configuration skill for the Subzero Agent Factory. It replaces static model assignments with a role-based, guided workflow. Skills, agents, and scripts name only roles (`builder`, `auditor`, `planner`, `epic_planner`, `scorer`, `subagents`, `briefer`); actual model names live exclusively in `models.yml` and `models.allowed.yml`.

---

## 1. Invocation

```bash
# Guided interactive execution:
$setup-models

# Or via script CLI:
./scripts/setup-models.sh

# Apply template defaults (builder: strong, auditor: independent, subagents/briefer: cheap):
./scripts/setup-models.sh --defaults

# Non-interactive CLI flag assignment:
./scripts/setup-models.sh --builder <model> --auditor <model> [--planner <m>] [--epic-planner <m>] [--subagents <m>] [--scorer <m>] [--briefer <m>]
```

---

## 2. Role Assignment Principles

When assigning models to roles, the skill follows cost and capability tiering:

1. **Strong Models (`builder`, `planner`, `epic_planner`)**:
   - Complex code construction, test-driven implementation, architecture decomposition, and failure recovery.
2. **Independent Adversarial Model (`auditor`)**:
   - Independent audit and interrogation of PR diffs and runtime proofs.
   - **Hard Invariant**: `auditor != builder` (builder must never audit its own work).
3. **Cheap / Fast Models (`briefer`, `scorer`, `subagents`)**:
   - `briefer`: Pre-prompt task card normalization and clarifying inquiry.
   - `scorer`: PR diff quality and safety scoring.
   - `subagents`: Read-only helper searches, file lookups, and background routines.

---

## 3. Interactive Protocol

When executed interactively:
1. **Query Available Models**: First checks live environment capabilities using `orchestrator_capabilities` or runs `python3 scripts/sync_orchestrator_models.py --sync` to ensure `models.allowed.yml` contains all active, enabled models across installed providers. Reads allowed model slugs from `models.allowed.yml`.
2. **Prompt for Selection**: Prompts César to select available models or accept proposed assignments, without artificial subset filtering.
3. **Validate Invariants**:
   - Rejects unlisted or prohibited model families.
   - Forbids assigning the same model to both `builder` and `auditor`.
4. **Present Role Map for Approval**: Displays the complete role mapping table and prompts for explicit confirmation (`Y/n`).
5. **Persist & Synchronize**:
   - Writes `models.yml`.
   - Synchronizes agent frontmatter in `.cursor/agents/builder.md` and `.cursor/agents/interrogator.md`.
   - Runs `python3 scripts/validate_models.py` to ensure 100% compliance.

---

## 4. Verification

After changing models, verify configuration:

```bash
python3 scripts/validate_models.py
```
- Exits `0` with validated role mapping.
- Exits `1` if any invariant is violated or if hardcoded model slugs are detected outside `models.yml` / `models.allowed.yml`.
