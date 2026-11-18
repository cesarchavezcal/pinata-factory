# Interface Engineering: Multi-Environment & Multi-Stack Adaptation Guide

This guide details how to adapt and deploy the `interface-engineering` skill system across diverse **AI agent environments** and **frontend technology stacks**.

---

## 1. Slash Commands & Equivalent Invocations

In environments where interactive slash commands (like `/interface-init`) are supported (e.g., Cursor, Claude Code with custom tools), commands can be triggered directly.

In environments where slash commands are **not available** (e.g., T3 Code CLI, headless CI, standard GitHub Copilot chat, script runners), use the documented equivalent invocations below:

| Slash Command | Equivalent Invocation (CLI / Prompt / Script) | Underlying Specialized Skill | Primary Action |
| :--- | :--- | :--- | :--- |
| **`/interface-init`** | `$orchestrate init` or `"Initialize interface engineering for this project"` | `interface-init` | Inspects project, discovers existing design assets, creates `.factory/interface-manifest.json` without overwriting existing assets. |
| **`/interface-plan`** | `$orchestrate plan <issue>` or `"Plan the interface and component architecture for [feature]"` | `interface-planning` | Translates user journeys and intent into an interface plan; evaluates Reuse -> Compose -> Extend -> Create. |
| **`/interface-audit`** | `$orchestrate audit` or `"Audit the interface for duplication, inconsistencies, a11y, and responsiveness"` | `interface-audit` | Evaluates 5 dimensions; documents current system first, separating observed facts from proposed improvements. |
| *(ordinary request)* | `"Implement [feature UI]"` (processed via `interface-engineering`) | `interface-engineering` | Automatically selects and loads required sub-skills lazily without manual user intervention. |

---

## 2. Adaptation by Agent Environment

### A. T3 Code / Antigravity Harness
- **Location**: `.agents/skills/interface-*` loaded automatically via T3 Code skill discovery.
- **Context Management**: Token-efficient dynamic loading. The top-level orchestrator (`interface-engineering`) preloads only the sub-skills needed for the specific prompt turn.
- **Handoffs**: Follows the five-runner architecture (`$brief -> $planner -> $work -> $review -> $ship`), saving artifacts under `<target_repo>/artifacts/<id>/`.

### B. Cursor
- **Rule Placement**: Defined in `.cursor/rules/interface-engineering.mdc` (`alwaysApply: true` or scoped to frontend files).
- **Slash Commands**: Mapped directly in Cursor Chat via `/interface-init`, `/interface-plan`, `/interface-audit`.
- **Subagent Delegation**: Uses configured model roles (e.g., `builder-flash`, `builder-grok`, `interrogator-grok`).

### C. Claude Code
- **Configuration**: Expose through `CLAUDE.md` or `.claude/commands/`.
- **Invocation**: Trigger via prompt prefixes:
  ```
  claude "interface-init: discover existing components and initialize .factory/interface-manifest.json"
  ```
- **Tool Mapping**: Reads `.agents/skills/interface-engineering/SKILL.md` as reference documentation.

### D. GitHub Copilot & Copilot Workspace
- **Configuration**: Documented in `.github/copilot-instructions.md`.
- **Convention**: Instruct Copilot to adhere to the `Reuse -> Compose -> Extend -> Create` order and consult `.factory/interface-manifest.json` before writing new UI components.

### E. Headless CLI / Factory Daemon
- Automated CI/CD pipelines run the Python runner:
  ```bash
  python3 scripts/factory_runner.py --repo <path> --issue <id>
  ```
- Reads the project's `.factory/interface-manifest.json` to resolve paths, verification scripts (`verify-<app>`), and CI checks.

---

## 3. Adaptation by Frontend Stack

The interface-engineering methodology is stack-agnostic. The table below outlines stack-specific mappings:

| Stack | Component Path Convention | Style / Token Location | Verification Harness (`verify-<app>`) |
| :--- | :--- | :--- | :--- |
| **React / Next.js** | `src/components/ui/`, `src/components/`, `src/features/` | `src/app/globals.css`, `tailwind.config.ts`, `tokens.json` | `npm test`, `npm run build`, `npm run lint` |
| **Vue / Nuxt** | `components/base/`, `components/features/` | `assets/css/main.css`, `uno.config.ts` | `npx vitest run`, `npx nuxi typecheck` |
| **Svelte / SvelteKit** | `src/lib/components/` | `src/app.postcss`, `src/lib/tokens/` | `npm run test`, `npm run check` |
| **iOS (SwiftUI)** | `Sources/Views/Components/`, `Sources/Features/` | `Sources/DesignTokens/Colors.swift`, `Typography.swift` | `swift test`, Xcode build |
| **React Native / Expo**| `components/ui/`, `components/primitives/` | `constants/Colors.ts`, `styles/tokens.ts` | `npx jest`, `npx expo-doctor` |
| **Static HTML / Tailwind** | `templates/partials/`, `src/partials/` | `dist/output.css`, `tailwind.config.js` | `npm run build:css`, html-validate |

### Key Stack Rules:
1. **Never Force Incompatible Conventions**:
   - In React/Next.js: use standard props and React composition.
   - In Vue: use slots and props.
   - In Svelte: use snippets or slots.
   - In SwiftUI: use View modifiers and protocols.
2. **Atomic Design is a Flexible Reference**:
   - Never force a stack that uses feature-based folder organization to reorganize into rigid `atoms/`, `molecules/`, `organisms/` folders. Respect the existing architecture.
3. **Registry and Manifest Placement**:
   - Always place `interface-manifest.json` under `.factory/` in the target project repository.
   - Keep the hub repository strictly free of target project tokens and design assets.
