# Context Scout Brief: Issue #264

**Issue**: [#264](https://github.com/cesarchavezcal/subzero-agent-factory/issues/264)
**Target**: `subzero-agent-factory` (Factory Hub documentation and changelog)

## Systems & Components
- **`CHANGELOG.md`**: Tracks user-facing, runner, and architecture additions, changes, and fixes according to Keep a Changelog.
- **`README.md`**: Master documentation for repository overview, quick start, workflow, five-runner architecture, model setup, and repository directory map.

## Boundaries & Invariants
- `CHANGELOG.md` must link to issues `#254`, `#255`, `#258`, `#259`, and `#260` with exact titles and Keep a Changelog categorization (`### Added`, `### Changed`).
- `README.md` must accurately detail the Five Runner skills architecture (`$brief`, `$planner`, `$work`, `$review`, `$ship`), Rule 0 (Issue-Anchor Hard Gate), `scripts/create_issue.py`, intake remote default branch auto-sync (`--pull`/`--no-pull`), and `ui-sdk` integration.
- Strictly zero modifications to `models.yml`, `models.allowed.yml`, and `scripts/factory_runner.py`.
- Preserve existing badges, zero-paid API key rules, and testing integrity.
