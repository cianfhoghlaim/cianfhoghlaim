# Web Scraping & Browser Automation Migration Guide

> **Single canonical source of truth** synthesizing the repository-wide audit of scraping code, Docker/MCP infrastructure, skills, and OpenSpec specs (2026-12-24).
>
> **Short version:** **Self-hosted Crawl4AI `0.9.6`** + **`packages/oss-browser/`** (`OssBrowserRouter` / `FirecrawlCompatClient`) is primary. **Patchright** (`bonneagar/stacks/browser/browser-grid/`, CDP `:9222`) handles stealth/anti-bot. **Playwright CDP** / `chrome-devtools-mcp` handles interactive forms and UI verification. **Lightpanda** is a planned ARM64 Tier-0 eval target (**not yet deployed** in `bonneagar/`). **Firecrawl** is retired from default paths and retained only as an explicit, gated paid fallback (`USE_FIRECRAWL_FALLBACK=1` + `FIRECRAWL_API_KEY`).

---

## 1. Executive Summary & Clarifications

- **Primary backend ($0):** `unclecode/crawl4ai:0.9.6` (REST + native MCP on `:11235`) accessed via `packages/oss-browser/` (`OssBrowserRouter`, `FirecrawlCompatClient`) and `agents/meaisinfhoghlaim/oss_browser_mcp/client.py` (`OssBrowserMCPClient`).
- **Stealth / anti-bot backend ($0):** **Patchright** stealth Chromium (`bonneagar/stacks/browser/browser-grid/`, CDP `:9222`).
  - **Clarification:** `opatchwright` is a typo / does **not** exist anywhere in code, compose, or docs. Use **Patchright** (`patchright`).
- **Low-RAM ARM64 DOM target ($0, planned):** **Lightpanda** is documented as an ARM64 Tier-0 evaluation target in [`.agents/skills/browser-tools/SKILL.md`](../.agents/skills/browser-tools/SKILL.md), but has **zero** Docker Compose services, scripts, or Python integration yet.
- **Interactive / UI verification ($0):** `chrome-devtools-mcp` and self-hosted Playwright CDP (`:9222`).
- **Opt-in semantic/AI agents ($0, off by default):** Skyvern (`BROWSER_ENABLE_SKYVERN=1`) and Stagehand (`BROWSER_ENABLE_STAGEHAND=1`).
- **Optional paid fallback:** Firecrawl MCP/SDK/CLI, strictly gated behind `USE_FIRECRAWL_FALLBACK=1` and `FIRECRAWL_API_KEY`.
- **Removed:** **Browserbase** was removed 2026-06-29 (re-confirmed 2026-08-21); do not reintroduce.

---

## 2. Decision & Routing Ladder (Tier 0–5)

| Tier | Backend | Cost | Endpoint / Env | Use When | Status |
| :--- | :--- | ---: | :--- | :--- | :--- |
| **0 (cache)** | Local scrape cache (`stedding/ingest_queue/`) | $0 | `USE_LOCAL_SCRAPES=true` | Dev/CI/offline runs & deterministic fixtures | Live (default in dev) |
| **0 (planned)** | **Lightpanda** (ARM64 Zig/Rust CDP) | $0 | TBD (CDP) | Ultra-low-RAM DOM/text extraction before Chromium | Eval target (not deployed) |
| **1 (primary)** | **Crawl4AI `0.9.6`** (`OssBrowserRouter` / MCP) | $0 | `:11235` (`/crawl`, `/mcp`, `/mcp/sse`) | Static/JS pages, batch/deep/adaptive crawl, PDF (`pypdf`), CSS/LLM extraction | Live (primary) |
| **2 (interactive)** | **Playwright CDP** / `chrome-devtools-mcp` | $0 | `:9222` | Forms, dropdowns, authenticated sessions, CWV/a11y/screenshot verification | Live |
| **3 (stealth)** | **Patchright** (`browser-grid`) | $0 | `ws://browser-grid:9222` | Anti-bot / WAF 403 / `navigator.webdriver` bypass | Live in `browser` stack (unpinned npm) |
| **4 (opt-in)** | **Skyvern** / **Stagehand** | $0 | `:8000` / `:3100` (`BROWSER_ENABLE_*=1`) | Multi-step vision forms or autonomous `act`/`extract`/`observe` | Off by default |
| **5 (fallback)** | **Firecrawl** (MCP / SDK / CLI) | Paid | `USE_FIRECRAWL_FALLBACK=1` + `FIRECRAWL_API_KEY` | Last-resort fallback only when explicitly opted in | Optional / legacy |

