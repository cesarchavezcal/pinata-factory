# Pinata Factory's global UX and multi-role workflow

## Context

Pinata Factory is an autonomous software delivery system that coordinates planning, test-driven implementation, independent adversarial review, and risk-gated shipping across multiple AI harnesses—three core agent engines (Antigravity, Claude, and Codex) plus three visual workspace wrappers that run them underneath (T3 Code, Conductor, and Paseo). Today it is operated by two developers who want to expand it so that product managers, designers, and engineers can create and contribute to multiple products without copying factory templates into every repository.

It enters a rapidly evolving landscape of AI-assisted product delivery tools and skill ecosystems, including `vercel-labs/skills`, Claude Code plugins, Antigravity plugins, Cursor rules, Devin, Lovable, Bolt, and Replit Agent, alongside the default workaround of ad-hoc prompting inside a raw repository with a hand-maintained `AGENTS.md`.

## Gap

Today Pinata Factory is caught in an architectural split-brain between a legacy per-repo template model and a partial Hub-and-Spoke worktree model. Mounting subproject worktrees inside the Hub repository breaks the single-repo assumption of modern AI harnesses, causes sandbox and nested-git friction, and leaves key scripts unwired (`factory_runner.py` deletes CLI-created worktrees on exit and does not run skill overlays or project adapters).

None of the existing alternatives combine cross-harness portability (working identically across Antigravity, Claude, Codex, and wrappers like T3 Code, Conductor, and Paseo), strict engineering safety gates (`planner` zero-code boundary, `auditor != builder`, risk-gated merge), and clean, template-free product repositories that non-engineers and engineers can both open directly. At the same time, the current hub ships 90 skills—42 of which are unreferenced or project-specific—creating heavy cognitive and maintenance overhead before a user completes their first task.

## Opportunity

For two developers today—and cross-functional product teams (PMs, designers, and developers) next—unbundling Pinata Factory into a globally installed toolbelt with a thin, declarative per-project contract removes template drift while letting every contributor open any product repository directly in their preferred AI harness.

Now is the right moment because multi-harness AI adoption is already happening on the team, the core orchestration primitives (`scaffold_project.py`, `project_adapter.py`, `skills_resolver.py`, `WorktreeManager`, and stage agents) are already ~70% built, and locking down the distribution and UX boundary before adding more projects prevents compounding migration debt.

## Goals

- Any contributor can install the Factory once on their machine and immediately use it across any product repository in their preferred AI harness without cloning a central Hub or copying template files.
- Product managers, designers, and developers can all participate in any phase of delivery—including writing code—without bypassing planning, verification, or independent audit invariants.
- Product repositories stay clean and portable, containing only lightweight declarative context (`.factory.yml`, minimal `AGENTS.md`, and optional project-owned `CONTEXT.md`, `design.md`, or project-specific skills).
- Global Factory improvements propagate to every project through a single explicit update action with zero per-repo sync PRs.

## Constraints

- **Zero-terminal Phase 1 UX:** Non-technical users (PMs, Designers, anyone with AI access) must be able to install, create projects, contribute, and update the Factory in Phase 1 without opening a terminal or running CLI commands directly.
- **Team capacity:** Built and maintained by two developers alongside active product work; distribution and maintenance overhead must stay minimal (favoring native plugin/marketplace installs and agent-driven chat bootstrap over building a custom desktop/web app from scratch).
- **Multi-harness reality:** Must target the 3 core engines (Antigravity, Claude, Codex) cleanly so the 3 visual wrappers (T3 Code, Conductor, Paseo) inherit support automatically, without relying on IDE-exclusive UI widgets (every prompt/decision must degrade cleanly to plain text).
- **Zero paid API keys & provider presets:** Must operate on authenticated sessions only using selectable model preset templates (`gemini`, `claude`, `codex`, or `hybrid`) matched to whatever provider(s) the user has, while preserving existing governance invariants (`auditor != builder`, no `--delete-branch`, no issue/PR comments).
- **Non-nested repositories:** Product repositories must function as standard, standalone git repositories so IDE git panels, sandboxes, and external contributors are never disrupted.

