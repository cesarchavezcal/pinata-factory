# Verify: Issue #299

Runtime check that the copied handoff is present and internally linked. No app UI. `verify-app` was not exercised because this change is planning documents only.

```text
OK docs/planning/handoff-pinata-factory-ux/README.md
OK docs/planning/global-factory-ux-and-skill-tiering.md
OK docs/planning/decision-log-pinata-factory-ux.md
OK docs/planning/brief-pinata-factory-ux.md
OK docs/planning/journey-pinata-factory-ux.md
OK docs/planning/blueprint-pinata-factory-system.md
FOUND Tier 1 — Bundled Global Factory (41 Skills)
FOUND Tier 3 — Remove from Global Factory (42 Skills)
FOUND 41 Bundled Global Skills decision
LINK-OK ../brief-pinata-factory-ux.md
LINK-OK ../journey-pinata-factory-ux.md
LINK-OK ../blueprint-pinata-factory-system.md
LINK-OK ../global-factory-ux-and-skill-tiering.md
LINK-OK ../decision-log-pinata-factory-ux.md
LINK-OK ../global-factory-ux-and-skill-tiering.md
LINK-OK ../blueprint-pinata-factory-system.md
EXIT:0
```

exitCode: 0
