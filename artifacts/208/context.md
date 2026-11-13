# Context Brief — Target-Repo Artifact Routing & Post-Merge Artifact Archiving

## 1. Root Cause Analysis (Why `pinata-website` `artifacts/90` landed in Hub Root)
- During `$orchestrate plan /pinata-website/issues/90`, the session ran from the Factory Hub root (`/Users/cesaradalbertochavezcalderon/Personal/grok-bot-agent-factory`) before a worktree existed, writing `artifacts/90/context.md` and `artifacts/90/plan.md` into the hub's `artifacts/90/` directory.
- Additionally, `scripts/merge_risk.py` (line 223), `scripts/run_audit.py` (lines 91, 352), and `scripts/validate_pr_proof.py` (line 82) default `repo_root` to `Path(__file__).resolve().parent.parent` (the Factory Hub root) rather than resolving the active target project's repository/worktree root (from `--repo-root`, current working directory git toplevel, or `.factory/active_project.json`).
- Note: PR #92 on `cesarchavezcal/pinata-website` (`a4c24a9`) *did* commit `artifacts/90/*` to `origin/main` in `pinata-website` from `.factory/worktrees/cesarchavezcal/pinata-website/workspace`, leaving an orphaned copy in `grok-bot-agent-factory/artifacts/90/` while the local `/Users/cesaradalbertochavezcalderon/Personal/pinata-website` checkout had not yet pulled `origin/main`.

## 2. Relevant Files & Modules
1. `.agents/skills/orchestrate/SKILL.md`, `.agents/skills/plan-epic/SKILL.md`, `.agents/skills/implement-ticket/SKILL.md`:
   - Must specify that `artifacts/<id>/` always resolves inside `<target_repo_root>/artifacts/<id>/` (the active target project's local repo or worktree), never in the Factory Hub root when targeting an external project.
2. `scripts/merge_risk.py`, `scripts/run_audit.py`, `scripts/validate_pr_proof.py`:
   - Must resolve target `repo_root` from `--repo-root`, the current working directory's git root (`git rev-parse --show-toplevel`), or `.factory/active_project.json` before falling back to `ROOT_DIR`.
3. `scripts/archive_artifacts.py` (new) + `scripts/factory_runner.py` + `.github/workflows/`:
   - Automatically moves completed `artifacts/<id>/` directories for closed/merged issues into `artifacts/archive/<id>/` inside the target repository via both:
     1. A GitHub Action triggered on `pull_request: types: [closed]` (`if: github.event.pull_request.merged == true`), and
     2. An automatic pre-flight sweep during `$orchestrate` / `scripts/factory_runner.py` for any already-closed issues.
