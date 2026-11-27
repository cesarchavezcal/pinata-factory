---
name: select-project
description: Interactive project intake hook that presents available projects, prompts user selection via ask_question, sets active session state, and routes between staging worktrees and t3_thread_launch.
---

# Interactive Project Selector (`select-project`)

This skill provides an interactive project intake mechanism for T3 Code threads and CLI factory runs. It resolves target repositories, prompts the user to select which project to touch, and prevents T3 Code IDE sandbox pre-tool hook errors.

---

## When to Trigger
Trigger this intake flow when:
1. A new thread starts in the **Factory Core Hub** (`pinata-factory`) and the prompt does not specify an explicit `--repo` or issue identifier.
2. The user explicitly asks to switch or choose a project (e.g. `$select-project`, "which project should we use?").
3. A cross-project skill (like `interface-engineering`, `$orchestrate`, `$implement-ticket`) is invoked without project context.

---

## Workflow Steps

### 1. Retrieve Candidate Projects
Candidate projects are gathered by merging:
- Configured registry projects in `.factory/projects.json`.
- Discovered local projects from `~/Personal/` and T3 Code workspaces.
- The default option: **`Factory Core Hub (pinata-factory)`**.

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
        "Factory Core Hub (pinata-factory) — Core Engine",
        "pinata-website (node) — cesarchavezcal/pinata-website [/Users/.../pinata-website]",
        "small-vercel-app (node) — cesarchavezcal/small-vercel-app [/Users/.../small-vercel-app]"
      ],
      "is_multi_select": false
    }
  ]
}
```

### 3. Persist Active Selection & Sync Remote Default Branch
Save the selected project to session state:
```bash
python3 scripts/select_project.py --select "<USER_SELECTED_OPTION>"
```
By default, this command automatically synchronizes the target repository with its remote default branch (`origin/main` or `origin/master`):
- Runs `git fetch origin <default-branch>` and `git pull --ff-only origin <default-branch>` on clean working trees.
- If the working tree has uncommitted edits or is on a feature branch, it warns and skips fast-forwarding to avoid collisions.
- Use `--no-pull` if you explicitly want to skip remote synchronization:
  ```bash
  python3 scripts/select_project.py --select "<USER_SELECTED_OPTION>" --no-pull
  ```
This updates `.factory/active_project.json`.

---

## 4. In-Workspace Staging & Execution Routing

### Path A: In-Workspace Interactive UI Design (`interface-engineering`, `/interface-init`)
Interactive design and live preview tools operate directly within the Hub by creating an in-workspace staging worktree:
- Prepare an in-workspace staging worktree:
  ```bash
  python3 scripts/select_project.py --select "<USER_SELECTED_OPTION>" --staging
  ```
- This mounts a clean git worktree under `.factory/worktrees/<repo-slug>/workspace` inside the Factory Hub workspace.
- All file reads, edits (`view_file`, `replace_file_content`), and live preview tools run natively within this directory without triggering sandbox pre-tool hook denials.
- Pushes from this worktree target the external repository remote directly without touching the Hub.
- If the user explicitly asks for a standalone thread (e.g. `--new-thread`), call `t3_thread_launch` as an optional fallback.

### Path B: Autonomous Engineering Pipeline (`$orchestrate code`, `$orchestrate bug`, `$orchestrate`)
Autonomous PR workflows operate safely from the Hub without sandbox collisions:
- Execute `scripts/factory_runner.py` targeting the selected project's `--repo`.
- Run work inside isolated Git staging worktrees under `.factory/worktrees/<repo-slug>/<issue-id>`.
- Verify tests, update changelogs, and squash merge PRs to `main`.

### Path C: Greenfield Project Creation (`$select-project new`, `➕ Create new project...`)
When the user selects `➕ Create new project...` or runs `$select-project new [<name>]`:
- Transition to the [`scaffold-project`](../scaffold-project/SKILL.md) wizard under `~/Projects/<app>`.
- Ask at most two clarifying questions (project name and app type). Automatic steps: project purpose, framework recommendation, adapter generation (`.factory.yml` and the 5-line `AGENTS.md`), and optional public GitHub remote bootstrap. Do not install project skills and do not copy `.github/` templates.
- On completion, register the project in `~/.pinata-factory/projects.json` and set it active in `.factory/active_project.json`.
