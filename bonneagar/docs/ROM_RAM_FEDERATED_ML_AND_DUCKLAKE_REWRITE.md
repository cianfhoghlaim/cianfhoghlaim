# ROM / Warm-Cache / Hot-RAM Hierarchy, Flower Federated ML, Pangolin/Komodo QoL & DuckLake `1.5.5` Migration Audit

> **Status:** Verified Architecture & Repo-Wide Rewrite Blueprint (Phase 6 — 2026-12-20)
> **Live Runtime Baseline:** DuckDB `1.5.5` | DuckLake extension `d8a1881e` (DuckLake `v1.0`) | `httpfs 827222f` | MLflow `v3.15.1` | Komodo `v2.4+` | Pangolin `1.22+` / CLI `v0.17+`
> **Companion Blueprints:**
> - [`THREE_TIER_STORAGE_AND_COMPUTE_ARCHITECTURE.md`](./THREE_TIER_STORAGE_AND_COMPUTE_ARCHITECTURE.md)
> - [`CENTRALISED_DUCKLAKE_METADATA_AND_OFFLOAD_REGISTRY.md`](./CENTRALISED_DUCKLAKE_METADATA_AND_OFFLOAD_REGISTRY.md)

---

## 1. Three-Layer Memory & Storage Hierarchy Across the 6 Planes (ROM → Warm Intermediary → Hot RAM)

Treating every storage surface as a flat disk caused the MacBook M4 Max (`1 TB` NVMe) to hit **`98%` capacity (`883 / 926 GiB`, `19 GiB` free)** while `arm1-oci` (`200 GB` SSD) reached **`72%` (`139 / 194 GB`)**. Instead, the 6-plane stack operates as an explicit **three-speed memory hierarchy** — **Immutable Cold ROM**, **Bounded Warm Intermediary Staging**, and **Zero-Copy Hot RAM / VRAM** — with strict promotion and eviction rules at every boundary:

```mermaid
flowchart LR
  subgraph ROM["Tier 0 — Immutable Cold ROM (20 TB Google Drive)"]
    RAW["archive-raw:// (Zone-A Public)\nRaw PDFs, .tar.zst HTR shards,\nLoRA/GGUF checkpoints, cold Parquet"]
    CRYPT["archive-crypt:// (Zone-B AES/XSalsa20)\nEncrypted vaults, personal Photos,\niPhone/OneDrive backups, comics"]
  end

  subgraph WARM["Tier 1 — Bounded Warm Intermediary Cache (TTL / Compaction Managed)"]
    GARAGE["arm1-oci Garage S3 (:3900)\ns3://ducklake/ & s3://lance/ hot Parquet,\ns3://cianfhoghlaim/modal-staging/ (7d TTL)"]
    INLINE["DuckLake 1.5.5 DATA_INLINING\nMicro-batches (<500 rows) buffered\nin lakehouse-postgres before Parquet flush"]
    SCRATCH["Ephemeral NVMe Scratch\nColab /content & /content/drive VFS,\nModal /tmp + Volume('hf-model-cache'),\nMacBook /tmp/metal_work (wiped post-lease)"]
  end

  subgraph HOT["Tier 2 — Hot RAM / Unified Memory / VRAM (Active Compute Only)"]
    METAL["MacBook M4 Max 48 GiB Unified RAM\nMetal llama-server (:8888) Gemma 4,\nUnsloth MPS/MLX, Zone-B zero-egress"]
    CLOUDGPU["Modal ($280) & Colab AI Ultra VRAM\nL4 (24 GB bf16) / L40S (48 GB) / H100 (80 GB)\nZone-A public shards ONLY"]
    ARROW["In-Process DuckDB 1.5.5 + PyArrow\nZero-copy .fetch_arrow_table() / Ibis,\nPlanetScale PS-5 (:6543) <50 MB hot ledger"]
  end

  RAW <-->|"rclone --checksum / Colab Drive mount"| GARAGE
  RAW -->|"stream .tar.zst / Parquet"| SCRATCH
  CRYPT <-->|"bunchloch ONLY (local Locket key)"| SCRATCH
  INLINE -->|"ducklake_flush / merge_adjacent_files"| GARAGE
  GARAGE <-->|"CREATE SECRET (TYPE S3) + HTTP range pushdown"| ARROW
  SCRATCH -->|"mmap / zero-copy Arrow"| METAL
  SCRATCH -->|"bf16 tensor batches"| CLOUDGPU
```

