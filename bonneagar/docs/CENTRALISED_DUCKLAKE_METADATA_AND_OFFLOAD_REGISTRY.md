# Centralised DuckLake Source Metadata Registry & 20 TB Offload Manifest

> **Status:** Canonical architecture & offload blueprint (2026-12-20, Phase 5)  
> **Scope:** Unified DuckLake source metadata registry (`lake.source_registry.*` + affiliated `*_ref` schemas), 4-way cross-plane bridge (`arm1-oci` DuckLake ↔ PlanetScale `PS-5` ↔ Web/Edge ↔ Google ADK/Colab), complete per-`sruth` pre-hydrated vs. hydration-driven inventory, and the prioritized MacBook M4 Max → 20 TB Google Drive offload manifest (`~209–226 GB` reclamation).  
> **Companion files:** [`THREE_TIER_STORAGE_AND_COMPUTE_ARCHITECTURE.md`](./THREE_TIER_STORAGE_AND_COMPUTE_ARCHITECTURE.md), [`../sql/planetscale_handoff_ledger.sql`](../sql/planetscale_handoff_ledger.sql), [`../config/archive_storage.example.yaml`](../config/archive_storage.example.yaml), [`../../notebooks/colab/_colab_bootstrap.py`](../../notebooks/colab/_colab_bootstrap.py), [`../../dlt_sources/destinations/ducklake.py`](../../dlt_sources/common/destinations/ducklake.py).

---

## 1. Executive Summary & Live MacBook Disk Emergency

Live disk telemetry on the MacBook M4 Max (`bunchloch`, `/System/Volumes/Data`) shows free NVMe capacity has dropped an additional `2 GiB` during active development (`21 GiB → 19 GiB`):

| Metric | Live Measurement (2026-12-20) | Target Post-Offload Posture |
| :--- | :--- | :--- |
| **MacBook M4 Max NVMe (`/System/Volumes/Data`)** | **`883 GiB` used / `926 GiB` total / `19 GiB` free (`98%` full, `13M` inodes)** | **`~228–245 GiB` free (`~74%` used)** after **`~209–226 GB`** reclaimed |
| **Tier 1 — Zone-A Public Cold Offload (`archive-raw:`)** | **`40.4 GB`** raw corpora & reference snapshots on local SSD | `0 GB` raw bloat on MacBook; SHA-256 manifests + hot DuckDB/DuckLake/Lance indexes retained |
| **Tier 2 — Encrypted Personal/Media/Backup Offload (`archive-crypt:`)** | **`~148.6 GB`** personal media, iPhone/OneDrive backups, comics & retired bundles | Zero-knowledge AES/XSalsa20 `archive-crypt:` on 20 TB Google Drive; rolling 7d OCI backups (`174 MB`) + hot DuckDB indexes retained |
| **Tier 3 — Rebuildable Local Caches & Docker Bloat** | **`~20–35 GB`** (`sruth/tuatha/target` `5.4 GB`, Docker cache/exited dupes `8.1–22.0 GB`, inactive HF `~3.5 GB`, `.mypy_cache` `0.98 GB`) | Safely pruned locally with **zero** Docker volume (`-v`) deletions |
| **Intentional Hot Working Set Retained on MacBook** | **`~41.5 GB`** (`leabharlann/` `3.4 GB`, Zone-B vaults `5.94 GB`, 13 local DuckDBs `73 MB`, active GGUF/HF weights, `.git`, `.cocoindex_code`, `.venv`, `node_modules`) | Kept 100% local on FileVault NVMe for native Metal Gemma 4 (`127.0.0.1:8888`) & active development |

> [!WARNING]
> **Why `<20 GiB` Free Is an Immediate I/O Deadlock Risk:** On a `48 GiB` unified-memory M4 Max, macOS dynamic VM swap + OrbStack sparse disk growth + a single Unsloth/GGUF checkpoint write can exhaust `19 GiB` instantly. Every offload below is coupled to **`lake.source_registry.source_hydrations`** (`rclone_check_passed = TRUE` + `content_sha256`) so **zero bytes are deleted locally without cryptographic archive verification**, and every offloaded dataset remains queryable across Data Engineering, DevOps, Web, and Agentic workflows.

---

## 2. Centralised DuckLake Source Metadata Registry (`lake.source_registry.*`)

### A. Reuse Without Reinvention — Existing Repo Surfaces Unified

| Existing Repo Path | What Exists Today | How `lake.source_registry.*` Unifies It |
| :--- | :--- | :--- |
| `dlt_sources/destinations/ducklake.py:126-128,331-383,489-550,632-646` | Attaches `lakehouse-postgres:5432/ducklake_cianfhoghlaim` + Garage `s3://ducklake/` as `DUCKLAKE_NAME = "lake"`, with `apply_data_inlining_to_table(row_limit=100)` and `ducklake_cianfhoghlaim_at_version(v)`. | Hosts `lake.source_registry.*` and `lake.<domain>_ref.*` with `data_inlining_row_limit = 500` on `arm1-oci` (`data_inlining = False` on PlanetScale `PS-5`); `source_hydrations.ducklake_snapshot_id` pins `AT (VERSION => v)` directly. |
| `bonneagar/stacks/lakehouse/init-db.sql:1-161`, `bonneagar/stacks/lakehouse/db_manifest.yaml:1-87` | Provisions 14 internal Postgres DBs (`ducklake_cianfhoghlaim`, `dagster_local`, `mlflow`, `cognee_cianfhoghlaim`, etc.). | Zero new Postgres databases required on `arm1-oci` — `source_registry` and `*_ref` live as DuckLake schemas inside `ducklake_cianfhoghlaim`. |
| `notebooks/_shared/schema.py:1-856` | Read-only AST + `information_schema` helpers (`schema_introspect`, `list_dlt_sources`, `list_cocoindex_apps`, `list_structured_classes`; line 330 still hardcodes legacy `1024`-d `KNOWN_LANCE_MOUNTS`). | Adds `list_registered_sources(conn, sruth=None)` reading live `lake.source_registry.*` (`768-d` `google/embeddinggemma-2`, SHA-256, `rclone_check_passed`, Drive/S3 URIs) and cross-checking AST discovery. |
| `packages/codeolas/src/cianfhoghlaim/codeolas/models.py:1-161`, `store.py:1-321`, `mcp_server.py:1-235` | Git-tracked `packages/codeolas/catalog/*.yaml` (`Source`, `Snapshot`, `Change`, `Article`) + `store._redact()` (`private=True` redaction at lines 243–253) + 8 stdio MCP tools. | Keeps `catalog/*.yaml` as the Git authoring surface for upstream repos/docs/feeds/Wikipedia pages; `codeolas sync` upserts entries (`source_id = 'codeolas.' || id`) and snapshot receipts straight into `source_registry`. |
| `dlt_sources/common/curriculum_registry.py:1-160`, `dlt_sources/common/migrations/2026-07-27-cianfhoghlaim-subject-registry.sql:1-175`, `dlt_sources/british_isles/_cross/biep_4_stage_registry.py:1-140`, `dlt_sources/british_isles/_cross/registry_loader.py:1-757` | `SubjectRegistry` / `URLResolver`, `cianfhoghlaim.education._registry.*`, the **119-flow** 4-stage (`LC`+`JC`+`GCSE`+`A-Level` × 4 boards) Pydantic v2/DLT map, and the **640-row** 8-subnation loader. | Promoted into affiliated pre-hydrated schema `lake.cianfhoghlaim_ref.*` with `source_id` lineage back to `lake.source_registry.sources`. |
| `bonneagar/sql/planetscale_handoff_ledger.sql:1-227` | `PS-5` `handoff_ledger.{dataset_shards,processing_leases,artifact_manifests}` restricting `'modal'` & `'colab'` strictly to `sensitivity_tier = 'public'`. | Links `handoff_ledger.dataset_shards.source_id -> source_registry_public.sources(source_id)` on `PS-5` for end-to-end download-to-DuckLake provenance. |
| `scripts/hydrate_track4_sruth.py:45-84`, `scripts/generate-edge-showcase-snapshot.ts:1-120`, `web/apps/cianfhoghlaim-nua/worker/edge-worker.ts:1-90` | `SYNC_PLAN` across Track 4 domains + sanitized build-time `showcase.v1.json` + Cloudflare `PUBLIC_CATALOG_D1` / `HOT_EXAMS_R2`. | Driven directly from `lake.source_registry` (`WHERE allow_public_edge_export = TRUE AND shippable = TRUE`). |

### B. Primary Registry DDL (`lake.source_registry.*` — 4 Core Tables)

