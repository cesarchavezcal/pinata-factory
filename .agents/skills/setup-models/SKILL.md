---
name: setup-models
description: Guided model configuration skill for Pinata Factory ($setup-models). Interactively queries available models, assigns roles by cost and need (auditor != builder), asks for confirmation, writes models.yml, and regenerates agent frontmatter.
---

# Guided Model Setup (`setup-models`)

The generic model configuration skill for Pinata Factory. It replaces static model assignments with a role-based, guided workflow and provider presets (`gemini`, `claude`, `codex`, `hybrid`). Skills, agents, and scripts name only roles (`builder`, `auditor`, `planner`, `epic_planner`, `scorer`, `subagents`, `briefer`, plus optional advisory `extra_review`); actual model names live exclusively in `models.yml`, `models.templates.yml`, and `models.allowed.yml`.

---

## 1. Invocation

```bash
# Guided interactive execution:
$setup-models

# Or via script CLI:
./scripts/setup-models.sh

# List available templates from models.templates.yml with (default) and (active) markers:
./scripts/setup-models.sh --list-templates

# Switch active preset (gemini default, claude, codex, or hybrid):
./scripts/setup-models.sh --template <gemini|claude|codex|hybrid>

# Detect an authenticated session directory and apply that preset (no paid API keys):
./scripts/setup-models.sh --detect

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
   - Optional second-opinion review pass (enabled by default in `hybrid`; omitted in `gemini`, `claude`, and `codex`).
   - **Hard Invariant**: `extra_review != builder` when configured, and strictly non-gating (advisory findings never block or flip a passing `auditor` verdict). Pass `--extra-review ""` or switch to `gemini`, `claude`, or `codex` to clear it cleanly.

---

## 3. Interactive Protocol

When executed interactively (via `$setup-models`):
1. **Inspect Templates & Capabilities**: Optionally list presets with `./scripts/setup-models.sh --list-templates` (`gemini` default, `claude`, `codex`, `hybrid`). `./scripts/setup-models.sh --detect` selects a preset from session directories (`~/.gemini`, `~/.claude`, `~/.codex`) and ignores paid API key environment variables. If no session directory exists, detect stops with no fallback.
2. **Select Template or Individual Roles**: Prompt César to choose a named preset (`./scripts/setup-models.sh --template <name>`) or customize individual roles from `models.allowed.yml` without artificial subset filtering.
3. **Validate Invariants**:
   - Rejects unlisted models, Argon, Cursor, retired Grok ids, and legacy API model ids.
   - Allowlisted session models for the four presets pass.
   - Forbids assigning the same model to `builder` and `auditor` or `extra_review`.
   - If a configured model is unavailable, stop and tell the user. No fallback and no builder self-approval.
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
