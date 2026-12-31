# Cianfhoghlaim Google Colab (AI Ultra) Exploratory & Pedagogical Suite

This directory (`notebooks/colab/`) hosts the **9-notebook (`00`–`08`) literate Jupyter (`.ipynb`) suite** and shared dual-runtime helpers ([`_colab_bootstrap.py`](./_colab_bootstrap.py), [`../_shared/duckdb_modern.py`](../_shared/duckdb_modern.py), [`../_shared/pdf_observability.py`](../_shared/pdf_observability.py), and [`../_shared/vlm_ocr_benchmark.py`](../_shared/vlm_ocr_benchmark.py)) connecting **Google Colab (Google AI Ultra GPU/TPU compute units)** directly to our **20 TB Google Drive archive (`archive-raw`)**, **DuckLake `1.5.5` (`d8a1881e`)**, and **PlanetScale `PS-5` Postgres coordination ledger**.

For the full 6-plane hardware, budget, metadata registry, and security specifications, see:
- [`bonneagar/docs/THREE_TIER_STORAGE_AND_COMPUTE_ARCHITECTURE.md`](../../bonneagar/docs/THREE_TIER_STORAGE_AND_COMPUTE_ARCHITECTURE.md)
- [`bonneagar/docs/CENTRALISED_DUCKLAKE_METADATA_AND_OFFLOAD_REGISTRY.md`](../../bonneagar/docs/CENTRALISED_DUCKLAKE_METADATA_AND_OFFLOAD_REGISTRY.md)
- [`bonneagar/docs/ROM_RAM_FEDERATED_ML_AND_DUCKLAKE_REWRITE.md`](../../bonneagar/docs/ROM_RAM_FEDERATED_ML_AND_DUCKLAKE_REWRITE.md)

---

## 1. How Google Colab Fits Into the 6-Plane Architecture

Google AI Ultra includes both **20 TB of Google Drive storage** and **Colab Pro+/Ultra GPU & TPU compute units** (`L4`, `A100`, high-RAM runtimes). Mounting `/content/drive` inside Colab gives interactive notebooks **high-throughput, zero-egress local-mount access** to public shards stored in `MyDrive/cianfhoghlaim_raw/public/...` without touching the MacBook M4 Max SSD or spending `$280` Modal batch credits on interactive experimentation.

| Plane | Substrate | Primary Role | Zone-B Vault / Personal Data Allowed? |
| :--- | :--- | :--- | :--- |
| **Plane 1 — MacBook M4 Max (`bunchloch`)** | 48 GB unified Metal GPU, 1 TB SSD, `llama-server :8888` | Interactive local dev, `marimo` HITL consoles, **100% of air-gapped vault & personal inference/LoRA** | **YES** (local APFS + `ZeroEgressViolationError` guard) |
| **Plane 2 — `arm1-oci` (24/7 Hot Plane)** | 4 ARM cores, 24 GB RAM, 200 GB SSD | Always-on Dagster (`:3335`), Komodo Core (`:9120`), 4 private Postgres clusters, Garage S3, DuckLake/LanceDB, Stage B CPU sharding | **NO** (hot public/derived catalogs only) |
| **Plane 3 — 20 TB Archive (`rclone`)** | 20 TB Google Drive (`archive-raw` + `archive-crypt`) | Cold corpora, raw PDFs, dataset shards, model weights/GGUFs (`archive-raw`), plus AES/XSalsa20 encrypted vault backups (`archive-crypt`) | **Encrypted ciphertext only** (`archive-crypt:`) |
| **Plane 4 — Modal Serverless Burst** | `$280` credits (`L4`, `L40S`, `A100-80GB`, `H100`) | Headless `@app.function.map` parallel GPU fan-out & unattended multi-hour training dispatched by `arm1-oci` Dagster | **HARD-FORBIDDEN** (`forbid_crypt_secrets: true`) |
| **Plane 5 — PlanetScale `PS-5` Postgres** | `$171` credits (`$5/mo` = ~34.2 mo, `:6543` TLS PgBouncer) | 24/7 TLS `handoff_ledger` (`dataset_shards`, `processing_leases`, `artifact_manifests`), `codeolas`, `ducklake_public` pointers | **HARD-FORBIDDEN** (`chk_zero_egress_cloud_gpu`) |
| **Plane 6 — Google Colab (AI Ultra)** | Colab `L4` / `A100` / TPU + native `/content/drive` mount | **Exploratory/explanatory literate `.ipynb` labs**, interactive GPU prototyping over 20 TB Drive, package anatomy & onboarding | **HARD-FORBIDDEN** (`assert_colab_zone_a_only()`) |