> [!NOTE]
> **DuckLake 1.0 vs. PostgreSQL 17 DDL Contract:** DuckLake 1.0 Parquet-backed tables (`ATTACH 'ducklake:...' AS lake`) support schemas, typed columns, `NOT NULL`, `DEFAULT`, `ALTER TABLE ... SET (data_inlining_row_limit = 500)`, and `SET SORTED BY (...)`. Cross-table `FOREIGN KEY` and `CHECK` constraints are validated by Pydantic/`dlt` on DuckLake writes and **physically enforced by PostgreSQL 17 `FOREIGN KEY` + `CHECK` constraints** on the PlanetScale `PS-5` `source_registry_public.*` projection.

```sql
CREATE SCHEMA IF NOT EXISTS lake.source_registry;

-- 1. Policy Matrix (pre-hydrated seed; governs compute, DB, archive crypt, edge export & LLM tier)
CREATE TABLE IF NOT EXISTS lake.source_registry.source_sensitivity_policy (
    policy_id                   VARCHAR NOT NULL,   -- PK: 'zone_a_public' | 'zone_a_public_non_shippable' | 'zone_b_personal_crypt' | 'zone_b_vault_local_only'
    zone                        VARCHAR NOT NULL,   -- 'zone_a' | 'zone_b'
    sensitivity_tier            VARCHAR NOT NULL,   -- 'public' | 'personal_crypt' | 'vault_local_only'
    allowed_compute_planes_json VARCHAR NOT NULL,   -- e.g. '["arm1-oci","modal","colab","bunchloch_metal","gha"]' vs '["bunchloch_metal"]'
    allowed_db_planes_json      VARCHAR NOT NULL,   -- e.g. '["ducklake_oci","planetscale_ps5","cloudflare_d1"]' vs '["macbook_duckdb_only"]'
    archive_remote_required     VARCHAR NOT NULL,   -- 'archive-raw' | 'archive-crypt' | 'local_only'
    allow_planetscale_sync      BOOLEAN NOT NULL DEFAULT FALSE,
    allow_public_edge_export    BOOLEAN NOT NULL DEFAULT FALSE,
    llm_tier_policy             VARCHAR NOT NULL,   -- 'tier1_2_3_any' | 'tier3_local_gemma4_8888_only'
    redaction_rule              VARCHAR NOT NULL,   -- 'none' | 'counts_and_hashes_only' | 'hard_exclude'
    updated_at                  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 2. Canonical Sources Master (seeded idempotently from Git YAML/JSON + codeolas catalog)
CREATE TABLE IF NOT EXISTS lake.source_registry.sources (
    source_id                   VARCHAR NOT NULL,   -- PK: deterministic slug, e.g. 'biep.ie.lc.mathematics', 'cheiltis.htr.duchas_cbes'
    sruth_vertical              VARCHAR NOT NULL,   -- 'cianfhoghlaim' | 'cianchosaint' | 'ciancheiltis' | 'tuatha' | 'codeolas' | 'leabharlann' | 'deep_research'
    track_id                    VARCHAR NOT NULL,   -- 'track1_biep' | 'track2_htr' | 'track3_photos_stub' | 'track4_sruth' | 'codeolas'
    source_kind                 VARCHAR NOT NULL,   -- 'official_portal' | 'pdf_corpus' | 'iiif_manuscript' | 'seed_reference' | 'readonly_worktree' | 'github_repo' | 'blog_feed' | 'wikipedia_page'
    hydration_class             VARCHAR NOT NULL,   -- 'pre_hydrated_ref' (Git seed) | 'hydration_driven' (runtime DLT/Dagster/GPU)
    policy_id                   VARCHAR NOT NULL,   -- logical FK -> source_sensitivity_policy.policy_id
    jurisdiction                VARCHAR NOT NULL DEFAULT 'GLOBAL', -- 'IE'|'ENG'|'SCT'|'WLS'|'NI'|'IM'|'JE'|'GG'|'BI_CROSS'|'GLOBAL'
    language_codes_json         VARCHAR NOT NULL DEFAULT '["en"]', -- e.g. '["en","ga"]' or '["ga","gd"]'
    title_en                    VARCHAR NOT NULL,
    title_local                 VARCHAR,            -- Irish / Welsh / Scottish Gaelic / Manx title
    authority_or_publisher      VARCHAR,            -- 'NCCA' | 'SEC' | 'AQA' | 'CCEA' | 'SQA' | 'WJEC' | 'Gaois/Dúchas' | 'CSO' | 'HMGCC'
    licence                     VARCHAR,            -- 'PSI-IE' | 'OGL-v3' | 'CC-BY-NC-4.0' | 'CC-BY-SA-4.0' | 'description_only_fair_dealing'
    shippable                   BOOLEAN NOT NULL DEFAULT TRUE, -- FALSE for media_intel descriptors & restricted corpora
    dlt_source_name             VARCHAR,            -- matches notebooks/_shared/schema.py list_dlt_sources()
    dagster_asset_key           VARCHAR,
    structured_extractor        VARCHAR,            -- matches list_structured_extractors() / BIEP_STRUCTURED_EXTRACTORS
    cocoindex_app               VARCHAR,            -- matches list_cocoindex_apps()
    target_ducklake_table       VARCHAR,            -- e.g. 'lake.cianfhoghlaim.mathematics_syllabus'
    target_lance_table          VARCHAR,            -- e.g. 's3://lance/cianfhoghlaim/track1_education_chunks_768d'
    expected_refresh_cadence    VARCHAR,            -- 'static_seed' | '6h_gha' | 'daily_sensor' | 'annual_exam_cycle' | 'on_demand'
    status                      VARCHAR NOT NULL DEFAULT 'ACTIVE',
    created_at                  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at                  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 3. Multi-Plane Source Locations (official upstream URL + 20 TB Drive + Colab mount + Garage S3)
CREATE TABLE IF NOT EXISTS lake.source_registry.source_locations (
    location_id                 VARCHAR NOT NULL,   -- PK: sha256(source_id || ':' || location_role || ':' || uri)[:32]
    source_id                   VARCHAR NOT NULL,   -- logical FK -> sources.source_id
    location_role               VARCHAR NOT NULL,   -- 'upstream_origin' | 'archive_cold' | 'colab_drive_mount' | 'oci_hot_s3' | 'local_stedding' | 'readonly_leabharlann' | 'edge_r2_cache'
    uri_scheme                  VARCHAR NOT NULL,   -- 'https' | 'archive-raw' | 'archive-crypt' | 'colab-drive' | 's3' | 'local' | 'r2'
    uri                         VARCHAR NOT NULL,   -- NEVER raw private filenames inside stedding/{dlithe_vault,chosaint_vault,identity}/!
    is_authoritative            BOOLEAN NOT NULL DEFAULT FALSE,
    auth_secret_ref             VARCHAR,            -- optional 'infisical://dev-baile/...' URI ref (never plaintext secret)
    format_hint                 VARCHAR,            -- 'pdf' | 'parquet' | 'tar.zst' | 'lance' | 'duckdb' | 'json' | 'iiif_manifest'
    bytes_estimated             BIGINT,
    last_verified_at            TIMESTAMPTZ
);

-- 4. Runtime Hydration Receipts (populated by dlt / Dagster / hydrate_track*.py / Modal / Colab)
CREATE TABLE IF NOT EXISTS lake.source_registry.source_hydrations (
    hydration_id                VARCHAR NOT NULL,   -- PK: run UUID or deterministic load receipt ID
    source_id                   VARCHAR NOT NULL,   -- logical FK -> sources.source_id
    run_plane                   VARCHAR NOT NULL,   -- 'arm1-oci' | 'modal' | 'colab' | 'bunchloch_metal' | 'gha'
    dagster_run_id              VARCHAR,
    dlt_load_id                 VARCHAR,
    handoff_shard_id            VARCHAR,            -- links to PS-5 handoff_ledger.dataset_shards.shard_id
    mlflow_run_id               VARCHAR,
    ducklake_snapshot_id        BIGINT,             -- enables `AT (VERSION => ducklake_snapshot_id)` time-travel
    lance_table_version         BIGINT,
    row_count                   BIGINT NOT NULL DEFAULT 0,
    chunk_count                 BIGINT NOT NULL DEFAULT 0,
    byte_size                   BIGINT NOT NULL DEFAULT 0,
    content_sha256              VARCHAR NOT NULL,   -- aggregate manifest SHA-256
    ocr_backend                 VARCHAR,            -- 'docling-serve' | 'olmocr-2-7b-1025' | 'dots-ocr' | 'paddleocr' | 'none'
    schema_version              VARCHAR,
    embed_runtime               VARCHAR,            -- enforced 'google/embeddinggemma-2' (or NULL if non-vector)
    embed_dim                   INTEGER,            -- enforced 768 (or NULL)
    ragas_faithfulness          DOUBLE,
    rclone_check_passed         BOOLEAN NOT NULL DEFAULT FALSE, -- MUST be TRUE before reclaiming local MacBook SSD copy!
    archive_receipt_uri         VARCHAR,            -- verified 20 TB archive-raw:// or archive-crypt:// target
    status                      VARCHAR NOT NULL,   -- 'SUCCEEDED' | 'PARTIAL' | 'FAILED' | 'PENDING_HYDRATION'
    started_at                  TIMESTAMPTZ NOT NULL,
    finished_at                 TIMESTAMPTZ
);

-- DuckLake 1.0 small-table inlining & sort keys on arm1-oci (omit inlining on PS-5!)
ALTER TABLE lake.source_registry.source_sensitivity_policy SET (data_inlining_row_limit = 500);
ALTER TABLE lake.source_registry.sources                   SET (data_inlining_row_limit = 500);
ALTER TABLE lake.source_registry.sources                   SET SORTED BY (sruth_vertical, jurisdiction, source_id);
ALTER TABLE lake.source_registry.source_locations          SET (data_inlining_row_limit = 500);
ALTER TABLE lake.source_registry.source_hydrations         SET SORTED BY (source_id, finished_at);
```

