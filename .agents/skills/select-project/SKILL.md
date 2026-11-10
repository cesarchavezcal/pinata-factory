---
name: select-project
description: Interactive project intake hook that presents available projects, prompts user selection via ask_question, sets active session state, and routes between staging worktrees and t3_thread_launch.
---

# Interactive Project Selector (`select-project`)

This skill provides an interactive project intake mechanism for T3 Code threads and CLI factory runs. It resolves target repositories, prompts the user to select which project to touch, and prevents T3 Code IDE sandbox pre-tool hook errors.

---

## When to Trigger
Trigger this intake flow when:
1. A new thread starts in the **Factory Core Hub** (`subzero-agent-factory`) and the prompt does not specify an explicit `--repo` or issue identifier.
2. The user explicitly asks to switch or choose a project (e.g. `$select-project`, "which project should we use?").
3. A cross-project skill (like `$design-director`, `$orchestrate`, `$implement-ticket`) is invoked without project context.

---

## Workflow Steps

### 1. Retrieve Candidate Projects
Candidate projects are gathered by merging:
- Configured registry projects in `.factory/projects.json`.
- Discovered local projects from `~/Personal/` and T3 Code workspaces.
- The default option: **`Factory Core Hub (subzero-agent-factory)`**.

Run:
```bash
python3 scripts/select_project.py --list
```

### 2. Prompt the User (`ask_question`)
If running in an interactive T3 Code thread, prompt the user using `ask_question`:
```json
{
  "questions": [
    {
      "question": "Which project do you want to touch?",
      "options": [
        "Factory Core Hub (subzero-agent-factory) — Core Engine",
        "pinata-website (node) — cesarchavezcal/pinata-website [/Users/.../pinata-website]",
        "small-vercel-app (node) — cesarchavezcal/small-vercel-app [/Users/.../small-vercel-app]"
      ],
      "is_multi_select": false
    }
  ]
}
```

### 3. Persist Active Selection
Save the selected project to session state:
```bash
python3 scripts/select_project.py --select "<USER_SELECTED_OPTION>"
```
This updates `.factory/active_project.json`.

---

## 4. Dual-Path Execution & Workspace Boundary Routing

### Path A: Interactive UI Design (`$design-director`, `$impeccable`)
Interactive design and live preview tools require direct write access to the project's source tree.
- If the selected project is an external directory outside the current workspace, **DO NOT attempt direct file reads/writes from the Hub thread** (which triggers `denied by pre-tool hook`).
- Instead, invoke **`t3_thread_launch`**:
  ```json
  {
    "projectId": "<selected_project_id>",
    "title": "<selected_project_name>",
    "message": "$design-director"
  }
  ```
- Link the launched thread in your reply so the user can continue in a native project workspace.

### Path B: Autonomous Engineering Pipeline (`$orchestrate code`, `$orchestrate bug`, `$orchestrate`)
Autonomous PR workflows operate safely from the Hub without sandbox collisions:
- Execute `scripts/factory_runner.py` targeting the selected project's `--repo`.
- Run work inside isolated Git staging worktrees.
- Verify tests and squash merge PRs to `main`.
