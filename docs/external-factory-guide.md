# External Core Factory Guide

This guide describes how to operate the **External Core Factory (Hub-and-Spoke)** architecture defined in [ADR 0002](adr/0002-external-core-factory-architecture.md).

The External Core Factory allows you to orchestrate autonomous agent lifecycles across external target repositories without duplicating factory scripts, prompts, workflows, or skills inside each client project.

---

## 1. Architecture Overview

```
                      ┌─────────────────────────────────────────┐
                      │   External Core Factory (Hub)           │
                      │   - factory_runner.py                   │
                      │   - factory_daemon.py                   │
                      │   - project_adapter.py                  │
                      │   - skills_resolver.py                  │
                      │   - git_identity.py                     │
                      │   - Global Memory (~/.factory/memory/)  │
                      └────────────────────┬────────────────────┘
                                           │
                    Orchestrates Worktrees │ (stateless & isolated)
                                           ▼
       ┌───────────────────────────────────┴───────────────────────────────────┐
       │                                                                       │
       ▼                                                                       ▼
┌───────────────────────────────┐                       ┌───────────────────────────────┐
│ Target Project A (Node.js)    │                       │ Target Project B (Rust/Go/Py) │
│ Staged at:                    │                       │ Staged at:                    │
│ ~/.factory/worktrees/repoA/1  │                       │ ~/.factory/worktrees/repoB/2  │
│ - Zero factory boilerplate    │                       │ - Optional .factory.yml       │
│ - Local skills override       │                       │ - Isolated branch & cleanup   │
└───────────────────────────────┘                       └───────────────────────────────┘
```

---

## 1.1 Project Scaffolding Wizard (`$orchestrate new` / `scaffold_project.py`)

To quickly initialize external projects that are immediately factory-ready, run the scaffolding wizard:

### Via Agent Chat
```text
$orchestrate new verce-mvp
```
The agent guides you through project purpose, suggests a framework (Next.js, Expo, Vite, Python, Rust, Go), installs `find-skills` into the project source, creates `.factory.yml`, and sets up the GitHub remote.

### Via CLI Tool
```bash
python3 scripts/scaffold_project.py \
  --name verce-mvp \
  --framework nextjs \
  --purpose "Interactive customer billing MVP" \
  --github \
  --public \
  --webhook-url https://factory.example.com/webhook
```

---

## 2. CLI Runner (`factory_runner.py`)

The primary execution vehicle is the CLI runner. It creates isolated worktrees under `~/.pinata-factory/worktrees/<repo-slug>/<issue-id>` (outside any git repo). Worktrees persist until `--cleanup` or `--cleanup-stale`. Remote URLs and `owner/repo` slugs are cached as bare mirrors under `~/.pinata-factory/mirrors/`.

```bash
python3 scripts/factory_runner.py \
  --repo https://github.com/my-org/my-project.git \
  --issue 42 \
  --branch feat/42-new-feature
```

### Supported Flags

| Flag | Required | Description |
| :--- | :--- | :--- |
| `--repo` | No | Target project git repository URL, remote, or local directory path (defaults to active project in `.factory/active_project.json`) |
| `--issue` | Yes | Target issue number or unique identifier |
| `--branch` | Yes | Branch name to checkout or create |
| `--dry-run` | No | Print actions without altering files or creating worktrees |
| `--base-dir` | No | Custom worktree staging directory (defaults to `~/.pinata-factory/worktrees`, or `FACTORY_WORKTREES_DIR`) |
| `--cleanup` | No | Discard the issue worktree. Refuses unmerged trees unless `--force` is also set |
| `--force` | No | Explicit consent to delete an unmerged worktree |
| `--list-stale` | No | List worktrees older than 14 days |
| `--cleanup-stale` | No | Delete only merged worktrees older than 14 days |

---

## 2.1 Project Registry & Interactive Selection (`select-project`)

Pinata Factory maintains a multi-project registry (`.factory/projects.json`) validated against `.factory/schemas/projects-registry.schema.json`:

