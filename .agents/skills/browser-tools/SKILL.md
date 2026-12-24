---
name: browser-tools
description: "Router for all browser automation + web scraping + agent-on-the-web tools in Cianfhoghlaim. Use this to decide which tool fits a task: Crawl4AI (self-hosted REST, primary v0.9.6), OssBrowserRouter / FirecrawlCompatClient (packages/oss-browser/), Crawl4AI MCP (v0.9.6 native), Chrome DevTools MCP, Playwright/CDP, optional/legacy Firecrawl MCP/CLI fallback, or opt-in Skyvern/Stagehand. Covers ARM64 OSS options (Lightpanda, Patchright), Google Drive Plane 3 archiving (gdrive_rclone.py), auth + cookie patterns, and Cianfhoghlaim safety rules."
---

# Browser Tools — Router (Crawl4AI `0.9.6` + `oss-browser` primary)

Cianfhoghlaim is **self-hosted Crawl4AI-first**: Python pipelines route through `packages/oss-browser/` (`OssBrowserRouter` / `FirecrawlCompatClient`) backed by self-hosted Crawl4AI `0.9.6` (`:11235`). **Firecrawl is retired from default paths and retained only as an optional paid fallback** when explicitly configured.

## Backends (Self-Hosted First)

| Backend | Default? | Cost | Port | When to use |
|:--|:--|:--|--:|:--|
| **Crawl4AI REST + `oss-browser`** (`OssBrowserRouter` / `FirecrawlCompatClient`) | ✅ PRIMARY | $0 | 11235 | Default Python SDK path (`dlt_sources`, `orchestration`, `agents`). CSS+LLM extraction, deep/adaptive crawl, PDF (`pypdf`), local cache, `httpx`+BS4 fallback. |
| **Crawl4AI MCP** (self-hosted, `0.9.6` native) | ✅ PRIMARY | $0 | 11235 | Native MCP server (`/mcp/sse`, `/mcp/ws`, `/mcp/schema`). Bearer-authed (`CRAWL4AI_API_TOKEN`). Best for MCP-native agents. |
| **Chrome DevTools MCP** (`chrome-devtools-mcp`) | ✅ ON | $0 | n/a | Local Chrome debugging — deployment verification, CWV profiling, a11y snapshots, screenshots. |
| **Playwright CDP** (self-hosted) | ✅ ON | $0 | 9222 | Drive a real Chromium browser locally for fine-grained interactions. |
| **Patchright** (stealth Chromium, `browser-grid`) | ✅ ON | $0 | 9222 | Self-hosted Patchright stealth Chromium (`bonneagar/stacks/browser/browser-grid/`, CDP `:9222`) — OSS anti-bot/WAF step before any paid fallback. |
| **Lightpanda** (ARM64 option) | ⚙️ Planned / Eval | $0 | CDP | Zig/Rust CDP-compatible headless browser — planned ultra-low-RAM Tier-0 DOM/text extraction on ARM64 nodes (**not yet deployed in `bonneagar/`**). |
| **Firecrawl MCP / CLI** (paid) | ⚙️ OPTIONAL/LEGACY | $0.005-0.05/page | MCP | Retired from default paths; optional fallback **only** when `USE_FIRECRAWL_FALLBACK=1` and `FIRECRAWL_API_KEY` are explicitly set. |
| **Skyvern** (opt-in) | ⚙️ `BROWSER_ENABLE_SKYVERN=1` | $0 | 8000 | Vision-based semantic navigation for complex multi-step forms/portals. |
| **Stagehand** (opt-in) | ⚙️ `BROWSER_ENABLE_STAGEHAND=1` | $0 | 3100 | AI-powered UI interactions (`act`/`extract`/`observe`) + agent mode. |

> **Archive destination (Plane 3 Google Drive)**: Stream large scraped PDFs/media to cold archive via `dlt_sources/destinations/gdrive_rclone.py` (`RcloneBlobDestination` → `archive-raw:cianfhoghlaim_raw/public/...`).
>
> **Browserbase was removed 2026-06-29** (no credits, no replacement plan)
> **and re-confirmed 2026-08-21** (per `openspec/changes/2026-08-21-complete-browserbase-archive-and-crawl4ai-mcp-v1/`).
> The opt-in backends are OFF by default to keep surface area and ARM64 RAM usage small.

## The 5 corresponding skills

| If you need to… | Use this tool | Skill |
|:--|:--|:--|
| Bulk extraction from a single URL into markdown/JSON (Python pipeline) | **Crawl4AI REST** | `crawl4ai` |
| Bulk extraction from many URLs (deep crawl) | **Crawl4AI REST** (BFS/DFS) | `crawl4ai` |
| MCP-native bulk extraction (MCP client / Google Antigravity (agy) agent) | **Crawl4AI MCP** (v0.9.x) | n/a — `mcp:smoke:crawl4ai` |
| Agent-driven research + structured extraction | **Crawl4AI `0.9.6`** (`oss-browser`) / **Crawl4AI MCP** (optional Firecrawl fallback if `USE_FIRECRAWL_FALLBACK=1`) | `crawl4ai` |
| Anti-bot / JS-rendered scraping | **Patchright** (`browser-grid` `:9222`) / **Crawl4AI `0.9.6`** (optional Firecrawl fallback only if `USE_FIRECRAWL_FALLBACK=1`) | `browser-tools` |
| Local Chromium / Firefox via Playwright | **Playwright** (via the `browser` stack) | `browser` |
| Vision-based semantic navigation | **Skyvern** (opt-in) | n/a — set BROWSER_ENABLE_SKYVERN=1 |
| AI-powered UI interactions + agent mode | **Stagehand** (opt-in) | n/a — set BROWSER_ENABLE_STAGEHAND=1 |