---

## 3. Code Migration Matrix

Summary of Python/TS/shell surface across `packages/`, `dlt_sources/`, `orchestration/`, `agents/`, `meaisinfhoghlaim/`, `web/`, `sruth/`, `scripts/`, `notebooks/`, and `cocoindex_flows/` (219 files reference `firecrawl` / `FirecrawlCompatClient` / `OssBrowserRouter`; 0 code hits for `opatchwright` or `lightpanda`):

### 3.1 Already Migrated / Shim (keep)

| Path | Role |
| :--- | :--- |
| [`packages/oss-browser/src/cianfhoghlaim/oss_browser/router.py`](../packages/oss-browser/src/cianfhoghlaim/oss_browser/router.py) | Canonical `OssBrowserRouter` (local cache → Crawl4AI `/crawl` → `httpx` + BS4). |
| [`packages/oss-browser/src/cianfhoghlaim/oss_browser/compat.py`](../packages/oss-browser/src/cianfhoghlaim/oss_browser/compat.py) | Drop-in `FirecrawlCompatClient` (`scrape_url`, `map_url`, `crawl_url`). |
| [`agents/meaisinfhoghlaim/oss_browser_mcp/client.py`](../agents/meaisinfhoghlaim/oss_browser_mcp/client.py) | Canonical `OssBrowserMCPClient`; Firecrawl gated by `USE_FIRECRAWL_FALLBACK=1`. |
| [`agents/meaisinfhoghlaim/firecrawl_mcp/client.py`](../agents/meaisinfhoghlaim/firecrawl_mcp/client.py) | Re-export shim aliasing `OssBrowserMCPClient` → `FirecrawlMCPClient`. |
| [`dlt_sources/common/firecrawl_source.py`](../dlt_sources/common/firecrawl_source.py) | `sruth-browser` → `OssBrowserRouter` → gated `FirecrawlApp` (`USE_FIRECRAWL_FALLBACK=1`). |
| [`dlt_sources/common/site_crawler.py`](../dlt_sources/common/site_crawler.py) | `local_cache` → `sruth-browser` → `OssBrowserRouter` → gated `FirecrawlApp`. |
| [`dlt_sources/british_isles/republic_of_ireland/education/_agentic_discovery_helpers.py`](../dlt_sources/british_isles/republic_of_ireland/education/_agentic_discovery_helpers.py) | `FirecrawlApp` gated behind `USE_FIRECRAWL_FALLBACK=1`. |
| [`dlt_sources/british_isles/republic_of_ireland/education/university/official_docs/uog_official_docs_source.py`](../dlt_sources/british_isles/republic_of_ireland/education/university/official_docs/uog_official_docs_source.py) | Defaults to `map_urls`; `FirecrawlApp.agent()` gated by `USE_FIRECRAWL_FALLBACK=1` + `STAGE_0_MAX_CREDITS`. |
| [`agents/adk/tools/dev_env.py`](../agents/adk/tools/dev_env.py) | Uses `OssBrowserRouter` primary + gated Firecrawl search (see bug #1 below). |
| [`agents/adk/curriculum/mcp_curriculum_agent.py`](../agents/adk/curriculum/mcp_curriculum_agent.py) | Uses `OssBrowserMCPClient` (legacy enum value `FIRECRAWL = "firecrawl-mcp"` still at L39). |

### 3.2 Direct `FirecrawlApp` → Replace with Crawl4AI / `oss-browser`

| Path | Lines | Action |
| :--- | :--- | :--- |
| [`orchestration/resources.py`](../orchestration/resources.py) | 650–661, 691–715 | Replace direct `FirecrawlApp` default in `FirecrawlResource.get_client()` with `FirecrawlCompatClient` (or gate behind `USE_FIRECRAWL_FALLBACK=1`); remove Browserbase requirement from `AgenticCrawlerResource`. |
| `sruth/ciancheiltis/dlt_sources/cultural_heritage/celtic_mythology.py` | 110–132, 187–195 | Replace direct `FirecrawlApp` with `dlt_sources.common.site_crawler` / `FirecrawlCompatClient`. |
| `sruth/ciancheiltis/dlt_sources/cultural_heritage/hidden_heritages.py` | 115–120 | Replace direct `FirecrawlApp` with `site_crawler` / `FirecrawlCompatClient`. |
| `sruth/tuatha/sources/mythology/celtic_mythology.py` | 110–132, 187–195 | Deduplicate & migrate to `site_crawler` / `FirecrawlCompatClient`. |
| `sruth/gemini_hackathon/dlt_pipelines/_subject_base.py` & 6 `ireland/ncca_*.py` files | 167–193 / 77–123 | Standalone hackathon repo — only modify when explicitly requested. |
| `sruth/cianchosaint/dlt_sources/common/{firecrawl_source,site_crawler}.py` & `sruth/ciandlithe/dlt_sources/common/{firecrawl_source,site_crawler}.py` | 72–87 / 256–289 | Older vendored copies lacking `OssBrowserRouter` / `USE_FIRECRAWL_FALLBACK` — sync with root `dlt_sources/common/`. |
| `sruth/{cianchosaint,ciandlithe}/agents/meaisinfhoghlaim/firecrawl_mcp/client.py` | 297–314, 790 | Older non-shim copies — sync with root shim. |
| [`scripts/mcp_smoke.sh`](../scripts/mcp_smoke.sh) | 25, 46–52 | Keep Crawl4AI primary; mark Firecrawl smoke check optional and add Patchright CDP check. |

### 3.3 Stealth / WAF 403 → Replace with Patchright (`browser-grid` `:9222`)

| Path | Lines | Action |
| :--- | :--- | :--- |
| [`dlt_sources/common/endpoint_recovery.py`](../dlt_sources/common/endpoint_recovery.py) | 11, 47, 55, 201–258, 343–375 | Hardcoded `proxy="stealth"` via direct `FirecrawlApp` with **no** `USE_FIRECRAWL_FALLBACK=1` gate. Wire Patchright as Strategy 2 before Wayback / optional Firecrawl. |
| `sruth/{cianchosaint,ciandlithe}/dlt_sources/common/endpoint_recovery.py` | 223–262, 342–374 | Sync older vendored copies with root after Patchright wiring. |
| `sruth/ciandlithe/dlt_sources/ciandlithe/england/medicine/gmc.py` | 36–39 | Uses `GMC_RECOVERY_STRATEGY = "stealth"` (targets Patchright). |

### 3.4 Interactive Forms / JS Dropdowns → Playwright CDP / Lightpanda

| Path | Lines | Action |
| :--- | :--- | :--- |
| [`packages/fleet/src/cianfhoghlaim/fleet/tools/web_form_fill.py`](../packages/fleet/src/cianfhoghlaim/fleet/tools/web_form_fill.py) | 1–41 | Already targets `PLAYWRIGHT_MCP_URL` (`http://playwright-mcp:8080/v1/browser/fill_form`). |
| [`dlt_sources/british_isles/republic_of_ireland/education/_examinations_helpers.py`](../dlt_sources/british_isles/republic_of_ireland/education/_examinations_helpers.py) | 136–221 | Playwright-native primary; falls back to Stagehand. Keep Playwright CDP / evaluate Lightpanda. |
| [`dlt_sources/british_isles/republic_of_ireland/education/sec_examinations_browser.py`](../dlt_sources/british_isles/republic_of_ireland/education/sec_examinations_browser.py) | 34–42 | Stagehand docstring for `examinations.ie` dropdowns; target Playwright CDP. |
| [`dlt_sources/british_isles/republic_of_ireland/education/cao.py`](../dlt_sources/british_isles/republic_of_ireland/education/cao.py) & [`tertiary.py`](../dlt_sources/british_isles/republic_of_ireland/education/tertiary.py) | 22 / 6 | Docstrings mention Skyvern/Stagehand for CAO dropdowns; target Playwright CDP / Lightpanda. |
| [`packages/oss-browser/src/cianfhoghlaim/oss_browser/router.py`](../packages/oss-browser/src/cianfhoghlaim/oss_browser/router.py) | 26 | Wire `DEFAULT_PLAYWRIGHT_CDP_URL` (currently unused) between Crawl4AI and `httpx`. |

### 3.5 Concrete Bugs & Dead Imports to Fix

1. **`agents/adk/tools/dev_env.py:610–611`** — Calls `scraped = await router.scrape(release_url)` then `scraped.get("markdown")`. `OssBrowserRouter.scrape()` is synchronous and returns a Pydantic `ScrapeResult`, so this always raises `TypeError` (silently swallowed at L637).
2. **`agents/meaisinfhoghlaim/oss_browser_mcp/client.py:238`** (and vendored `sruth/{cianchosaint,ciandlithe}/.../firecrawl_mcp/client.py:790`) — `from firecrawl_mcp import _runtime_call` is a dead/non-existent import.
3. **`sruth/{cianchosaint,ciandlithe}/dlt_sources/common/endpoint_recovery.py:262`** — `from firecrawl_mcp import FirecrawlMCPClient` is missing the `agents.meaisinfhoghlaim.` prefix.
4. **`packages/oss-browser/src/cianfhoghlaim/oss_browser/router.py:26`** — `DEFAULT_PLAYWRIGHT_CDP_URL` is declared but never used in `scrape()`.

---

## 4. Infrastructure & Config Migration Matrix

| Stack / File | Current State | Gap / Action Required |
| :--- | :--- | :--- |
| **`bonneagar/stacks/crawl4ai/`** | `unclecode/crawl4ai:${TAG:-0.9.6}`, `127.0.0.1:11235:11235`, `shm_size: "1gb"`, `user: "appuser"`; Pangolin `crawl4ai-mcp.cianfhoghlaim.ie` -> `:11235` (`Member`); Infisical `dev-baile/crawl4ai/{api_token,jwt_secret}` | **Komodo vs OCI mismatch:** `bonneagar/komodo/stacks/crawl4ai-arm1-oci.toml` comment says `2560M RAM limit`, while `compose.oci.yaml` sets `2048M`. Align comment/limit. |
| **`bonneagar/stacks/browser/`** | `browser-grid` (Patchright CDP `:9222`), `solver-service`, FastAPI `api` (`:8003`, `DEFAULT_BACKEND=crawl4ai`), profile `full-browser` (`skyvern`, `crawl4ai`, `stagehand-proxy`, `litellm`, `garage`), Pangolin `noop: true` | **Pin images:** `unclecode/crawl4ai:latest` (pin `0.9.6`), `theyka/turnstile-solver:latest`, `skyvern{,-ui}:latest`; pin `patchright` in `browser-grid/Dockerfile`. Remove/gate `BROWSER_FIRECRAWL_API_KEY` (L53) and `FIRECRAWL_API_KEY` in `secrets.env` (L22; also strip trailing spaces on L22/L27/L32). |
| **`bonneagar/stacks/stagehand/`** | `chromedp/headless-shell:stable`, `cianchosaint/stagehand:local` (`:3000`), Pangolin `stagehand.cianchosaint.ie` (`Member`) | Optional/opt-in; keep clean. |
| **`bonneagar/stacks/skyvern/`** | `postgres:14-alpine`, `skyvern{,-ui}:latest` (`:8000` / `:8080` / `:9090`), Pangolin `noop: true` | Stale compose: placeholder `<your_openai_key>`, hardcoded `skyvern`/`skyvern` DB creds, broken Streamlit healthcheck (switch to `/api/v1/health`), pin tags & upgrade Postgres to `16-alpine`. |
| **`.gemini/mcp_config.template.json`** | `crawl4ai` -> `http://127.0.0.1:11235/mcp` (**no Bearer header**); registers `firecrawl` (`firecrawl-mcp@latest`) and `firecrawl-remote` (`https://mcp.firecrawl.dev/v2/mcp`); `chrome` / `chrome-cdp` (`:9222`) | Add `Authorization: Bearer {env:CRAWL4AI_API_TOKEN}` to `crawl4ai`; remove or mark optional `firecrawl` / `firecrawl-remote`. |
| **`mise.toml`** | `mcp:smoke:crawl4ai` primary; still carries `mcp:smoke:firecrawl`, `lint:firecrawl-budget`, `sync:firecrawl`, `sync:cognee:firecrawl_concepts`, and `data:media-intel:*` descriptions citing "Plan A keyless Firecrawl" (L1809–1874) | Update `data:media-intel:*` descriptions; mark Firecrawl tasks legacy/optional or replace with Crawl4AI/Códeolas equivalents. |
| **`pyproject.toml`** | L93–94 declares `firecrawl>=4.28.2` extra | Move/document as optional fallback extra. |
| **Lightpanda** | No compose service or CDP endpoint in `bonneagar/` | Add only during Wave 4 ARM64 eval. |

---

## 5. Documentation & Spec Alignment Checklist

Already aligned: [`AGENTS.md`](../AGENTS.md), [`README.md`](../README.md), [`dlt_sources/DATA_PLATFORM_ROUTER.md`](../dlt_sources/DATA_PLATFORM_ROUTER.md), [`DATA-LAKEHOUSE-AND-PIPELINES.md`](DATA-LAKEHOUSE-AND-PIPELINES.md), [`INFRASTRUCTURE-AND-DEPLOYMENT.md`](INFRASTRUCTURE-AND-DEPLOYMENT.md), [`CURRICULUM-AND-BIEP.md`](CURRICULUM-AND-BIEP.md), [`ONBOARDING-AND-CHEATSHEET.md`](ONBOARDING-AND-CHEATSHEET.md), [`OBSERVABILITY.md`](OBSERVABILITY.md), [`assets/README.md`](assets/README.md), [`.agents/skills/crawl4ai/SKILL.md`](../.agents/skills/crawl4ai/SKILL.md), [`.agents/skills/agentic-frontend-frameworks/SKILL.md`](../.agents/skills/agentic-frontend-frameworks/SKILL.md), and [`.agents/skills/google-adk/SKILL.md`](../.agents/skills/google-adk/SKILL.md).

Updated in this pass (2026-12-24):
- **Docs (`docs/`):** created this guide; updated [`ANTIGRAVITY-AND-ECOSYSTEM.md`](ANTIGRAVITY-AND-ECOSYSTEM.md) (L361, L451, L650) and [`stacks/INDEX.md`](stacks/INDEX.md) (removed stale `crawl4ai: missing-doc`).
- **Skills (`.agents/skills/`):** `browser-tools/SKILL.md`, `INDEXING_AND_COGNITION.md`, `chrome-devtools/SKILL.md`, `per-jurisdiction-education-pdf-ingestion/SKILL.md`, `dagster/SKILL.md`, `firecrawl/SKILL.md`, `firecrawl-cli/SKILL.md`, `change-detection/SKILL.md`.
- **OpenSpec (`openspec/specs/`):** `crawl4ai-stack/spec.md` (`v0.9.4` → `0.9.6`), `site-crawler/spec.md` (cache-first + Crawl4AI + Playwright/Patchright + gated Firecrawl), `dual-search-architecture/spec.md`, `firecrawl-corpus-and-portals/spec.md`.

Intentionally untouched (historical records): `docs/research/**` and `openspec/changes/archive/**`.

Minor follow-ups (low priority): `.agents/skills/dlt/SKILL.md` (L171–172, L457–458), `openspec/SKILL.md` (L150), `cognee/SKILL.md` (L485), `cocoindex/SKILL.md` (L776), `lancedb/SKILL.md` (L689–690), `motherduck/SKILL.md` (L223–224), `agent-fleet-orchestration/SKILL.md` (L3), `secrets-management/SKILL.md` (L306, L334, L356), and `docs/stacks/dagster.md` (L5 external screenshot).

---

## 6. Prioritized Next Implementation Waves

1. **Wave 1 — Bugs & unpinned images:** Fix `agents/adk/tools/dev_env.py:610–611` sync/Pydantic call, remove dead `_runtime_call` import, pin `unclecode/crawl4ai:0.9.6` & `patchright` in `bonneagar/stacks/browser/`, align `crawl4ai-arm1-oci.toml` (`2560M` vs `2048M`), and add Bearer auth header to `crawl4ai` in `.gemini/mcp_config.template.json`.
2. **Wave 2 — Unmigrated `FirecrawlApp` & Patchright stealth wiring:** Migrate `orchestration/resources.py` and `sruth/{ciancheiltis,tuatha}` direct `FirecrawlApp` calls to `site_crawler` / `FirecrawlCompatClient`; wire Patchright (`browser-grid` `:9222`) into `dlt_sources/common/endpoint_recovery.py` Strategy 2 and `packages/oss-browser/src/cianfhoghlaim/oss_browser/router.py` (`DEFAULT_PLAYWRIGHT_CDP_URL`).
3. **Wave 3 — Vendored `sruth/` sync & MCP cleanup:** Sync vendored `dlt_sources/common/` and `firecrawl_mcp/client.py` in `sruth/{cianchosaint,ciandlithe}/`; mark/remove stale `firecrawl` / `firecrawl-remote` entries in `.gemini/mcp_config.template.json`; add Patchright CDP smoke check to `scripts/mcp_smoke.sh`; clean up `mise.toml` `data:media-intel:*` descriptions and stale `bonneagar/stacks/skyvern/compose.yaml`.
4. **Wave 4 — Lightpanda ARM64 Tier-0 eval:** Benchmark Lightpanda CDP container memory/latency on `arm1-oci` against Crawl4AI `0.9.6` before adding a compose service.
