# Gemini Deep Research → Google Drive → CocoIndex 1.4 & ADK Sync Runbook

End-to-end automated pipeline for turning **Gemini Deep Research** reports generated on `gemini.google.com` (mobile or web, Google AI Pro / Ultra) into searchable local context for **CocoIndex 1.4** (LanceDB + `google/embeddinggemma-2`), **DuckDB/DuckLake**, and the **Google ADK 2.16+** Plan Compiler — without taking screenshots, AirDropping, or manually downloading `.docx`/`.pdf` files.

---

## Architecture Overview

```mermaid
flowchart LR
    Phone["Gemini App / gemini.google.com<br/>Tap 'Export to Docs'"] --> GDrive["Google Drive (My Drive)<br/>Native Google Docs"]
    API["Programmatic Path<br/>mise run research:run-api<br/>(Interactions API)"] --> Vault

    GDrive -->|"scripts/deep_research/gdrive_sync.py<br/>Drive API export -> .md (+ frontmatter)<br/>+ (1)/(2) dedupe + manifest"| Vault["stedding/deep_research/gdrive_exports/<br/>(gitignored, zero-egress)"]

    Vault -->|"dlt: deep_research_lakehouse_source"| DuckDB["DuckDB / DuckLake<br/>4 normalized tables"]
    Vault -->|"CocoIndex 1.4 live_walk<br/>debounce + EmbeddingGemma-2"| LanceDB["LanceDB<br/>deep_research_chunks<br/>(Vector + BM25 FTS)"]
    DuckDB --> ADK["Google ADK 2.16+ Workflow<br/>Normalize -> Parallel Intel -> Plan Compiler"]
    ADK --> Plans["stedding/deep_research/compiled_plans/<br/>Antigravity /plan & OpenSpec drafts"]
```

### Why `.gdoc` Stubs Need This Bridge
- Tapping **Export to Docs** in `gemini.google.com` creates a native Google Doc directly in your **Google Drive (`My Drive/` root)** (tens of KB per doc against your Google AI Pro/Ultra Drive storage).
- On macOS Google Drive for Desktop (`~/Library/CloudStorage/GoogleDrive-*/My Drive/`), `.gdoc` files are **178-byte JSON pointer stubs** (`{"doc_id": "..."}`) — not readable Markdown/Word content.
- `scripts/deep_research/gdrive_sync.py` resolves those Google Docs via the Drive API (`files.export` to `text/markdown`), collapses `(1)`/`(2)`/`(3)` duplicate exports to the newest revision, prepends YAML provenance frontmatter (`gdrive_doc_id`, `gdrive_title`, `gdrive_modified_time`, `gdrive_url`), and writes incrementally into `stedding/deep_research/gdrive_exports/`.

---

## Step-by-Step Setup & Implementation Guide

### Step 1: Authenticate Google Drive (Choose Option A or B)

#### Option A — Interactive Antigravity `gdrive` Plugin (Fastest)
1. Open the **Antigravity Plugins Manager**.
2. Locate the installed **`gdrive`** plugin (`provider: google`, scopes `drive` + `userinfo.email`) and click **Reconnect / Sign In**.
3. `gdrive_sync.py` automatically detects `gdrive` on `PATH` (`--transport auto`).

#### Option B — Headless OAuth2 (Recommended for Unattended / Scheduled Sync)
1. In Google Cloud Console, enable the **Google Drive API** and create an **OAuth 2.0 Client ID (Desktop app)**.
2. Save the downloaded client JSON to the gitignored local vault:
   ```bash
   mkdir -p stedding/credentials
   mv ~/Downloads/client_secret_*.json stedding/credentials/gdrive_oauth_client.json
   chmod 600 stedding/credentials/gdrive_oauth_client.json
   ```
3. Install the optional Google Drive Python client if not already present:
   ```bash
   uv add google-api-python-client google-auth-oauthlib
   ```
4. The first run opens a one-time browser consent prompt and caches the refresh token at `stedding/credentials/gdrive_deep_research_token.json` (`0o600`, gitignored).

---

### Step 2: Create a Dedicated Drive Folder (Optional but Recommended)
1. In Google Drive (`drive.google.com`), create a folder named **`Gemini Deep Research`** under `My Drive/`.
2. Override the default folder name or pin an explicit folder ID via environment variables if desired:
   ```bash
   export GEMINI_GDRIVE_FOLDER_NAME="Gemini Deep Research"
   # Optional explicit folder ID:
   # export GEMINI_GDRIVE_FOLDER_ID="<drive_folder_id>"
   ```

