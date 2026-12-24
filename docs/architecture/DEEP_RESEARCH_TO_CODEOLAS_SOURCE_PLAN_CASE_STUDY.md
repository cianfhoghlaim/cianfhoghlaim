# Case Study & Playbook: Deep Research → Multi-Modal `codeolas` + `dlt` + Browser-MCP Source Plan

> **Reusable pattern for turning any Deep Research report, link dump, or visual social post into a structured, zero-waste, multi-modal ingestion plan across `cianfhoghlaim`, `sruth/ciandlithe`, and `sruth/cianchosaint`.**
> Related: [`packages/codeolas/README.md`](../../packages/codeolas/README.md) · [`bonneagar/docs/BROWSER_MCP_TROUBLESHOOTING.md`](../../bonneagar/docs/BROWSER_MCP_TROUBLESHOOTING.md) · [`bonneagar/scripts/register_iac_prompts.py`](../../bonneagar/scripts/register_iac_prompts.py) · [`meaisinfhoghlaim/media/video_pipeline.py`](../../meaisinfhoghlaim/media/video_pipeline.py)

---

## 1. End-to-End Architecture

```mermaid
flowchart LR
    DR["Deep Research Output<br/>(Docs, URLs, PDFs, Posts)"]
    Planner["MLflow 3.18.0 Prompt-as-IaC Planner<br/>(prompts:/codeolas-deep-research-source-planner@production)"]
    Router{"Cheapest-First<br/>Modality Router"}
    Codeolas["codeolas Catalog & Fetchers<br/>(github_repo / docs_site / blog_feed / youtube_channel)"]
    DLT["dlt_sources/<br/>(REST APIs / Exports / Manifests)"]
    BMCP["Browser-MCP Visual Capture<br/>(Chrome CDP :9222 + multimodal read_file)"]
    Media["meaisinfhoghlaim/media/<br/>(hevc_videotoolbox / libsvtav1)"]
    Lake["CocoIndex 1.4 + DuckLake + LanceDB<br/>(hybrid vector + FTS RRF)"]
    GDrive["Google Drive Plane 3<br/>(rclone copy + check --one-way)"]

    DR --> Planner --> Router
    Router -->|"Repos / Docs / RSS / YT Atom"| Codeolas
    Router -->|"Structured APIs / Manifests"| DLT
    Router -->|"JS / Carousels / Diagrams"| BMCP
    Router -->|"Large Video / PDFs"| Media
    Codeolas --> Lake
    DLT --> Lake
    BMCP -->|"shippable=false metadata + transcript"| Lake
    BMCP -->|"raw captures"| GDrive
    Media --> GDrive
```

**Core Principle:** Always select the **cheapest, cleanest, highest-signal modality first** (Atom/RSS/API → `llms.txt`/Docs → YouTube VTT transcripts → Tier-2 Crawl4AI → Tier-1 HITL Browser-MCP visual capture), use the MacBook as temporary intermediary scratch, and persist durable raw blobs to **Google Drive Plane 3** (never bloating `arm1-oci` or git).

---

## 2. Cheapest-First Modality Routing Table

| Modality / `SourceKind` | Best Primary Tool | Output / Target | Why Use It / Cost |
| :--- | :--- | :--- | :--- |
| **`github_repo`** | `packages/codeolas/` (`github_repo` fetcher) | DuckDB `codeolas.{sources,snapshots,changes}` + Markdown mirror → `codeolas_chunks` | Tracks releases, commits, and README diffs with zero scraping. |
| **`docs_site`** | `packages/codeolas/` (`docs_site` / `llms.txt` / sitemap) + Crawl4AI `0.9.6` (`:11235/mcp`) | Per-page Markdown mirror in `stedding/codeolas/mirror/` → CocoIndex 1.4 | Zero-cost diff tracking for official documentation and changelogs. |
| **`api` / `blog_feed`** | `dlt_sources/` (`@dlt.source`, `merge`) or `codeolas` `blog_feed` (RSS 2.0 / Atom 1.0) | DuckLake tables + `codeolas.articles` | Structured, schema-validated, incremental; ideal for official feeds & APIs. |
| **`youtube_channel`** | `packages/codeolas/src/cianfhoghlaim/codeolas/fetchers/youtube.py` (Atom 1.0 + optional `yt-dlp --skip-download --write-auto-sub`) | `codeolas.articles` + Markdown transcript mirror (`CODEOLAS_YOUTUBE_TRANSCRIPTS=true`) | Free Atom discovery, zero API quota, **zero MP4 bloat**; falls back to `dlt_sources/youtube_videos.py` only when frame visuals matter. |
| **`browser_mcp_visual`** | Tier-1 `chrome-cdp` (`:9222`, `mise run browser:admin-sso:up`) / built-in `browser` subagent + multimodal `read_file` | Screenshots/metadata in `stedding/` (`shippable: false`) + transcribed Markdown summary | Handles JS-rendered graphics, architecture diagrams, and multi-slide carousels via `codeolas-visual-browser-capture` prompt. |
| **`local_path` / `media_dir`** | `meaisinfhoghlaim/media/video_pipeline.py` (`hevc_videotoolbox` / `libsvtav1`) + `dlt_sources/local/` | SHA-256 manifest JSON + `rclone copy` → `gdrive:cianfhoghlaim_raw/...` | Keeps MacBook light (optional `--prune-local-after-verify` after `rclone check --one-way`) and `arm1-oci` clean. |

