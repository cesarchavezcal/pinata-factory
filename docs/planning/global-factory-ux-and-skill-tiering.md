# Global Factory UX Architecture & Skill-Tiering Plan

> **Status:** Draft (awaiting approval before execution)  
> **Scope:** Transition `pinata-factory` from a hybrid template/nested-hub repository into a **Globally Installed Factory + Clean Product Repo** architecture usable by anyone with AI access (PMs, Designers, Developers) across multiple harnesses (`Antigravity`, `T3`, `Orca`, `Paseo`, `Codex`, `Claude`).

---

## 1. Architectural Decision: Global Factory + Clean Product Repos

### Problem with Previous Models
1. **Per-Repo Template Installation (Legacy):** Copying 40–90 skills, 7 stage agents, and 36 scripts into every project causes severe upgrade drift, sync-PR noise, and repo bloat.
2. **Global Hub with Nested Worktrees (Current Partial State):** Mounting subproject worktrees inside `<hub>/.factory/worktrees/` fights the `1 workspace = 1 git repo` assumption of Claude Code, Codex, T3, Orca, Paseo, and Antigravity. It causes nested-git confusion, sandbox boundary errors, and high onboarding friction for teammates and non-developers.

### Chosen Architecture (Option C: Thin-Contract Product Repos + Global Toolbelt)
Separate **Factory Machinery (installed once per machine)** from **Project Context (optional, declarative, owned by the product repo)**:

```text
~/.pinata-factory/                      # Installed ONCE per machine (`factory setup` / `factory update`)
  ├── skills/                           # Global Core Factory skills & stage agents
  ├── cli/                              # `factory` CLI (setup, update, new, work, review, ship)
  ├── projects.json                     # Optional quick-switcher registry of local projects
  └── worktrees/                        # Sibling task worktrees (OUTSIDE any git repository)
        └── <repo-slug>/<issue-id>/

# Auto-linked by `factory setup` into each detected AI harness:
~/.claude/skills    ──symlink──► ~/.pinata-factory/skills
~/.codex/skills     ──symlink──► ~/.pinata-factory/skills
~/.gemini/skills    ──symlink──► ~/.pinata-factory/skills
~/.agents/skills    ──symlink──► ~/.pinata-factory/skills

~/Projects/<my-app>/                    # Normal, standalone, clean git repository
  ├── src/
  ├── .factory.yml                      # ~10 lines: stack, verify_command, build_command, exclude_skills
  ├── AGENTS.md                         # ~5 lines: pointer to Pinata Factory conventions
  ├── CONTEXT.md                        # Optional: domain glossary (PM + Dev)
  ├── design.md                         # Optional: product design tokens & intent (Designer)
  └── .agents/skills/                   # Optional: project-only skills (e.g., verify-<app>)
```

---

## 2. Current-State Audit Findings (Gaps to Close)

Audit of the current repository revealed an architectural split-brain between ADR 0002 (Hub-and-Spoke) and legacy template rules:

1. **Runner Wiring & Worktree Lifecycle (`scripts/factory_runner.py`):**
   - `WorktreeManager` currently defaults to `<HUB_ROOT>/.factory/worktrees/<repo-slug>/<issue-id>` instead of `~/.pinata-factory/worktrees/...` (creating nested git repos).
   - CLI invocations trigger `atexit` traps that immediately delete the created worktree upon process exit.
   - `factory_runner.py` never invokes `skills_resolver.py`, `project_adapter.py`, or `git_identity.py`, and fails on remote repo URLs (requires a pre-existing local clone).
2. **Disconnected Scaffolding & Split State (`scripts/scaffold_project.py`, `scripts/select_project.py`):**
   - `scaffold_project.py` defaults to `cwd`, does not register new projects in `.factory/projects.json`, and still copies `.github/` templates and installs skills into target repos.
   - Active-project state is split between `.factory/projects.json` (`active_project_id`) and `.factory/active_project.json` (not gitignored). Pipeline scripts (`create_issue.py`, `brief.py`, `review_pr.py`) do not auto-resolve active project context.
3. **Legacy Template Contradictions:**
   - `.agents/rules/factory.md` (§0), `scripts/init.sh`, `scripts/sync-template.sh`, and `.factory/config.json` still assume `--template cesarchavezcal/pinata-factory`.
   - `.agents/agents/orchestrate.md` hard-stops if `<target>/.agents/skills/verify-<app>/SKILL.md` is missing, even when `.factory.yml` defines `verify_command`.
