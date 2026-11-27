# Plan #308

**Status**: Approved

1. `scripts/factory` dispatches `setup` and `update`.
2. `setup` calls `install_factory`, records this checkout in `state.json`, and symlinks `~/.local/bin/factory`.
3. `update` runs `git pull --ff-only` in that checkout, then `apply_update`. A dirty checkout stops.
4. Tests prove a product directory is unchanged.
5. README step 1 shows the commands.
