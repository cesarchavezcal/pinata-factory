# Context #294

Issue: #294 (part of #290)
Brief: .factory/briefs/294.md
Branch: feat/294-global-factory-setup
Planner in models.yml: gemini-4-neon-xhigh
This session: Grok 4.7 (that Gemini slug is not available here)

Decisions:
- Codex, T3 Code, Conductor, and Paseo are not assumed to follow symlinks. Symlink each skill, readback with an injectable probe, copy that engine only when the probe fails. Wrappers inherit ~/.codex/skills and/or ~/.claude/skills; they have no skill root of their own.
- 41 skills = current .agents/skills directories = tiering doc Tier 1. No new skill. Bootstrap is a prompt plus scripts/global_factory_setup.py.
- Preset written only to ~/.pinata-factory/models.yml from models.templates.yml keys gemini, grok, gemini-grok. No claude/codex model presets. Do not run setup-models.sh.
- OAuth decision launches `gh auth login --web` via an injected runner. Reuse git_identity parsing; do not edit it. Tests never call real gh.
- 24h check is read-only: rate limit, 2s offline timeout, mid-task deferral, no apply.
- High-risk because scripts/ is already a high-risk prefix. WAIT FOR CÉSAR.

Seams: scripts/global_factory_setup.py; share/pinata-factory/BOOTSTRAP.md; share/pinata-factory/plugins/claude/plugin.json; share/pinata-factory/plugins/antigravity/plugin.json; tests/test_global_factory_setup.py

Don't touch: README.md, AGENTS.md, .agents/, repo models.yml, init.sh, sync-template.sh, setup-models.sh, git_identity.py, skills_resolver.py, factory_runner.py

Test: python3 -m unittest tests.test_global_factory_setup
Risk: high