---

## 3. Worked Example: Instagram Carousel + Deep Research Link

**Source:** Public post `instagram.com/p/DhN5YaOCGsh` (`@whistlingmilk`, 3-slide carousel) paired with shared Gemini Deep Research link `share.gemini.google/IrBH0q62uAT8`.

1. **Discover & classify (Planner prompt):** `codeolas-deep-research-source-planner` split the input into two modalities:
   - `browser_mcp_visual` for the 3 JS-rendered carousel slides on Instagram.
   - `docs_site` / browser capture for the linked Gemini Deep Research summary.
2. **Capture without bloating git:** Captured the 3 slide images locally into gitignored `stedding/lakehouse/instagram_media/` (zero Meta cookies/tokens committed; `shippable: false`).
3. **Multimodal extraction:** Used multimodal `read_file` to transcribe every slide's diagram text, architecture layers, and takeaways accurately alongside the Deep Research summary.
4. **Canonicalize & wire into repo:**
   - Added the distilled case study directly to root [`README.md`](../../README.md).
   - Fixed the stale entrypoint path in `dlt_sources/bonneagar/interactive_workflows.py` so `dlt_sources/instagram_export.py` maps cleanly alongside `dlt_sources/instagram_adfree_collector.py`.
   - Logged session provenance via `bonneagar/scripts/sync_browser_sessions.py` → `dlt_sources/bonneagar/browser_sessions.py`.

---

## 4. Cross-Vertical Reuse Matrix

| Vertical | Example Deep Research Inputs | Primary `codeolas` / `dlt` Targets | Special Privacy / Compliance Rule |
| :--- | :--- | :--- | :--- |
| **`cianfhoghlaim`** *(Education & Core Stack)* | Package release notes, data-engineering YouTube channels, NCCA/SEC syllabus PDFs, architecture carousels | `packages/codeolas/catalog/software_stack.yaml`, `dlt_sources/youtube_videos.py`, `dlt_sources/bonneagar/`, CocoIndex `codeolas_chunks` | Keep copyrighted media `shippable: false` (description/metadata only in Lakehouse). |
| **`sruth/ciandlithe`** *(Legal & Regulatory)* | Irish/UK/EU statutes, court judgments, regulator circulars, consultation docs, PDF packs | `packages/codeolas/catalog/` (`docs_site` / `blog_feed` RSS), `dlt_sources/`, BAML legal extractors + DuckLake provenance | Preserve verbatim citations, effective dates, and SHA-256 source digests; no lossy paraphrasing for statutory text. |
| **`sruth/cianchosaint`** *(Security & Vault)* | **Zone-A (public OSINT):** advisories, CVEs, GitHub security repos, public regulator comms<br>**Zone-B (private vault):** case files, device/photo exports, internal evidence | **Zone-A:** `codeolas` + Crawl4AI + DuckLake<br>**Zone-B:** local-only `stedding/chosaint_vault/` + `assert_cloud_eval_allowed()` | **Strict air-gap for Zone-B:** route exclusively to local Tier-3 Unsloth Studio Gemma 4 (`:8888`). Never send Zone-B bytes to cloud LLMs, Langfuse cloud, or external observability APIs. |

---

## 5. Hard Security & Operational Boundaries

1. **No auth, MFA, passkey, or CAPTCHA bypass:** Humans sign in manually using the loopback-only persistent HITL profile (`mise run browser:admin-sso:up` → `127.0.0.1:9222`, `stedding/browser-profiles/admin-sso`).
2. **Zero secrets in prompts, manifests, or git:** Never store API keys, session cookies, OAuth tokens, or private URLs with credentials in `register_iac_prompts.py`, `codeolas` catalogs, or committed Markdown.
3. **`shippable: false` for third-party / personal media:** Raw carousel images, screenshots, YouTube MP4s, and game captures remain description/metadata-only in Lakehouse indexes and never ship in product bundles.
4. **MacBook as intermediary scratch → Google Drive Plane 3:** Stage and compress locally (`meaisinfhoghlaim/media/video_pipeline.py`), verify checksums with `rclone check --one-way`, and offload to `gdrive:cianfhoghlaim_raw/...` with strict excludes (`*.cookies*`, `*profile*`, `*.env*`, `*vault*`).
5. **Respect Zone-B air-gapping:** Call `assert_cloud_eval_allowed()` before any external evaluator or cloud API touches datasets originating in `stedding/`.
