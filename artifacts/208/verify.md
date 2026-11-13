# Runtime Verification — Issue #208

**Status**: `NOT RUN: no verify-<app> skill in target repository (subzero-agent-factory is the factory hub)`

## Executed Verification Commands
1. **Artifact Routing & Proof Gate Suite**:
   - Command: `python3 -m unittest -v tests/test_artifact_routing.py tests/test_orchestrate_skill.py tests/test_merge_risk.py tests/test_validate_pr_proof.py tests/test_factory_runner.py`
   - Result: `Ran 51 tests in 1.451s — OK`
   - Verified:
     - `test_resolve_target_repo_root_priority`: Resolves `--repo-root` -> CWD git toplevel -> `.factory/active_project.json` -> `ROOT_DIR`.
     - `test_create_worktree_carries_planning_artifacts`: Copies `<target_repo>/artifacts/<id>/(context|plan).md` into `<worktree>/artifacts/<id>/` on worktree creation.
     - `test_merge_risk_writes_to_target_repo_root`: Writes `merge-risk.json` into `<target_repo>/artifacts/<id>/`.
     - `test_skills_specify_target_repo_root_for_artifacts`: `.agents/skills/{orchestrate,plan-epic,implement-ticket}/SKILL.md` explicitly require `<target_repo_root>/artifacts/<id>/`.
2. **Adversarial Audit**:
   - Cross-model `gemini-3.8-flash-high` auditor marked `NOT RUN: user explicitly instructed to keep using Argon model`.