---

## 2. When to Use Colab `.ipynb` vs. Marimo `.py` vs. Modal vs. MacBook M4 Max

| Question / Workload Pattern | Canonical Surface | Why |
| :--- | :--- | :--- |
| **"Teach me how `dlt`, `Pydantic v2 + HF Transformers`, `DuckLake`, `CocoIndex`, `Unsloth`, `Flower`, or `Google ADK` work end-to-end — or visually audit PDF extraction & VLM-vs-OCR trade-offs across 5,003 ROI files"** | **Colab `.ipynb`** (`notebooks/colab/00..08`) | Persistent cell outputs (including inline rendered PDF page thumbnails & SVG heatmaps/radars), narrative markdown pedagogy, 1-click `"Open in Colab"` badges, and zero local setup. |
| **"Prototype a prompt, inspect a 20 TB Drive dataset shard on an `L4`/`A100`, or run an interactive `<4 hr` public LoRA experiment"** | **Colab `.ipynb`** (`execution_target = 'colab'`) | Native `google.colab.drive.mount('/content/drive')` streams from 20 TB Drive for free and preserves the `$280` Modal pool for batch runs. |
| **"Operate a live production dashboard, reactive filter UI, or local HITL review console"** | **Marimo `.py`** (`notebooks/*.py`) | Pure-Python Git-diffable reactive DAG (`@app.cell`, `mo.ui.*`), zero hidden cell execution-order state, embeddable in web apps. |
| **"Fan out OCR/embeddings across 50 shards in parallel or run unattended 8–12 hr `H100` `gemma-4-26B-A4B` training from Dagster"** | **Modal** (`meaisinfhoghlaim/training/modal_finetune/`) | Headless per-second containers (`$0` idle, no browser keep-alive disconnects) orchestrated directly by `arm1-oci` Dagster. |
| **"Analyze `ciandlithe` (`dlithe_vault`), `chosaint_vault`, `identity`, personal Apple Photos (`Track 3`), or personal `lc_exam_ipad` handwriting"** | **MacBook M4 Max Metal** (`127.0.0.1:8888` + local `marimo` / `finetune_unsloth_local.py`) | Hard air-gap boundary: private legal, policing, identity, and personal media **never** leave Apple Silicon unencrypted. |

---

## 3. Colab Setup Checklist (`userdata` Secrets & 20 TB Drive Layout)

### A. Allowed `google.colab.userdata` Secrets (🔑 Sidebar in Colab)
Configure **only** Zone-A credentials in Colab's **Secrets** tab (toggle *Notebook access* on):

| Secret Key | Required? | Purpose |
| :--- | :--- | :--- |
| `PLANETSCALE_POOLER_URL` | Optional *(falls back to in-memory DuckDB demo mirror)* | Scoped TLS PgBouncer URL (`:6543`, `?sslmode=verify-full`) using a least-privilege Postgres role restricted to `sensitivity_tier = 'public'` rows in `handoff_ledger`. |
| `GEMINI_API_KEY` | Optional *(for live `google-genai` / `ADK` cells in `05`)* | Google AI Studio / AI Ultra API key for Tier-1 Gemini 4 Carbon / Neon / Hydrogen calls on public data. |
| `TYPESAFE_API_KEY` | Optional *(Zone-A public `querio_jev` cells in `02`, `07`, `08`)* | TypeSafe AI key for pinned `jev-1.16.0` (LTSafe) System-1 pre-filtering. US servers only today (EU/APAC mid-Jan 2027); **never** send Zone-B (`stedding/`) payloads. |
| `HF_TOKEN` | Optional *(for gated Gemma 4 / EmbeddingGemma-2 weights in `03` & `04`)* | Read-only Hugging Face Hub token for `google/embeddinggemma-2` and `unsloth/gemma-4-*`. |

