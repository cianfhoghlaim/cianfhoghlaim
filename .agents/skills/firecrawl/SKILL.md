---
name: firecrawl
description: Use the Firecrawl MCP server (the 12 Firecrawl tools exposed to the agent runtime). Use when integrating Firecrawl into application code or as an agent tool for web scraping, search results, structured extraction, browser interaction, or research paper retrieval. For the Bash CLI variant (terminal/CI/scheduled jobs), use the `firecrawl-cli` skill instead. For the routing decision (when to use Firecrawl vs Crawl4AI vs Skyvern vs Stagehand vs Playwright), use the `browser-tools` skill. Triggers for Firecrawl API calls, "fire girl" shorthand, or any app-level web-data requirement that should map to /scrape, /search, /interact, or /research.
license: ISC
metadata:
  author: firecrawl
  version: "0.1.0"
  homepage: https://www.firecrawl.dev
  source: https://github.com/firecrawl/skills
inputs:
  - name: FIRECRAWL_API_KEY
    description: Optional Firecrawl API key for fallback cloud usage (only when USE_FIRECRAWL_FALLBACK=1). Store in `.env` or Infisical (`dev-baile/firecrawl/api_key`).
    required: false
  - name: FIRECRAWL_API_URL
    description: Optional base URL for self-hosted Firecrawl deployments. Only set this when the project is not using the hosted `api.firecrawl.dev`.
    required: false
---

# Firecrawl (meta-skill — OPTIONAL / LEGACY FALLBACK)

> **Status (2026-12-24): Optional / legacy paid fallback.** Cianfhoghlaim is **self-hosted Crawl4AI `0.9.6`-first** via `packages/oss-browser/` (`OssBrowserRouter` / `FirecrawlCompatClient`), **Patchright** (`browser-grid` `:9222`) for stealth/anti-bot, and **Playwright CDP** for interactive/forms (Lightpanda planned for ARM64 Tier-0 eval). Use Firecrawl only when explicitly enabled with `USE_FIRECRAWL_FALLBACK=1` and `FIRECRAWL_API_KEY`. See [`docs/SCRAPING-AND-BROWSER-MIGRATION.md`](../../../docs/SCRAPING-AND-BROWSER-MIGRATION.md).

Use this skill when the task is "use Firecrawl" in any form — either integrating it into application code, or as a one-off research tool. The skill picks the right sub-skill for the job.

## Firecrawl MCP v3 Architecture

Per the [Firecrawl MCP v3 Changelog](https://www.firecrawl.dev/changelog/firecrawl-mcp-v3) (Nov 2026):

- **3,000+ Tools with Automatic Provider Waterfalls**: Massive tool surface across Alexandria providers with intelligent fallback waterfalls.
- **60x Higher Rate Limits & 4x More Usage**: Enhanced throughput and capacity for multi-agent and intensive extraction workflows.
- **Subtasks for Parallel Work**: Agents can spawn subtasks to execute complex, multi-source scraping and research concurrently.
- **Streamable HTTP & Cloud Transport**:
  - Remote endpoint: `https://mcp.firecrawl.dev/v2/mcp` (pass `Authorization: Bearer <FIRECRAWL_API_KEY>` or use keyless free tier)
  - OAuth browser sign-in: `https://mcp.firecrawl.dev/v2/mcp-oauth`
  - Local stdio package: `firecrawl-mcp@latest` via `bunx` / `npx` (Node `>=22.0.0`)

### Harness Configurations

- **Antigravity** (`~/.gemini/config/mcp_config.json`, `.gemini/settings.json`, `.gemini/mcp.json`):
  - Local runner: `bunx -y firecrawl-mcp@latest` with `${FIRECRAWL_API_KEY}`
  - Remote endpoint: `https://mcp.firecrawl.dev/v2/mcp`
- **Google Antigravity (agy)** (`.gemini/mcp_config.template.json`):
  - Remote server (`type: "remote"`): `https://mcp.firecrawl.dev/v2/mcp` with `Authorization: Bearer {env:FIRECRAWL_API_KEY}`
  - Local server (`type: "local"`): `bunx -y firecrawl-mcp@latest` with `{env:FIRECRAWL_API_KEY}`

## Sub-skill routing

Default toward the most specific sub-skill:

- **`firecrawl-build`** — integrating Firecrawl into application code (web search, live search, page scraping, structured extraction, browser interaction). Use when building any feature that needs data from the web in code, even if the user does not mention Firecrawl explicitly.
- **`firecrawl-build-scrape`** — Firecrawl `/scrape` endpoint (single-page content extraction). Use for single-page markdown, HTML, screenshots, metadata, or structured output.
- **`firecrawl-build-search`** — Firecrawl `/search` endpoint (web search with optional content scraping). Use for finding pages on the web.
- **`firecrawl-build-interact`** — Firecrawl `/interact` endpoint (dynamic pages, browser actions). Use after scraping to handle JS-rendered pages, pagination, forms, or auth-aware flows.
- **`firecrawl-build-onboarding`** — getting started, project setup, SDK installation, auth flow.
- **`firecrawl-research-index`** — terminal-only research: finding the papers that answer a query (semantic search, semantic + structural expansion, in-body verification). Use for single-paper lookups or full multi-paper sets.

## Choosing a sub-skill

1. If the task is **building product code that needs web data**, route to `firecrawl-build` (or the more specific build sub-skill).
2. If the task is **one-off terminal research** (find papers, browse docs, extract data), route to `firecrawl-research-index` for papers or to `firecrawl-build-scrape` for general web pages.
3. If the task is **onboarding/setup**, route to `firecrawl-build-onboarding`.

## The endpoints, and what each is uniquely good at

- **`/scrape`** (single page): markdown, HTML, screenshots, metadata, structured JSON extraction, or screenshot
- **`/search`** (web): title, URL, description, optional markdown content
- **`/interact`** (dynamic pages, browser actions): clicks, form fills, pagination, auth-aware flows
- **`/research`** (papers): semantic (HyDE) search over abstracts, structural/semantic expansion, in-body verification

## CONSTRAINTS

- **NEVER** make a Firecrawl call without `FIRECRAWL_API_KEY` set in the environment (or `.env`)
- For one-off terminal tasks, prefer `crawl4ai` (local) if no API credits are available
- Self-hosted Firecrawl works too — set `FIRECRAWL_API_URL` to point at your instance