### C. Affiliated Domain Schemas (`*_ref` Pre-Hydrated Seeds vs. Runtime Hydration Tables)

Every affiliated `*_ref` table carries `source_id VARCHAR NOT NULL` linking back to `lake.source_registry.sources(source_id)` and is idempotently seed-loaded from Git (`mise run registry:seed`, proposed task), whereas runtime tables are populated strictly by pipeline runs and audited via `source_hydrations`:

| Domain / `sruth` | Pre-Hydrated Reference Schema (`hydration_class = 'pre_hydrated_ref'`, Git-seeded) | Hydration-Driven Runtime Schema (`hydration_class = 'hydration_driven'`, pipeline-populated) |
| :--- | :--- | :--- |
| **1. Education (`cianfhoghlaim` / BIEP)** | **`lake.cianfhoghlaim_ref`**: `jurisdictions_and_boards`, `curriculum_subjects` (`640` 8-subnation rows + `40` LC slugs + `119` 4-stage structured flows), `stages` (`5`), `hei_institutions` (`13`), `qqi_awards` (`8`), `cross_jurisdiction_bridges` (`13+`), `leabharlann_corpora_ref` (6 read-only corpora aggregate counts **only** — zero filenames). | **`lake.cianfhoghlaim` + `s3://lance/cianfhoghlaim/*`**: `track1_education_documents`, `track1_education_chunks`, `biep_subject_extraction_runs`, `education_marking_scheme_catalog`, `gov_ie_circulars`, `track1_education_chunks_768d`. |
| **2. Politics, Policing & Civic (`cianchosaint` Zone-A)** | **`lake.cianchosaint_ref`**: `official_jurisdiction_portals` (`13`), `political_parties_master` (`14`), `statistical_unit_crosswalk` (`3`: CSO ED ↔ NISRA SDZ ↔ ONS LSOA), `electoral_atlas_units` (`49`), `hmgcc_compliance_matrix_ref` (`3` + `3` forensics rules), `psni_statutory_guardrails_ref` (`9` baseline/guardrail rows). | **`lake.cianchosaint_politics` + `track4_sruth_chunks_768d`**: `political_people_roles` (`32+`), `public_security_advisories` (`codeolas` HMGCC/Garda/PSNI/gov feeds), `electoral_contest_results` *(Zone-B `chosaint_vault/` strictly excluded)*. |
| **3. Celtic & Historical MMO (`ciancheiltis` & `tuatha`)** | **`lake.ciancheiltis_ref` & `lake.tuatha_ref`**: `celtic_languages_ref` (`8` vernaculars, `1.5x` ANAM multiplier), `manuscript_collections_ref` (`duchas_cbes`, `hidden_heritages`), `historical_polities_ref` (`17`), `modern_syllabus_realms_ref` (`5`..`8`), `media_intel_classes_ref` / `media_syllabus_alignments` (`4` seeds, `shippable = FALSE`). | **`lake.ciancheiltis` & `lake.tuatha_atlas`**: `track2_htr_samples` / `celtic_htr_line_manifest` (scaling to `50,000` lines), `celtic_htr_eval_runs` (honest DP `cer`, `wer`, `diplomatic_vs_caighdean_delta`), `historical_polity_sources` (`22`), `media_power_descriptors` (`25`, `shippable = FALSE`), `track2_htr_chunks_768d`. |
| **4. Legal & Personal Air-Gapped (`ciandlithe` & Personal)** | **`local_duckdb.ciandlithe_local`** *(proposed local-only MacBook `stedding/lakehouse/ciandlithe_local.duckdb` `0600` — **NEVER** on `arm1-oci` or `PS-5`!)*: `local_sources`, `local_locations`, `legal_matters_ref`, `statutory_rules_ref`, `chosaint_vault_manifests`, `identity_audit_receipts` (`policy_id = 'zone_b_vault_local_only'`). *(Only **blank** public court form templates from `sruth/ciandlithe/dlt_sources/court_forms_source.py` may register in Zone-A `ciandlithe_public_ref.court_form_templates`.)* | **`local_duckdb.ciandlithe_local`, `metadata_index.duckdb` & `hitl_reviews.duckdb`**: `local_hydrations`, `vault_ocr_extractions` (Tier-3 Gemma 4 `:8888` only), `ipad_exam_approvals` (`lc_exam_ipad`), `photos_metadata` (`23,531` stubs, `cloud_egress_allowed = FALSE`). **Zero rows exist on `arm1-oci` or `PS-5`.** |

---

## 3. Four-Way Cross-Plane Bridge (`arm1-oci` DuckLake ↔ PlanetScale `PS-5` ↔ Web ↔ Agentic Dev)

```mermaid
flowchart LR
    GIT["Git Seeds (lc_subjects.json, registry_loader.py, codeolas/*.yaml, *_ref SQL)"] -->|"mise run registry:seed"| OCI["arm1-oci DuckLake (lake.source_registry.* + lake.*_ref.*)"]
    RUNS["dlt / Dagster / Modal / Colab / hydrate_track*.py"] -->|"Append receipt + sha256 + snapshot_id"| OCI
    OCI -->|"Zone-A filter (allow_planetscale_sync=TRUE, latest hydration, <5 MB)"| PS5["PlanetScale PS-5 (:6543 source_registry_public.* <-> handoff_ledger)"]
    PS5 <-->|"TLS :6543 lookup"| WORKERS["Colab (_colab_bootstrap.py) + Modal + GitHub Actions"]
    OCI -->|"Internal read"| HONO["hono-api-staging (/api/v1/registry/*)"]
    PS5 -->|"allow_public_edge_export=TRUE AND shippable=TRUE"| EDGE["demo.cianfhoghlaim.ie (showcase.v1.json + PUBLIC_CATALOG_D1)"]
    OCI & PS5 -->|"MCP + ADK FunctionTools"| AGENTS["Google ADK / Paseo / Marimo (notebooks/_shared/schema.py)"]
    MAC["MacBook ciandlithe_local.duckdb (0600 Air-Gapped)"] -.->|"HARD AIR-GAP (ZeroEgressViolationError)"| AGENTS_LOCAL["Local Gemma 4 (:8888) ONLY"]
```

1. **`arm1-oci` DuckLake ↔ PlanetScale `PS-5` (`source_registry_public`, `< 5 MB` inside `10 GB` / `512 MB` `PS-5`):**
   - Post-hydration sync replicates **only Zone-A rows** (`WHERE p.allow_planetscale_sync = TRUE`, enforced in PostgreSQL 17 by `CHECK (policy_id IN ('zone_a_public', 'zone_a_public_non_shippable'))`) plus **only the latest `source_hydrations` receipt per `source_id`** (`QUALIFY row_number() OVER (PARTITION BY source_id ORDER BY finished_at DESC) = 1`) into `PS-5` schema `source_registry_public`.
   - Adds `source_id TEXT REFERENCES source_registry_public.sources(source_id)` to `handoff_ledger.dataset_shards` (`bonneagar/sql/planetscale_handoff_ledger.sql`), allowing **Modal**, **Colab**, and **GitHub Actions** workers to resolve `archive-raw://` / `/content/drive/...` locators and write completion receipts over PgBouncer `:6543` without exposing `arm1-oci`'s private Postgres.
2. **Web Bridge (`hono-api-staging` + `demo.cianfhoghlaim.ie` Sanitized Edge):**
   - **`hono-api-staging` (`web/hono-api/`):** Read-only `/api/v1/registry/sources` & `/api/v1/registry/provenance` endpoints joining `sources` + `*_ref` + latest `source_hydrations` (live row counts, `ducklake_snapshot_id`, `embed_runtime = 'google/embeddinggemma-2'`, and `ragas_faithfulness`).
   - **`demo.cianfhoghlaim.ie` (`scripts/generate-edge-showcase-snapshot.ts` + `web/apps/cianfhoghlaim-nua/worker/edge-worker.ts`):** Filters strictly `WHERE p.allow_public_edge_export = TRUE AND s.shippable = TRUE` (excluding all Zone-B rows **and** `shippable = FALSE` `media_intel` descriptors), strips internal `s3://`/`local://` paths (retaining public `https://` authority URLs + SHA-256 digests), and emits `showcase.v1.json` / `PUBLIC_CATALOG_D1`.