| Hierarchy Tier | Backing Surfaces Across the 6 Planes | Retention / Capacity Envelope | Promotion & Eviction Contract |
| :--- | :--- | :--- | :--- |
| **1. Cold ROM (Source of Truth Archive)** | **20 TB Google Drive**: `archive-raw:` (Zone-A public corpora, `.tar.zst` WebDataset shards, trained LoRA/GGUF weights, cold MLflow/Langfuse exports) + `archive-crypt:` (client-side encrypted Zone-B backups, personal media, comics). | **Permanent / Versioned** (`14d` daily, `8w` weekly, `12m` monthly, `3y` yearly); `0 B` steady-state MacBook SSD cost. | Append/immutable by default. Local deletions require the **4-Gate Safety Protocol** (`rclone copy --checksum` → `rclone check` / `cryptcheck` → `lake.source_registry.source_hydrations` SHA-256 receipt → canary restore). |
| **2. Warm Intermediary Zone (Staging & Active Lakehouse Files)** | **`arm1-oci` Garage S3 (`:3900`)** (`s3://ducklake/`, `s3://lance/`, `s3://cianfhoghlaim/modal-staging/`), **DuckLake `DATA_INLINING_ROW_LIMIT = 500`** inside `lakehouse-postgres`, **Modal `Volume("hf-model-cache")`**, **Colab `/content` NVMe**, and **MacBook `/tmp/metal_work`** + hot local DuckDB catalogs (`stedding/lakehouse/*.duckdb`, `73 MB`). | **`arm1-oci` `< 120 GB`** (`< 60%` of `200 GB` SSD); **MacBook `/tmp` `< 10 GB`** transient per lease; **DuckLake inlined rows `< 500`/table** before columnar flush. | Stage B writes bounded `100–500 MB` `.tar.zst` / `.parquet` shards; DuckLake compacts small Parquet files via `ducklake_merge_adjacent_files` and expires old metadata via `ducklake_expire_snapshots`; Stage D wipes staging shards immediately once `scratch_pruned_at` is stamped. |
| **3. Hot RAM / VRAM (Zero-Copy Execution)** | **MacBook M4 Max `48 GiB` Unified RAM** (`127.0.0.1:8888` native Metal `llama-server -ngl 99`, active Unsloth/MLX training), **Modal & Colab GPU VRAM** (`L4` `24 GB`, `L40S` `48 GB`, `A100`/`H100` `80 GB` in `bfloat16`), **In-Memory DuckDB `1.5.5` + PyArrow** buffers, and **PlanetScale `PS-5` `512 MB` RAM** (`:6543` PgBouncer active lease rows). | **MacBook `>= 32–36 GiB` free** when entering ML/VLM runs (local Docker stacks stopped on-demand); **Modal `$0` idle** (per-second teardown); **`PS-5` `< 50 MB`** working set. | Zero Pandas `.fetchdf()` double-buffering on large scans — stream straight through PyArrow (`fetch_arrow_table()`) / Polars / Ibis pushdown; tear down `ai:local-vlm:down` and `ocr:fleet` containers immediately after batch completion. |

---

## 2. PostgreSQL Strengths vs. DuckLake `1.5.5` Strengths — Canonical Workload Split

PostgreSQL (`PlanetScale PS-5` + `arm1-oci` `lakehouse-postgres:5432`) and DuckLake `1.5.5` (`ducklake d8a1881e` + Garage S3 Parquet) are **complementary, not interchangeable**. Using PostgreSQL for multi-million-row curriculum chunk scans bloats B-tree indexes and `512 MB` `PS-5` RAM; using DuckDB `.duckdb` single-writer file locks for concurrent multi-worker job queues causes `IOException: Could not set lock on file` across processes.

