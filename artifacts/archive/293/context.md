# Context #293

Target: pinata-factory hub (`cesarchavezcal/pinata-factory`), branch `feat/293-relocate-worktrees`, worktree `~/.pinata-factory/worktrees/cesarchavezcal/pinata-factory/293`.

## Seams
- `WorktreeManager` default root, persistence, explicit discard, stale scan.
- `ensure_local_repo` bare mirrors for URLs and `owner/repo` slugs.
- `prepare_worktree`: adapter, skill overlay, `.git/info/exclude`, local git identity.
- `validate_worktree_remote` / `verify_push_destination` stay as they are.
- Active project: `active_project.json` then explicit `active_project_id`.
- `resolve_verification_plan`: skill, `.factory.yml`, auto-detect, NOT RUN.

## Constraints
Hub-push guards stay strict. Unmerged worktrees are never auto-deleted. No installer work. No issue or PR comments. `.agents/` and `AGENTS.md` edits are high-risk: `WAIT FOR CÉSAR`.

## Glossary
No `CONTEXT.md` contradiction. HITL Delivery Gate applies because verification copy lives in `.agents/` and `AGENTS.md`. `verify_command` is the blueprint term for the project test command.
