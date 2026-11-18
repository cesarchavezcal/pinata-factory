---
name: planner
description: Second runner skill in the Subzero daily workflow ($planner <issue>). Reads .factory/briefs/<N>.md, scouts repository architecture with wayfinder, and synthesizes specifications (to-spec) and tickets (to-tickets). Automatically invokes interface-engineering for UI tickets. Strictly zero application code modifications.
---

# Planner Runner (`planner`)

The planning and specification runner for the Subzero Agent Factory. It consumes the normalized brief produced by `$brief` and performs codebase reconnaissance, spec synthesis, and ticket decomposition with on-demand loading of planning sub-skills.

---

## 1. Invocation

```bash
$planner <issue>
# Or as part of the pipeline:
$orchestrate <issue>
```

---

## 2. Operating Protocol & Model Roles

1. **Model Resolution**:
   - For single-feature or bug tickets: resolves the **`planner`** role from `models.yml`.
   - For initiatives or epics: resolves the **`epic_planner`** role from `models.yml`.
   - Helper tasks and read-only searches utilize **`subagents`**.
   - Model names are never hardcoded in this skill.
2. **Input Handoff**:
   - Reads strictly from `.factory/briefs/<N>.md`.
   - If the brief file is missing or has unanswered questions, `$planner` halts immediately and directs the workflow back to `$brief`.
3. **Pure Planning Invariant (Mechanical Stage Boundary Guard)**:
   - **Zero Application Code Edits**: Strictly forbidden from editing application source files, making git commits, or altering branches.
   - Outputs are strictly confined to planning documentation artifacts under `<target_repo_root>/artifacts/<id>/`.
   - **Mechanical Abort Guard**: If an agent attempts to call code modification tools (`replace_file_content`, `write_to_file` on application source, or git commit commands) while in `$planner`, the run is mechanically aborted as a Rule 0 violation.


---

## 3. Dynamic Sub-Skill Loading

`$planner` loads auxiliary skills lazily, ensuring low initial context overhead:

| Sub-Skill | Purpose | When Loaded |
| :--- | :--- | :--- |
| **`wayfinder`** | Maps modules, interfaces, and architecture seams | Always loaded at the start of reconnaissance |
| **`to-spec`** | Synthesizes findings into testable specification | Loaded to generate `artifacts/<id>/plan.md` |
| **`to-tickets`** | Decomposes spec into vertical tracer-bullet sub-issues | Loaded when planning an epic (`epic_planner`) |
| **`domain-modeling`** | Sharpens terminology and updates domain models | Loaded when encountering complex entity boundaries |
| **`interface-engineering`** | Frontend architecture, component discovery, and interface planning | Loaded automatically when the brief touches UI, styling, or redesigns |

---

## 4. Required Planning Artifacts

Before concluding, `$planner` must persist two discrete artifacts into `<target_repo_root>/artifacts/<id>/`:
1. **Context Scout Brief** (`artifacts/<id>/context.md`):
   - Concise summary (<2 KB) of targeted systems, boundaries, and seams.
2. **Plan Specification** (`artifacts/<id>/plan.md`):
   - Testable requirements, architecture design, file diff plan, edge cases, and test plan.
   - For epics: includes the decomposed sub-issue dependency sequence.

---

## 5. Plan-Then-Build Protocol

- If open questions or technical ambiguities remain:
  - Stop execution immediately without modifying code.
  - Report the questions in the thread final message for César.
- If zero open questions remain:
  - Output `"No questions, starting build"`.
  - Hand off to the next stage (`$work` / `artifacts/<id>/plan.md`).