> [!CAUTION]
> **NEVER add `rclone_crypt_password`, `rclone_crypt_salt`, `INFISICAL_TOKEN`, or `arm1-oci` SSH keys to Colab `userdata`.** [`_colab_bootstrap.py`](./_colab_bootstrap.py) actively blocks crypt/vault secret names and raises `ZeroEgressViolationError` (`PermissionError`) if any path references `archive-crypt`, `dlithe_vault`, `chosaint_vault`, `identity`, `photos_export`, `Photos Library.photoslibrary`, or `lc_exam_ipad`.

### B. Canonical 20 TB Google Drive Folder Layout (`/content/drive/MyDrive/cianfhoghlaim_raw/`)
```text
MyDrive/cianfhoghlaim_raw/
├── public/                              # Zone-A — readable by Colab & Modal (`archive-raw`)
│   ├── _jev_cache/                      # Persistent `querio_jev` disk TSV cache (`querio_jev_answers.tsv`) across Colab restarts
│   ├── education/british_isles/         # Track 1 8-subnation raw PDFs & local scrapes
│   ├── datasets/celtic_htr_v1/          # Track 2 public Dúchas (ga) & Hidden Heritages (gd) shards + Croissant JSON-LD
│   ├── shards/{track1_biep,track2_htr,track4_sruth,tuatha_fibo}/
│   ├── ml/{checkpoints,models,gguf}/    # Trained public LoRA adapters & Q4_K_M GGUF exports
│   └── media/fibo/                      # Generated 2D LC apparatus diagrams & Tuatha PBR packs
└── encrypted/                           # Zone-B ciphertext (`archive-crypt`) — OPAQUE & BLOCKED IN COLAB/MODAL
```

---

## 4. The 9-Notebook Exploratory, Explanatory & Observability Curriculum (`00`–`08`)

Every notebook runs **both in Google Colab** (via the badge below) **and locally** (`uv run jupyter lab notebooks/colab/`), sharing four reusable zero-deprecated-GUC helpers:
- [`_colab_bootstrap.py`](./_colab_bootstrap.py) — dual-runtime detection, `/content/drive` 20 TB `archive-raw` mounter, `assert_colab_zone_a_only()` `ZeroEgressViolationError` guard, and PlanetScale `PS-5` / DuckDB `handoff_ledger` bridge.
- [`../_shared/duckdb_modern.py`](../_shared/duckdb_modern.py) — DuckDB `1.5.5` + DuckLake `d8a1881e` `CREATE OR REPLACE SECRET`, `DATA_INLINING_ROW_LIMIT`, zero-copy `.to_arrow_table()`, snapshot/compaction helpers, and ROM/Warm/Hot RAM tier telemetry.
- [`../_shared/pdf_observability.py`](../_shared/pdf_observability.py) — reusable multi-subnation (`ie`, `eng`, `ni`, `sct`, `wls`, `im`, `je`, `gg`) PDF inventory scanner, inline `pymupdf` page-thumbnail gallery renderer, instrumented `pymupdf4llm` / `ocr-router` extraction tracer, and self-contained SVG coverage heatmaps.
- [`../_shared/vlm_ocr_benchmark.py`](../_shared/vlm_ocr_benchmark.py) — generalized jurisdiction Track-A (Docker/Classical OCR) vs Track-B (Modern VLM) benchmark harness, graceful `vlm_pending` endpoint probing, rubric scoring helpers, downstream asset blueprint builder, and inline SVG radar/matrix visuals.

