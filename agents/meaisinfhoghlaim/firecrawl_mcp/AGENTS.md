# `agents/meaisinfhoghlaim/firecrawl_mcp/` — Backwards-Compatible OSS Browser Shim

> **Deprecated path — use [`../oss_browser_mcp/`](../oss_browser_mcp/AGENTS.md) for all new code.**

`FirecrawlMCPClient` and `corpus.py` now delegate **OSS-first** to self-hosted **Crawl4AI `0.9.6`** (`OssBrowserMCPClient` / `cianfhoghlaim.oss_browser.OssBrowserRouter`) while preserving all historical `Firecrawl*Response` Pydantic models. Live Firecrawl fallback is strictly gated behind `USE_FIRECRAWL_FALLBACK=1`.

## Cross-References

- [`../oss_browser_mcp/AGENTS.md`](../oss_browser_mcp/AGENTS.md)
- [`../AGENTS.md`](../AGENTS.md)
- [`../../../.agents/skills/browser-tools/SKILL.md`](../../../.agents/skills/browser-tools/SKILL.md)