| Architectural Dimension | PostgreSQL 17 (`PlanetScale PS-5` `:6543` & `arm1-oci` `lakehouse-postgres:5432`) | DuckLake `1.5.5` (`ducklake d8a1881e` Catalog + Garage S3 / 20 TB Drive Parquet) |
| :--- | :--- | :--- |
| **Storage & Execution Engine** | Row-oriented heap + B-tree / GiST indexes + MVCC tuple locks. Sub-millisecond point lookups and single-row `UPDATE`s. | Columnar vectorized pushdown over immutable Parquet files + SQL metadata catalog (`DATA_INLINING_ROW_LIMIT` bridges small micro-inserts cleanly!). |
| **Concurrency Model** | **Hundreds of concurrent read/write OLTP clients** via PgBouncer `:6543` transaction pooling and row-level **`FOR UPDATE OF s SKIP LOCKED`**. | **Optimistic snapshot isolation** for concurrent analytical readers + batch `dlt` / Dagster writers without holding POSIX file locks across hosts. |
| **Declarative Integrity** | Full server-enforced **`PRIMARY KEY`, `FOREIGN KEY`, and `CHECK` constraints** (e.g. `chk_zero_egress_modal`, `chk_zero_egress_cloud_gpu`, `chk_crypt_uri_for_non_public` in `bonneagar/sql/planetscale_handoff_ledger.sql`). | Enforces `NOT NULL` and `DEFAULT` + schema evolution (`ADD COLUMN`); cross-table invariants are validated via Dagster `@dg.asset_check` and Pydantic v2 structured-output contracts. |
| **Time-Travel & Change Feeds** | Requires explicit audit triggers or logical replication slots (expensive on `PS-5` `10 GB` SSD). | **Built-in zero-copy ACID snapshots**: `lake.snapshots()`, `SELECT ... AT (VERSION => n)`, and **CDC `ducklake_table_changes(...)`** between snapshot versions. |
| **Zero-Copy ML / Analytics Interop** | Row wire-protocol serialization (`psycopg`) — ideal for `< 1 KB` lease payloads, slow for `100k` 768-d float vectors. | Native **Apache Arrow (`fetch_arrow_table()`)**, **`Ibis` SQL pushdown**, and federated joins alongside **`LanceDB`** (`s3://lance/`) & Parquet on `/content/drive`. |

### Concrete Table-Family Placement Matrix

| Cianfhoghlaim Workload / Table Family | Canonical Engine & Host | Why It Belongs Here |
| :--- | :--- | :--- |
| **`handoff_ledger.{dataset_shards,processing_leases,artifact_manifests}`** & **`source_registry_public.*` (`< 5 MB`)** | **PlanetScale `PS-5` PostgreSQL** (`:6543` TLS) | Needs internet-reachable TLS + PgBouncer pooling + atomic `FOR UPDATE SKIP LOCKED` leases across `arm1-oci`, Modal, Colab, GHA, and `bunchloch` without exposing `arm1-oci:5432`. |
| **Infisical vault DB, Komodo/FerretDB, Pangolin, Pocket-ID, Dagster run queue, MLflow run/metric store, DuckLake *catalog metadata* DB (`ducklake_cianfhoghlaim`)** | **`arm1-oci` `lakehouse-postgres:5432`** (Internal Docker network only) | High-chatter 24/7 OLTP traffic (`1,000s` of small heartbeats/min) stays on free local loopback inside `arm1-oci` (`0` WAN latency, `0` PlanetScale `100 GB/mo` egress burn). |
| **`lake.source_registry.*` (full analytical history), Track 1 8-subnation BIEP syllabi/exams/marking tables, Track 2 public HTR manifests, Track 4 `cianchosaint` / `tuatha` / `codeolas` analytical tables** | **DuckLake `1.5.5` on `arm1-oci`** (`lakehouse-postgres` catalog + `s3://ducklake/` Garage S3 + `archive-raw:` cold ROM) | Multi-table analytical aggregations, `AT (VERSION => n)` curriculum revision audits, `ducklake_table_changes` incremental CocoIndex triggers, and zero-copy Arrow/Ibis exports. |
| **Zone-B Air-Gapped Tables (`photos_export/metadata_index.duckdb`, `hitl_reviews.duckdb`, `ciandlithe` case DuckDBs)** | **Local MacBook M4 Max DuckDB (`read_only=True` for readers)** | Strict `ZeroEgressViolationError` boundary: raw personal/legal rows never touch `arm1-oci` or `PS-5`; off-site backup is exclusively encrypted `archive-crypt:`. |

---

## 3. Federated Learning (`flwr.dev` Flower) + Distributed `MLflow v3.15.1` Architecture

