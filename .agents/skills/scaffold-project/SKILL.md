---
name: scaffold-project
description: Interactive project scaffolding wizard that asks at most two questions, creates a Clean Product Repo under ~/Projects/<app>, and registers it in ~/.pinata-factory/projects.json.
---

# Scaffold Project Wizard (`scaffold-project`)

Creates a **Clean Product Repo** for Pinata Factory. The factory stays in the Global Factory. This wizard does not copy hub skills or `.github/` templates into the product repo.

Accessible via:
```bash
$select-project new [<project-name>]
```
or via the CLI tool:
```bash
python3 scripts/scaffold_project.py --name <project-name> --framework <nextjs|expo|vite|python|rust|go>
```

Default location is `~/Projects/<app>`. Do not scaffold inside the factory checkout.

---

## Interactive Wizard Protocol

Ask at most two clarifying questions: project name and app type.

### 1. Name and app type
- If the name was not provided, ask for it.
- Ask which app type fits: Next.js, Expo, Vite, Python, Rust, or Go.
- Do not run a longer purpose interview.

### 2. Clean contract files
- Run the official framework CLI for the chosen app type.
- Write `.factory.yml` (validated adapter config with the default verify and build commands).
- Write this 5-line `AGENTS.md`:

```text
# AGENTS.md

This repository is a Clean Product Repo. Pinata Factory runs from the Global Factory, not from files copied into this repo.

Domain language belongs in `CONTEXT.md`. Design intent belongs in `design.md`.
```

- Do not run `npx skills add`.
- Do not copy `.github/` issue or pull request templates.

### 3. Register the product repo
- Register the new directory in `~/.pinata-factory/projects.json`.
- A public GitHub remote is optional and is not template cloning. When a remote is created, visibility stays public (`workingRepoVisibility`).
