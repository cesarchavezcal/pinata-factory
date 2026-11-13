# Context Brief: Issue #195 (Phase 4b Adversarial Interrogate Audit)

## Seams and Files
- `scripts/run_audit.py`: Phase 4b interrogate audit runner script executing pstack `interrogate` skill (`interrogate reviewers: grok-4.7`).
- `scripts/classify_pr_risk.py`: Merge verdict computation and risk tiering; enforces that the audit is counted as RUN only when `audit.json` proof artifact physically exists.
- `scripts/validate_pr_proof.py`: CI proof file gate; enforces proof file existence, builder != auditor, and findings consistency.
- `.agents/skills/orchestrate/SKILL.md`: Documented Phase 4b adversarial interrogate audit launch path, checklist table, and merge verdict requirement.
- `.agents/skills/implement-ticket/SKILL.md`: Documented Phase 4b adversarial interrogate audit and proof artifact requirements.
- `.agents/skills/fix-bug/SKILL.md`: Documented Phase 6 adversarial interrogate audit.
- `.cursor/agents/interrogator-grok.md`: Configured Phase 4b interrogator agent instructions aligned with pstack `interrogate` review panel.
- `skills-lock.json` & `scripts/init.sh`: Locked and installed generic pstack `interrogate` skill.
- `tests/test_interrogate_audit.py`: Test suite covering RUN path, NOT RUN path, model configuration, and merge verdict proof artifact integration.
