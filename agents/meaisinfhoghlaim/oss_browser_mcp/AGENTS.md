# `agents/meaisinfhoghlaim/oss_browser_mcp/` — OSS-First Crawl4AI MCP Client

Canonical OSS-first external web scraping, search, sitemap discovery, and PDF parsing client for the Cianfhoghlaim agent fleet.

- **Primary engine**: Self-hosted **Crawl4AI `0.9.6`** via `cianfhoghlaim.oss_browser.OssBrowserRouter` (`packages/oss-browser/`).
- **Optional fallback**: Firecrawl MCP / SDK **only** when `USE_FIRECRAWL_FALLBACK=1` is explicitly set in the environment.

## Quick Start

```python
from agents.meaisinfhoghlaim.oss_browser_mcp import OssBrowserMCPClient

client = OssBrowserMCPClient()
page = client.scrape("https://www.curriculumonline.ie/")
hits = client.search("NCCA Leaving Certificate Computer Science specification", limit=5)
```

## Cross-References

- [`../AGENTS.md`](../AGENTS.md)
- [`../../AGENTS.md`](../../AGENTS.md)
- [`../../../.agents/skills/browser-tools/SKILL.md`](../../../.agents/skills/browser-tools/SKILL.md)
- [`../../../.agents/skills/crawl4ai/SKILL.md`](../../../.agents/skills/crawl4ai/SKILL.md)