---

### Step 3: One-Time Backfill of Existing `My Drive/` Root `.gdoc` Files
Preview what will be exported (no files written):
```bash
mise run research:sync-gdrive --scan-root --only-deep-research --dry-run
```

Run the full backfill + DLT DuckLake ingestion + CocoIndex/LanceDB `EmbeddingGemma-2` indexing + Antigravity `/plan` compiler:
```bash
mise run research:sync-and-index --scan-root --only-deep-research
```

What this does automatically:
1. Exports each unique Deep Research Google Doc as clean Markdown (`.md`) with YAML frontmatter into `stedding/deep_research/gdrive_exports/`.
2. Collapses `(1)`/`(2)`/`(3)` duplicate exports to the newest revision and records state in `stedding/deep_research/gdrive_exports/.gdrive_manifest.json`.
3. Skips short non-research scratchpads (`--only-deep-research`).
4. Runs `dlt` (`deep_research_lakehouse_source`) into `stedding/lakehouse/cianfhoghlaim_research.duckdb` (4 normalized tables: `deep_research_documents`, `deep_research_sections`, `deep_research_citations`, `deep_research_work_items`), backfilling `gdrive_doc_id`, `gdrive_title`, `gdrive_modified_time`, and `gdrive_url` from `.gdrive_manifest.json` for `.docx`-fallback exports that lack YAML frontmatter.
5. Upserts unified `DeepResearchChunk/v2` records into LanceDB `deep_research_chunks` (`chunk_id`, `document_id`, `file_name`, `gdrive_doc_id`, `heading_path`, `section_title`, `primary_quadrant`, `research_intent`, `reconciled_epic_id`, `chunk_index`, `text`, `indexed_at`, plus canonical `embedding` vector column) using non-destructive `merge_insert("chunk_id")` with BM25 FTS + optional `google/embeddinggemma-2` (768-d) vectors. Pass `--rebuild-lance` only when migrating from a legacy v1 schema (`vector` column).
6. Materializes `deep_research.deep_research_graph_edges` SQL triples and optionally pushes live bi-temporal episodes to Graphiti (`--live-graphiti`, real `add_episode()` via `FALKORDB_URI` with metadata-only zero-egress guard for `stedding/` rows unless `CIANFHOGHLAIM_GRAPH_LOCAL_ONLY=true`) and/or Cognee (`--live-cognee`).
7. Compiles Antigravity `/plan` drafts, `openspec_draft/{proposal.md,tasks.md,spec_delta.md}` bundles, and Context Briefs into `stedding/deep_research/compiled_plans/`.

---

### Step 4: Ongoing Phone-to-Repo Workflow
1. On your phone in **`gemini.google.com`**, tap **Export to Docs** on any completed Deep Research report (and optionally move it into `My Drive/Gemini Deep Research/`).
2. Run the incremental sync (unchanged docs are skipped via `.gdrive_manifest.json`):
   ```bash
   mise run research:sync-and-index
   ```
3. Search your indexed Deep Research corpus from the terminal or Antigravity:
   ```bash
   mise run research:search "CocoIndex 1.4 incremental indexing"
   ```
4. **Optional live CocoIndex 1.4 watcher** (`live_walk` with `debounce=250ms`, `debounce_max_wait=5s`, `rescan_interval=3600s`, hybrid vector + FTS):
   ```bash
   uv run cocoindex update -L cocoindex_flows/corpus/deep_research_flow.py:deep_research_flow_app
   ```
5. **Dagster Layer 1 Component (Pre-wired, `STOPPED` by default)**: `orchestration/defs/1_ingestion/deep_research/` provides 4 chained assets (`gdrive_deep_research_exports` → `deep_research_lakehouse` → `deep_research_chunks` → `deep_research_graph_edges`), `deep_research_manifest_sensor` (watches `.gdrive_manifest.json` mtime/size), and `deep_research_daily_sync_schedule` (`15 6 * * * Europe/Dublin`). Legacy `orchestration/pipelines/raw_files/gemini_deep_research/defs.yaml` remains scoped strictly to read-only `../leabharlann/gemini_deep_research/`.
6. **Fail-Closed Promotion to Tracked Repo**: Use `scripts/deep_research/promote.py` (`zone="public"`, `dry_run=True` by default) to audit secrets, PII, hardcoded `/Users/.../` paths, and private-vault markers before promoting cleared reports to `docs/research/deep_research/` or `openspec_draft/` (`target_kind="openspec_draft"`) to `openspec/changes/<date>-<slug>/`.

