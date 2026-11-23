---
name: no-comments
description: Generic factory hub skill enforcing /no-comments hygiene: strip redundant or phase-narrating comments and preserve real constraints by encoding them into types, schemas, assertions, and linters.
---

# No-Comments Hygiene (`/no-comments`)

Code should state what it does through naming, types, schemas, and assertions. Comments exist only when a non-obvious *why* cannot be expressed in code.

## Delete on Sight

- **Phase/step narration**: `# 1. Parse payload`, `# Step 2: write file`, `// Phase 1: render`. Split into named helper functions or test assertion messages (`self.assertTrue(ok, "persisted across restart")`).
- **Restatements**: `# Increment counter` above `count += 1`, `# Return result` above `return result`.
- **Commented-out code**: Delete dead code; git history preserves prior versions.
- **Band-aid rationalizations**: Long defensive comments excusing `except Exception: pass` or fallback defaults (`audit_passed: bool = True`). Fix the root state machine instead.

## Preserve Constraints Before Deleting

When a comment documents a real invariant, encode it structurally before deleting the comment:

1. **Type System**: Replace prose constraints with validated value types, `Literal` / `Enum`, or discriminated unions checked under `mypy --strict`.
2. **Runtime & Schema Guards**: Encode required fields, bounds, and `additionalProperties: false` in JSON Schema or SQLite `CHECK` / `UNIQUE` constraints.
3. **Executable Assertions**: Move step descriptions into `assert` / `self.assert*` failure messages or structured error messages.
4. **Actionable Lints**: Encode recurring rules in [`scripts/lint_factory.py`](../../../scripts/lint_factory.py) (`SUBZERO004`) emitting `<file>:<line>: <error>. Fix: <exact command>`.

## What May Stay

- Non-obvious *why* (upstream platform bugs, subtle concurrency ordering, macOS `/tmp` symlink behavior).
- Machine-checked pragmas required by tools (`#!/usr/bin/env python3`, `# type: ignore[...]`, `# noqa: ...`).
- Required legal, copyright, or license attribution headers.

## Verification

Run `SUBZERO004` checks before review or commit:

```bash
python3 scripts/lint_factory.py --rules SUBZERO004 scripts/ tests/ docs/metrics.js docs/index.html
```