| # | Notebook | Core Packages & Canonical Verbiage Taught | Launch in Google Colab |
| :--- | :--- | :--- | :--- |
| **00** | [`00_marimo_to_colab_atlas_and_glossary.ipynb`](./00_marimo_to_colab_atlas_and_glossary.ipynb) | **Master Atlas & Verbiage Glossary:** Marimo `.py` reactive DAGs vs. Colab `.ipynb` literate labs; taxonomy mapping all 75+ `notebooks/*.py` files into 6 domain families; queryable cross-package terminology dictionary (`dlt`, `Dagster`, `Pydantic v2 + HF Transformers`, `DuckLake`/`Ibis`, `CocoIndex`/`LanceDB`, `Cognee`/`Graphiti`, `Unsloth`, `Google ADK`). | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/cianfhoghlaim/cianfhoghlaim/blob/main/notebooks/colab/00_marimo_to_colab_atlas_and_glossary.ipynb) |
| **01** | [`01_architecture_6plane_and_gdrive_colab_bridge.ipynb`](./01_architecture_6plane_and_gdrive_colab_bridge.ipynb) | **6-Plane Pooling & `Dagster` 1.13+:** `@dg.asset`, `AssetExecutionContext`, `MaterializeResult`, `@dg.asset_check`, `AutomationCondition`, `DagsterPipes`; mounting 20 TB Drive (`/content/drive`); PlanetScale `PS-5` `FOR UPDATE SKIP LOCKED` leases; proving `ZeroEgressViolationError` on Zone-B paths. | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/cianfhoghlaim/cianfhoghlaim/blob/main/notebooks/colab/01_architecture_6plane_and_gdrive_colab_bridge.ipynb) |
| **02** | [`02_dlt_structured_output_and_ducklake_federated_sql.ipynb`](./02_dlt_structured_output_and_ducklake_federated_sql.ipynb) | **Ingestion-to-Lakehouse Triad (`dlt` + `cianfhoghlaim.structured_output` + `DuckLake`/`Ibis`):** `@dlt.source`/`@dlt.resource`, `write_disposition` (`merge`/`append`/`replace`), incremental cursors, `_dlt_loads`; Pydantic v2 (`StructuredModel`, `DynamicSchemaBuilder`, `ExtractionCollector`), `google-genai` `response_json_schema`, HF `transformers` `llguidance` / `parse_chat_response`; `DuckLake` catalog-vs-Parquet split, time-travel, and lazy `ibis` expressions over Track 1 British Isles curricula. | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/cianfhoghlaim/cianfhoghlaim/blob/main/notebooks/colab/02_dlt_structured_output_and_ducklake_federated_sql.ipynb) |
| **03** | [`03_cocoindex_lancedb_and_agent_memory_graphs.ipynb`](./03_cocoindex_lancedb_and_agent_memory_graphs.ipynb) | **Incremental Vectors & Agent Memory (`CocoIndex` + `LanceDB` + `Cognee`/`Graphiti`):** `coco.App`, `@coco.fn` memoization, `mount_table_target`; `google/embeddinggemma-2` (`768-d` `bfloat16` vs Turing `fp16` overflow, `SearchQuery`/`Document` prompts); `LanceDB` hybrid vector + BM25 RRF & `lance_scan()`; `Cognee` ontologies vs `Graphiti` bi-temporal episodes. | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/cianfhoghlaim/cianfhoghlaim/blob/main/notebooks/colab/03_cocoindex_lancedb_and_agent_memory_graphs.ipynb) |
| **04** | [`04_unsloth_gemma4_vision_and_celtic_htr_colab.ipynb`](./04_unsloth_gemma4_vision_and_celtic_htr_colab.ipynb) | **Celtic Paleography & `Unsloth` Vision QLoRA (`Gemma 4`):** Seanchló ponc séimhithe, Tironian `⁊`, Scottish Gaelic graves, diplomatic vs `CaighdeanTransform`, `group_key` splits, Croissant 1.0 + PyLaia exports; `FastVisionModel` 4-bit QLoRA (`bf16=True, fp16=False`), CER/WER evaluation, and Stage-1 Colab/Modal → Stage-2 MacBook `lc_exam_ipad` handoff. | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/cianfhoghlaim/cianfhoghlaim/blob/main/notebooks/colab/04_unsloth_gemma4_vision_and_celtic_htr_colab.ipynb) |
| **05** | [`05_google_adk_genai_and_multi_sruth_exploration.ipynb`](./05_google_adk_genai_and_multi_sruth_exploration.ipynb) | **First-Party Google AI (`google-genai` + `Google ADK`) & Multi-`Sruth` Tour:** Gemini 4 Carbon/Neon/Hydrogen routing, `GenerateContentConfig` Pydantic schemas; `LlmAgent`, `SequentialAgent`/`ParallelAgent`/`LoopAgent`, `FunctionTool`, `Runner.run_async()`, `LiteLlm`, `enforce_zero_egress_llm_route()`; `RAGAS` gauges + `tuatha` / `cianchosaint` public exploration. | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/cianfhoghlaim/cianfhoghlaim/blob/main/notebooks/colab/05_google_adk_genai_and_multi_sruth_exploration.ipynb) |
| **06** | [`06_rom_ram_federated_ml_and_ducklake_155.ipynb`](./06_rom_ram_federated_ml_and_ducklake_155.ipynb) | **ROM/Warm/Hot RAM Hierarchy, `DuckLake 1.5.5` & `Flower` Federated ML:** 20 TB Drive ROM → Garage/`DATA_INLINING` warm cache → zero-copy Arrow Hot RAM (`duckdb_modern.py`); PostgreSQL vs DuckLake `1.5.5` CDC (`ducklake_table_changes`) & compaction; 6-round `Flower` (`flwr.dev`) `FedAvg` LoRA-delta simulation with `MLflow v3.15.1` (zero private raw egress from `bunchloch`); Pangolin & Komodo v2.4+ QoL. | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/cianfhoghlaim/cianfhoghlaim/blob/main/notebooks/colab/06_rom_ram_federated_ml_and_ducklake_155.ipynb) |
| **07** | [`07_roi_lc_jc_e2e_pdf_observability.ipynb`](./07_roi_lc_jc_e2e_pdf_observability.ipynb) | **ROI Leaving Cert & Junior Cycle E2E PDF Observability (`5,003` Real PDFs):** Traces all `5,003` Republic of Ireland LC & JC PDFs end-to-end (`pdf_observability.py`) — raw filesystem & `scrape_manifest.duckdb` breakdown, inline SVG coverage heatmaps (`Subject × Doc Type`, `Level × Language`, `Year × Doc Type`), **inline rendered PDF page thumbnails**, step-by-step `pymupdf` / `pymupdf4llm` / `ocr-router` extraction package traces, and `DuckLake 1.5.5` / `source_registry` / `LanceDB` / `MLflow` checks (reusable template for `eng`, `ni`, `sct`, `wls`, `im`, `je`, `gg`). | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/cianfhoghlaim/cianfhoghlaim/blob/main/notebooks/colab/07_roi_lc_jc_e2e_pdf_observability.ipynb) |
| **08** | [`08_jurisdiction_vlm_vs_ocr_comparison.ipynb`](./08_jurisdiction_vlm_vs_ocr_comparison.ipynb) | **Generalized Jurisdiction VLM vs Docker/Classical OCR Comparison Workbench (`vlm_ocr_benchmark.py`):** Side-by-side Track A (`pymupdf`, `pymupdf4llm`, `docling-serve :5001`, `paddleocr :8891`, `unstract :8000`) vs Track B (`unsloth/gemma-4-26B-A4B-it-GGUF`, `unsloth/gemma-4-E4B-it-GGUF`, `allenai/olmOCR-2-7B-1025`, `gemini-4-neon-aistudio`) harness defaulting to `JURISDICTION = "ie"` (lateralizes cleanly to `ni`, `eng`, `sct`, `wls`, `im`, `je`, `gg`). Includes subject bundles, inline PDF page inspection, live endpoint probing (`vlm_pending` when offline — zero fabricated outputs), inline SVG radar/matrix charts, archetype deep-dives, and concrete syllabus→exam→scheme→A2UI asset blueprints. | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/cianfhoghlaim/cianfhoghlaim/blob/main/notebooks/colab/08_jurisdiction_vlm_vs_ocr_comparison.ipynb) |