```bash
# List all configured and auto-discovered projects
python3 scripts/projects_registry.py list

# Register a new target project
python3 scripts/projects_registry.py add /path/to/my-project --name "My Project"

# Select active project for current session
python3 scripts/select_project.py --select "my-project"
```

### Workspace Boundary & Pre-Tool Hook Guard
When operating within T3 Code:
- **Autonomous Engineering** (`$orchestrate code`, `$orchestrate bug`): Executes via `factory_runner.py` inside isolated Git staging worktrees.
- **Interactive Design** (`interface-engineering`, `/interface-init`): If an external project is chosen from the Hub, the agent triggers `t3_thread_launch` to create a dedicated thread bound to that `projectId`, giving direct workspace access and avoiding IDE sandbox pre-tool hook denials.

---

## 3. Zero-Config Framework Detection & `.factory.yml`

By default, the factory automatically detects standard build and verification commands:

| Language / Marker | Detected Framework | Default Verify Command | Package Manager |
| :--- | :--- | :--- | :--- |
| `package.json` | Node.js (`node`) | `npm test` | `npm` |
| `pyproject.toml` / `requirements.txt` | Python (`python`) | `pytest` | `pip` |
| `Cargo.toml` | Rust (`rust`) | `cargo test` | `cargo` |
| `go.mod` | Go (`go`) | `go test ./...` | `go` |

### Customizing with `.factory.yml`

For multi-step verification or custom setups, add a `.factory.yml` to the root of the target project:

```yaml
# .factory.yml
name: customer-billing-service
framework: node
base_branch: main
verify_command: npm run test:ci && npm run lint
build_command: npm run build
package_manager: pnpm

# Skill overrides
exclude_skills:
  - apple-design
  - mobile-native

# Multi-identity Git overrides
github_user: my-org-bot
git_email: bot@my-org.com

# Memory tier (global, local, or dual)
memory_tier: global
```

The configuration is strictly validated against `.factory/schemas/factory-adapter.schema.json`.

---

## 4. Layered Skills Resolution (`skills_resolver.py`)

When an external worktree is staged, `skills_resolver.py` dynamically overlays Global Core Skills from the factory repository into `.agents/skills/`:

1. **Symlink Isolation**: Global skills are linked via symlinks without committing anything to the client project's git index.
2. **Local Precedence**: If the client repository defines its own `.agents/skills/<skill-name>`, the local version takes precedence and the global skill is not linked.
3. **Exclusion Filtering**: Skills listed under `exclude_skills` in `.factory.yml` are omitted.

```bash
# Manually overlay skills into a worktree
python3 scripts/skills_resolver.py --worktree ~/.factory/worktrees/my-project/42

# Clean up overlay symlinks
python3 scripts/skills_resolver.py --worktree ~/.factory/worktrees/my-project/42 --clean
```

---

## 5. Webhook Listener Daemon (`factory_daemon.py`)

To dispatch agent runs automatically from GitHub issues, run the lightweight HTTP daemon. By default, it operates in `--dry-run` mode for safety; pass `--no-dry-run` for live execution:

```bash
# Default: dry-run mode (safely simulates runs without modifying repositories)
python3 scripts/factory_daemon.py --port 8088 --concurrency 4

# Live runner execution mode (executes factory_runner against target repositories)
python3 scripts/factory_daemon.py --port 8088 --concurrency 4 --no-dry-run
```

### GitHub Webhook Configuration
1. In your GitHub repository settings, navigate to **Webhooks** $\to$ **Add webhook**.
2. **Payload URL**: `https://<your-factory-domain>/webhook` (or ngrok/tunnel during development).
3. **Content type**: `application/json`.
4. **Events**: Select **Issues**.
5. When an issue is labeled with `agent`, the daemon receives the event and queues an asynchronous job in the runner thread pool.

---

## 6. Git Identity Governance (`git_identity.py`)

All commits and PR operations strictly default to `cesarchavezcal` (`cesarchavezcal@gmail.com`).

The governance engine automatically:
- Checks `gh auth status` before git push/PR creation.
- Switches active `gh` auth to `cesarchavezcal` (or custom user from `.factory.yml`).
- Automatically restores the previous account upon completion or failure.