3. **Agentic Dev & Notebook Bridge (`Google ADK` + `codeolas` MCP + `notebooks/colab/_colab_bootstrap.py`):**
   - **`notebooks/_shared/schema.py`:** `list_registered_sources(conn, sruth=None)` exposes live `source_registry` + `*_ref` metadata to `notebooks/00_control_panel.py` and `notebooks/colab/00..05_*.ipynb`.
   - **`notebooks/colab/_colab_bootstrap.py`:** `resolve_source_path(source_id)` *(proposed helper)* resolves `location_role = 'colab_drive_mount'` in Colab vs. `'local_stedding'` on MacBook, passing every URI through `assert_colab_zone_a_only()`.
   - **Google ADK & `packages/codeolas/src/cianfhoghlaim/codeolas/mcp_server.py`:** Read-only tools `registry_get_source(source_id)` and `registry_can_reclaim_local_disk(source_id)` (returns `True` **only** when `source_hydrations.rclone_check_passed = TRUE` and `content_sha256` is non-empty). Any `ciandlithe_local` query executes strictly on MacBook routed to `127.0.0.1:8888` via `enforce_zero_egress_llm_route()` (`agents/adk/tools/infra_and_document_tools.py`).

---

## 4. Per-`Sruth` Pre-Hydrated vs. Hydrated Today vs. Pending Hydration Inventory

### A. `cianfhoghlaim` — British Isles Education (8 Subnations) & Read-Only `leabharlann/` Contract

- **40 Leaving Certificate / Senior Cycle Subject Slugs** (`dlt_sources/british_isles/republic_of_ireland/education/subjects/lc_subjects.json`):
  `mathematics`, `applied_mathematics`, `english`, `gaeilge`, `french`, `german`, `spanish`, `italian`, `japanese`, `russian`, `arabic`, `mandarin`, `latin`, `greek`, `classical_studies`, `history`, `geography`, `physics`, `chemistry`, `biology`, `agricultural_science`, `business`, `accounting`, `economics`, `home_economics`, `art`, `music`, `design_communication_graphics`, `engineering`, `technology`, `construction_studies`, `physical_education`, `computer_science`, `philosophy`, `politics_and_society`, `religious_education`, `link_modules_lcvp`, `transition_year`, `lca_mathematical_applications`, `lca_gaeilge_cumarsaideach`.
- **Additional Git Taxonomies:** `stages.json` (**5** bilingual EN/GA stages) & `hei.json` (**13** Irish HEIs + **8** QQI awards) in `dlt_sources/british_isles/republic_of_ireland/education/subjects/`; **119** 4-stage Pydantic v2/DLT extraction flows (`15 LC + 8 JC + 9 GCSE + 15 A-Level` priority subjects × `4` exam boards `aqa`/`ocr`/`edexcel`/`ccea` in `dlt_sources/british_isles/_cross/biep_4_stage_registry.py:42-77`); **640** 8-subnation `SubjectRegistryRow` definitions (`ie`, `eng`, `ni`, `sct`, `wls`, `im`, `je`, `gg` in `dlt_sources/british_isles/_cross/registry_loader.py:1-757`); and **6** Crown Dependency fixtures (`scripts/hydrate_track1_education.py:63-160`).

| Lifecycle Status | Repo Source / Upstream Portals | Target Registry & Runtime Tables | Live Measured Counts |
| :--- | :--- | :--- | :--- |
| **[Pre-Hydrated Today]** | `lc_subjects.json`, `stages.json`, `hei.json`, `registry_loader.py`, `biep_4_stage_registry.py`, `curriculum_registry.py`, `hydrate_track1_education.py` | `lake.source_registry.{sources,source_locations}` + `lake.cianfhoghlaim_ref.{subjects,stages,exam_boards,hei_institutions,qqi_awards,structured_stage_flows}` | **`640`** 8-subnation subject rows, **`40`** LC slugs, **`5`** stages, **`13`** HEIs, **`8`** QQI awards, **`119`** 4-stage structured flows, **`6`** Crown Dep fixtures |
| **[Hydrated Today]** | `scripts/hydrate_track1_education.py` from `stedding/downloads/british_isles/` (`14 GB`) | **`arm1-oci` DuckLake:** `education.subjects`, `cianfhoghlaim.{track1_education_documents,track1_education_chunks,ie_curriculum_cohorts,ni_curriculum_cohorts,extracted_documents,education_marking_scheme_catalog,ie_documents,ni_documents}` + `s3://lance/cianfhoghlaim/track1_education_chunks_768d`<br>**Local `stedding/lakehouse/`:** `british_isles_corpus_manifest.duckdb`, `education_annotated.duckdb`, `case_studies.duckdb` (`ni_education.*`), `tuatha_workbench.duckdb` | **`arm1-oci`:** `education.subjects=640`, `track1_education_documents=52`, `track1_education_chunks=192`, `ie_curriculum_cohorts=12`, `ni_curriculum_cohorts=12`, `extracted_documents=12`, `education_marking_scheme_catalog=11`, `ie_documents=3`, `ni_documents=3`, Lance `10.4 MB` / `18` objects.<br>**Local DuckDB:** `british_isles_pdfs=5,194` (`ie=5,006`, `en=125`, `ni=56`, `wl=4`, `sc=3`), `education_blank_exam_catalog=35`, `ni_education=10`, `official_syllabus_documents=143`, `official_pdf_pages=4,193` |
| **[Pending Hydration]** | `curriculumonline.ie` (`en` + `/ga-ie`), `examinations.ie`, `ncca.ie`, `gov.ie`, `oide.ie`, `edcolearning.ie`, `gov.uk`/`ncce`/`ofsted`, `aqa.org.uk`, `ocr.org.uk`, `qualifications.pearson.com`, `ccea.org.uk`, `education-ni.gov.uk`, `etini.gov.uk`, `education.gov.scot`, `sqa.org.uk`, `hwb.gov.wales`, `wjec.co.uk`, `estyn.gov.wales`, `desc.gov.im`, `gov.je`, `gov.gg` → cold PDFs at `archive-raw:cianfhoghlaim_raw/public/education/british_isles/` | `lake.cianfhoghlaim.{track1_education_documents,track1_education_chunks,biep_subject_extraction_runs,gov_ie_circulars}` + `s3://lance/cianfhoghlaim/*_768d` | Modal `L4`/`L40S` (`$47.50`) OCR (`docling` + `olmOCR-2-7b`/`dots-ocr`) & `768-d` `google/embeddinggemma-2` backfill across remaining **`5,142`** downloaded PDFs + fresh crawls for `wls` (`4` PDFs), `sct` (`3` PDFs), and Crown Deps (`im`/`je`/`gg` = `0` raw PDFs today) |

- **Read-Only `leabharlann/` Metadata Contract** (`packages/dlt-common/src/cianfhoghlaim/dlt_common/leabharlann_policy.py:1-196` & `packages/codeolas/catalog/leabharlann.yaml` — **2,411 total files**, `assert_outside_leabharlann()` write-protected, aggregate counts only, zero filenames exposed):
  - `ollscoil_na_gaillimhe`: **`1,878`** files (`.pdf=876`, `.docx=339`, `.png=253`, `.pptx=55`, `.ipynb=52`) — `local_reference`, `private=True`, `allow_cloud_llm=False`, `shippable=False`.
  - `gemini_deep_research`: **`251`** files (`.pdf=249`, `.md=2`) — `{technology, culture}` = `public_context` (`allow_cloud_llm=True`); `politics` = `osint_vertical` (`allow_cloud_llm=False`, `sruth/cianchosaint`); `{law, medical}` = **`airgapped_vault`** (`allow_cloud_llm=False`, `allow_public_brief=False`, `sruth/ciandlithe`).
  - `zotero`: **`167`** files (`.pdf=164`, `.tsv=1`, `.txt=1`, `.doc=1`) — `local_reference` (`allow_cloud_llm=False`).
  - `gaeilge`: **`78`** files (`.pdf=40`, `.png=37`, `.md=1`) — `local_reference` (`sruth/ciancheiltis`).
  - `aigne`: **`21`** `.pdf` files — clinical matches routed to **`airgapped_vault`** (`sruth/ciandlithe`); pedagogical files `local_reference`.
  - `mata`: **`16`** `.pdf` files — copyrighted textbooks, `local_reference` (`shippable=False`, `allow_cloud_llm=False`).
  - *Hydrated local index today:* `stedding/lakehouse/leabharlann_index.duckdb` → `leabharlann.documents` (**`245` rows**).

### B. `cianchosaint` — Politics, Policing, Road Safety & Hardware Forensics (Zone-A Public)

