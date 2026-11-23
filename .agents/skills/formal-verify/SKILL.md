---
name: formal-verify
description: Generic factory hub skill for writing TLA+ state-machine models under formal/, pairing each model with a failing *_bug_replay.cfg negative proof, and executing TLC in CI.
---

# Formal Verification (`formal-verify`)

Model concurrent, distributed, and irreversible factory state machines in TLA+ before shipping runtime guards. Every specification proves two opposite outcomes under TLC: the hardened protocol passes all invariants, and a paired bug-replay configuration reproduces a historical failure and violates an invariant.

## When to Use

- Multi-worker concurrency, locks, or worktree/database state sharing.
- PR merge gates, audit proof validation, or role-separation state machines.
- Webhook deduplication, epic/sub-issue lifecycle transitions, or branch-protection fallbacks.

## Required File Layout

Every formal model lives under `formal/`:

1. `formal/<SpecName>.tla` — TLA+ module defining `TypeOK`, initial state `Init`, state transitions `Next`, safety/liveness invariants, and `Spec`.
2. `formal/<SpecName>.cfg` — Passing model configuration (`INVARIANT TypeOK`, domain safety invariants, finite `CONSTANTS`).
3. `formal/<SpecName>_bug_replay.cfg` (or `*BugReplay.cfg` for smoke checks such as [`SmokeBugReplay.cfg`](../../../formal/SmokeBugReplay.cfg)) — Negative configuration toggling a historical bug constant or broken action guard.

## Bug-Replay Proof Invariant

Never trust a TLA+ spec solely because its main `.cfg` passes.

- Every specification MUST ship with at least one negative `*_bug_replay.cfg` (or `*BugReplay.cfg`) configuration.
- TLC MUST exit non-zero on the bug-replay config **with an invariant violation** (`Invariant <Name> is violated`), not a syntax or missing-file error.
- Keep model bounds small (`<= 3` workers/issues/rounds) so exhaustive TLC exploration finishes in seconds on CI.
- Once Python trace drivers are added under `tests/formal/`, replay counterexample traces against real functions in `scripts/`.

## Modeling Rules

- Avoid raw model slugs inside `.tla` or `.cfg` constants; use abstract role identifiers such as `"pro_model"` and `"flash_model"` to satisfy [`lint_factory.py`](../../../scripts/lint_factory.py) (`SUBZERO001`).
- Keep `UNCHANGED vars` or explicit stuttering in `Next` so terminal states never trigger spurious deadlock noise unless deadlock detection is the target check.
- Pin `tla2tools.jar` by release version and SHA-256 checksum in [`.github/workflows/ci.yml`](../../../.github/workflows/ci.yml).

## Running TLC Locally & in CI

```bash
java -XX:+UseParallelGC -cp ~/.cache/tlaplus/tla2tools.jar tlc2.TLC \
  -cleanup -workers 1 -config formal/SmokeBugReplay.cfg formal/SmokeExample.tla

java -XX:+UseParallelGC -cp ~/.cache/tlaplus/tla2tools.jar tlc2.TLC \
  -cleanup -workers 1 -config formal/SmokeExample.cfg formal/SmokeExample.tla
```

Run the automated smoke harness via:

```bash
python3 -m unittest tests/test_formal_smoke.py
```

In CI, the `formal-verify` job fails if any main `.cfg` fails OR if any `*_bug_replay.cfg` / `*BugReplay.cfg` passes without violating an invariant.
