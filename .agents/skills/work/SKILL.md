---
name: work
description: Third Stage Agent launcher ($work <issue>). Dispatches .agents/agents/work.md to read artifacts/<id>/plan.md, run tdd + targeted poteto-mode pages on models.yml:builder, and record test-evidence.txt. Never merges.
---

# Work Runner (`work`)

Thin launcher for Stage Agent [`.agents/agents/work.md`](../../agents/work.md). Executes test-driven construction (Red-Green-Refactor) on `builder` from `models.yml`.

## Invocation

```bash
$work <issue>
$orchestrate <issue>
```

## Operating Protocol

1. **Model Role**: Resolves `builder` (and `subagents` for helpers) from `models.yml`.
2. **Input Gate**: Reads `<target_repo_root>/artifacts/<id>/plan.md` and halts if missing.
3. **Never Merge**: Strictly writes code, tests, and evidence—never opens self-approvals or executes `gh pr merge`.

## Dynamic Sub-Skill Loading

| Sub-Skill | Purpose | When Loaded |
| :--- | :--- | :--- |
| **`tdd`** | Test-driven development (Red-Green-Refactor) | Always first |
| **`poteto-mode`** | Production playbooks & patterns | Targeted pages on-demand |
| **Design Skills** | UI polish, copy, color, motion | Only if prescribed in `plan.md` |

## Required Output Artifact

- `<target_repo_root>/artifacts/<id>/test-evidence.txt`: Real terminal output proving passing automated tests.
