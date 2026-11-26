# Implementation Plan: Three Switchable Model Templates (`gemini`, `grok`, `gemini-grok`)

## Goal Description

Introduce three named, declarative model configuration templates (`gemini`, `grok`, and `gemini-grok`) in [`models.templates.yml`](../../models.templates.yml) so the user can select or switch the active factory template on demand via `./scripts/setup-models.sh --template <name>` or `$setup-models`.

Confirmed decisions:
- **Grok 4.7 allowed**: Lift the blanket `"grok"` ban from validators/linters and allowlist `grok-4.7-low` and `grok-4.7-high` in `models.allowed.yml` (legacy `grok-2` / `grok-beta` and Claude/GPT/OpenAI/Anthropic/Cursor/Argon remain strictly rejected).
- **On-demand switching**: Keep `gemini` as the default `models.yml`, support switching back and forth between `gemini`, `grok`, and `gemini-grok` at any time with full synchronization of `models.yml`, `.factory/config.json`, and `.agents/agents/*.md`, and display the active template in `--list-templates` and in the `models.yml` header comment.
- **Role defaults**: `briefer` maps to `grok-4.7-low` in `grok` and `gemini-grok` (and stays `gemini-4-neon-low` in `gemini`); `epic_planner` matches `planner` in all templates; `extra_review` is an optional, non-gating advisory role (`grok-4.7-high` in `gemini-grok`, omitted in `gemini` and `grok`).

---

## Template Matrix

| Role (`models.yml`) | Mode | `gemini` (default) | `grok` | `gemini-grok` |
|---|---|---|---|---|
| `planner` | plan | `gemini-4-neon-xhigh` | `grok-4.7-high` | `gemini-4-neon-xhigh` |
| `epic_planner` | plan | `gemini-4-neon-xhigh` | `grok-4.7-high` | `gemini-4-neon-xhigh` |
| `builder` | build | `gemini-4-neon-medium` | `grok-4.7-low` | `gemini-4-neon-medium` |
| `auditor` | review | `gemini-4-neon-high` | `grok-4.7-high` | `gemini-4-neon-high` |
| `scorer` | ship | `gemini-4-hydrogen-low` | `grok-4.7-low` | `grok-4.7-low` |
| `subagents` | subagents | `gemini-4-neon-low` | `grok-4.7-low` | `grok-4.7-low` |
| `briefer` | brief | `gemini-4-neon-low` | `grok-4.7-low` | `grok-4.7-low` |
| `extra_review` *(optional)* | extra review pass | *(omitted)* | *(omitted)* | `grok-4.7-high` *(advisory, non-gating)* |

---

## Proposed Changes

### 1. Model Registry & Templates

#### [MODIFY] `models.allowed.yml`
Add the allowlisted Grok 4.7 slugs:
```yaml
  # Grok models
  - grok-4.7-low
  - grok-4.7-high
```

#### [NEW] `models.templates.yml`
Declarative template registry at repo root with `default_template: gemini` and `templates:` (`gemini`, `grok`, `gemini-grok`), each containing `description`, `roles`, and per-mode rationale comments.

#### [MODIFY] `.factory/template-sync.json`
Add `"models.templates.yml"` to `managedPaths` so downstream repos receive template definitions while preserving local `models.yml`.

---

### 2. Validation, Linting & Policy Scripts

#### [MODIFY] `scripts/validate_models.py`
- Remove `"grok"` from `FORBIDDEN_PATTERNS` (keep `["argon", "claude", "gpt", "openai", "anthropic", "cursor"]`).
- Add `OPTIONAL_ROLES = ["extra_review"]` and validate any present optional role against `allowed_models`, `FORBIDDEN_PATTERNS`, and `!= builder`.
- Add `validate_templates(templates_path, allowed_path)` and run it in `main()` when `models.templates.yml` exists.
- Exempt `"models.templates.yml"` in `scan_for_hardcoded_slugs()`.

#### [MODIFY] `scripts/lint_factory.py`
- Remove `"grok"` from `FORBIDDEN_PROVIDER_KEYWORDS`.
- Treat `models.templates.yml` as a model registry file in `_check_subzero001` (alongside `models.yml` and `models.allowed.yml`) and add it to `PR1_CI_HARDENED_PATHS`.

