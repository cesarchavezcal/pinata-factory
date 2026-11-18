# Plan Specification: Issue #254 (Remote Sync on Intake & Pinata UI Reconciliation)

## Architecture Overview

This plan coordinates two interrelated subsystems:
1. **Intake Remote Sync Engine** inside the Agent Factory Hub (`subzero-agent-factory`), preventing repository drift by automatically fast-forwarding target repositories upon project selection.
2. **Production Editorial Component System** inside `pinata-website`, aligning components with the live production design system at [pinata-website.vercel.app](https://pinata-website.vercel.app/) and implementing an accessible `EmojiPicker` using `@ui-sdk/react`.

```mermaid
flowchart TD
    subgraph IntakeFlow [select-project Intake]
        Sel["python3 scripts/select_project.py --select <project>"] --> CheckDirty{"Working tree clean?"}
        CheckDirty -->|No| WarnDirty["Warn & skip fast-forward\n(Preserve local edits)"]
        CheckDirty -->|Yes| CheckBranch{"On default branch\n(main/master)?"}
        CheckBranch -->|No| SkipBranch["Skip fast-forward\n(Preserve feature branch)"]
        CheckBranch -->|Yes| Fetch["git fetch origin <default-branch>"]
        Fetch --> Pull["git pull --ff-only origin <default-branch>"]
        Pull --> SaveActive["Save to .factory/active_project.json"]
        WarnDirty --> SaveActive
        SkipBranch --> SaveActive
    end

    subgraph PinataUI [pinata-website Visual System]
        EditorialStyle["Maëlle-Inspired Editorial Design\n(#163cae blue, #FFFFFF cards, emerald accents)"]
        EmojiPicker["EmojiPicker.tsx\n- Search input\n- Arrow keys grid navigation\n- Enter selection\n- Screen reader live region"]
        ShowcaseRoute["/[locale]/emoji-picker/page.tsx\n(Integrated with proxy.ts i18n)"]
        
        EditorialStyle --> EmojiPicker
        EmojiPicker --> ShowcaseRoute
    end
```

---

## 1. Tracer-Bullet Tickets (Decomposition & Dependency Sequence)

The work is partitioned into three vertical tracer bullets:

### Ticket 254.1: Intake Remote Default Branch Synchronization (Hub)
- **Scope**:
  - Implement `sync_remote_default_branch(project)` in `scripts/select_project.py`.
  - Add `--pull` (default: True) and `--no-pull` CLI flags.
  - Fail-safe checks: abort pull if uncommitted modifications exist (`git status --porcelain`) or branch != default branch.
  - Document workflow in `.agents/skills/select-project/SKILL.md`.
- **Dependencies**: None.
- **Verification**: 11/11 unit tests in `tests/test_select_project.py`.

### Ticket 254.2: Production Style Restoration & EmojiPicker (Target: `pinata-website`)
- **Scope**:
  - Reconcile local repository with `origin/main` (`4d8b12d`), discarding uncommitted dark-cosmic experiments.
  - Implement `src/components/EmojiPicker.tsx` utilizing `@ui-sdk/react`.
  - Provide full keyboard navigation: Down from search to grid, arrow keys across grid rows/columns, Enter to select.
  - Screen reader accessibility: `aria-live="polite"` feedback on selection.
  - Styling: Royal blue background (`oklch(0.42 0.22 262)` / `#163cae`), white surface cards, subtle borders (`rgba(255,255,255,0.12)`), emerald badges (`#10B981`).
- **Dependencies**: Ticket 254.1.
- **Verification**: `npm run build` succeeds (exit code 0); `npm test` passes 41/41 suites.

### Ticket 254.3: Showcase Page & i18n Routing Integration (Target: `pinata-website`)
- **Scope**:
  - Create `src/app/[locale]/emoji-picker/page.tsx` adhering to Next.js App Router and `src/proxy.ts` i18n redirects.
  - Mount live `EmojiPicker` with status badge and copy feedback.
- **Dependencies**: Ticket 254.2.
- **Verification**: Live runtime verification on `http://localhost:3000/en/emoji-picker`.

---

## 2. File Diff Plan

| Repository | Path | Purpose |
| :--- | :--- | :--- |
| `grok-bot-agent-factory` | `scripts/select_project.py` | Add `sync_remote_default_branch()`, `--pull`, `--no-pull` |
| `grok-bot-agent-factory` | `.agents/skills/select-project/SKILL.md` | Document intake auto-sync behavior |
| `grok-bot-agent-factory` | `tests/test_select_project.py` | Add 4 unit tests covering sync scenarios |
| `grok-bot-agent-factory` | `tests/test_interface_engineering_e2e.py` | Allow `AVAILABLE` state for brownfield verify skill |
| `pinata-website` | `src/components/EmojiPicker.tsx` | Accessible emoji picker matching editorial styling |
| `pinata-website` | `src/app/[locale]/emoji-picker/page.tsx` | Localized preview and showcase page |

---

## 3. Edge Cases & Safeguards

1. **Uncommitted Local Changes in Target Repo**:
   - *Risk*: A hard git pull or merge could overwrite uncommitted work.
   - *Mitigation*: Run `git status --porcelain`. If output is non-empty, emit a warning log and skip the pull.
2. **Target Repo on a Feature Branch**:
   - *Risk*: Pulling `origin/main` directly into a feature branch causes unintentional merge commits or conflicts.
   - *Mitigation*: Run `git rev-parse --abbrev-ref HEAD`. If `HEAD != default_branch`, skip pulling.
3. **Next.js i18n Route Interception**:
   - *Risk*: Adding routes at root `src/app/emoji-picker/` triggers a 307 redirect by `proxy.ts`.
   - *Mitigation*: Nest under `src/app/[locale]/emoji-picker/page.tsx`.

---

## 4. Test Plan & Acceptance Criteria

- [x] `tests/test_select_project.py`: Clean pull, dirty tree, non-git dir, branch mismatch scenarios pass (11/11 OK).
- [x] Full Factory test suite passes (`tests/test_interface_engineering_e2e.py` passes 7/7 OK).
- [x] Target repository `npm run build` exits code 0 with zero lint or TypeScript errors.
- [x] Target repository `npm test` passes 41/41 unit test suites.
- [x] Visual validation on `http://localhost:3000/en/emoji-picker` matches production editorial theme.
