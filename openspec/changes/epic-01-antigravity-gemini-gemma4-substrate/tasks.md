# Tasks: epic-01-antigravity-gemini-gemma4-substrate

- [x] Upgrade `@fission-ai/openspec` to v2.3.0 and `uv` pin in `mise.toml` to 0.13.5
- [x] Retire `opencode.json` and `.opencode/` across monorepo in favour of `GEMINI.md` + `.agents/`
- [x] Configure `baml_src/clients.baml` `Primary` 3-tier fallback (AI Studio Gemini -> Vertex AI -> Unsloth Gemma 4)
- [x] Restore `packages/model-registry` and switch `MODEL_REGISTRY` default to `gemini-3.5-flash-aistudio`
- [x] Run full `lint:skills` and verify all MCP servers in `.gemini/settings.json`
