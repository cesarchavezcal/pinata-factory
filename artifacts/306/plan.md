# Plan #306

**Status**: Approved (César: do the plan)

## Edits

1. In `README.md`, delete the three sentences that say the installer and `~/.pinata-factory/worktrees` are not shipped.
2. Step 1: paste `share/pinata-factory/BOOTSTRAP.md`. The agent runs `scripts/global_factory_setup.py`, links detected engines, writes the Antigravity and Claude plugin manifests, and keeps preset `gemini`, `grok`, or `gemini-grok`. Do not send this step to `./scripts/init.sh`.
3. Step 5: the isolated worktree is `~/.pinata-factory/worktrees/<repo>/<issue>`.
4. Step 7: exact replies are `Update the Factory`, `Resume my unfinished task`, `Discard my unfinished task`, and `Uninstall the Factory`. A newer release is a one-line notice that waits until the task ends.
5. Blueprint note: those boxes are shipped behavior.
6. `CHANGELOG.md` `[Unreleased]` / `Changed`: one line for this README correction.

## Out of scope

`docs/setup.md` and `docs/planning/✅_journey-pinata-factory-ux.md` stay unchanged. Do not copy that journey's unmerged `claude` / `codex` / `hybrid` presets.
