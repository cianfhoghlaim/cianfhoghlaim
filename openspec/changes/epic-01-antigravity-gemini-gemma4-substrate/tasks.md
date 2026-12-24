# Tasks: epic-01-antigravity-gemini-gemma4-substrate

- [x] Upgrade `@fission-ai/openspec` to v2.3.0 and `uv` pin in `mise.toml` to 0.13.5
- [x] Retire `opencode.json` and `.opencode/` across monorepo in favour of `GEMINI.md` + `.agents/`
- [x] Configure `baml_src/clients.baml` `Primary` 3-tier fallback (AI Studio Gemini -> Vertex AI -> Unsloth Gemma 4)
- [x] Restore `packages/model-registry` and switch `MODEL_REGISTRY` default to `gemini-3.5-flash-aistudio`
- [x] Run full `lint:skills` and verify all MCP servers in `.gemini/settings.json`
- [x] Add Antigravity operational playbook (`docs/ANTIGRAVITY-AND-ECOSYSTEM.md`), 3-site Google AI ecosystem catalogs (`docs/ANTIGRAVITY-AND-ECOSYSTEM.md`), and `antigravity-workflows` skill
- [x] Add `/teamwork` autonomous optimization briefs, orchestration recipes, and reusable `/run-workflow` Python scripts (`docs/examples/antigravity/`)
- [x] Add workspace custom subagents (`.agents/agents/*.md`), `PreToolUse` workspace guard hook (`.agents/hooks.json` + `scripts/hooks/antigravity_guard.py`), and extend `scripts/_antigravity_validate.py`