### Existing Repo Baseline & Drift Audit
Our read-only `rg` audit found an existing federated Irish HTR/OCR foundation at:
- [`meaisinfhoghlaim/federated/irish_ocr_federated.py`](../../meaisinfhoghlaim/federated/irish_ocr_federated.py) (`618` LOC) and [`meaisinfhoghlaim/federated/__init__.py`](../../meaisinfhoghlaim/federated/__init__.py), wired into Dagster Layer 3 via `CelticFederatedOcrComponent` (`irish_ocr_federated_smoke`) in [`orchestration/components/layer3_model_lifecycle.py`](../../orchestration/components/layer3_model_lifecycle.py) (lines `647–782`).
- **What it already models well:** `FedAvgStrategy`, `FedProxStrategy(mu=0.01)`, regional dialect partitions (`IRISH_DIALECTS`: `connacht`, `munster`, `ulster`, `standard`), device profiles, and `FederatedConfig` DP-SGD knobs (`differential_privacy`, `dp_epsilon`, `dp_delta`, `dp_max_grad_norm`).
- **Three concrete drifts to modernize next:**
  1. **Deprecated Flower v1 API (`irish_ocr_federated.py:319-336, 444-465`)**: Calls legacy `fl.server.start_server(...)` and `fl.client.NumPyClient`, which Flower `1.13+`/`2.x` superseded with the long-running **`SuperLink` + `SuperNode` (`ServerApp` / `ClientApp`)** deployment engine.
  2. **Pre-Gemma-4 Model Default (`irish_ocr_federated.py:28, 129` & `layer3_model_lifecycle.py:676`)**: Still defaults `model_name = "gemma-3-4b"` instead of `unsloth/gemma-4-E4B-it` (or `unsloth/gemma-4-26B-A4B-it` QLoRA) and transfers dense parameter arrays rather than **rank-decomposed LoRA adapter deltas (`FedLoRA`: `lora_A`, `lora_B` only)**.
  3. **Legacy Module Path (`layer3_model_lifecycle.py:686`)**: References `"cianfhoghlaim.meaisinfhoghlaim.federated"` rather than flattened `"meaisinfhoghlaim.federated"`.

### Target 6-Plane `Flower SuperLink / SuperNode` + `MLflow v3.15.1` Topology

Flower's **SuperLink / SuperNode** split fits our Zone-A / Zone-B privacy architecture naturally because **raw private data never leaves the edge `SuperNode`** — only compact LoRA weight updates (`~15–45 MB` in `bf16`/`fp16` for `r=8..16`, vs. `8–50 GB` full checkpoints) and scalar evaluation metrics traverse the encrypted mesh:

```mermaid
flowchart TB
  subgraph OCI["arm1-oci (24/7 Control Plane — No GPU Needed)"]
    SL["Flower SuperLink (:9091 Fleet / :9092 Exec)\nBehind Pangolin WireGuard + mTLS\nRuns ServerApp (FedAvg / FedProx over LoRA ΔW)"]
    MLF["MLflow v3.15.1 (:5000)\nParent Run = Global Federated Experiment\nChild Runs = Per-Round Scalar CER/WER/Fada Recall"]
  end

  subgraph ZB["Zone-B Air-Gapped Silo (MacBook M4 Max 48 GiB Metal)"]
    SN_MAC["bunchloch SuperNode (Outbound-Only -> SuperLink)\nClientApp: Unsloth/MLX Gemma 4 E4B LoRA + optional DP-SGD\nData: lc_exam_ipad handwriting / local dialect crops\nRAW IMAGES & TEXT NEVER LEAVE MACBOOK"]
  end

  subgraph ZA["Zone-A Ephemeral Cloud GPU SuperNodes (Public Data Only)"]
    SN_MOD["Modal L40S SuperNode ($280 pool)\nData: archive-raw:// Hidden Heritages Scottish Gaelic"]
    SN_COL["Google Colab AI Ultra SuperNode\nData: /content/drive/.../public/ Dúchas Seanchló"]
  end

  ROM20["20 TB Google Drive (archive-raw:public/ml/federated_adapters/)"]

  SN_MAC -->|"LoRA ΔW tensors + scalar loss/CER ONLY (mTLS over Pangolin)"| SL
  SN_MOD -->|"LoRA ΔW tensors + scalar loss/CER (mTLS)"| SL
  SN_COL -->|"LoRA ΔW tensors + scalar loss/CER (mTLS)"| SL
  SL -->|"Aggregated global LoRA adapter W_(t+1)"| SN_MAC
  SL -->|"Aggregated global LoRA adapter W_(t+1)"| SN_MOD
  SL -->|"Aggregated global LoRA adapter W_(t+1)"| SN_COL
  SL -->|"Scalar metrics + archive_target_hint tag (NO multi-GB weights!)"| MLF
  SL -->|"rclone copy converged global LoRA + Q4_K_M GGUF"| ROM20
```