## Decision tree (Crawl4AI-first)

```
Need to scrape a single static page (Python pipeline)?  → Crawl4AI REST (use css strategy)
Need MCP-native bulk extraction (agent runtime)?        → Crawl4AI MCP (v0.9.x native)
Need to extract structured data with a schema?        → Crawl4AI (use LLM strategy)
Need to deep-crawl a docs site?                        → Crawl4AI (BFS/DFS strategy)
Need to click / login / fill a form?                   → Playwright CDP / chrome-devtools-mcp (or Patchright :9222 for stealth; Skyvern/Stagehand opt-in; Firecrawl interact only if USE_FIRECRAWL_FALLBACK=1)
Need vision-based navigation?                          → Skyvern (opt-in)
Need an autonomous agent that can plan?                 → Stagehand agent mode (opt-in)
Need a self-hosted scraper with no LLM cost?            → Crawl4AI (use css strategy — free)
Need full Playwright control locally?                   → browser (Playwright / Patchright browser-grid :9222)
Need to monitor a page for changes?                     → ChangeDetection.io / codeolas (Firecrawl monitor optional/legacy)
Need to interact with a page (login + click)?           → Playwright CDP / chrome-devtools-mcp (Firecrawl interact optional/legacy)
Need to scrape many URLs in batch?                      → Crawl4AI batch / OssBrowserRouter (Firecrawl batch optional/legacy)
Need to verify a deployed site renders correctly?     → Chrome DevTools MCP (chrome_navigate_page + chrome_take_snapshot + chrome_list_console_messages)
Need to capture Core Web Vitals (LCP/INP/CLS)?        → Chrome DevTools MCP (chrome_performance_start_trace)
Need to take a full-page screenshot for review?       → Chrome DevTools MCP (chrome_take_screenshot)
```

## The 5 backends in Python

```python
from cianfhoghlaim.core.browser import BrowserClient, BackendType

client = BrowserClient()

# 1. Crawl4AI (default, self-hosted, port 11235)
result = client.search(backend=BackendType.CRAWL4AI_LOCAL, query="...")

# 2. Firecrawl (OPTIONAL/LEGACY paid fallback — requires USE_FIRECRAWL_FALLBACK=1)
result = client.search(backend=BackendType.FIRECRAWL_MCP, query="...")

# 3. Playwright CDP (default, self-hosted, port 9222)
result = client.search(backend=BackendType.CDP_LOCAL, query="...")

# 4. Skyvern (opt-in, only if BROWSER_ENABLE_SKYVERN=1)
result = client.search(backend=BackendType.SKYVERN_LOCAL, query="...")

# 5. Stagehand (opt-in, only if BROWSER_ENABLE_STAGEHAND=1)
result = client.search(backend=BackendType.STAGEHAND_LOCAL, query="...")
```

## Crawl4AI `0.9.6` features (`packages/oss-browser/` primary)

| Feature | Use case | API |
|:--|:--|:--|
| `OssBrowserRouter` / `FirecrawlCompatClient` | Primary Crawl4AI `0.9.6` REST adapter with local cache + `httpx`/BS4 fallback | `cianfhoghlaim.oss_browser` |
| `JsonCssExtractionStrategy` | Zero-cost extraction for known-structure pages (NCCA, SEC, DES) | `client.extract_with_css(url, schema)` |
| `LLMExtractionStrategy` | Type-safe structured extraction with Pydantic | `client.extract_with_llm(url, PydanticClass)` |
| `MemoryAdaptiveDispatcher` | Dynamic RAM-aware concurrency throttling (`psutil`) | `memory_threshold=0.8` |
| `BFSDeepCrawlStrategy` / `DFSDeepCrawlStrategy` + `resume_state` | Full-site crawling with crash recovery & `AsyncUrlSeeder` | `client.bulk_crawl(seed_url, strategy="BFS")` |
| `AdaptiveCrawler` (`Statistical` / `Embedding`) | Query-driven stopping when sufficient content is gathered | `AdaptiveConfig` |
| Native PDF extraction (`pypdf`) | Extract PDFs to Markdown/JSON; archive raw PDFs via `gdrive_rclone.py` | `archive-raw:` Plane 3 |
| Hooks (`on_page_context_created`, etc.) | Login automation + cookie capture | n/a (advanced) |

## Cianfhoghlaim safety rules