---

### Step 5: Programmatic Alternative (Skip Mobile UI Completely)
When launching Deep Research directly from your dev environment, use the built-in **Gemini Interactions API** client (`deep-research-preview-04-2026`):
```bash
mise run research:run-api --prompt "Compare CocoIndex 1.4 partial updates with Dagster asset sensors" --output stedding/deep_research/cocoindex_vs_dagster.md
mise run research:ingest --embed
```

---

## Implemented Files & Components

| Component | Path | Responsibility |
|:--|:--|:--|
| Google Drive sync bridge | [`scripts/deep_research/gdrive_sync.py`](../../scripts/deep_research/gdrive_sync.py) | Incremental Drive API / `gdrive` CLI exporter, `.gdoc` stub discovery, `(1)`/`(2)` deduplication, YAML frontmatter, `.gdrive_manifest.json` |
| Fail-closed promotion gate | [`scripts/deep_research/promote.py`](../../scripts/deep_research/promote.py) | `--zone public\|private` PII/secret/vault audit; routes `target_kind="openspec_draft"` to `openspec/changes/<date>-<slug>/` |
| Unified CLI | [`scripts/deep_research/cli.py`](../../scripts/deep_research/cli.py) | `auth-doctor`, `sync-gdrive`, `ingest` (`--rebuild-lance`, `--live-graphiti`, `--live-cognee`), `compile-plan`, `search`, `ground-context`, `run-api` |
| CocoIndex 1.4 App | [`cocoindex_flows/corpus/deep_research_flow.py`](../../cocoindex_flows/corpus/deep_research_flow.py) | Unified `DeepResearchChunk/v2` schema (`embedding`, `gdrive_doc_id`), `live_walk()`, `merge_insert` non-destructive upsert |
| DLT 4-table source | [`dlt_sources/raw_files/gemini_deep_research.py`](../../dlt_sources/raw_files/gemini_deep_research.py) | Parses YAML frontmatter **and** backfills `.docx`-fallback provenance from `.gdrive_manifest.json` |
| Graphiti / Cognee sync | [`agents/meaisinfhoghlaim/firecrawl_mcp/memory/deep_research_graph_sync.py`](../../agents/meaisinfhoghlaim/firecrawl_mcp/memory/deep_research_graph_sync.py) | SQL `deep_research_graph_edges` + real async Graphiti `add_episode()` (`FALKORDB_URI`, zero-egress guard) + optional Cognee `cognify()` |
| Dagster Layer 1 component | [`orchestration/defs/1_ingestion/deep_research/__init__.py`](../../orchestration/defs/1_ingestion/deep_research/__init__.py) | 4 chained assets, `deep_research_manifest_sensor`, `deep_research_daily_sync_schedule` (`STOPPED` by default) |
| Google ADK 2.16+ workflow | [`agents/adk/workflows/deep_research_workflow.py`](../../agents/adk/workflows/deep_research_workflow.py) | Exposes `tool_sync_gdrive_deep_research` FunctionTool and `sync_gdrive_deep_research` A2A skill |
| `mise` tasks | [`mise.toml`](../../mise.toml) | `research:sync-gdrive`, `research:sync-and-index`, `research:ingest-doc`, `research:auth-doctor` |
| Unit & integration tests | [`tests/deep_research/`](../../tests/deep_research/) | Sync, manifest backfill, `DeepResearchChunk/v2` upsert, Graphiti/Cognee hooks, `openspec_draft/`, `promote.py` fail-closed gate (18 tests) |

---

## Privacy & Workspace Boundaries

- **Zero-egress local vault**: All synced exports land under `stedding/deep_research/gdrive_exports/` (gitignored, `private: true`). Files inside `stedding/` are never committed to Git and route to local Tier-3 Unsloth Gemma 4 (`:8888`) via `is_offline_mode(source_path)`.
- **Read-only corpus preserved**: `../leabharlann/` is never mutated by this pipeline.

---

## Verification Commands

```bash
# Run Deep Research unit + ADK integration tests
uv run pytest tests/deep_research/ tests/test_deep_research_and_case_studies.py -v

# Verify CocoIndex 1.4 API conformance (must report 0 findings)
mise run core:cocoindex:scan

# Inspect CLI flags
uv run python3 scripts/deep_research/cli.py sync-gdrive --help
```