1. **Central `SuperLink` on `arm1-oci` (`CPU-only`, `< 300 MiB` RAM)**:
   - Runs `flower-superlink` bound strictly to the private **Pangolin/Newt** interface with Flower root/server TLS certificates (`--ssl-ca-certfile`, `--ssl-certfile`, `--ssl-keyfile` injected via **Infisical + Locket** `/run/secrets/locket/`).
   - `ServerApp` aggregates **only named PEFT LoRA tensors** (`[k for k in state_dict if "lora_" in k]`) via weighted `FedAvg` / `FedProx`, keeping `arm1-oci` RAM flat and round payloads `< 50 MB`.
2. **Zone-B Private `SuperNode` on `bunchloch` (MacBook M4 Max)**:
   - Connects **outbound** over `pangolin up` / `newt` to `arm1-oci` `SuperLink`.
   - Trains locally on private `lc_exam_ipad` handwriting or dialectal HITL corrections stored on local FileVault NVMe (`hitl_reviews.duckdb`), optionally clipping per-sample gradients (`dp_max_grad_norm = 1.0`, Gaussian noise `dp_epsilon = 2.0`) before transmitting `ΔW`.
   - **Hard Zero-Egress Guarantee**: `ClientApp` strips all sample IDs, file paths, and token strings from `MetricRecord`; only `{num-examples, train_loss, val_cer, val_wer, diacritic_fada_recall}` scalars + LoRA `ArrayRecord` tensors cross the socket.
3. **Zone-A Burst `SuperNodes` on Modal (`$280`) & Google Colab (`notebooks/colab/06_*.ipynb`)**:
   - Ephemeral `flower-supernode` workers pull `PUBLIC_ORIGINS = {"duchas_cbes", "hidden_heritages"}` shards from 20 TB `archive-raw:`, contribute high-volume paleographic gradients on `L40S` GPUs (`bf16=True`), and shut down after the round completes.
4. **Distributed `MLflow v3.15.1` Tracking Without Disk Bombs**:
   - `ServerApp` opens one parent MLflow run (`experiment="celtic_htr_federated_v1"`) on `arm1-oci:5000` and logs nested per-round scalar metrics + `archive_target_hint = "archive-raw:public/ml/federated_adapters/<run_id>/round_<r>/"` — **never** pushing multi-GB weights into `arm1-oci`'s `200 GB` Garage S3 disk (matching the Phase 3 fix in [`meaisinfhoghlaim/training/modal_finetune/finetune_irish.py`](../../meaisinfhoghlaim/training/modal_finetune/finetune_irish.py)).

---

## 4. Pangolin (`pangolin.net`) & Komodo (`komo.do` v2.4+) Quality-of-Life (QoL) Improvements

Building directly on the existing IaC commands in `bonneagar/iac/commands/` and skills (`.agents/skills/{pangolin-ai-gateway,pangolin-cli,komodo}/SKILL.md`), six declarative QoL upgrades tighten reliability across all 6 planes:

### A. Pangolin (`pangolin.net`) QoL Upgrades
1. **Overlapping-FQDN Public + Private AI Gateway (`ai.cianfhoghlaim.ie`)**:
   - Wire [`bonneagar/iac/commands/sync-ai-gateway.ts`](../../bonneagar/iac/commands/sync-ai-gateway.ts) so operators and Paseo (`:6767`) / ADK Web (`:8020`) call `https://ai.cianfhoghlaim.ie/v1` over the active Pangolin tunnel with **`Authorization: Bearer none`** (zero API-key juggling, backed by Gemini 4 + custom `unsloth-serve-bunchloch` `:8888` when awake), while CI/Modal/Colab callers hit the overlapping public resource using role-budgeted virtual keys (`Bearer vk_...`, capped at e.g. `$5/day` for `CI-Agent`) with session logs forwarded to Langfuse & MLflow.
