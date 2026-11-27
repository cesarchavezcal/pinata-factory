# Plan #293 — Relocate worktrees and wire the runner

**Status**: No questions, starting build
**Risk**: high (HITL Delivery Gate). Merge verdict stays `WAIT FOR CÉSAR`.

## Seams under test
1. Default worktree directory and CLI persistence after process exit.
2. Explicit `--cleanup` / `--force` and >14-day stale cleanup that skips unmerged trees.
3. Remote URL and `owner/repo` resolution via `~/.pinata-factory/mirrors/`.
4. Overlay excludes and local git identity, with hub-push guards unchanged.
5. One active-project read path, used by `brief.py`, `create_issue.py`, and `review_pr.py`.
6. Verification order: `verify-<app>` → `.factory.yml:verify_command` → auto-detected command → `NOT RUN`.

## Files
- `scripts/factory_runner.py` — default path, no `atexit` deletion, mirrors, prepare, CLI cleanup/stale, registry fallback in `resolve_target_repo_root`.
- `scripts/skills_resolver.py` — `append_git_exclude`.
- `scripts/project_adapter.py` — `resolve_verification_plan`.
- `scripts/projects_registry.py` and `scripts/select_project.py` — keep `active_project.json` and `active_project_id` aligned.
- `scripts/brief.py`, `scripts/create_issue.py`, `scripts/review_pr.py` — call `resolve_target_repo_root()`.
- `.agents/agents/orchestrate.md`, `.agents/agents/review.md`, `.agents/skills/orchestrate/SKILL.md`, `.agents/skills/review/SKILL.md`, `.agents/rules/factory.md`, `AGENTS.md` — fallback order. Still stop and ask only when the chain is exhausted. Never run a hub copy for another repo.
- `docs/external-factory-guide.md` — document the new default path and cleanup flags.
- Tests in `tests/test_factory_runner.py`, `tests/test_project_adapter.py`, `tests/test_projects_registry.py`.

## Out of scope
Zero-terminal installer. Weakening `validate_worktree_remote` or `verify_push_destination`. Auto-merge. Deleting branches.

## Verification
`python3 -m unittest tests.test_factory_runner tests.test_project_adapter tests.test_projects_registry tests.test_artifact_routing tests.test_proof_backed_workflow tests.test_select_project`
