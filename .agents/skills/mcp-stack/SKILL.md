---
name: mcp-stack
description: Canonical MCP server routing order and fresh-context-before-upgrade workflow for Cianfhoghlaim agents. Use when deciding which MCP server to query for upstream docs, local code, Google/Gemini APIs, or web scraping.
---

# MCP Stack & Fresh-Context Routing (`cianfhoghlaim`)

Always fetch **fresh upstream context before upgrading stacks or writing integration code**, using the cheapest, self-hosted surface first:

| Priority | MCP Server | Purpose | Smoke Check |
| :---: | :--- | :--- | :--- |
| 1 | `codeolas` (`uv run codeolas mcp`) | Upstream repo/docs snapshots, `llms.txt` feeds, change diffs (`codeolas.changes`) | `bash scripts/mcp_smoke.sh codeolas` |
| 2 | `cocoindex-code` (`ccc mcp`) | Semantic + FTS local codebase search (excludes `stedding/`) | `bash scripts/mcp_smoke.sh cocoindex-code` |
| 3 | `gemini-docs` (`https://gemini-docs.dev/mcp`) | Live Google Gemini / Interactions / Decisions / ADK docs | `bash scripts/mcp_smoke.sh gemini-docs` |
| 4 | `crawl4ai` (`http://127.0.0.1:11235/mcp`) | Primary self-hosted `0.9.6` Streamable HTTP scraper (bearer `CRAWL4AI_API_TOKEN`) | `bash scripts/mcp_smoke.sh crawl4ai` |
| 5 | `chrome` / `chrome-cdp` (`:9222`) | Stateful human-signed-in UI verification & HITL `gemini.google.com` Deep Research | `bash scripts/mcp_smoke.sh chrome-cdp` |
| 6 | `firecrawl` / `firecrawl-remote` | **Optional/legacy paid fallback only** (`USE_FIRECRAWL_FALLBACK=1`) | `bash scripts/mcp_smoke.sh firecrawl` |

## Fresh-Context Commands

```bash
# Smoke-test zero-cost core MCP servers
mise run mcp:smoke:core

# Refresh Códeolas software_stack catalog + inspect latest upstream diffs
mise run context:fresh
```

## Hard Boundaries

- Never send `stedding/`, `dlithe_vault/`, `chosaint_vault/`, or `identity/` paths/content to external MCP servers (`gemini-docs`, `firecrawl-remote`, `huggingface`).
- Never bypass CAPTCHAs, anti-bot gates, or auth prompts via browser MCPs.
- Use `INFISICAL_CLIENT_SECRET` (not `INFISICAL_SECRET`) for `@infisical/mcp`.