| Lifecycle Status | Repo Source / Upstream Portals | Target Registry & Runtime Tables | Live Measured Counts |
| :--- | :--- | :--- | :--- |
| **[Pre-Hydrated Today]** | `sruth/cianchosaint/dlt_sources/cianchosaint/politicians/{_registry.py,british_isles_party_hydrator.py}`, `sruth/cianchosaint/dlt_sources/hardware_forensics/hmgcc_counterfeit_phone_ontology.py`, `sruth/cianchosaint/dlt_sources/road_safety/{psni_all_island_road_harm.py,multi_jurisdiction_road_ontology.py,statutory_investigation_chain.py,catalog.py}`, `sruth/cianchosaint/dlt_sources/law_enforcement/*`, `packages/codeolas/catalog/{government_politics.yaml,policing_security.yaml}` | `lake.cianchosaint_ref.{political_parties_master,official_jurisdiction_portals,statistical_unit_crosswalk,hmgcc_compliance_matrix_ref,road_forensics_statutory_rules_ref,psni_statutory_guardrails_ref}` | **`14`** parties, **`13`** official portals, **`3`** CSO ED / NISRA SDZ / ONS LSOA crosswalks, **`6`** HMGCC/forensics statutory rules, **`9`** PSNI road-harm baseline/guardrail rows, **`7`** `codeolas` official feeds |
| **[Hydrated Today]** | `scripts/hydrate_track4_sruth.py` from `british_isles_politics.duckdb`, `cianfhoghlaim_research.duckdb`, `case_studies.duckdb` | **`arm1-oci` DuckLake:** `cianchosaint_politics.*`, `deep_research.*`, `google_ai_docs.google_ai_ecosystem_docs` + `s3://lance/cianfhoghlaim/track4_sruth_chunks_768d`<br>**Local-only DuckDB today:** `political_social_media_timeline`, `case_studies.duckdb` (`hmgcc_forensics.*`, `psni_road_harm.*`, `leabharlann_politics.*`) | **`arm1-oci` (100% parity):** `electoral_atlas_units=49`, `political_people_roles=32`, `political_parties_master=14`, `official_jurisdiction_portals=13`, `statistical_unit_crosswalk=3`; `deep_research` = `13` docs / `112` sections / `634` citations / `48` work_items / `525` edges; `google_ai_ecosystem_docs=12`.<br>**Local-only today:** `political_social_media_timeline=45`, `hmgcc_ch2026_001_compliance_matrix=3`, `road_forensics_statutory_rules=3`, `road_harm_lifecycle_phases=4`, `road_harm_collision_baselines=3`, `statutory_ni_guardrails=2`, `leabharlann_political_inventory=100`, `transnational_thematic_axes=5` |
| **[Pending Hydration]** | Public GCHQ/HMGCC OSS repos (`stedding/hmgcc/` `227 MB` → `archive-raw:cianfhoghlaim_raw/public/hmgcc/`), `oireachtas.ie`, `parliament.uk`, `niassembly.gov.uk`, `senedd.wales`, `parliament.scot`, `tynwald.org.im`, `statesassembly.gov.je`, `gov.gg`, `psni.police.uk`, `garda.ie`, `rsa.ie` | `lake.cianchosaint_politics.{electoral_contests,parliamentary_questions,policing_bulletins}` + promote `15` public HMGCC/PSNI rows to `lake.cianchosaint_ref.*` *(Zone-B `chosaint_vault/` strictly excluded!)* | Promote **`15`** public HMGCC/PSNI rows from `case_studies.duckdb` to `arm1-oci` DuckLake + run 6h `codeolas` feed hydration on `arm1-oci` |

### C. `ciancheiltis` & `tuatha` — Celtic HTR, Folklore, Historical Polities & `shippable = false` `media_intel`

| Lifecycle Status | Repo Source / Upstream Portals | Target Registry & Runtime Tables | Live Measured Counts |
| :--- | :--- | :--- | :--- |
| **[Pre-Hydrated Today]** | `packages/codeolas/catalog/{tuatha_history.yaml,celtic_research.yaml,lineage.yaml}`, `agents/adk/tools/media_library.py` (`MEDIA_LIBRARY`), `dlt_sources/tuatha_media_intel/curriculum_media_bridge.py`, `dlt_sources/cultural_heritage/{duchas.py,duchas_images_htr.py,hidden_heritages.py,gaois.py,celtic_mythology.py}`, `dlt_sources/lexicographic/*` | `lake.ciancheiltis_ref.{folklore_collections,celtic_languages,caighdean_rules}` + `lake.tuatha_ref.{historical_polities,historical_polity_sources,modern_syllabus_realms,media_syllabus_alignments}` (`zone_a_public_non_shippable` / `shippable = FALSE` for `media_intel`) | **`45`** CC-BY-SA-4.0 / Gaois / RIA / DIAS locators in `tuatha_history.yaml` + **`2`** in `celtic_research.yaml`; **`4`** `tuatha_media_syllabus_alignments` seeds (`1.5x` vernacular multiplier, `shippable=False`); `MEDIA_LIBRARY` descriptors (Hades, Avatar, X-Men Hickman, Wheel of Time + retro tier) |
| **[Hydrated Today]** | `scripts/hydrate_track2_htr.py` & `scripts/hydrate_track4_sruth.py` | **`arm1-oci` DuckLake:** `tuatha_atlas.{historical_polities,historical_polity_sources,modern_syllabus_realms}`, `cianfhoghlaim.{track2_htr_samples,track2_htr_chunks,track2_gaeilge_documents}` + `s3://lance/ciancheiltis/track2_htr_chunks_768d`<br>**Local `stedding/`:** `datasets/celtic_htr_v1/`, `tuatha_workbench.duckdb`, `media_comics.duckdb`, `hitl_reviews.duckdb` | **`arm1-oci`:** `historical_polities=17`, `historical_polity_sources=22`, `modern_syllabus_realms=5`, `track2_htr_samples=17`, `track2_htr_chunks=23`, `track2_gaeilge_documents=1` *(note: `ducklake_tuath` & `ducklake_meaisinfhoghlaim` PG DBs currently have `0` tables)*.<br>**Local:** `celtic_htr_v1` pilot (`224 KB`), `heritage_htr_approvals=17`, `anam_particles_v1=7`, `media_power_descriptors=25` (`shippable=false`), `gdrive_comics_catalog=51`, `gdrive_reading_orders=7` |
| **[Pending Hydration]** | **Gaois Dúchas API v0.6** (`https://docs.gaois.ie/en/data/duchas/v0.6/api` — **never** scrape live `duchas.ie` web HTML due to `/en/altcha` proof-of-work gate!), **Hidden Heritages** (`https://www.hiddenheritages.ai/en/s`), **RIA Corpas** (`corpas.ria.ie`), **DIAS ISOS** (`isos.dias.ie`), `stedding/{cheiltis_context,teanga}` (`1.23 GB` → `archive-raw:`), raw `stedding/{comics,comic_captures}` (`7.7 GB` → **`archive-crypt:media_study/`** per `packages/codeolas/catalog/tuatha_media.yaml`) | `lake.ciancheiltis.{track2_htr_samples,track2_htr_chunks,track2_htr_eval_runs}` (`cer_status='pending_vlm_run'` until GPU eval) + `lake.tuatha.media_power_descriptors` (`shippable=FALSE` blocked from public edge JSON) | Scale `celtic_htr_v1` (`PUBLIC_ORIGINS = {'duchas_cbes', 'hidden_heritages'}`) to **`50,000` lines** on `archive-raw:public/datasets/celtic_htr_v1/` and run Colab `L4`/`A100` + Modal `H100`/`L40S` (`$115.80`) Vision QLoRA & honest DP CER/WER benchmarks |

### D. `ciandlithe` & Personal Surfaces — Strict Zone-B Air-Gap Boundary

