---
name: setup-models
description: Guided model configuration skill for Pinata Factory ($setup-models). Interactively queries available models, assigns roles by cost and need (auditor != builder), asks for confirmation, writes models.yml, and regenerates agent frontmatter.
---

# Guided Model Setup (`setup-models`)

The generic model configuration skill for Pinata Factory. It replaces static model assignments with a role-based, guided workflow and switchable templates (`gemini`, `grok`, `gemini-grok`). Skills, agents, and scripts name only roles (`builder`, `auditor`, `planner`, `epic_planner`, `scorer`, `subagents`, `briefer`, plus optional advisory `extra_review`); actual model names live exclusively in `models.yml`, `models.templates.yml`, and `models.allowed.yml`.

---

## 1. Invocation

```bash
# Guided interactive execution:
$setup-models

# Or via script CLI:
./scripts/setup-models.sh

# List available templates from models.templates.yml with (default) and (active) markers:
./scripts/setup-models.sh --list-templates

# Switch active template on demand (gemini default, grok, or gemini-grok hybrid):
./scripts/setup-models.sh --template <gemini|grok|gemini-grok>

# Apply default template from models.templates.yml:
./scripts/setup-models.sh --defaults

# Non-interactive CLI flag assignment (can also override a template):
./scripts/setup-models.sh --builder <model> --auditor <model> [--planner <m>] [--epic-planner <m>] [--subagents <m>] [--scorer <m>] [--briefer <m>] [--extra-review <m>]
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
4. **Optional Advisory Review (`extra_review`)**:
   - Optional second-opinion review pass (enabled by default in the `gemini-grok` hybrid template; omitted in `gemini` and `grok`).
   - **Hard Invariant**: `extra_review != builder` when configured, and strictly non-gating (advisory findings never block or flip a passing `auditor` verdict). Pass `--extra-review ""` or switch to `gemini` / `grok` to clear it cleanly.

---

## 3. Interactive Protocol

When executed interactively (via `$setup-models`):
1. **Inspect Templates & Capabilities**: Optionally list presets with `./scripts/setup-models.sh --list-templates` (`gemini` default, `grok`, `gemini-grok`), and check live environment capabilities using `orchestrator_capabilities` or `python3 scripts/sync_orchestrator_models.py --sync` so `models.allowed.yml` contains all active, enabled allowlisted models.
2. **Select Template or Individual Roles**: Prompt César to choose a named template (`./scripts/setup-models.sh --template <name>`) or customize individual roles from `models.allowed.yml` without artificial subset filtering.
3. **Validate Invariants**:
   - Rejects unlisted, legacy Grok, or prohibited model families (Claude, GPT, OpenAI, Anthropic, Cursor, Argon).
   - Forbids assigning the same model to `builder` and `auditor` or `extra_review`.
4. **Present Role Map for Approval**: Displays the complete role mapping table (including `extra_review` if set) and prompts for explicit confirmation (`Y/n`).
5. **Persist & Synchronize**:
   - Writes `models.yml` (recording `# Template: <name>` when applied from a template and omitting `extra_review` when unset).
   - Synchronizes `.factory/config.json` (updating or cleanly removing `models.extraReview`) and agent frontmatter tiers in `.agents/agents/*.md`.
   - Runs `python3 scripts/validate_models.py` to ensure 100% compliance.

---

## 4. Verification

After changing models, verify configuration:

```bash
python3 scripts/validate_models.py
```
- Exits `0` with validated role mapping.
- Exits `1` if any invariant is violated or if hardcoded model slugs are detected outside `models.yml` / `models.allowed.yml`.
