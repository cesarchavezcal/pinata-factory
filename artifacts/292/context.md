# Context: Issue #292

Provider presets replace the Gemini-only lock. Names come from the 2026-11-25 decision log: `gemini`, `claude`, `codex`, `hybrid`.

- Default preset stays `gemini`. Active `models.yml` stays on that preset.
- `auditor` and `builder` use different models in every preset. `hybrid` also sets advisory `extra_review` to a third model.
- Grok 4.7 session models stay allowlisted for `hybrid` advisory review and custom maps. They are not a named preset.
- Detection uses session directories only. `ANTHROPIC_API_KEY` and `OPENAI_API_KEY` are ignored. `strictZeroCost` stays true.
- `disallowClaude` is false. Argon, Cursor, retired Grok ids, and legacy API ids stay denied.
- Unavailable models abort before `models.yml` is written.
- `AGENTS.md` and `.agents/` edits are high-risk. Merge verdict is `WAIT FOR CÉSAR`.

No questions, starting build.
