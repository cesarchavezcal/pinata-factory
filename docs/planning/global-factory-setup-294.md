# Global Factory setup — issue #294

**Branch:** `feat/294-global-factory-setup`  
**Issue:** [#294](https://github.com/cesarchavezcal/pinata-factory/issues/294) (part of #290)  
**Brief:** `.factory/briefs/294.md`  
**One PR.** Pure planning only; this document does not change application code.

**Models:** `models.yml` on this branch sets `planner: gemini-4-neon-xhigh`. This plan was written by Grok 4.7 because that Gemini slug is not available in this session. The builder role stays `models.yml` `builder` (`gemini-4-neon-medium`). Do not edit `models.yml` to record that fact.

## Destination

A non-technical contributor can install Pinata Factory once, from a plugin manifest or one pasted chat prompt, into an injectable home directory. The install links the existing 41 skills into detected engines, proves the link with readback, falls back to a copy when a probe cannot see a symlink, notices updates without applying them, and can resume, discard, or uninstall in plain English.

## Goal

Ship `scripts/global_factory_setup.py` plus fixtures and tests that:

- Install `~/.pinata-factory/` idempotently (41 global skills, CLI copies, preset, state) and link every detected engine with readback.
- Keep a per-skill symlink when an injectable discovery probe can read `SKILL.md` through it, and replace that engine’s links with real directory copies when the probe cannot.
- Run a 24-hour update check that is rate-limited, returns within the offline timeout (default 2 seconds), defers during an active task, and never applies an update.
- Document and fixture-validate Antigravity and Claude plugin manifests and the one-prompt Codex/wrapper bootstrap.
- Decide to launch browser GitHub OAuth when `gh` is unauthenticated, without performing OAuth in tests.
- Uninstall only Factory-owned files, and resume or discard an unfinished worktree under the Factory worktree root.
- Map a small set of plain-English phrases onto those actions.

## Problem Statement

Contributors still meet Pinata Factory as a repository full of scripts. Journey Step 1 and Blueprint Stage 1 require a one-time machine install that PMs and designers can start from a plugin click or a single chat prompt. Journey Step 7 and Blueprint Stage 6 require a later, non-blocking update notice and a way to resume or discard unfinished work. None of that exists as a home-scoped installer. `scripts/skills_resolver.py` only symlinks skills into a project worktree. `scripts/init.sh` tells a missing `gh` session to run `gh auth login` in a terminal and exits. `scripts/setup-models.sh` writes the repository `models.yml`.

## Solution

The chat agent, or a plugin host, calls one Python module. The user never has to open a terminal. The module installs under a passed-in home directory, links skills, selects an allowlisted model preset, and returns plain-English results. A later call only checks for a newer release. Applying an update, discarding work, or uninstalling happens only when the user says the matching phrase.

## User Stories

1. As a first-time contributor in Claude or Antigravity, I want a plugin manifest the host can install, so that I do not copy a repository template.
2. As a first-time contributor in Codex, T3 Code, Conductor, or Paseo, I want one plain-English prompt to paste, so that the agent performs setup for me.
3. As that contributor, I want setup to be safe to run again, so that a second run does not duplicate skills, break links, or change my preset.
4. As that contributor, I want every detected engine to show the same skill text the Factory installed, so that a link that did not actually resolve is not reported as success.
5. As a Codex or wrapper user, I want setup to leave a real skill directory when the host cannot see a symlink, so that skills still load.
6. As a Claude or Antigravity user whose host can see symlinks, I want setup to keep the symlink, so that a later Factory update is one tree, not a stale copy.
7. As a wrapper user, I want T3 Code, Conductor, and Paseo to inherit Claude and/or Codex skills, so that setup does not invent a fourth skill root.
8. As a project owner, I want `<project>/.agents/skills/<name>` to beat the global skill of the same name, so that product skills stay local.
9. As a returning contributor, I want at most one calm update sentence per 24 hours, so that I am not nagged.
10. As a contributor mid-task or offline, I want the check to finish quickly and change nothing in the active install, so that work is not interrupted.
11. As a contributor who replies “Update the Factory”, I want the install refreshed and the previous tree kept, so that I can roll back.
12. As a contributor who is not signed in to GitHub, I want the agent to open browser OAuth and still keep the local install if I cancel.
13. As a contributor who reopens a project, I want a resume or discard choice for an unfinished worktree, and I want discard to be unable to delete my main checkout.
14. As a contributor who says “Uninstall the Factory”, I want Factory files and Factory-owned engine links removed, and unrelated skills left alone.
15. As César reviewing the PR, I want `Closes #294` and a high-risk hold, so that this script change is not auto-merged.

## Decisions so far

Recorded here on purpose. No wayfinder map, no child tickets, no GitHub comments.

1. **Symlink versus copy.** Codex, T3 Code, Conductor, and Paseo are not treated as symlink-capable. Blueprint Stage 1 still links by symlink first. The failure mode “Symlink / Discovery Mismatch” requires a copy fallback and readback, per engine, leaving other engines alone. `skills_resolver.py` never probes engine discovery; it only overlays a worktree. The installer therefore writes per-skill symlinks, then asks an injectable probe. The default probe is “`SKILL.md` can be read through that path” (ordinary OS follow). A probe that returns false replaces that engine’s Factory symlinks with real directories and must pass readback afterward. Wrappers have no skill directory of their own (failure mode “Wrapper Engine Not Linked”). If `~/.codex` exists they inherit Codex; if `~/.claude` exists they inherit Claude; if both exist they inherit both, because both roots were linked anyway.
2. **The 41 skills already exist.** Tier 1 in `docs/planning/global-factory-ux-and-skill-tiering.md` is the same 41 directories now under `.agents/skills/` (32 core + 9 `interface-*`). `tests/test_interface_engineering_e2e.py` already treats `ui-sdk` as outside that bundle. The installer copies those names only. It does not add a skill. No new hub skill is required; the bootstrap entry is a prompt file plus this script. The existing `setup-models` skill remains one of the 41 and is copied, not rewritten.
3. **Presets stay on the allowlist.** Journey text names `gemini`, `claude`, `codex`, and `hybrid`. `models.templates.yml` only defines `gemini`, `grok`, and `gemini-grok`, and `AGENTS.md` forbids Claude and OpenAI model slugs. Auto-select writes `~/.pinata-factory/models.yml` from those three templates only. `gemini-grok` is the hybrid preset. Unknown provider names, including `claude` and `codex`, do not select a template; an empty probe uses `default_template` (`gemini`). A second setup does not change a preset already stored in state. Do not execute `scripts/setup-models.sh`; it writes the repository `models.yml`.
4. **OAuth is a decision, then an injected launch.** Reuse `GitIdentityManager.parse_active_account` on status text. Do not edit `scripts/git_identity.py`. Unauthenticated means the next action is `gh auth login --web --hostname github.com`. Tests supply a fake runner. Cancel leaves the install in place. `scripts/init.sh` stays as the legacy terminal path.
5. **Update check is not an update.** Explicit `apply_update` is a separate function. The check never calls it.
6. **Worktree hooks are new and narrow.** Do not change `WorktreeManager` in `scripts/factory_runner.py` (hub path and `atexit` cleanup stay as they are). Resume and discard operate only on `<home>/.pinata-factory/worktrees/<repo>/<issue>`.

## Seams

Create:

- `scripts/global_factory_setup.py` — install, link, probe, preset, update check, explicit update, auth decision, phrases, uninstall, resume, discard.
- `share/pinata-factory/BOOTSTRAP.md` — the one prompt.
- `share/pinata-factory/plugins/claude/plugin.json`
- `share/pinata-factory/plugins/antigravity/plugin.json`
- `tests/test_global_factory_setup.py`

Do not edit:

- `README.md`
- `AGENTS.md`, `CONTEXT.md`, `docs/adr/`
- `.agents/` (skills, agents, rules)
- `models.yml`, `models.allowed.yml`, `models.templates.yml`
- `scripts/init.sh`, `scripts/sync-template.sh`, and any other legacy template installer
- `scripts/setup-models.sh`, `scripts/git_identity.py`, `scripts/skills_resolver.py`, `scripts/factory_runner.py`
- Nagging or urgency copy; mid-task auto-update

Library functions take `home: Path` and never call `Path.home()` or `os.path.expanduser`. The only `HOME` read is `main()`, and tests that exercise `main()` do it in a subprocess whose `HOME` is a temp directory. Every other test passes the temp home in-process.

## Implementation Decisions

**Install layout.** `<home>/.pinata-factory/skills/<name>/` holds a real copy of each Tier 1 skill that exists in the source tree. Also copy into `<home>/.pinata-factory/cli/` the new module plus unmodified copies of `git_identity.py` and `skills_resolver.py` so the installed tree can import them. Copy `share/pinata-factory/` to `<home>/.pinata-factory/share/`. Write `<home>/.pinata-factory/state.json` and `<home>/.pinata-factory/models.yml`.

**Engine dirs.** Antigravity is `~/.gemini/skills`. Claude is `~/.claude/skills`. Codex is `~/.codex/skills`. Shared agents are `~/.agents/skills`. Link per skill directory inside those folders. Do not replace the parent folder when it already contains unrelated skills. If the parent itself is a symlink, replace only that parent symlink with a real directory, then link children. An engine is detected when its home directory exists (`~/.gemini`, `~/.claude`, `~/.codex`) or when the caller passes an explicit engine list. `~/.agents/skills` is always linked.

**Owned marker.** Each copied skill directory contains `.pinata-factory-owned`. Uninstall removes Factory symlinks whose target resolves under `<home>/.pinata-factory/` and copied skill dirs that contain the marker. Anything else under `~/.codex/skills` stays.

**Readback.** For each linked skill, read `SKILL.md` and compare it to the canonical install copy. The report records `method` as `symlink` or `copy` and fails that engine if readback fails. Other engines are unchanged.

**Preset.** `select_preset({"gemini"})` → `gemini`; `{"grok"}` → `grok`; both → `gemini-grok`; empty or only unknown names → `gemini`. Written role map is the matching `models.templates.yml` `roles` block. Assert `auditor` and `builder` differ.

**Update check.** `check_for_update(home, now, fetcher, task_in_progress, timeout_s=2.0)`:

- `task_in_progress=True`: status `deferred`, fetcher not called, `last_notice_at` unchanged, no skill, model, link, or worktree writes.
- Last successful check younger than 24 hours: status `rate_limited`, fetcher not called.
- Fetcher that does not return before `timeout_s`: status `offline`, elapsed within the timeout, install bytes unchanged, `last_update_check_at` not advanced (a failed attempt must not hide a later check).
- Remote version equal to `state.json` `installed_version`: `up_to_date`, no notice.
- Remote version different: one notice, then `last_notice_at` and `last_update_check_at` set. A second call inside 24 hours does not fetch and does not return another notice.
- Default `timeout_s` is `2.0` (`DEFAULT_UPDATE_TIMEOUT_SECONDS`).
- Notice text is exactly `Pinata Factory {version} is available. Reply "Update the Factory" when you want it installed.` It must not contain `urgent`, `asap`, `right now`, `don't miss`, `immediately`, or `!!!`.

`apply_update` runs only when called directly. It moves the current `skills/` tree to `releases/<old-version>/` and installs the new source. The check does not call it.

**Auth.** Status return code nonzero, or status text with no parsed account, yields `launch_browser_oauth` and argv `["gh", "auth", "login", "--web", "--hostname", "github.com"]`. A parsed account yields `already_authenticated` and does not launch. `run_auth_gate` calls the injected status runner and, only in the launch case, the injected launch runner. User-facing text: `GitHub needs a sign-in in the browser. You can cancel and the local setup stays in place.` A nonzero launch result leaves `.pinata-factory/` in place.

**Plugin fixtures.** Both JSON files include `name` = `pinata-factory`, a `version`, a `description`, and a `skills` path. Antigravity adds `"engine": "antigravity"`. Install writes Claude’s manifest to `<home>/.claude/plugins/pinata-factory/.claude-plugin/plugin.json` and Antigravity’s to `<home>/.gemini/plugins/pinata-factory/plugin.json`, with `skills` set to the absolute `<home>/.pinata-factory/skills` path. Tests load the JSON and assert those keys and that the skills path exists. The 1-click control is the host’s; this PR only ships the manifest the host reads.

**Bootstrap prompt.** `share/pinata-factory/BOOTSTRAP.md` is one prompt the user pastes. It must contain `Set up Pinata Factory on this machine.`, `Do not ask the user to open a terminal.`, and the four reply phrases below. It must not contain `urgent`, `ASAP`, `right now`, `don't miss`, or `nag`.

**Phrases.** Exact, case-sensitive:

- `Update the Factory` → `apply_update` only
- `Resume my unfinished task` → resume the single unfinished worktree, or say there is nothing to resume
- `Discard my unfinished task` → delete that worktree directory only
- `Uninstall the Factory` → uninstall

Any other text, including a partial match, performs none of those side effects. Resume copy: `You have unfinished work on {repo} #{issue}. Reply "Resume my unfinished task" or "Discard my unfinished task".` Install-ready copy must not contain the word `terminal`.

**Worktrees.** An unfinished task is a directory `<home>/.pinata-factory/worktrees/<repo>/<issue>/state.json` with `"status": "unfinished"`. Resume sets status to `active` and returns the path. Discard deletes only that directory. If the resolved path is not inside `<home>/.pinata-factory/worktrees`, discard raises and deletes nothing.

**Precedence.** `effective_skill(home, project, name)` returns `<project>/.agents/skills/<name>` when that `SKILL.md` exists, otherwise the global skill. Global setup never writes under the project. Existing `resolve_skills_overlay` behavior (local non-symlink preserved) stays the worktree overlay; this PR does not change it.

**`main` contract.** `python3 -m scripts.global_factory_setup` reads `HOME` from the environment and calls `install_factory`. Subcommands or phrase arguments dispatch the other functions. Tests of the library do not need `main`.

## Testing Decisions

Good tests call the public functions, use `tempfile.TemporaryDirectory` as `home`, and assert files, return values, and non-mutation. They do not assert private helper structure. They do not touch the developer’s real home. Prior art: `tests/test_skills_resolver.py` (temp dirs, symlink versus local preserve), `tests/test_git_identity.py` (auth status text), `tests/test_models.py` (template presets).

Red then green, in `tests/test_global_factory_setup.py`. A missing module or a wrong return is the red. One PR turns them green together; do not leave a slice red.

1. `test_global_skill_names_match_repo_and_tier_doc` — `GLOBAL_SKILL_NAMES` has length 41, equals the set of `.agents/skills/*` directories, includes every Tier 1 name from the tiering doc (the nine entry skills, ten planning skills, seven build skills, six review skills, nine interface skills), and does not include `ui-sdk`, `implement-ticket`, or `fix-bug`.
2. `test_install_is_idempotent_and_readback_links_engines` — with `~/.gemini`, `~/.claude`, and `~/.codex` present under temp home, install creates 41 skills, CLI copies, `models.yml`, and `state.json`. Readback passes and each engine skill `SKILL.md` matches the install copy. A second install does not add directories, does not retarget links, and does not change the preset even if the provider probe changes.
3. `test_symlink_kept_when_discover_succeeds` — default or always-true probe leaves per-skill symlinks (`method == "symlink"`).
4. `test_copy_fallback_when_discover_rejects_symlink` — probe returns false when `Path.is_symlink()` else true. That engine’s skill dirs are real directories, bytes match, `method == "copy"`. A second engine with a passing probe stays a symlink.
5. `test_wrappers_have_no_skill_root` — report lists `t3`, `conductor`, and `paseo` as inheriting `codex` and/or `claude` from which of those homes exist. No `~/.t3/skills`, `~/.conductor/skills`, or `~/.paseo/skills`.
6. `test_project_local_skill_wins` — a real `<project>/.agents/skills/tdd/SKILL.md` is unchanged after install, and `effective_skill` returns it instead of the global `tdd`.
7. `test_update_check_rate_limit_offline_and_deferral` — covers rate limit (fetcher spy not called), offline timeout (blocking fetcher, `timeout_s=2.0`, elapsed ≤ 2.5s, no mutation, check timestamp not advanced), `DEFAULT_UPDATE_TIMEOUT_SECONDS == 2.0`, mid-task deferral with no fetcher and no mutation, one notice then silence for 24 hours, and the banned-word list. A separate assertion shows `check_for_update` does not call `apply_update`. Use an injectable clock, not `sleep` for the 24-hour case. The offline case is the only wait, and it must end by the timeout.
8. `test_plugin_manifests_and_bootstrap_prompt` — fixtures on disk and installed copies validate the JSON keys and the bootstrap sentences above.
9. `test_missing_gh_auth_decides_browser_oauth_without_launching_real_gh` — fake status text and return codes only. Launch spy records argv and is not `gh` itself. Authenticated status does not launch. Failed launch keeps the install. Assert the real `gh` executable was not invoked (spy only).
10. `test_uninstall_and_worktree_resume_discard` — uninstall removes Factory skills and owned links, keeps an unrelated Codex skill, and does not delete a fake project repo. Resume preserves files and flips status. Discard removes only the unfinished issue directory. A path that escapes the worktree root raises and leaves files in place.
11. `test_plain_english_phrases` — the four exact phrases dispatch, and a nearby sentence does not uninstall, update, or discard. User-facing install text has no `terminal`.

**Command:** `python3 -m unittest tests.test_global_factory_setup`  
Also run `python3 -m unittest discover tests` and keep the existing suite green.

## Out of Scope

- Pruning skills, editing `SKILLS.md` / `skills-lock.json`, or adding a skill. Asking “Is this skill generic or project-specific?” is not required, because no skill is added.
- Rewriting `README.md` or retiring legacy templates (`init.sh`, `sync-template.sh`). That is sub-issue 5 of #290.
- Moving `WorktreeManager` off `<hub>/.factory/worktrees/` or removing its `atexit` deletion.
- Publishing a marketplace listing, clicking a real plugin Install button, or running real `gh auth login`.
- Claude, Codex, OpenAI, or other non-allowlisted model presets.
- Auto-merge, issue or PR comments, and per-repo sync PRs.
- Changing two-layer exclusion (`.factory.yml` `exclude_skills`) behavior inside `skills_resolver.py`.

## Merge expectation

`scripts/` is already in `HIGH_RISK_PREFIXES` inside `scripts/classify_pr_risk.py`. This PR adds a script, so classification is **high-risk**. **WAIT FOR CÉSAR.** Do not auto-merge.

HITL Delivery Gate (CONTEXT.md): edits to `.agents/skills/`, `.agents/agents/`, or `AGENTS.md` also wait for César. This PR must not make those edits. It also must not change repository `models.yml` or `scripts/git_identity.py`. The high-risk hold still applies because of `scripts/`.

PR body, written later by ship, not by this planner:

- `## Why`
- `## What changed`
- `## How it was tested` — unittest command, symlink-versus-copy result, update-check result, models actually used (`planner` note above, `builder` from `models.yml`)
- `Closes #294`

## Further Notes

Journey Steps 1 and 7, Blueprint Stages 1 and 6, the decision log safeguards (no urgency, no mid-task apply, same channel for uninstall and discard), and the handoff’s open symlink question are the source of the decisions above. Grilling stopped there: the allowlist already answers the preset names, and the blueprint already answers the symlink spike with probe-then-copy. No `CONTEXT.md` or ADR edit.

No questions, starting build