| Surface & Repo Path | Sensitivity Policy | Allowed Local MacBook DuckDB Tables (`0600` ONLY) | Hard Air-Gap & Forbidden Planes |
| :--- | :--- | :--- | :--- |
| **Blank Public Court Form Templates** (`sruth/ciandlithe/dlt_sources/court_forms_source.py`: `IRISH_COURT_FORMS` from `courts.ie/content/domestic-violence`, `electronicirishstatutebook.ie`, `legislation.gov.uk`) | `zone_a_public` *(blank un-filled templates ONLY)* | `ciandlithe_public_ref.court_form_templates` (**`3`** Domestic Violence Act 2018 blank specs pre-hydrated today) | Once filled/signed via DocuSeal (`stedding/dlithe_vault/submitted/`), transitions immediately to **`zone_b_vault_local_only`**. |
| **Civil Suit / Legal / Medical Vault** (`stedding/dlithe_vault/` **`5.2 GB`**, `leabharlann/gemini_deep_research/{law,medical}`, clinical `aigne/`) | **`zone_b_vault_local_only`** | `local_duckdb.ciandlithe_local.{local_sources,local_locations,legal_matters_ref,local_hydrations,vault_ocr_extractions}` in local MacBook `ciandlithe_local.duckdb` *(proposed `0600` local DB, Gemma 4 `:8888` only)* | **ZERO rows** (not even redacted hashes/filenames) in `arm1-oci` DuckLake, PlanetScale `PS-5`, Colab, Modal, `archive-raw:`, `hono-api-staging`, or `demo.cianfhoghlaim.ie`. Off-Mac backup: **`archive-crypt:` ONLY**. |
| **Policing / Defence Private Vault & Identity** (`stedding/chosaint_vault/` **`398 MB`**, `stedding/identity/` **`338 MB`**) | **`zone_b_vault_local_only`** | `local_duckdb.ciandlithe_local.{chosaint_vault_manifests,identity_audit_receipts}` on MacBook M4 Max only | Hard-blocked everywhere outside MacBook (`ZERO_EGRESS_VAULT_MARKERS`). |
| **Track 3 Personal Apple Photos** (`~/Pictures/Photos Library.photoslibrary` + `scripts/hydrate_track3_photos_index.py` → `stedding/photos_export/metadata_index.duckdb` **`2.3 MB`**) | **`zone_b_personal_crypt`** / **`zone_b_vault_local_only`** | **[Hydrated Locally Today]:** `metadata_index.duckdb` → `main.photos_metadata` (**`23,531` rows**: **`4`** local on disk, **`23,527`** iCloud stubs, opaque `ph_<16hex>` IDs, `include_gps=false`, `images_copied=false`, `cloud_egress_allowed=false`) + `hitl_reviews.duckdb` → `hitl_review.photo_routing_decisions` (**`2` rows**) | Raw media (`~/Pictures` `42 GB`, `~/Documents/iphone` `41 GB`) and `metadata_index.duckdb` **NEVER** enter `arm1-oci`, `PS-5`, Colab, Modal, or web; raw archives go exclusively to **`archive-crypt:`**. |
| **Personal `lc_exam_ipad` Handwriting** (`stedding/lakehouse/education_annotated.duckdb`, `stedding/lakehouse/hitl_reviews.duckdb`) | **`zone_b_personal_crypt`** | `education_blank_exam_catalog` (**`35`** rows today) + `hitl_review.ipad_exam_approvals` (**`0`** rows today) + Stage-2 local Metal LoRA (`meaisinfhoghlaim/training/modal_finetune/finetune_unsloth_local.py`) | Blocked in Colab & Modal by `ZERO_EGRESS_VAULT_MARKERS` (`"lc_exam_ipad"`) and `_colab_bootstrap.assert_colab_zone_a_only()`. |

---

## 5. Prioritized MacBook M4 Max → 20 TB Google Drive Offload Manifest & 6-Plane Integration

### A. Mandatory 4-Gate Pre-Delete Safety Protocol (Zero Blind Moves)

Before **any** local `rm -rf` is run on a Tier 1 or Tier 2 directory:
1. **Copy (never blind `rclone move`):**
   ```bash
   rclone copy --checksum --fast-list --skip-links <local_src> <target_uri>
   ```
2. **Cryptographic Parity Check:**
   - **Tier 1 (`archive-raw:`):** `rclone check --one-way <local_src> archive-raw:<subpath> --checkers 16 --fast-list` (`0 differences`).
   - **Tier 2 (`archive-crypt:`):** `rclone cryptcheck <local_src> archive-crypt:<subpath> --checkers 16` (verifies local plaintext against remote AES/XSalsa20 ciphertext nonce-for-nonce without downloading).
3. **Registry Receipt:** Record verified `archive_receipt_uri`, `content_sha256`, `byte_size`, `row_count`, and `rclone_check_passed = TRUE` in `lake.source_registry.source_hydrations` (and `handoff_ledger.artifact_manifests` on `PS-5` for Zone-A public shards — **never** private filenames).
4. **Canary Spot-Restore (for `>5 GB` trees):** Pull 1 sample blob back to `/tmp` and assert `shasum -a 256` match before unlinking local blocks.

### B. Tier 1 — Offload Now to `archive-raw:` (Zone-A Public Corpora & Reference Snapshots: `40.4 GB`)

| Local Path | Live Size | Target 20 TB Google Drive URI (`archive-raw:`) | Pre-Delete Verification & Local Stub Policy |
| :--- | ---: | :--- | :--- |
| `cianfhoghlaim/docs/BitCraftPublic` | **`15.0 GB`** | `archive-raw:cianfhoghlaim_raw/public/reference/BitCraftPublic/` | `rclone check --one-way` + SHA-256 receipt in `source_registry`; removes 15 GB from repo/IDE indexers. |
| `stedding/downloads/british_isles` | **`14.0 GB`** | `archive-raw:cianfhoghlaim_raw/public/education/british_isles/` | Already mirrored on `arm1-oci:/srv/stedding/downloads` (`14 GB`); verify `rclone check` + `source_hydrations` receipt; keep `stedding/ingest_queue/` (`31 MB`) hot. |
| `stedding/repos` | **`3.5 GB`** | `archive-raw:cianfhoghlaim_raw/public/reference/oss_repos/` | Shallow OSS clones (`cal.diy` 1.3G, `n8n` 783M, `console` 683M, `vikunja` 108M, `garage-*` 23M); `rclone check` + tracked in `codeolas`. |
| `stedding/education` | **`2.1 GB`** | `archive-raw:cianfhoghlaim_raw/public/education/stedding_education/` | Offload raw subtrees (`web` 758M, `data_engineering` 470M, `machine_learning` 421M, `marimo` 172M, `ie` 34M); **keep** `curriculum_unified.duckdb` (`1.0 MB`) hot. |
| `stedding/gsoc` | **`1.3 GB`** | `archive-raw:cianfhoghlaim_raw/public/reference/gsoc/` | `rclone check --one-way` + `source_registry` receipt. |
| `stedding/dev` | **`1.3 GB`** | `archive-raw:cianfhoghlaim_raw/public/reference/stedding_dev/` | `flows` (887M), `taighde_1` (391M), `havona` (53M); `rclone check --one-way` + receipt. |
| `stedding/reference_examples` | **`0.92 GB`** | `archive-raw:cianfhoghlaim_raw/public/reference/reference_examples/` | Mirrored on `arm1-oci` (`934 MB`); `rclone check --one-way` + receipt. |
| `stedding/cheiltis_context` | **`0.80 GB`** | `archive-raw:cianfhoghlaim_raw/public/celtic/cheiltis_context/` | `gaeilge` corpus (`799 MB`, mirrored on `arm1-oci` `804 MB`); `rclone check` + receipt. |
| `stedding/teanga` | **`0.43 GB`** | `archive-raw:cianfhoghlaim_raw/public/celtic/teanga/` | `426 MB` (mirrored on `arm1-oci` `433 MB`); `rclone check` + receipt. |
| `stedding/{web,gemini_hackathon_data,hmgcc,stagehand,saontacht_oideachais}` | **`1.02 GB`** | `archive-raw:cianfhoghlaim_raw/public/{web,gemini_hackathon_data,hmgcc,stagehand,saontacht_oideachais}/` | `297M + 241M + 227M` (public UK GCHQ/HMGCC OSS: `stroom`, `Gaffer`, `CyberChef`, `Bailo`) `+ 141M + 116M`; `rclone check` + receipt. |
| `stedding/datasets/celtic_htr_v1` *(scaled shards)* | **`0.22 MB` now** *(→ `15–40 GB` @ 50k lines)* | `archive-raw:cianfhoghlaim_raw/public/datasets/celtic_htr_v1/` | Keep `manifest.json` & `croissant.json` hot; stream `PUBLIC_ORIGINS` (`duchas_cbes`, `hidden_heritages`) `.tar.zst`/Parquet shards directly to `archive-raw:`. |

### C. Tier 2 — Offload Now to `archive-crypt:` (Encrypted Personal, Media & Backups: `~148.6 GB`)