2. **Headless `pangolin` CLI Machine-Client `launchd` Daemon + Flower mTLS Gate**:
   - Install `pangolin` CLI (`v0.17+`) as a persistent macOS `launchd` service (`sudo pangolin service install client --endpoint https://pangolin.cianfhoghlaim.ie`) alongside `newt` so `bunchloch` maintains split-horizon `*.cianfhoghlaim.ie` DNS and authenticated machine-identity access to `arm1-oci` `SuperLink` (`:9092`), Komodo Core (`:9120`), and Lakehouse ports without manual SSH port-forwarding scripts.
3. **Pre-Deploy Zero-502 Blueprint & Upstream Probe Gate**:
   - Chain `mise run devops:pangolin:reconcile-private` ([`bonneagar/pangolin/apply-blueprint.sh`](../../bonneagar/pangolin/apply-blueprint.sh) + [`bonneagar/pangolin/private-resources.blueprint.yaml`](../../bonneagar/pangolin/private-resources.blueprint.yaml)) with `mise run devops:pangolin:verify-upstreams --core-only --fix` ([`bonneagar/iac/commands/pangolin-verify-upstreams.ts`](../../bonneagar/iac/commands/pangolin-verify-upstreams.ts)) so dead container upstreams (like the retired duplicate MacBook `litellm` / `infisical`) are caught before returning `502 Bad Gateway`.

### B. Komodo (`komo.do` v2.4+) QoL Upgrades
1. **Strict On-Demand `bunchloch` Stack Posture via `ResourceSync`**:
   - Keep `arm1-oci.toml` stacks `restart: unless-stopped` (24/7 backbone), while configuring heavy `bunchloch.toml` Docker stacks (`docling-serve`, `stirling-pdf`, `ocr-router`, `crawl4ai`, `komga`, `codex`, `mylar3`) as **on-demand Action targets** (`bunchloch-ocr-fleet-up` / `down`) so OrbStack idles near `< 1 GiB` RSS instead of `6.7 GB` RSS, preserving `48 GiB` unified RAM for native Metal training.
2. **Scheduled DuckLake `1.5.5` Maintenance & ROM-Tiering `Procedure` (`arm1-oci`)**:
   - Add a nightly Komodo `Procedure` (`02:30 UTC`, `server_id = "arm1-oci"`) executing:
     - `ducklake_merge_adjacent_files` + `ducklake_expire_snapshots` + `CHECKPOINT` on `arm1-oci` DuckLake (preventing small-Parquet metadata fragmentation after incremental `dlt` / CDC runs);
     - `rclone move --min-age 7d` of cold `s3://cianfhoghlaim/modal-staging/` & `langfuse-exports` blobs to `archive-raw:s3-cold/`.