#### [MODIFY] `scripts/score_pr.py`
- Remove `"grok"` from `FORBIDDEN_PATTERNS` so `scorer: grok-4.7-low` passes availability checks while unlisted and forbidden models remain rejected.

#### [MODIFY] `scripts/review_pr.py`
- Remove `"grok"` from `FORBIDDEN_MODELS`.
- Include optional `extra_review` in `resolve_and_validate_models()` when set.

#### [MODIFY] `scripts/run_audit.py`
- Remove `"grok"` from `FORBIDDEN_MODELS`.
- Return optional `extra_review` in `resolve_audit_models()` (validated against `FORBIDDEN_MODELS` and `!= builder`).
- Support recording optional `extra_review` advisory output (`extra_review_model`, `advisory_findings`) in `audit.json` strictly as non-gating suggestions that never flip a `PASS` gate verdict.

---

### 3. On-Demand Template Switching (`setup-models.sh` & `$setup-models`)

#### [MODIFY] `scripts/setup-models.sh`
- Add `--list-templates` (prints all templates from `models.templates.yml` and marks whichever template matches the current `models.yml` as `(active)`).
- Add `--template <name>` (`gemini`, `grok`, `gemini-grok`) to switch the active configuration in one command, failing fast on unknown names.
- Add `--extra-review <model>` (optional) to set or override `extra_review`; write `extra_review:` to `models.yml` only when non-empty.
- Write a `# Template: <name>` header comment in `models.yml` when applied from a template.
- Sync `.factory/config.json` (adding/updating `models.extraReview` when `extra_review` is set, and cleanly removing stale `models.extraReview` when switching to a template without it) and `.agents/agents/*.md`, then run `python3 scripts/validate_models.py`.

#### [MODIFY] `.agents/skills/setup-models/SKILL.md`
Document `--list-templates`, `--template <gemini|grok|gemini-grok>`, `--extra-review <model>`, and the interactive template-switching workflow so users can change templates anytime via `$setup-models`.

---

### 4. Stage Agent & Policy Documentation

#### [MODIFY] `.agents/agents/review.md`
Document optional `extra_review` pass after primary `auditor` review, with findings recorded as advisory suggestions rather than merge gates.

#### [MODIFY] `AGENTS.md` & `.agents/rules/factory.md`
Update model invariants to reflect allowlisted Gemini and Grok 4.7 templates (`models.templates.yml`), optional `extra_review`, and continued prohibition of Claude, GPT, Cursor, and Argon.

---

### 5. Tests

#### [MODIFY] `tests/test_models.py`
- Update allowlist provider test to permit `gemini-*` and `grok-4.7-*` while keeping `grok-2`, `grok-beta`, `gpt-4o`, `claude-3-5-sonnet`, `cursor-small` rejected.
- Add unit tests for `validate_templates()` covering `gemini`, `grok`, and `gemini-grok`, plus optional `extra_review` validation.
- Add CLI tests for `./scripts/setup-models.sh --list-templates`, `--template grok`, `--template gemini-grok`, `--template gemini` (verifying clean switch + `extra_review` / `config.json` cleanup), and invalid `--template` rejection.

#### [MODIFY] `tests/test_score_pr.py`
Add test verifying `grok-4.7-low` is accepted as scorer while forbidden/unlisted models remain rejected.

#### [MODIFY] `tests/test_interrogate_audit.py`
Add test verifying `grok-4.7-low` / `grok-4.7-high` and non-gating `extra_review` advisory findings work as expected.

---

## Verification Plan

### Automated Tests
```bash
python3 scripts/validate_models.py && \
python3 scripts/lint_factory.py && \
python3 -m unittest tests/test_models.py tests/test_lint_factory.py tests/test_score_pr.py tests/test_interrogate_audit.py tests/test_review_pr.py
```

### Manual Verification
1. `./scripts/setup-models.sh --list-templates`
2. `./scripts/setup-models.sh --template grok` -> verify `models.yml`, `.factory/config.json`, `.agents/agents/*.md`
3. `./scripts/setup-models.sh --template gemini-grok` -> verify `extra_review: grok-4.7-high`
4. `./scripts/setup-models.sh --template gemini` -> verify default restored and `extra_review` removed