| Local Path | Live Size | Target Encrypted 20 TB Drive URI (`archive-crypt:`) | Pre-Delete Verification & Local Retention Rule |
| :--- | ---: | :--- | :--- |
| `~/Pictures` (`Photo Booth` `31 GB` + `Photos Library` `11 GB`) | **`42.0 GB`** | `archive-crypt:personal_media/pictures/` | Confirm `scripts/hydrate_track3_photos_index.py` (`2.3 MB` hot DuckDB) is current; `rclone cryptcheck` on Photo Booth (`31 GB`) + enable iCloud "Optimize Mac Storage" (`~38–40 GB` freed). |
| `~/Documents/iphone` | **`41.0 GB`** | `archive-crypt:personal_media/iphone_backup/` | Mandatory `rclone cryptcheck` + canary SHA-256 restore check + local DuckDB receipt before removing local `41 GB` dump. |
| `~/Downloads` | **`25.0 GB`** | `archive-crypt:personal_archives/downloads_2026/` | `rclone cryptcheck` on personal media/Takeout zips (`~20 GB`); public training subsets (`~5 GB`) may optionally split to `archive-raw:`. |
| `~/dev/OneDrive_Cache_Backup` | **`24.0 GB`** | `archive-crypt:cloud_migrations/onedrive_cache_backup/` | `rclone cryptcheck` + canary restore check before removing legacy OneDrive cache copy. |
| `stedding/comics` (`6.3 GB`) + `comic_captures` (`1.4 GB`) | **`7.7 GB`** | `archive-crypt:media_study/{comics,comic_captures}/` | `rclone cryptcheck` + `media_comics.duckdb` (`1.8 MB`) receipt; mount read-only on demand when running `mise run media:comics:up`. |
| `~/Desktop` *(cold captures/archives)* | **`5.0 GB`** *(of `7.0 GB`)* | `archive-crypt:personal_archives/desktop_2026/` | `rclone cryptcheck` on cold archives (`~5 GB`), keeping `~2 GB` active working files. |
| `stedding/backups` *(retired bundles >7d)* | **`3.9 GB`** *(of `4.1 GB`)* | `archive-crypt:ops_backups/stedding_backups/` | Offload `opencode-retired` (`3.1 GB`), `sister-git-bundles` (`299 MB`), `web-apps-pre-v6` (`253 MB`), `kings_college_galway` (`169 MB`); **keep** rolling 7-day `backups/oci/` (`174 MB`) hot. |
| `stedding/stedding` (`1.6 GB`) + personal `stedding/` exports (`~0.37 GB`) | **`2.0 GB`** | `archive-crypt:personal_archives/stedding_personal_staging/` | Strictly `archive-crypt:` (`filename_encryption = standard`, `directory_name_encryption = true`), verified via `rclone cryptcheck`. |

### D. Tier 3 — Rebuildable Local Caches & Docker Bloat (`~20–35 GB`, Zero Cloud Upload)

| Local Cache / Artifact | Live Size | Safe Reclamation Command | Safety Guarantee |
| :--- | ---: | :--- | :--- |
| `cianfhoghlaim/sruth/tuatha/target` | **`5.4 GB`** | `(cd sruth/tuatha && cargo clean)` | 100% rebuildable Rust/`wgpu`/SpacetimeDB intermediates. |
| MacBook Docker Build Cache + Exited Duplicate Images | **`8.1–22.0 GB`** | `docker builder prune -af` (`5.52 GB`) + `docker rm` 23 exited `lakehouse-*`/`komga`/`codex`/`mylar3` containers + `docker image prune -af` (`2.41 GB` immediate → `~15+ GB` once exited container refs removed; **NEVER pass `-v`!**) | Canonical `lakehouse-*` & `infisical-*` run 24/7 on `arm1-oci`; all local Docker named volumes (`947 MB`) remain untouched. |
| `~/.cache/huggingface` *(inactive checkpoints)* | **`~3.5 GB`** *(of `6.3 GB`)* | `huggingface-cli delete-cache` (selective) | Keep active `google/embeddinggemma-2` (`~1.5 GB`) hot; evict superseded model snapshots. |
| `cianfhoghlaim/.mypy_cache` | **`0.98 GB`** | `rm -rf cianfhoghlaim/.mypy_cache` | Regenerated incrementally in seconds. |

### E. Keep Hot on MacBook M4 Max (`~41.5 GB` Intentional Hot Working Set)
- **Immutable Research Worktree:** `~/dev/leabharlann` (**`3.4 GB`** — read-only; **never** mutate or delete).
- **Zone-B Air-Gapped Vaults:** `stedding/dlithe_vault` (**`5.2 GB`**), `stedding/chosaint_vault` (**`398 MB`**), `stedding/identity` (**`338 MB`**) — **`5.94 GB` total** kept hot on FileVault NVMe for native Metal Gemma 4 (`127.0.0.1:8888`) inference (optional encrypted off-site mirror to `archive-crypt:` only with explicit `--allow-crypt-vault`, never unlinked locally).
- **Hot Analytical & Metadata Catalogs:** `stedding/lakehouse/*.duckdb` (**`73 MB`** across 13 DuckDBs), `stedding/photos_export/metadata_index.duckdb` (**`2.3 MB`**), `stedding/ingest_queue/` (**`31 MB`**), `stedding/codeolas/` (**`19 MB`**), `stedding/public_oci_export/` (**`2.8 MB`**).
- **Active Local ML & Monorepo Toolchains:** `~/.unsloth` + GGUF weights (**`3.5 GB`**), active HF embedder (`~2.8 GB`), `cianfhoghlaim/.git` (**`8.3 GB`**), `cianfhoghlaim/.cocoindex_code` (**`7.1 GB`** live `ccc` index), `.venv` (**`3.1 GB`**), `node_modules` (**`4.6 GB`**).

### F. End-to-End 3-Way Pipeline Integration Matrix (Data Eng ↔ DevOps ↔ Web & Agentic)