4. **Harness & Model Lock-In:**
   - Prompts and rules assume Antigravity-only UI tools (`ask_question`) and Gemini-only `models.yml`, creating friction for Codex, Claude, T3, Orca, and Paseo users.

---

## 3. Role-Agnostic Phase Pipeline + Role Skill Lenses

### Architectural Invariant: Subagents Stay Per-Phase, Not Per-Role
Because PMs can code, Designers can code, and Developers can design, **subagents must remain organized by execution phase** (`brief` -> `planner` -> `work` -> `review` -> `ship`), NOT by job title:

- **Phase Subagents enforce safety invariants** regardless of who triggers them:
  - `planner`: read-only, zero code edits.
  - `work`: TDD + implementation + verification.
  - `review`: independent audit (`auditor != builder`).
  - `ship`: 5-dimension merge-risk + 100% green CI gate.
- **Roles act as Skill Lenses / Entry Flows** rather than siloed agents:
  - **Product / PM Lens:** Discovery, problem framing, `CONTEXT.md` updates, spec/ticket slicing — can still seamlessly hand off to `work -> review -> ship` if the PM wants to prototype or ship code.
  - **Design Lens:** Design direction, `design.md`, UI planning/auditing, responsive & visual QA — rides the same safe worktree -> PR -> review pipeline.
  - **Engineering Lens:** Issue pickup, TDD, debugging, verification, formal checks, and shipping.

---

## 4. Install, 2-Layer Skill Precedence & Update UX

### One-Time Install
```bash
npx pinata-factory setup   # or: npx github:cesarchavezcal/pinata-factory setup
```
1. Installs/syncs `~/.pinata-factory/`.
2. Auto-detects installed AI harnesses (`Claude`, `Codex`, `Antigravity`, `T3`, `Orca`, `Paseo`) and links global skills into each harness's native skill path.
3. Verifies `git` identity and `gh auth status` (guides login if missing).

### Two-Layer Skill Precedence (Zero Duplication)
1. **Global Layer (`~/.pinata-factory/skills/`):** Available in every project automatically via harness global skill discovery.
2. **Project Layer (`<project>/.agents/skills/`):** Only product-specific skills (e.g., `verify-<app>`, domain-specific workflows).
3. **Resolution:** Project-local overrides Global on name collision; `.factory.yml` (`exclude_skills`) disables irrelevant global skills per project.

### Zero-Friction Updates
- **Explicit:** `factory update` pulls the latest `~/.pinata-factory/`, refreshes harness symlinks, and prints a concise changelog. Every project on the machine receives updates immediately with zero sync PRs.
- **Passive Notice:** Non-blocking 24-hour version check prints a one-line notice (`Pinata Factory vX.Y available — run 'factory update'`) without ever auto-mutating mid-task.

---

## 5. Skills Audit & 3-Tier Pruning Plan (90 -> 41 Global)

Full cross-reference of all **90** skill directories in `.agents/skills/` against `.agents/agents/*.md`, `.agents/rules/*.md`, `AGENTS.md`, `SKILL-INDEX.md`, and `skills-lock.json`:

### Summary Counts
| Tier | Count | Disposition |
| :--- | :---: | :--- |
| **Tier 1 — Global Factory Core + Custom `interface-*` Suite** | **41** | Keep in Global Factory (32 stack-agnostic core + 9 custom Interface Engineering skills, loaded conditionally on UI projects) |
| **Tier 2 — Optional Project-Level & Legacy** | **7** | 4 external UI/QA skills + 1 Formal Verify (opt-in per project) + 2 Legacy orchestrators (retire) |
| **Tier 3 — Project-Only / Unreferenced** | **42** | Remove from Global Factory (9 project-layer design skills + 13 stack-specific + 20 unused leftovers) |
| **Total** | **90** | Exact partition (`41 + 7 + 42 = 90`) |

### Tier 1 — Bundled Global Factory (41 Skills)
- **Entry & Orchestration (9):** `orchestrate`, `brief`, `planner`, `work`, `review`, `ship`, `scaffold-project`, `select-project`, `setup-models`
- **Planning & Framing (10):** `reframe`, `wayfinder`, `grill-with-docs`, `domain-modeling`, `to-spec`, `to-tickets`, `how`, `architect`, `arena`, `plan-epic`
- **Build & Code Discipline (7):** `tdd`, `poteto-mode`, `blast-radius`, `unslop`, `benchmark-checklist`, `show-me-your-work`, `no-comments`
- **Review, Ship & Health (6):** `review-pr`, `interrogate`, `in-your-own-words`, `merge-risk`, `factory-doctor`, `verify-app`
- **Custom Interface Engineering Suite (9 — conditional on UI projects):** `interface-engineering`, `interface-init`, `interface-planning`, `interface-audit`, `interface-composition`, `interface-validation`, plus its 3 internal custom companions (`component-discovery`, `component-evolution`, `design-system-governance`)

