---
name: pr
description: "Use when writing a PR body."
metadata:
  credits:
    skill: show-me
    author: Dex Horthy
    organisation: Humanlayer
    url: "https://github.com/humanlayer/skills/blob/main/plugins/show-me/skills/show-me/SKILL.md"
---

Use this template for writing the PR body:

```markdown
## Why

<!-- 1–3 sentences explaining the problem and approach. Link context or parent epic if applicable. -->

## What changed

<!-- Concise summary or diff-sketch of the modifications. -->

## How it was tested

> [!IMPORTANT]
> **PROOF RULE**: A step only counts if the PR links its proof file (e.g. `artifacts/<id>/verify.md` with screenshots or `artifacts/<id>/audit.json` with model name and verdict). No file means the step did not run and must NOT be claimed. If a step cannot run, record `NOT RUN: <reason>`.

- **Models Used**: `builder: <builder-model>`, `auditor: <auditor-model>` (read from `models.yml`)
- **Runtime Proof** (`exitCode: 0`): [verify.md](artifacts/<id>/verify.md)
```text
# verification command output
```
- **Audit Verdict**: [audit.json](artifacts/<id>/audit.json)
```text
verdict: PASS
```

Closes #<!-- number (never use Refs #N; for final deploy sub-issue of an epic, also add Closes #EPIC) -->

## Merge verdict

- **Verdict**: <AUTO-MERGE | WAIT FOR CÉSAR (<reason>) | DO NOT MERGE (<reason>)>
- **Checks Run**:
  - <check>: <proof / exitCode>
- **Checks NOT RUN**:
  - <check>: NOT RUN: <reason>
- **Merge Order**: <PR stack merge order, e.g. PR #188 -> PR #189, or "None / direct on main">
```

## Sections

Skip all preambles and keep prose brief. Use the user's domain language from `GLOSSARY.md`.

### Why

Brief explanation of the problem, motivation, and solution approach (1–3 sentences). Link parent issues or specifications.

### What changed

Pick the smallest view that makes the key point clear.

- Show logic or an algorithm as pseudocode:

```text
on(save)
  if content is unchanged
    return cached result
  write new content
  return fresh result
```

- Show runtime control flow as a call tree:

```text
submitForm
  createSession
    persistPrompt
    launchAgent
  navigateToSession
```

- Show UI structure as a component tree, including state and module boundaries that matter:

```text
<SessionPage> (apps/example/src/routes/session.tsx)
  useSessionEvents()
  <SessionToolbar>
    <RunSkillButton> (packages/ui)
```

- Show file responsibility or a broad refactor as a shallow file tree:

```text
src/
├── commands/       # parses user actions
├── sessions/       # owns session state
└── transport/      # sends API requests
```

- Show component interaction, control flow, or data flow with Mermaid:

```mermaid
sequenceDiagram
    participant User
    participant UI
    participant Daemon
    User->>UI: choose command
    UI->>Daemon: send expanded prompt
    Daemon-->>UI: stream result
```

- Use `diff` when the point is what changes and the surrounding shape already exists. Match the diff shape to the topic.

For a component change:

```diff
 <SessionPage>
   useSessionEvents()
   <SessionToolbar>
+    <RunSkillButton />
   <SessionTimeline>
+    <SkillResultCard />
```

For a file-layout change:

```diff
 src/
 ├── commands/
+│   └── show-me.ts       # expands the slash command
 ├── sessions/
-└── transport.ts
+└── transport/
+    ├── client.ts
+    └── stream.ts
```

For a call-tree or call-stack change:

```diff
 submitForm
   createSession
     persistPrompt
+    expandSkillMention
     launchAgent
-  navigateToSession
+  navigateToSession
+    subscribeToEvents
```

For a state or control-flow change:

```diff
 on(save)
-  write content
+  if content is unchanged
+    return cached result
+  write new content
+  invalidate cache
```

- Show the whole block when most of it is new, when omitted context would hide ownership or order, or when the user needs a copyable target shape:

```ts
function expandSkill(command: string): string {
  const skillName = command.slice(1);
  return `use the ${skillName} skill`;
}
```

#### Guidance

Place each visual next to the short text it supports. Keep only the calls, files, props, states, and boundaries needed to answer the user's current question or the options to resolve the current discussion point.

You may use one of these, you may use several, it is unlikely you will use all of them. Use your judgement and don't overwhelm the user.

### How it was tested

Concrete evidence and verification that the change works.
- Proof files are required: every step must link its proof file (e.g. `artifacts/<id>/verify.md` with screenshots or `artifacts/<id>/audit.json` with model name and verdict). No file means the step did NOT run.
- Include models dynamically read from `models.yml` (`builder` and `auditor`).
- Include runtime verification proof (Phase 4a `verify-app` / `verify-<app>` or test run output with `exitCode: 0` linking `artifacts/<id>/verify.md`).
- Include independent adversarial interrogation verdict (Phase 4b Grok audit `verdict: PASS` linking `artifacts/<id>/audit.json`).

Screenshots are S-tier for visual changes.
Execution-based evidence is A-tier: test results, console output showing exact tests passing.

### Closes #N

Mandatory issue closing directive. Always use `Closes #N` (never `Refs #N`). For the final deploy sub-issue of an epic, also append `Closes #<EPIC_NUMBER>`.

### Merge verdict

Mandatory explicit Merge verdict line at the end of every PR body, one of:
- `AUTO-MERGE (low-risk + CI green + independent audit passed)`
- `WAIT FOR CÉSAR (high-risk or normal tier, with the reason)`
- `DO NOT MERGE (failing or missing checks)`

Requirements:
- The verdict is computed from `scripts/classify_pr_risk.py` output + CI status + audit proof, not self-asserted by the builder.
- The builder may NOT mark its own work as reviewed (`builder != auditor`, `builder != reviewer`).
- `poteto-mode` tests are NOT a review; passing tests alone do not grant review approval.
- Must explicitly list checks run vs checks `NOT RUN` (with real proof files or commands).
- Must explicitly declare the merge order for stacked PRs (e.g. `PR #188 -> PR #189` or `None (direct on main)`).