## Guiding Principles

1. **Phases enforce safety; roles shape entry.** Subagents stay organized by execution phase (`brief -> planner -> work -> review -> ship`) so safety gates never weaken, while PM, Designer, and Developer workflows act as open skill lenses anyone can enter.
2. **Global machinery, local context.** Operational tooling, generic skills, and isolated task worktrees live once on the machine (`~/.pinata-factory/`); only declarative, product-specific context lives in the product repo.
3. **Earn every core skill.** A skill belongs in the global core only if an active stage agent or universal workflow depends on it; stack-specific and aesthetic skills stay opt-in or project-local.
4. **Meet users in their harness.** Never force a contributor to switch AI tools or memorize internal scripts to do routine product, design, or engineering work.

## Key Assumptions & Open Questions

### Key Bets
- **Zero-terminal bootstrap tolerance:** We bet that non-technical users can onboard via a 1-click plugin install (where supported) or a single pasted chat prompt where the AI runs setup and browser OAuth on their behalf; this bet is wrong if permission prompts, missing local runtimes (Node/Python/git), or GitHub auth dialogs cause non-technical users to drop off before their first task.
- **Global skill discovery parity:** We bet that linking `~/.pinata-factory/skills/` (or native plugin manifests) into each target harness yields consistent skill activation; this bet is wrong if primary harnesses ignore global links or require separate packaging formats.
- **Core skill sufficiency:** We bet that trimming the global factory from 90 skills down to 41 (32 stack-agnostic core skills + the 9-skill custom `interface-*` suite, loaded conditionally on UI projects) preserves full delivery quality while measurably reducing prompt noise and setup complexity; this bet is wrong if contributors repeatedly stall on missing third-party UI or workflow skills during normal feature work.
- **Conversational entry before issue IDs:** We bet that allowing freeform discovery before minting a `#219` issue increases adoption among PMs and designers without weakening traceability; this bet is wrong if work routinely leaks into code edits without an anchored issue.

### Open Questions
- None remaining for strategic framing. Ready for `/journey` (step-by-step user flows) and `/blueprint` (harness/worktree architecture and failure modes).

## Proposed Scope (Phase 1)

### Included in Phase 1
- Prune the 42 unreferenced/project-layer skills from `.agents/skills/`, move third-party UI/QA skills (`ui-sdk`, `break-ui`, `match`, `viewports`) to optional/project-level, bundle the custom `interface-*` suite (conditional on UI projects), retire legacy `implement-ticket`/`fix-bug`, fix the `ship` collision in `skills-lock.json`, and update `SKILLS.md` and `SKILL-INDEX.md`.
- Replace the Gemini-only restriction in `models.yml` with provider-based model preset templates (`gemini`, `claude`, `codex`, `hybrid`) that enforce `auditor != builder` using whatever authenticated provider(s) the user has.
- Retire legacy per-repo template rules (`--template` requirement, `sync-template.sh` workflow) and allow `.factory.yml:verify_command` to satisfy verification when no `verify-<app>` skill exists.
- Design and build zero-terminal onboarding and updates targeting the 3 core engines (Antigravity, Claude, Codex) so visual wrappers (T3 Code, Conductor, Paseo) inherit support automatically, backed by `~/.pinata-factory/` with the CLI hidden as an internal engine invoked by the agent.
- Relocate task worktrees outside any git repository (`~/.pinata-factory/worktrees/<repo-slug>/<issue-id>`), fix the `factory_runner.py` CLI `atexit` deletion bug, and wire `project_adapter.py`, `skills_resolver.py`, and `git_identity.py`.
- Update `scaffold_project.py` to generate clean standalone repos containing only `.factory.yml` and a minimal `AGENTS.md`, invokable via plain-English chat.

### Deferred to Later Phases
- Dedicated standalone web or desktop app on top of the Factory (waits until zero-terminal plugin/chat onboarding across the 3 core engines + visual wrappers is validated with real non-technical users).
- Formal verification (`formal-verify`) and stack-specific skill packs beyond the core + optional UI pack.