1. **No unscraped authentication flows** — any login / OAuth / MFA
   interaction MUST use Playwright CDP / Patchright with a persistent
   context or a manually-set cookie (or optional Firecrawl interact if
   `USE_FIRECRAWL_FALLBACK=1`). Never inline credentials into a script.
2. **Domain allowlist for autonomous agents** — any agent
   that browses without human supervision must use the new
   opt-in Stagehand (with an explicit allowlist) or the
   Skyvern vision-based navigation. Unbounded browse is a
   credit-burn hazard.
3. **No raw `:latest` for upstream images** — the browser/crawl stacks use pinned tags (`unclecode/crawl4ai:0.9.6`, `Skyvern 1.x.y`, `Stagehand 1.x.y`).
4. **Token storage** — Firecrawl + Skyvern + Stagehand tokens
   come from the Infisical `dev-baile` vault. Never commit
   them to `.env` or to the source tree.
5. **Credit budget guard** — every Firecrawl call is routed
   through `CreditBudget` (SQLite-backed, persistent across
   restarts). When the budget is depleted, the router falls
   back to a free backend (Crawl4AI). The budget never raises
   `BudgetExhaustedError` to the caller.

## When to use Firecrawl MCP vs CLI

Use **MCP** (`firecrawl/SKILL.md`) only when Firecrawl is explicitly enabled
(`USE_FIRECRAWL_FALLBACK=1` + `FIRECRAWL_API_KEY`) as an optional paid fallback
after Crawl4AI `0.9.6` / `oss-browser` / Patchright.

Use **CLI** (`firecrawl-cli/SKILL.md`) when:

- Running in CI / scheduled jobs (no agent runtime).
- Needing a specific endpoint the MCP doesn't expose (e.g.
  `firecrawl monitor`, `firecrawl browser-sandbox`).
- Working from a terminal where you want the human-readable
  progress output.

The two are functionally equivalent for the 4 core endpoints
(scrape, crawl, search, extract); MCP just wraps them as MCP
tools.

## When to use the opt-in backends

The 5-backend Moderate strategy keeps Skyvern + Stagehand OFF
by default to minimize surface area. To enable them, set the
env vars:

```bash
# In .env or mise.toml
BROWSER_ENABLE_SKYVERN=1
BROWSER_ENABLE_STAGEHAND=1
```

When enabled, the corresponding DLT sources + Dagster assets
are registered (per the `defs/browser/auth_assets.py` pattern).

## Cross-references

- Canonical migration guide: [`docs/SCRAPING-AND-BROWSER-MIGRATION.md`](../../../docs/SCRAPING-AND-BROWSER-MIGRATION.md)
- The canonical Python module: `packages/oss-browser/` (`OssBrowserRouter` / `FirecrawlCompatClient`) and `cianfhoghlaim.core.browser`
  (formerly `sruth_browser`; renamed 2026-06-29 per
  openspec/changes/2026-06-29-browser-stack-crawl4ai-refactor)
- The browser stack YAML files: `bonneagar/stacks/browser/`
  (v4 worktree split; bug fixes need 2 PRs)
- The new Dagster Component: `cianfhoghlaim/assets/_cianfhoghlaim_dagster_defs/defs/browser/`
  (DltLoadCollectionComponent + crawl4ai_defs + firecrawl_defs + auth_defs)
- The BAML extraction: `cianfhoghlaim/core/baml/_cianfhoghlaim_src/author_archive.baml`
  (calls ScrapeStrategist for site map + bulk scrape)
- The DAG asset groups that use this: `author_archive_assets.py`,
  `leabharlann_inbox_assets.py`, `croilar_cv_extraction.py`,
  `official_media/scraping_assets.py`

## History

- 2026-12-24: Consolidated on self-hosted **Crawl4AI `0.9.6`** + `packages/oss-browser/` primary, Patchright (`bonneagar/stacks/browser/browser-grid/`, `:9222`) for stealth/anti-bot, Playwright CDP for interactive/forms, Lightpanda as planned ARM64 Tier-0 eval, and Firecrawl gated as optional fallback (`USE_FIRECRAWL_FALLBACK=1`). See [`docs/SCRAPING-AND-BROWSER-MIGRATION.md`](../../../docs/SCRAPING-AND-BROWSER-MIGRATION.md).
- 2026-08-14: Firecrawl MCP was previously promoted to external search surface (`2026-08-14-firecrawl-mcp-ccc-dual-search-v1`); later superseded by Crawl4AI `0.9.6` MCP + `OssBrowserMCPClient` (`agents/meaisinfhoghlaim/oss_browser_mcp/client.py`).
- 2026-06-28: v4 consolidation (5 quadrants → 1 cianfhoghlaim package)
- 2026-06-29: Browser stack + Crawl4AI refactor
  - Phase A: DAG integration (new `defs/browser/` Component)
  - Phase B: killed browserbase (no credits)
  - Phase D: cut to 3 backends, added Skyvern + Stagehand back as opt-in
  - Phase E: Crawl4AI upgrade path (originally 0.7.4; now pinned to `0.9.6`)
  - Phase F: renamed `sruth_browser` → `browser` (v4 cleanup)
