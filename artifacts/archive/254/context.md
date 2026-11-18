# Context Scout: Issue #254 (Remote Sync on Intake & Pinata UI Reconciliation)

## Objective
Establish automated remote synchronization during project selection in `subzero-agent-factory` to eliminate local-versus-remote drift, and reconcile `pinata-website` with its authentic production design system (https://pinata-website.vercel.app/) by implementing an accessible `EmojiPicker` adhering to the Maëlle-inspired Minimal Editorial palette.

## Core Decisions & Boundary Seams
1. **Intake Synchronization Seam (`scripts/select_project.py`)**:
   - `sync_remote_default_branch(project)` executes automatically on `--select <target>`.
   - Checks `git symbolic-ref refs/remotes/origin/HEAD` (or fallback to `origin/main` / `origin/master`).
   - Strictly fast-forwards (`git pull --ff-only`) only when `git status --porcelain` is clean and HEAD matches the default branch.
   - Provides `--pull` (default: True) and `--no-pull` flags for explicit opt-out.
2. **Factory Hub Test Boundary**:
   - Tests in `tests/test_select_project.py` mock all git subprocess invocations to guarantee deterministic, isolated unit verification without relying on network or mutating local clones.
3. **Target Project Seam (`pinata-website`)**:
   - Production palette: Royal blue (`#163cae`), high-contrast white card containers (`#FFFFFF`), subtle `border-white/12`, and emerald green (`#10B981`) status indicators.
   - Component isolation: [`src/components/EmojiPicker.tsx`](file:///Users/cesaradalbertochavezcalderon/Personal/pinata-website/src/components/EmojiPicker.tsx) uses `@ui-sdk/react` foundations, keyboard event handling (`ArrowUp`, `ArrowDown`, `ArrowLeft`, `ArrowRight`, `Enter`), and screen reader live region announcements.
   - i18n routing seam: Pages must reside in `src/app/[locale]/...` to align with `src/proxy.ts` middleware and prevent redirect loops.
