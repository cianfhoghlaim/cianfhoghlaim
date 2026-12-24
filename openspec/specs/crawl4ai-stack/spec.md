# crawl4ai-stack Specification

## Purpose

Canonical surface for the self-hosted Crawl4AI web scraper stack — the primary `$0` OSS LLM web crawler + scraper (`unclecode/crawl4ai:0.9.6` standalone REST + native MCP on `:11235`), paired with the `browser-grid` Patchright stealth Chromium companion (`:9222` CDP) in `bonneagar/stacks/browser/`. See `docs/SCRAPING-AND-BROWSER-MIGRATION.md` for the full browser routing ladder and migration matrix.

## Requirements

### Requirement: Crawl4AI pinned to 0.9.6

The system SHALL pin the Crawl4AI container in `bonneagar/stacks/crawl4ai/compose.yaml` to `unclecode/crawl4ai:${TAG:-0.9.6}` (with the `0.9.6` default tag) and serve REST + native MCP endpoints on port `11235`.

#### Scenario: Crawl4AI uses pinned 0.9.6 image

- **WHEN** the Crawl4AI container starts
- **THEN** the container SHALL be running `unclecode/crawl4ai:0.9.6`
- **AND** standalone REST + native MCP endpoints (`/mcp`, `/mcp/sse`, `/mcp/ws`, `/mcp/schema`) SHALL listen on `:11235`
- **AND** older defaults (`:v0.9.2`, `:v0.9.4`, or floating `:latest`) SHALL NOT appear as the default

### Requirement: Companion Patchright stealth Chromium grid for WAF/anti-bot pages

The system SHALL pair standalone Crawl4AI (`:11235`) with the `browser-grid` Patchright stealth Chromium container in `bonneagar/stacks/browser/` exposing CDP on `:9222` for JS-heavy and WAF/anti-bot-protected targets.

#### Scenario: Browser routing escalates from Crawl4AI to Patchright CDP

- **WHEN** a target page requires stealth Chromium or interactive CDP sessions beyond Crawl4AI REST/MCP
- **THEN** traffic SHALL escalate to the companion `browser-grid` Patchright CDP endpoint on `:9222`
- **AND** commercial Firecrawl SHALL remain strictly optional behind `USE_FIRECRAWL_FALLBACK=1` + `FIRECRAWL_API_KEY`

## Cross-references

- `docs/SCRAPING-AND-BROWSER-MIGRATION.md` — canonical scraping & browser migration guide
- `openspec/specs/site-crawler/spec.md` — DLT `site_crawler` backend tier order