| Offloaded Pipeline Dataset & 20 TB URI | 1. Data Engineering Hook (`dlt` / Dagster / Colab / Modal / DuckLake) | 2. DevOps & Infra Hook (`rclone` / `mise` / Komodo / `arm1-oci`) | 3. Web & Agentic Hook (`hono-api`, `demo.cianfhoghlaim.ie`, Google ADK) |
| :--- | :--- | :--- | :--- |
| **`british_isles` (`14.0 GB`)**<br>`archive-raw:.../public/education/british_isles/` | `scripts/hydrate_track1_education.py` + `dlt_sources/british_isles/*` stream Stage B Parquet shards to **Colab** (`/content/drive/MyDrive/cianfhoghlaim_raw/public/...`) & **Modal `L4`** (`meaisinfhoghlaim/training/modal_finetune/embed_batch.py`) → promote 768-d vectors + tables to `arm1-oci` `s3://ducklake/` & `s3://lance/`, updating `lake.source_registry.source_hydrations`. | `arm1-oci` Dagster + ChangeDetection ingests new PDFs straight to `archive-raw:` (`0 B` MacBook SSD); `rclone check` gated by `mise run archive:verify`; `arm1-oci` `/srv/stedding/downloads` (`14 GB`) also prunable once `archive-raw:` receipt is committed. | `web/hono-api/src/routes/british-isles-education.ts` & `web/hono-api/src/routes/biep-v3/` serve live DuckLake tables on `hono-api-staging`; `scripts/generate-edge-showcase-snapshot.ts` emits `showcase.v1.json` on `demo.cianfhoghlaim.ie`; ADK curriculum agents query Lance Namespace (`:8182`). |
| **`stedding/education` (`2.1 GB`)**<br>`archive-raw:.../public/education/stedding_education/` | Keep `curriculum_unified.duckdb` (`1.0 MB`) + `education_annotated.duckdb` (`0.8 MB`) hot; register cold HTML/PDF scrape packs as `source_locations` (`archive-raw://`) hydrated on demand in `notebooks/colab/02_dlt_structured_and_ducklake_federated_sql.ipynb` (`USE_LOCAL_SCRAPES=true`). | Synced via `mise run archive:sync -- stedding/education public`; tracked under `bonneagar/komodo/resource-syncs/storage-infrastructure.toml`. | Powers BIEP v2/v3 explorers (`web/hono-api/src/routes/biep-v2/`, `web/hono-api/src/routes/biep-v3/`) and `agents/adk/subjects/lc/planner.py` study-plan generation. |
| **`celtic_htr_v1` (`224 KB` → `15–40 GB` @ 50k lines)**<br>Public: `archive-raw:.../datasets/celtic_htr_v1/`<br>Private `lc_exam_ipad`: `archive-crypt:...` | `scripts/hydrate_track2_htr.py` & `meaisinfhoghlaim/datasets/celtic_exam_htr_dataset.py` write public `duchas_cbes` + `hidden_heritages` Unsloth/PyLaia/Croissant shards to `archive-raw:` (leased via **PlanetScale `PS-5`** to **Colab** `04_unsloth_gemma4_vision_and_celtic_htr_colab.ipynb` & **Modal `L40S`/`H100`** `finetune_irish.py`); Stage-2 `lc_exam_ipad` stays 100% local Metal (`hitl_reviews.duckdb` `1.8 MB` hot). | Modal secret `cianfhoghlaim-modal-burst` & Colab `userdata` exclude `archive-crypt` keys; Stage-2 runs natively on macOS via `bonneagar/scripts/start-local-metal-vlm.sh` (`:8888`). | `web/hono-api/src/routes/hitl/` & `web/hono-api/src/routes/ipad-exams/` serve local/staging HITL queues; `scripts/generate-edge-showcase-snapshot.ts` publishes honest `track2Preview` (`status: "preview_not_yet_run"` until MLflow CER/WER run promoted); ADK enforces `ZeroEgressViolationError` on `lc_exam_ipad`. |
| **`comics` + `comic_captures` (`7.7 GB`)**<br>`archive-crypt:media_study/{comics,comic_captures}/` | Metadata & panel descriptors (`shippable = false`) remain hot in `stedding/lakehouse/media_comics.duckdb` (`1.8 MB`) & `scripts/hydrate_track4_sruth.py` (`s3://ducklake/`), while raw `.cbz`/`.png` archives live in `archive-crypt:`. | Read-only on-demand FUSE mount (`rclone mount archive-crypt:media_study/comics ... --read-only --vfs-cache-mode writes`) paired with on-demand local comic containers (`komga`/`codex`/`mylar3` stopped when idle to save `1.2 GiB` RAM). | `web/hono-api/src/routes/media/` & ADK tools (`agents/adk/tools/comic_stack_tools.py`, `agents/adk/tools/media_library.py`) query description-only `MediaPowerDescriptor` rows (`0` copyrighted pixels shipped to `demo.cianfhoghlaim.ie`). |
| **`cheiltis_context` + `teanga` (`1.23 GB`)**<br>`archive-raw:.../public/celtic/{cheiltis_context,teanga}/` | Indexed into `arm1-oci` `s3://lance/ciancheiltis/` (`768-d` `google/embeddinggemma-2`) and `tuatha_historical_atlas.duckdb` (`3.2 MB` hot); raw Gaeilge/Celtic dumps mounted directly in **Colab** `03` & `04` from `/content/drive`. | Scheduled `bonneagar/komodo/procedures/hydrate-codeolas-arm1-oci.toml` refreshes Celtic Wikipedia (`ga`/`gd`/`cy`) & linguistic feeds every 6h on `arm1-oci`. | `web/hono-api/src/routes/sruth/_sruth_bridge.py` + ADK tools (`agents/adk/tools/tuatha_translation.py`, `agents/adk/tools/tuatha_curriculum_search.py`) power the `1.5x` Celtic Vernacular multiplier & Caighdeán grammar guidance. |
| **`hmgcc` (`227 MB`) & Public `cianchosaint`**<br>`archive-raw:.../public/hmgcc/` | Structured tables stay hot in `british_isles_politics.duckdb` (`6.3 MB` → `arm1-oci` DuckLake via `scripts/hydrate_track4_sruth.py`); raw GCHQ/HMGCC OSS repos (`stroom`, `Gaffer`, `CyberChef`, `Bailo`) archive to `archive-raw:` with `codeolas` release tracking. | Tracked by `bonneagar/komodo/procedures/cron-codeolas-sync-bunchloch.toml` & `bonneagar/komodo/procedures/hydrate-codeolas-arm1-oci.toml` (`codeolas.duckdb` `19 MB` hot) instead of storing full Git trees on MacBook. | `web/hono-api/src/routes/sruth/index.ts` & `notebooks/colab/05_google_adk_genai_and_multi_sruth_exploration.ipynb` expose Zone-A electoral/statistical crosswalks & OSS security patterns; **`chosaint_vault` (`398 MB`) stays strictly air-gapped**. |
| **`stedding/backups` (`4.1 GB`) & `/opt/backup` (`12 GB` OCI)**<br>`archive-crypt:ops_backups/...` | Backup manifests & snapshot timestamps recorded in `lake.source_registry.source_hydrations` (`zone_b_personal_crypt`); DuckLake Postgres & Garage S3 dumps remain time-travel restorable. | `bonneagar/scripts/backup-oci-to-mac.sh` (`mise run data:lakehouse:backup-to-mac`) + `bonneagar/stacks/backrest/compose.yaml` (`RESTIC_REPO_PASSWORD` + Garage `backrest`/`archive` buckets) chain `7d` local → `14d/8w/12m/3y` in `archive-crypt:`. | Infra backup health surfaced in `web/hono-api/src/routes/bonneagar/` & `notebooks/00_control_panel.py`; zero backup contents ever exposed to public web or cloud LLMs. |
| **`photos_export` (`2.3 MB` index) + `~/Pictures` & `iphone` (`83 GB` raw)**<br>`archive-crypt:personal_media/...` | `scripts/hydrate_track3_photos_index.py` keeps **only** GPS-stripped `metadata_index.duckdb` (`2.3 MB`, `23,531` items, `images_copied: false`, `cloud_egress_allowed: false`) hot on MacBook; raw `Photo Booth`/`iphone` blobs archive exclusively to `archive-crypt:`. | `bonneagar/komodo/procedures/deploy-apple-photos-ingest-bunchloch.toml` runs strictly on `server_id = "bunchloch"` against local `docling-serve`/`ocr-router` + `:8888` Metal Gemma 4. | **Hard-blocked** from `arm1-oci`, PlanetScale `PS-5`, Colab, Modal, `hono-api-staging`, and `demo.cianfhoghlaim.ie` by `ZERO_EGRESS_VAULT_MARKERS` (`agents/adk/tools/infra_and_document_tools.py`), `_colab_bootstrap.assert_colab_zone_a_only()`, and `scripts/generate-edge-showcase-snapshot.ts`. |

---

## 6. Phased Implementation Checklist (No Destructive Commands Run Yet)

- [ ] **Phase A — Immediate Zero-Risk Cache Reclamation (`~15–28 GB` freed on MacBook in `<5 min`, zero data upload required):**
  1. Inspect `docker system df`, then run `(cd sruth/tuatha && cargo clean)` (`5.4 GB`), `rm -rf .mypy_cache` (`0.98 GB`), and `docker builder prune -af` (`5.52 GB`) + remove the 23 exited duplicate `lakehouse-*`/`komga`/`codex`/`mylar3` containers and run `docker image prune -af` (**never `-v`**).
- [ ] **Phase B — Bootstrap `archive-raw:` + `archive-crypt:` & Seed `lake.source_registry.*`:**
  1. Configure `[archive-raw]` (20 TB Google Drive) and `[archive-crypt]` (`infisical://dev-baile/archive-storage/rclone_crypt_{password,salt}`) per [`../config/archive_storage.example.yaml`](../config/archive_storage.example.yaml) and pass canary smoke verification (`mise run archive:verify`).
  2. Create `lake.source_registry.{source_sensitivity_policy,sources,source_locations,source_hydrations}` and affiliated `lake.{cianfhoghlaim_ref,cianchosaint_ref,ciancheiltis_ref,tuatha_ref}.*` in `arm1-oci` DuckLake, seed from `lc_subjects.json` (`40` slugs), `registry_loader.py` (`640` rows), `biep_4_stage_registry.py` (`119` flows), `british_isles_politics.duckdb`, `tuatha_history.yaml`, and `packages/codeolas/catalog/*.yaml`, and project Zone-A rows (`<5 MB`) to PlanetScale `PS-5` `source_registry_public.*` linked to `bonneagar/sql/planetscale_handoff_ledger.sql`.
- [ ] **Phase C — Execute 4-Gate Offload for Tier 1 (`40.4 GB` → `archive-raw:`) & Tier 2 (`~148.6 GB` → `archive-crypt:`):**
  1. Run `rclone copy --checksum --fast-list --skip-links` followed by `rclone check --one-way` (Tier 1) or `rclone cryptcheck` (Tier 2) + canary SHA-256 restore on `>5 GB` directories (`BitCraftPublic`, `british_isles`, `~/Pictures`, `~/Documents/iphone`, `~/Downloads`, `~/dev/OneDrive_Cache_Backup`, `stedding/comics`).
  2. Write `source_hydrations` receipts (`rclone_check_passed = TRUE`) and verify `registry_can_reclaim_local_disk(source_id) == True` before unlinking local raw copies — lifting MacBook free NVMe from **`19 GiB` → `~228–245 GiB` (`~74%` used)**.
- [ ] **Phase D — Wire Downstream Consumers & Scale Pending Hydrations:**
  1. Expose `list_registered_sources()` in `notebooks/_shared/schema.py`, `resolve_source_path()` in `notebooks/colab/_colab_bootstrap.py`, `/api/v1/registry/{sources,provenance}` in `web/hono-api/`, and registry-driven filtering (`allow_public_edge_export = TRUE AND shippable = TRUE`) in `scripts/generate-edge-showcase-snapshot.ts`.
  2. Dispatch Modal `L4`/`L40S` (`$47.50`) over the remaining **`5,142`** `british_isles` PDFs and hydrate the **`50,000`-line** `celtic_htr_v1` corpus via **Gaois Dúchas API v0.6** + **Hidden Heritages** into `archive-raw:public/datasets/celtic_htr_v1/` for Colab (`04_*.ipynb`) and Modal `H100`/`L40S` (`$115.80`) Vision QLoRA runs.