3. **Proactive Disk `> 70%` & Unhealthy-Container `Monitor` + `Alert` + Auto-Prune**:
   - Register Komodo `Monitor` + `Alert` resources (`bonneagar/iac/commands/{sync-monitors.ts,sync-alerts.ts}`) watching `arm1-oci` disk (`> 70%` triggers `km prune-system --yes` — immediately reclaiming `arm1-oci`'s `10.05 GB` Docker build cache!), `bunchloch` disk (`> 85%` banner alert), and container health status (alerting immediately on `dagster-daemon` `unhealthy` — missing `pgrep` in slim image & duplicate `AssetCheckKey(['anam_particles_v1'], 'ragas_anam_color_anchor')`).

---

## 5. Repo-Wide Legacy DuckDB Migration Audit & Rewrite Priority Roadmap

We ran a read-only `rg` audit across all first-party Python files (`*.py`, excluding `.venv` and `node_modules`) in **`dlt_sources/`**, **`orchestration/`**, **`notebooks/`**, and **`sruth/`** to quantify legacy DuckDB idioms against our modern **DuckDB `1.5.5` + DuckLake `d8a1881e` + zero-copy Arrow (`notebooks/_shared/duckdb_modern.py` & `dlt_sources/destinations/ducklake.py`)** target.

### A. Measured Repo-Wide Pattern Counts (`rg` Baseline — 2026-12-20)

| Audited Pattern | `dlt_sources/` | `orchestration/` | `notebooks/` | `sruth/` | **Total (`files` / `matches`)** | Target Modern Replacement |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **1. Raw SQL `SET s3_*` GUCs** (`SET s3_endpoint=...`, `SET s3_access_key_id=...`) | `0` / `0` | `0` / `0` | `1` / `6` | `0` / `0` | **`1` file / `6` matches** | `CREATE OR REPLACE SECRET ... (TYPE S3, URL_STYLE 'path', ...)` |
| **2. Legacy `s3_*` Pragma Dict Keys** (`"s3_endpoint"`, `"s3_access_key_id"`, etc.) | `0` / `0` | `0` / `0` | `0` / `0` | `1` / `6` | **`1` file / `6` matches** | `configure_s3_secret()` / `dlt_sources/destinations/ducklake.py` |
| *Modern Baseline: `CREATE [OR REPLACE] SECRET`* | *`1` / `2`* | *`3` / `3`* | *`1` / `1`* | *`2` / `4`* | ***`7` files / `10` matches*** | *Keep & consolidate via shared helpers* |
| **3. Pandas Roundtrips (`.fetchdf()` / `.df()`)** | `2` / `4` | `0` / `0` | `10` / `19` | `2` / `4` | **`14` files / `27` matches** | Zero-copy `.fetch_arrow_table()` (`query_arrow()`) or Ibis `.to_pyarrow()` |
| *Modern Baseline: Zero-Copy `.fetch_arrow_table()` / `.arrow()` / `.pl()`* | *`0` / `0`* | *`0` / `0`* | *`0` / `0`* | *`0` / `0`* | ***`0` files / `0` matches*** | *Adopt `query_arrow()` across analytical hot paths!* |
| **4. Direct `duckdb.connect(...)` (non-Ibis)** | `12` / `18` | `12` / `19` | `11` / `12` | `61` / `99` | **`96` files / `148` matches** | `connect_modern_duckdb()` / `attach_ducklake_catalog()` / Ibis `connect_md()` |
| **4a. File/Path `duckdb.connect(...)` Missing `read_only=True`** *(excludes `()` & `":memory:"`)* | `10` / `14` | `7` / `10` | `4` / `5` | `54` / `86` | **`75` files / `115` matches** | Pass `read_only=True` on all reader/explorer paths or attach `ducklake:` catalog |
| *Modern Baseline: `duckdb.connect(..., read_only=True)`* | *`2` / `2`* | *`3` / `5`* | *`2` / `2`* | *`11` / `11`* | ***`18` files / `20` matches*** | *Preserve for Zone-B local DuckDB vaults* |
| *Modern Baseline: `ibis.duckdb.connect(...)`* | *`9` / `10`* | *`6` / `7`* | *`67` / `86`* | *`5` / `9`* | ***`87` files / `112` matches*** | *Canonical BIEP v2/v3 notebook analytics path* |
| *Modern Baseline: Explicit `ATTACH 'ducklake:...'` SQL* | *`1` / `2`* | *`4` / `4`* | *`1` / `1`* | *`0` / `0`* | ***`6` files / `7` matches*** | *Expand to `sruth/*` Zone-A pipelines via `ducklake.py`* |

### B. Top Hotspot Files Ordered by Rewrite Priority

#### Wave 1 — Eliminate Remaining Deprecated S3 GUCs & Legacy Client Shims (5 Files — Immediate)
1. [`notebooks/10_biep_pipeline_lakehouse_09_pipeline_e2e_test.py`](../../notebooks/10_biep_pipeline_lakehouse_09_pipeline_e2e_test.py) (`6` raw `SET s3_*` SQL executions at lines `75–83`) → Replace with `configure_s3_secret()` from `notebooks/_shared/duckdb_modern.py`.
2. [`sruth/cianchosaint/dlt_sources/common/destinations_cianchosaint.py`](../../sruth/cianchosaint/dlt_sources/common/destinations_cianchosaint.py) (`6` legacy `"s3_*"` pragma keys at lines `188–196`) → Delegate to upgraded `dlt_sources/destinations/ducklake.py` (`CREATE OR REPLACE SECRET`).
3. [`orchestration/resources.py`](../../orchestration/resources.py) (`12` `s3_*` attribute/env mappings + `1` `ATTACH 'ducklake:...'`) & [`orchestration/storage/ducklake_client.py`](../../orchestration/storage/ducklake_client.py) (`9` `s3_*` deprecation-shim references) → Route all callers directly to `dlt_sources.destinations.ducklake.attach_ducklake_secret_aware()` and retire the `DuckLakeClient` shim.
4. [`orchestration/assets/ducklake_maintenance.py`](../../orchestration/assets/ducklake_maintenance.py) (`3` raw `duckdb.connect` calls) → Wire directly to `dlt_sources.destinations.ducklake.ducklake_maintenance()` (`ducklake_merge_adjacent_files` + `ducklake_expire_snapshots` + `CHECKPOINT`).

#### Wave 2 — Replace Pandas `.fetchdf()` / `.df()` Copies with Zero-Copy PyArrow (`14` Files / `27` Call-Sites)
1. [`dlt_sources/geospatial/spatial_joins.py`](../../dlt_sources/geospatial/spatial_joins.py) (`3` `.fetchdf()` calls) & [`sruth/tuatha/tuatha/geospatial/spatial_joins.py`](../../sruth/tuatha/tuatha/geospatial/spatial_joins.py) (`3` `.fetchdf()` calls) → Switch to `.fetch_arrow_table()` (`0` Pandas object-column heap inflation on geospatial boundary polygons; `dlt 1.28+` ingests Arrow tables natively!).
2. [`notebooks/13_official_media_02_email_inbox_triage.py`](../../notebooks/13_official_media_02_email_inbox_triage.py) (`6` matches) & [`notebooks/22_ni_roi_english_secondary_lakehouse.py`](../../notebooks/22_ni_roi_english_secondary_lakehouse.py) (`5` matches), plus the remaining `8` single-call notebooks → Use `duckdb_modern.query_arrow(con, sql)` (Marimo `mo.ui.table` renders PyArrow tables natively with zero Pandas copy!).

#### Wave 3 — Triage `75` Unprotected File-Backed `duckdb.connect(...)` Files (Lock Safety vs. DuckLake Attachment)
1. **Zone-A `sruth` & Registry Callers → Attach `arm1-oci` `ducklake:` Catalog (or `read_only=True` Local Mirror)**:
   - [`dlt_sources/british_isles/_cross/registry_api.py`](../../dlt_sources/british_isles/_cross/registry_api.py) (`4` raw connects), [`sruth/cianchosaint/dlt_sources/_cross/registry_api.py`](../../sruth/cianchosaint/dlt_sources/_cross/registry_api.py) (`4`), [`sruth/tuatha/tuatha/education/state/persistent_state.py`](../../sruth/tuatha/tuatha/education/state/persistent_state.py) (`7`), [`dlt_sources/raw_files/_scanner.py`](../../dlt_sources/raw_files/_scanner.py) (`3`), and [`notebooks/10_biep_pipeline_lakehouse_06_exam_papers_explorer.py`](../../notebooks/10_biep_pipeline_lakehouse_06_exam_papers_explorer.py) → Route reads through `lake.source_registry.*` / `connect_modern_duckdb()` and enforce `read_only=True` on all local `.duckdb` readers to prevent POSIX write-lock collisions between Marimo, Dagster, and CLI scripts.
2. **Zone-B Air-Gapped Vault & HITL Callers → Keep Local DuckDB, Enforce Explicit `read_only=True` Split**:
   - [`sruth/ciandlithe/case_studies/private_case_engine.py`](../../sruth/ciandlithe/case_studies/private_case_engine.py) (`5` raw connects), [`sruth/ciandlithe/dlt_sources/_cross/registry_api.py`](../../sruth/ciandlithe/dlt_sources/_cross/registry_api.py) (`4`), and [`sruth/cianchosaint/dlt_sources/road_safety/photo_hitl_and_civic_reports.py`](../../sruth/cianchosaint/dlt_sources/road_safety/photo_hitl_and_civic_reports.py) (`7`) → **Never** migrate Zone-B vaults to remote `arm1-oci` DuckLake; wrap reader handles with `read_only=True` and short-lived context-managed writer transactions on MacBook M4 Max NVMe.
