# Plan Specification (`to-spec`) — Target-Repo Artifact Routing & Post-Merge Artifact Archiving

## Problem Statement
1. **Misrouted Client Artifacts**: When running `$orchestrate plan` or `$orchestrate <id>` for a client repository like `pinata-website`, planning and verification artifacts (`artifacts/<id>/*`) can be written to the Factory Hub root (`subzero-agent-factory/artifacts/<id>/`) instead of the target project's repository (`<target_repo>/artifacts/<id>/`) because scripts default `repo_root` to the hub script parent directory and planning starts before a build worktree is created.
2. **Unbounded Active `artifacts/` Accumulation**: Once an issue's PR is merged and closed, its `artifacts/<id>/` directory remains indefinitely at the top level of `artifacts/` alongside active work-in-progress issues.

## Solution
1. **Strict Target-Repo Artifact Routing**:
   - Route all `artifacts/<id>/` reads and writes (`context.md`, `plan.md`, `test-evidence.txt`, `verify.md`, `audit.json`, `merge-risk.json`) directly to `<target_repo_root>/artifacts/<id>/` during both `$orchestrate plan` and `$orchestrate <id>`.
   - Never write client project artifacts into the Factory Hub root (`subzero-agent-factory/artifacts/`) when the active project or target issue belongs to another repository.
2. **Automatic Post-Merge Archiving (`artifacts/<id>/` -> `artifacts/archive/<id>/`)**:
   - Once an issue/PR is closed/merged, automatically move `artifacts/<id>/` into `artifacts/archive/<id>/` inside that repository (tracked in git so active `artifacts/` only contains open/in-progress issues while preserving historical proof under `artifacts/archive/<id>/`).
   - Trigger the archive move via **both**:
     1. **GitHub Action on PR Merge**: Workflow on `pull_request: [closed]` (`merged == true`) that moves `artifacts/<id>/` -> `artifacts/archive/<id>/` and commits to the base branch.
     2. **Pre-Flight Sweep in `factory_runner.py` / `$orchestrate`**: Sweeps `artifacts/<id>/` (excluding `artifacts/archive/`) against closed issues and moves any already-closed issue folders into `artifacts/archive/<id>/`.

## User Stories
1. As a developer running `$orchestrate plan /pinata-website/issues/90`, I want `artifacts/90/context.md` and `artifacts/90/plan.md` written directly into `pinata-website/artifacts/90/` (and synced into its worktree on build), so that the Factory Hub repository stays free of client project artifacts.
2. As a developer running `scripts/merge_risk.py`, `scripts/run_audit.py`, or `scripts/validate_pr_proof.py` inside a target project or worktree, I want the scripts to resolve `<target_repo_root>/artifacts/<id>/` rather than hardcoding the Factory Hub's `ROOT_DIR`.
3. As a maintainer merging a PR that closes `#N`, I want `artifacts/N/` automatically moved to `artifacts/archive/N/` by a post-merge GitHub Action so top-level `artifacts/` only reflects active issues.
4. As a developer starting a new `$orchestrate` run, I want `factory_runner.py` to sweep any remaining top-level `artifacts/<closed_id>/` directories into `artifacts/archive/<closed_id>/` automatically.
5. As a CI proof validator (`validate_pr_proof.py`), I want proof links pointing to `artifacts/<id>/...` to resolve whether the artifact is currently in `artifacts/<id>/` or has been archived to `artifacts/archive/<id>/`.

## Implementation Decisions
- **Target Repo Resolution Helper**:
  - Resolve `<target_repo_root>` in priority order: explicit `--repo-root` CLI argument -> current working directory's git toplevel (when inside a target repo/worktree) -> `.factory/active_project.json` `path` -> Factory Hub `ROOT_DIR`.
  - When `factory_runner.py` creates an issue worktree (`prepare_issue_worktree`), if `<target_repo_root>/artifacts/<id>/` has uncommitted planning files (`context.md`, `plan.md`) created during `$orchestrate plan`, copy/carry them into `<worktree>/artifacts/<id>/` so the build PR includes them automatically.
- **Archive Structure & Script (`scripts/archive_artifacts.py`)**:
  - `artifacts/archive/<id>/` inside the repository is the canonical archive path.
  - `archive_artifacts.py` accepts `--issue <id>` (deterministic move for a just-merged PR) or `--sweep-closed` (queries `gh issue list --state closed` or inspects merged PRs to move all closed top-level `artifacts/<id>/` directories into `artifacts/archive/<id>/` via `git mv` / `shutil.move`).
  - `validate_pr_proof.py` checks `artifacts/archive/<id>/<file>` as a fallback if `artifacts/<id>/<file>` was already archived, and ignores `artifacts/archive/` when scanning for active `audit.json` files.
- **Dual Automation Triggers**:
  - Add `.github/workflows/archive-artifacts.yml` (and include in `.factory/template-sync.json` so target repos like `pinata-website` receive it) triggered on `pull_request: types: [closed]`.
  - Wire `archive_artifacts.py --sweep-closed` into `scripts/factory_runner.py` pre-flight and document in `.agents/skills/orchestrate/SKILL.md`.

## Testing Decisions
- **Primary Testing Seams**:
  1. `tests/test_artifact_routing.py`: Verify target repo resolution across `--repo-root`, CWD git toplevel, and `.factory/active_project.json`, plus carrying `<target_repo>/artifacts/<id>/(context|plan).md` into new worktrees in `factory_runner.py`.
  2. `tests/test_archive_artifacts.py`: Verify `archive_artifacts.py` moves `artifacts/<id>/` -> `artifacts/archive/<id>/` for closed issues, leaves open issues untouched, is idempotent, and `validate_pr_proof.py` resolves archived proof files cleanly.

## Out of Scope
- Deleting historical artifacts from git history (`git filter-repo`).
- External cloud storage (S3/GCS) for artifacts.
