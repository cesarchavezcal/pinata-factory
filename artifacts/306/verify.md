# Verify #306

Doc check only. No UI and no test suite.

Checked `README.md`:

- Opening names `scripts/global_factory_setup.py` and `~/.pinata-factory/worktrees/<repo>/<issue>`.
- Step 1 points at `share/pinata-factory/BOOTSTRAP.md` and the global installer. It does not send the reader to `./scripts/init.sh`.
- Step 5 names the external worktree path.
- Step 7 lists `Update the Factory`, `Resume my unfinished task`, `Discard my unfinished task`, and `Uninstall the Factory`.
- Blueprint note calls the setup engine and worktree manager shipped, with presets `gemini`, `grok`, and `gemini-grok`.
- `not shipped`, `Phase 2`, `Phase 3`, and `not part of this change` are gone.

`CHANGELOG.md` `[Unreleased]` / `Changed` has the #306 line.

`docs/setup.md` and `docs/planning/✅_journey-pinata-factory-ux.md` were not modified.