### Tier 2 — Optional / Project-Level & Legacy (7 Skills)
- **External UI / Visual QA (4 — install per project when needed):** `ui-sdk`, `break-ui`, `match`, `viewports` *(make conditional in `review.md` if installed in project)*
- **Formal Verification (1 — opt-in):** `formal-verify` *(only for stateful/critical systems)*
- **Legacy Label Orchestrators to Retire (2):** `implement-ticket`, `fix-bug` *(superseded by `$orchestrate`; note `fix-bug` currently references missing skills `ce-debug` and `principle-fix-root-causes`)*

### Tier 3 — Remove from Global Factory (42 Skills)
- **Project-Layer UI Craft (9 — already marked `<project>/.agents/skills/` in `SKILL-INDEX.md` §2):** `color`, `copy`, `defaults`, `icons`, `motion`, `animate`, `animation-performance`, `emil-design-eng`, `mobile-native`
- **Stack / Library Specific (13):** `write-swift`, `animate-expo`, `ask-sonner`, `apple-design`, `pick-ui-library`, `choreograph`, `animation-vocabulary`, `find-animation-opportunities`, `improve-animations`, `remove-animations`, `review-animations`, `stageshow`, `web-design-guidelines`
- **Unreferenced Pack Leftovers (20):** `alignment`, `audit`, `avatar`, `bots`, `deconstruct`, `frames`, `gather`, `keyboard`, `lab`, `prose`, `prototype`, `restraint`, `reuse`, `rule`, `scope`, `sketchbook`, `verify`, `grilling`, `improve-codebase-architecture`, `pr`

### Critical Lockfile Bug to Fix
- `skills-lock.json` currently maps `ship` to `raphaelsalaja/skills`, even though `.agents/skills/ship/SKILL.md` is Pinata Factory's custom Stage 5 launcher. Remove `ship` from `skills-lock.json` (and clean all pruned skills from `skills-lock.json`, `SKILLS.md`, and `SKILL-INDEX.md`).

---

## 6. Phased Implementation Roadmap

1. **Phase 1 — Skill Pruning & Hygiene:**
   - Remove the 42 Tier 3 skills from `.agents/skills/`.
   - Fix the `ship` collision in `skills-lock.json` and update `SKILLS.md` / `SKILL-INDEX.md`.
   - Decide & mark Tier 2 UI skills as either an opt-in `--with-ui` pack or conditional global skills; retire `implement-ticket` and `fix-bug` into `orchestrate`.
2. **Phase 2 — Global Installer & Updater (`factory setup` / `factory update`):**
   - Build a lightweight cross-harness installer that syncs `~/.pinata-factory/`, symlinks global skills to detected harnesses (`Claude`, `Codex`, `Antigravity`, `T3`, `Orca`, `Paseo`), and supports `factory update` with a 24h passive version check.
3. **Phase 3 — Un-Nest Worktrees & Wire Runner:**
   - Move default `WorktreeManager` path to `~/.pinata-factory/worktrees/<repo-slug>/<issue-id>` (outside any git repo).
   - Fix CLI `atexit` deletion bug (add explicit `--keep` / `cleanup` lifecycle).
   - Wire `project_adapter.py`, `skills_resolver.py`, and `git_identity.py` into `factory_runner.py`.
   - Unify active-project state and allow `.factory.yml:verify_command` to satisfy Stage 0 / Phase 4a when no `verify-<app>` skill exists.
4. **Phase 4 — Retire Legacy Template Rules & Finalize Docs:**
   - Update `AGENTS.md`, `.agents/rules/factory.md`, `.factory/config.json`, and `scaffold_project.py` so new projects are clean standalone repos with only `.factory.yml` + minimal `AGENTS.md`.

---

## 7. Open Decisions Before Execution

1. **Tier 2 UI Pack (13 skills):** Bundle them in the default global install (making `planner.md` / `review.md` load them conditionally for UI projects), or ship them as an opt-in pack (`factory setup --with-ui`)?
2. **Conversational Entry Relaxations:** Should exploratory chat (PM framing / Designer ideation) be allowed before minting a GitHub issue, with the Factory auto-creating the `#219` issue only when transitioning to `planner`/`work`?
