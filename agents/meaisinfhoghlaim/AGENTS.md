# `agents/meaisinfhoghlaim/` — Educational Agents, OSS Browser MCP & Memory Router

## Subpackages

| Path | Purpose |
|:--|:--|
| `educational/` | 3 educational specialists (`academic_history_agent`, `celtic_grammar_agent`, `celtic_morphology_agent`) + `academic_history_manifest.py`, all registered in `agents.core.registry.AGENT_REGISTRY`. |
| `oss_browser_mcp/` | Canonical **OSS-first** web scraping & crawl wrapper (`OssBrowserMCPClient`, `corpus.py`) powered by self-hosted **Crawl4AI `0.9.6`** (`cianfhoghlaim.oss_browser.OssBrowserRouter`) with optional `USE_FIRECRAWL_FALLBACK=1` Firecrawl fallback. |
| `firecrawl_mcp/` | Backwards-compatible shim delegating all operations OSS-first to `oss_browser_mcp` while preserving legacy Pydantic response models. |
| `memory/` | 5-backend memory stores (`cognee_store.py`, `graphiti_store.py`, `lancedb_store.py`, `falkordb_store.py`, `memgraph_store.py`, `router.py`) using `open_lance_store()` and 768-d `EmbeddingGemma2Embedder`. |
| `ocr/` & `alignment/` | Agent-facing OCR ensemble & bilingual Irish-English alignment adapters bridging top-level `meaisinfhoghlaim/`. |

## Priority Skills

- [`centralized-registry`](../../.agents/skills/centralized-registry/SKILL.md)
- [`browser-tools`](../../.agents/skills/browser-tools/SKILL.md)
- [`crawl4ai`](../../.agents/skills/crawl4ai/SKILL.md)
- [`agent-memory-systems`](../../.agents/skills/agent-memory-systems/SKILL.md)
- [`agent-observability`](../../.agents/skills/agent-observability/SKILL.md)

## Cross-References

- [`../AGENTS.md`](../AGENTS.md)
- [`oss_browser_mcp/AGENTS.md`](oss_browser_mcp/AGENTS.md)
- [`../../meaisinfhoghlaim/AGENTS.md`](../../meaisinfhoghlaim/AGENTS.md)
