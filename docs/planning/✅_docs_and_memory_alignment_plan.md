# Implementation Plan: Documentation & Memory Synchronization (Hardened)

Synchronize all factory documentation and memory stores (`CHANGELOG.md`, `README.md`, `AGENTS.md`, `SKILLS.md`, `CONTEXT.md`, and `.factory/memory/lessons.jsonl`) with recent architecture hardening from PR #275, adhering strictly to `/writing-for-agents` standards.

---

## 1. Goal Description
Bring `CHANGELOG.md`, `README.md`, `AGENTS.md`, and `.factory/memory/lessons.jsonl` into exact parity with recent factory deliverables (TLA+/TLC formal verification in CI, `scripts/lint_factory.py`, generic hub skills `formal-verify` & `no-comments`, canonical TaskCard schema, and `routine-maker` builder assignment).

---

## 2. Invariants & Negative Constraints

1. **Rule 0 & ADR 0001 (HITL Delivery Gate)**: Edits to `AGENTS.md` trigger high-risk scoring and strictly require human authorization (`WAIT FOR CÉSAR`). Never auto-merge.
2. **Zero Branch Deletion**: Never pass `--delete-branch` on merge.
3. **No Co-Authored-By**: Never include AI attribution or co-author trailers in git commits.
4. **Zero Issue/PR Comments**: Output questions exclusively in thread final messages.
5. **Identity Invariant**: Git commits and pushes must use `cesarchavezcal` (`cesarchavezcal@gmail.com`).
6. **No Ad-Hoc Markdown Memory**: Do NOT invent `INCIDENTS.md`; append structured lessons strictly to `.factory/memory/lessons.jsonl` via `scripts/record_retro.py` per `CONTEXT.md:39`.

---

## 3. Proposed Changes

### Component 1: `CHANGELOG.md`

#### [MODIFY] [`CHANGELOG.md`](file:///Users/cesaradalbertochavezcalderon/orca/workspaces/grok-bot-agent-factory/kelpie/CHANGELOG.md)
Update `## [Unreleased]` to record the full scope of PR #275:

```markdown
### Added
- Formal-Verify and no-comments skills, Subzero linter (SUBZERO001-SUBZERO009), and TLA+ smoke verification in CI.
- Hardened all 7 Stage Agent definitions in `.agents/agents/` with negative constraints and strict tool boundaries.
- Canonical 6-part TaskCard schema and Pure Planning Invariant entries in CONTEXT.md.
- Automated regression test and CI validation for executable bit enforcement on factory scripts.
```

---

### Component 2: `AGENTS.md`

#### [MODIFY] [`AGENTS.md`](file:///Users/cesaradalbertochavezcalderon/orca/workspaces/grok-bot-agent-factory/kelpie/AGENTS.md)
1. In Section 1 ("CRITICAL INVARIANTS"), clarify the Pure Planning Invariant boundary: `docs/planning/`, `<target_repo_root>/artifacts/<id>/`, `CONTEXT.md`, and `docs/adr/`.
2. In Section 1 ("Intake Gate & Skill Routing"), add reference to generic hub skills `formal-verify` and `no-comments`.
3. In Section 2 ("Models & Architecture"), confirm `routine-maker` operates under `models.yml:builder`.

```markdown
- **`formal-verify`** ([`formal-verify`](.agents/skills/formal-verify/SKILL.md)): Generic factory hub skill for TLA+ state-machine modeling, negative bug-replay proofs, and TLC CI verification.
- **`no-comments`** ([`no-comments`](.agents/skills/no-comments/SKILL.md)): Generic factory hub skill enforcing structural /no-comments hygiene via types, schemas, and assertions.
```

---

### Component 3: `README.md`

#### [MODIFY] [`README.md`](file:///Users/cesaradalbertochavezcalderon/orca/workspaces/grok-bot-agent-factory/kelpie/README.md)
Add a "Formal Verification & Structural Linting" subsection under Architecture / Features highlighting:
- TLA+/TLC smoke tests (`formal/SmokeExample.tla`, `SmokeBugReplay.cfg`).
- Subzero structural linter (`scripts/lint_factory.py`) with rules `SUBZERO001-SUBZERO009`.
- Generic hub skills `formal-verify` and `no-comments`.

---

### Component 4: Factory Memory (`.factory/memory/`)

#### [MODIFY] [`.factory/memory/lessons.jsonl`](file:///Users/cesaradalbertochavezcalderon/orca/workspaces/grok-bot-agent-factory/kelpie/.factory/memory/lessons.jsonl)
Record atomic retro entries via `scripts/record_retro.py`:
1. `failure_class`: `ci_permission_filemode_mismatch`, `target_skill`: `tdd`, `summary`: `Ruff rule EXE001 requires files with python shebang to have git index mode 100755`.
2. `failure_class`: `diff_keyword_scanner_false_positive`, `target_skill`: `ship`, `summary`: `score_pr.py diff scanning flags forbidden pattern literals in linters unless annotated with # forbidden pattern`.

---

## 4. Verification Plan

### Automated Tests
```bash
# 1. Verify model configurations and ensure no hardcoded provider slugs exist
python3 scripts/validate_models.py

# 2. Run structural factory linter across all markdown docs and agent prompts
python3 scripts/lint_factory.py --rules SUBZERO001,SUBZERO004,SUBZERO006

# 3. Verify convention checks and score PR diff
python3 scripts/validate_conventions.py branch
python3 scripts/score_pr.py --check-model

# 4. Full test discovery suite (including formal smoke tests and lint tests)
TMPDIR=/private/tmp python3 -m unittest discover tests
```

### Manual Verification
- Run `git diff` across `CHANGELOG.md`, `README.md`, `AGENTS.md`, and `.factory/memory/` to ensure clean, consistent formatting without broken markdown links.
