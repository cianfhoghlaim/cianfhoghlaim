# Six-Plane Pooled Storage & Compute Architecture

> **Status:** Canonical architecture blueprint (2026-12-20, Phase 1–4 consolidated)  
> **Scope:** Placement, zero-egress encryption, provider-agnostic 20 TB archive bootstrap, `$280` Modal GPU burst allocation, `$171` PlanetScale `PS-5` cross-plane coordination ledger, Google Colab (AI Ultra) interactive GPU & pedagogical notebook plane (`notebooks/colab/`), Komodo v2.4+ vs. Docker Swarm orchestration verdict, 4-stage cross-plane handoff workflow, offload seams, and immediate reclamation across all 6 planes.  
> **Companion files:** [`deployment-choice.yaml`](../../deployment-choice.yaml), [`bonneagar/config/archive_storage.example.yaml`](../config/archive_storage.example.yaml), [`bonneagar/sql/planetscale_handoff_ledger.sql`](../sql/planetscale_handoff_ledger.sql), [`notebooks/colab/README.md`](../../notebooks/colab/README.md), [`notebooks/colab/_colab_bootstrap.py`](../../notebooks/colab/_colab_bootstrap.py), [`dlt_sources/destinations/gdrive_rclone.py`](../../dlt_sources/common/destinations/gdrive_rclone.py), [`dlt_sources/raw_files/external_drives.py`](../../dlt_sources/local/external_drives.py), [`bonneagar/scripts/backup-oci-to-mac.sh`](../scripts/backup-oci-to-mac.sh).

---

## 1. Executive Summary & Live Footprint Crisis

The Cianfhoghlaim platform pools **six distinct compute, coordination, interactive lab, and storage planes**. As of the 2026-12-20 read-only audit, local disk saturation on the MacBook M4 Max (`bunchloch`) is **critical (21 GiB free / 98% full)** and threatens Docker stability, swap, and local Metal ML/VLM workloads — while 20 TB of cold archive storage, `$280` of serverless Modal GPU credits, Google AI Ultra Colab GPU/TPU compute units (with native `/content/drive` zero-egress 20 TB mounting), and `$171` (~34.2 months) of PlanetScale `PS-5` Postgres credits are available to absorb heavy public compute, interactive prototyping, cross-plane coordination, and cold data.

| Plane | Host / Service | Capacity / Live Footprint (2026-12-20) | Live RAM / Compute | Docker / Billing Posture | Canonical Role |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Plane 1 — Hot Metal GPU & Zero-Egress Edge** | **MacBook M4 Max (`bunchloch`)** (48 GiB unified, 1 TB SSD, Apple Metal/MPS/ANE) | **881 GiB / 926 GiB / 21 GiB free (98% full)** (`/System/Volumes/Data`) | Active ~15.5 GiB, Inactive ~15.8 GiB, Wired ~5.0 GiB, Compressor ~9.5 GiB, Free ~1.25 GiB | 38 images (**41.57 GB**), 15 running / 23 exited containers, 27 vols (944 MB), build cache (**5.52 GB**); OrbStack VM capped at **15.66 GiB / 16 CPUs** (~6.7 GB host RSS) | Local dev, interactive `marimo`, **100% of `zero_egress_vault` & personal inference/LoRA** (`llama-server -ngl 99` Gemma 4 on `127.0.0.1:8888`, PhotoKit/`osxphotos`), opportunistic AC-powered Metal queue draining |
| **Plane 2 — 24/7 Hot Control & CPU Prep Plane** | **`arm1-oci`** (4 ARM Ampere cores, 24 GB RAM, 200 GB SSD, CPU-only, 24/7) | **139 GB / 194 GB / 56 GB free (72% used)** (`/dev/sda1`) | **8.0 GiB / 23 GiB / 14 GiB available** (0B swap) | 33 images (**40.25 GB**), **34 running** / 2 exited containers, 47 vols (9.70 GB), build cache (**17.57 GB, 10.05 GB reclaimable**) | Always-on Komodo Core (`:9120`), Dagster (`:3335`), 4 private Postgres clusters, Garage S3 hot buckets (`:3900`), Lance/DuckLake/Iceberg, MLflow tracking UI/DB, Infisical, Stage B 24/7 CPU text/PDF/TEI sharding |
| **Plane 3 — 20 TB Cold / Archive Storage** | **20 TB Google Drive (AI Ultra)** behind provider-agnostic `rclone` (`gdrive` \| `onedrive` \| `external_hdd` \| `s3_garage`) | **20 TB** cold/bulk capacity | N/A | Included in AI Ultra (`$0` incremental) | Stage A direct raw ingestion (0 B MacBook SSD), cold PDFs, raw media libraries, MLflow multi-GB weights/checkpoints, retired backups, and **`rclone crypt`** zero-knowledge off-site vault backups |
| **Plane 4 — Serverless Burst GPU Plane** | **Modal Serverless GPU** (`L4`, `L40S`, `A100-80GB`, `H100`) | Ephemeral container NVMe (`/tmp`) + `modal.Volume("hf-model-cache")` & `ephemeral-checkpoints` | Per-second burst GPUs (`24 GB`–`80 GB` VRAM, native `bf16`) | **`$280.00` credits** (**124 planned GPU hrs**, `$0` idle cost; unpinned region) | Stage C1 **Zone-A `public` ONLY** heavy GPU fan-out: 14 GB+ British Isles PDF VLM/OCR + 768-d `EmbeddingGemma-2` backfills, 50k-line public Celtic HTR `gemma-4-26B-A4B` / `E4B` / `PyLaia` training, FIBO batch generation |
| **Plane 5 — Cross-Plane Coordination & Zone-A Catalog** | **PlanetScale `PS-5` Postgres** (`eu-west-3.pg.psdb.cloud`, DB `bunchloch`, single-node ARM & Intel) | **`10 GB` SSD** (+ 2× backup storage); target **`< 6 GB`** used | **`1/16 vCPU`, `512 MB` RAM**; `:6543` PgBouncer & `:5432` direct (`?sslmode=verify-full`) | **`$171.00` credits @ `$5/mo` = ~34.2 months runway** (`100 GB/mo` egress included; target `< 20 GB/mo`) | 24/7 TLS internet-reachable `handoff_ledger` (`dataset_shards`, `processing_leases`, `artifact_manifests`), `codeolas` GHA store, `ducklake_public` pointer catalog (`data_inlining=False`), low-write edge schemas — **zero `arm1-oci` public ports** |
| **Plane 6 — Interactive Cloud GPU & Pedagogical Lab** | **Google Colab (AI Ultra)** (`notebooks/colab/`, `L4` / `A100` / TPU + `google.colab.drive` & `userdata`) | Native `/content/drive` mount over 20 TB `archive-raw` (`MyDrive/cianfhoghlaim_raw/public/...`) | Interactive `L4` / `A100` GPU & TPU runtimes (`bf16` native) | Included AI Ultra compute units (`$0` Drive mount egress; preserves `$280` Modal pool) | Stage C3 **Zone-A `public` ONLY** exploratory/explanatory `.ipynb` curriculum (`00`–`05`), interactive Unsloth Gemma 4 Vision HTR prototyping (`<4 hr`), and live `PS-5` ledger inspection (`assert_colab_zone_a_only()` enforced) |

### Live Operational Issues Detected (Phase 1 Baseline)
- **MacBook disk critical:** Only **21 GiB free (98% full)**; target **>=150 GB SSD free** and **>=30 GB RAM free** during local ML/VLM runs.
- **Measured top disk consumers:**
  - *MacBook outside `dev/` (~116 GB):* `~/Documents` **42 GB** (`iphone` = 41 GB), `~/Pictures` **42 GB** (Photo Booth Library 31 GB + Photos Library 11 GB), `~/Downloads` **25 GB**, `~/Desktop` **7.0 GB**, plus `~/dev/OneDrive_Cache_Backup` **24 GB**.
  - *MacBook `~/dev/stedding/` (45 GB total; symlinked at `cianfhoghlaim/stedding`):* `downloads` **14 GB** (`british_isles` 14 GB), `comics` **6.3 GB**, `dlithe_vault` **5.2 GB** *(sensitive)*, `backups` **4.1 GB**, `repos` **3.5 GB**, `education` **2.1 GB**, `stedding` **1.6 GB** *(nested duplicate)*, `comic_captures` **1.4 GB**, `gsoc` **1.3 GB**, `dev` **1.3 GB**, `reference_examples` **920 MB**, `cheiltis_context` **799 MB**, `teanga` **426 MB**, `chosaint_vault` **398 MB** *(sensitive)*, `identity` **338 MB** *(sensitive)*, `web` **297 MB**, `gemini_hackathon_data` **241 MB**, `hmgcc` **227 MB**, `instagram-*` **219 MB**, `lakehouse` **73 MB** (`74 MB` logical across staging DuckDBs; largest: `case_studies.duckdb` 18M, `cianfhoghlaim_research.duckdb` 16M; Track 4 hot subset ~30 MB), `photos_export` **2.3 MB**.
  - *MacBook `~/dev/cianfhoghlaim/` (50 GB total):* `docs/BitCraftPublic` **15 GB**, `.git` **8.3 GB**, `.cocoindex_code` **7.1 GB**, `sruth/tuatha` **6.7 GB** (`target/` Rust build cache = **5.4 GB**), `node_modules` **3.2 GB** + `web/node_modules` **1.4 GB**, `.venv` **3.1 GB**, `sruth/gemini_hackathon` **1.4 GB**, `web/apps/cianfhoghlaim-nua` **1.1 GB**, `.mypy_cache` **978 MB**, `docs/research` **901 MB**. Read-only `~/dev/leabharlann/` is **3.4 GB**. ML caches: `~/.cache/huggingface` **6.3 GB**, `~/.unsloth` **3.5 GB**.
  - *`arm1-oci` top consumers:* `/srv/stedding` **21 GB** (`downloads` 14 GB, `education` 2.2 GB, `gsoc` 1.3 GB, `reference_examples` 934 MB, `cheiltis_context` 804 MB), `/home/ubuntu` **16 GB**, `/opt/backup` **12 GB** (Aug 2026 pangolin/system backups), `/srv/git` **1.9 GB**.
- **Container & daemon anomalies:** Duplicate `infisical-{backend,db,redis}` (~740 MiB active RAM) running on MacBook alongside canonical `arm1-oci` Infisical; local `litellm` stuck in `Restarting (2)` crash loop on MacBook; remote `dagster-daemon` `Up 44 hours (unhealthy)` on `arm1-oci`.

```mermaid
flowchart TB
    subgraph Cold["Plane 3: 20 TB Archive (rclone)"]
        RAW["archive-raw (Zone-A public bulk)"]
        CRYPT["archive-crypt (AES/XSalsa20 zero-knowledge)"]
    end

    subgraph PS5["Plane 5: PlanetScale PS-5 ($171 / ~34.2 mo)"]
        LEDGER["handoff_ledger (shards, leases, manifests)"]
        PUBCAT["codeolas + ducklake_public (data_inlining=False)"]
    end

    subgraph OCI["Plane 2: arm1-oci (24/7 CPU, 24 GB RAM / 200 GB SSD)"]
        STAGEB["Stage A/B: Dagster (:3335) + CPU Sharding"]
        HOT["4 Private PG Clusters + Garage S3 (:3900) + DuckLake/Lance + Komodo Core (:9120)"]
    end

    subgraph Modal["Plane 4: Modal Serverless GPU ($280 / 124 hrs)"]
        C1["Stage C1: L4 / L40S / A100 / H100 (PUBLIC ONLY, no crypt keys)"]
    end

    subgraph Colab["Plane 6: Google Colab AI Ultra (notebooks/colab/)"]
        C3["Stage C3: Interactive L4 / A100 / TPU + /content/drive (PUBLIC ONLY, no crypt keys)"]
    end

    subgraph Mac["Plane 1: MacBook M4 Max Metal (48 GB / 1 TB)"]
        C2["Stage C2: Host Metal launchd + Gemma 4 (:8888) + Unsloth/PhotoKit"]
        VAULT["Zone-B: dlithe_vault (5.2G), chosaint_vault (398M), identity (338M), Photos"]
    end

    STAGEB -->|"Stage A/B raw & .tar.zst shards"| RAW
    STAGEB -->|"Register READY_FOR_GPU"| LEDGER
    LEDGER <-->|"PgBouncer :6543 SKIP LOCKED"| C1
    LEDGER <-->|"PgBouncer :6543 public shards"| C3
    RAW <-->|"Pull shards / push >50MB weights"| C1
    RAW <-->|"Zero-egress /content/drive mount"| C3
    C1 -->|"Presigned Parquet/768d vectors"| HOT
    VAULT -->|"Mandatory ZeroEgress local Metal"| C2
    VAULT <-->|"Client-side rclone crypt ONLY"| CRYPT
    LEDGER <-->|"Optional AC-idle public or crypt leases"| C2
    HOT -->|"Stage D promote + nightly pg_dump/restic"| CRYPT
```

---

## 2. 5-Plane Compute & Storage Placement Matrix Across Every `sruth` & Pipeline

| Workload / `sruth` | Plane 1: MacBook M4 Max (48 GB Metal) | Plane 2: `arm1-oci` (24 GB CPU, 24/7) | Plane 3: 20 TB Archive (`rclone` / `crypt`) | Plane 4: Modal GPU (`$280` Burst) | Plane 5: PlanetScale `PS-5` (`$171` PG) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **(a) Education & Phase 6 Oral Audio** (`oideachais`, Track 1 BIEP, `leabharlann` OER) | Local dev, interactive `marimo` notebooks, stage-2 local GGUF inference (`llama-swap`), opportunistic Metal steal when on AC. | Stage A/B PDF preflight/sharding; `dagster-unified`/`daemon`, `lakehouse-*` (Iceberg/Lakekeeper, Cognee, Graphiti, FalkorDB, Memgraph, LanceDB viewer, Garage), `changedetection`, `adk-web`, `paseo`, `hono-api-staging`. | Cold/raw PDFs (`british_isles` **14 GB**, `education` **2.2 GB**, `leabharlann` snapshot) + curriculum SFT `.gguf`/checkpoints in **`archive-raw`** (public OER). | **Primary burst:** `L4`/`L40S` full 8-subnation PDF OCR (`docling` + `olmOCR-2-7b`/`dots-ocr`) + 768-d `EmbeddingGemma-2` (`bf16`) backfill (`$47.50`) + `H100`/`L4` 6-Celtic SFT & Whisper/Wav2Vec2 evals (`$48.20`). | `handoff_ledger` shard leases + `ducklake_public` catalog pointers (`data_inlining=False`) + read-only Cloudflare Hyperdrive views. |
| **(b) Celtic HTR (`ciancheiltis`, Track 2: 50k+ lines)** | **Stage-2 private adaptation:** `finetune_unsloth_local.py` (`r=8..16`, `$0`) on personal `lc_exam_ipad` slices + `hitl_reviews.duckdb` (**1.8 MB**). | Hosts promoted `s3://lance/ciancheiltis/track2_htr_chunks_768d` vectors & Dagster sensor orchestration. | Versioned public `images/`, `pylaia/`, `huggingface/*.parquet` shards in `archive-raw:`; personal `lc_exam_ipad` crops in **`archive-crypt:`**. | **Stage-1 public base ($115.80):** `H100`/`A100-80GB`/`L40S`/`L4` on `PUBLIC_ORIGINS = {"duchas_cbes", "hidden_heritages"}` (`gemma-4-26B-A4B` `r=64` Vision QLoRA, `gemma-4-E4B`, `PyLaia`, CER/WER sweeps). | Tracks public `track2_htr` shard states & CER/WER `artifact_manifests` (**never** private `lc_exam_ipad` paths). |
| **(c) Public `tuatha` MMO, `codeolas` & Track 4 Public `sruth`s** | Local Rust/PixiJS/Babylon.js dev (`cargo clean` 5.4 GB `target/` when idle). | Stage B HTML/TEI parsing, `hydrate_track4_sruth.py` promotion to DuckLake + `track4_sruth_chunks_768d`. | Completed FIBO/PBR packs (`archive-raw:media/fibo/`) & raw `codeolas` HTML bodies. | **Burst ($39.30):** `L40S`/`L4` batch `fibo`/`flux2-dev` LC apparatus diagrams, 8-realm Tuatha PBR textures, public `cianchosaint_politics` / `tuatha_atlas` / `deep_research` embeddings & RAGAS. | **`codeolas`** schema for every-6h GitHub Actions hydration + `tuatha_fibo` / `track4_sruth` shard leases. |
| **(d) Defence / Policing (`cianchosaint` Vault)** | **100% Zero-Egress local Metal:** Tier-3 Unsloth Gemma 4 (`:8888`) on `stedding/chosaint_vault` (**398 MB**). *(Only public electoral tables in `british_isles_politics.duckdb` may enter Zone-A.)* | Control-plane code only. **Zero raw vault files or cloud egress.** | **Mandatory `archive-crypt`** for off-site backup of `chosaint_vault` (398 MB) & `identity` (**338 MB**). | **HARD-FORBIDDEN** (`ZeroEgressViolationError` + DB `chk_zero_egress_modal` + no `crypt` keys). | **FORBIDDEN** for vault filenames/PII/text (air-gapped queues stay in local MacBook DuckDB). |
| **(e) Civil Suit / Legal (`ciandlithe` Vault)** | **100% Zero-Egress local Metal:** on-demand local OCR (`docling`/`ocr-router`) + local Gemma 4 (`:8888`) on `stedding/dlithe_vault` (**5.2 GB**). | **Do NOT store raw vault files.** | **Mandatory `archive-crypt`** for `dlithe_vault` (5.2 GB), `stedding/backups` (**4.1 GB**), and personal legal docs. | **HARD-FORBIDDEN** (`ZeroEgressViolationError`). | **FORBIDDEN** (100% local MacBook DuckDB). |
| **(f) Personal Media & Track 3 Apple Photos** | **100% local Metal** (`paddleocr`/`dots-ocr`/Gemma 4 `:8888` on local-on-disk HITL candidates; `metadata_index.duckdb` **2.3 MB**). Active comic VLM batches on demand. | Optional lightweight `webdav-ipad` (off when idle); hot `media_comics.duckdb` (**1.8 MB**) catalog only. Do **not** store raw media libraries. | **Primary home (`archive-crypt` mandatory for personal media):** `~/Documents/iphone` (41 GB), `~/Pictures` (42 GB), `~/Downloads` media (~15–20 GB), `OneDrive_Cache_Backup` (24 GB), `stedding/comics` (6.3 GB) + `comic_captures` (1.4 GB). | **HARD-FORBIDDEN** for personal Photos (`cloud_egress_allowed: false`) & private media. | **FORBIDDEN** for personal Photos (`metadata_index.duckdb` stays strictly on MacBook). |
| **(g) ML Training, VLMs & MLflow/Logs** | Interactive `<2 hr` 3B–7B / stage-2 private LoRA runs, active weights (`~/.cache/huggingface` 6.3 GB, `~/.unsloth` 3.5 GB). Keep **>=30 GB RAM** & **>=150 GB SSD** free. | **Tracking server only:** `mlflow` (1.71 GiB RAM, `lakehouse-postgres:5432/mlflow`) scalar params/metrics/UI; zero multi-GB weight hoarding on 200 GB SSD. | **Primary weight/checkpoint archive:** LoRA adapters, merged safetensors, quantized `.gguf` exports, inactive HF/FLUX weights, cold Dagster/Langfuse logs. | **Primary `13B+` / `26B-A4B` training & large eval sweeps** using shared `modal.Volume("hf-model-cache")`. | Stores `mlflow_run_id`, `modal_cost_usd_est`, `output_sha256`, and `cold_archive_uri` pointers in `artifact_manifests`. |

### Zero-Egress Air-Gap & LLM Routing Rules
- **Tier 1 (AI Studio / AI Ultra `gemini-4-neon/carbon/hydrogen-aistudio`) & Tier 2 (Vertex AI):** Default path via `agents/adk/litellm_agent.py` (`make_litellm_agent()` + `MODEL_REGISTRY`) for **public education**, curriculum synthesis, cross-lingual comparison, Track 4 public research, and non-sensitive agentic workflows. **STRICTLY FORBIDDEN** for `dlithe_vault`, `chosaint_vault`, `identity`, personal `stedding/` exports, personal `lc_exam_ipad` handwriting, or Apple Photos media.
- **Tier 3 (Local Unsloth Studio Gemma 4 on `:8888`, `gemma-4-26b-a4b` / `E4B`):** Mandatory for all `zero_egress_vault` workloads. Enforced programmatically by `enforce_zero_egress_llm_route()` (`agents/adk/tools/infra_and_document_tools.py:41-64`), which raises `ZeroEgressViolationError` on any non-local endpoint (and must be called inside every Modal entrypoint and Dagster Pipes launcher).
- **`leabharlann/`:** Read-only research corpus worktree (3.4 GB) — **never mutate or delete**.
- **Track 3 Apple Photos:** `stedding/photos_export/manifest.json` indexes **23,531** non-hidden/non-shared items (**4** local on disk, **23,527** iCloud-only stubs; 11,436 screenshots, 202 videos) with `include_gps: false`, `images_copied: false`, `cloud_egress_allowed: false` in `metadata_index.duckdb` (**2.3 MB**). Originals remain in iCloud/local library and must never hit a 3rd-party cloud unencrypted.

---

## 3. Provider-Agnostic Archive Contract (Plane 3)

Do **not** reinvent the sync layer. Generalize the existing Google Drive substrate while preserving backward compatibility:

- **`dlt_sources/destinations/gdrive_rclone.py`** (lines 1–442): Already provides `RcloneBlobConfig`, `RcloneBlobDestination`, `RcloneRunReceipt`, `RcloneVerifyReceipt`, `DEFAULT_MACOS_EXCLUDES`, `DEFAULT_TIMEMACHINE_NOISE_EXCLUDES`, and `DEFAULT_VAULT_EXCLUDES`. Registered in `dlt_sources/destinations/__init__.py:108-109` as `gdrive_rclone` and `raw_blob_gdrive` (keep as aliases).
  - *Google-Drive coupling to parameterize:* env vars `CIANFHOGHLAIM_GDRIVE_REMOTE` / `CIANFHOGHLAIM_GDRIVE_RAW_ROOT` (lines 75–78), unconditional `--drive-chunk-size` (lines 247–248) and `--drive-stop-on-upload-limit` (lines 254–255), and lack of `rclone crypt` wrapper support.
- **`dlt_sources/raw_files/external_drives.py`** (lines 1–590) + **`_external_drives.example.yaml`** (lines 1–33): Zero-local-copy `/Volumes/*` manifest scanner emitting `external_drive_volumes`, `external_drive_manifest`, and `external_drive_sync_runs` under `raw_external_drives.*`, with `sensitivity_tier: "public" | "personal" | "vault_local_only"` and `is_cloud_excluded()`.
  - *Coupling to generalize:* rename/alias output columns `gdrive_remote_path` (line 266) and `gdrive_uri` (line 339), and distinguish plaintext cloud from client-side-encrypted `archive-crypt` for `vault_local_only`.
- **`orchestration/defs/1_ingestion/external_drives/__init__.py`** (lines 1–173): Layer 1 Dagster wrapper (`raw_external_drive_inventory`, `raw_external_drive_gdrive_sync`, `raw_external_drive_gdrive_verify_check`, `external_drive_mount_sensor`).

### Canonical `rclone` Remote Naming: `archive-raw` vs. `archive-crypt`
- **`archive-raw`:** Base provider remote for public & low-risk bulk data (`gdrive`, `onedrive`, local `/Volumes/<hdd>/cianfhoghlaim_archive`, or S3 Garage `http://lakehouse-garage:3900`).
- **`archive-crypt`:** Zero-knowledge client-side encrypted overlay (`type = crypt`, wrapping `remote = archive-raw:<root>/encrypted`) with:
  - `filename_encryption = standard`
  - `directory_name_encryption = true`
  - Keys (`password` + `password2` salt) stored **only** in Infisical (`infisical://dev-baile/archive-storage/rclone_crypt_password`, `infisical://dev-baile/archive-storage/rclone_crypt_salt`) and local macOS `~/.locket/` / `stedding/credentials/` (`0600`) — **never** in cloud, Modal secrets, Git, or LLM context.

### Provider Profile Matrix (Zero Lock-In)

| `provider` | `rclone` backend | Provider-specific flags (gated on `provider`) | Default remote target |
| :--- | :--- | :--- | :--- |
| `gdrive` | `drive` | `--drive-chunk-size 128M`, `--drive-stop-on-upload-limit`, `--tpslimit 10 --tpslimit-burst 20` | `archive-raw:cianfhoghlaim_raw` |
| `onedrive` | `onedrive` | `--onedrive-chunk-size 100M`, `--tpslimit 8` | `archive-raw:cianfhoghlaim_raw` |
| `external_hdd` | `local` / `alias` | No rate limits; `--checksum` on verify | `/Volumes/<label>/cianfhoghlaim_archive` |
| `s3_garage` | `s3` (Garage v2) | `--s3-provider Other --s3-chunk-size 64M --s3-no-check-bucket` | `archive-raw:archive` (requires `archive` & `backrest` buckets in `garage_init.py`) |

### Sensitivity & Encryption Gate

| `sensitivity_tier` | Workloads | `external_hdd` / local `s3_garage` | 3rd-party cloud (`gdrive`, `onedrive`, external S3) |
| :--- | :--- | :--- | :--- |
| `public` | Public BIEP PDFs, open datasets, reproducible media | Allowed (`archive-raw`) | Allowed (`archive-raw`) |
| `personal` | Apple Photos exports, general personal archives, personal handwriting, private training artifacts | Allowed (`archive-raw`) | **Mandatory `archive-crypt`** (client-side AES/XSalsa20) |
| `vault_local_only` | `ciandlithe` (`dlithe_vault/`), `chosaint_vault/`, `identity/`, `.gnupg/`, `*.key`/`*.pem` | Encrypted at rest only (`restic` / APFS FileVault / `archive-crypt`) | **HARD-BLOCKED by default** (explicit `--allow-crypt-vault` override only for `archive-crypt`; never `archive-raw`) |

### Proposed `deployment-choice.yaml` Block
Add top-level `archive_storage:` (plus `modal_burst:`) alongside `enabled_stacks:` (`deployment-choice.yaml:112-140`):

```yaml
archive_storage:
  enabled: true
  provider: gdrive                 # gdrive | onedrive | external_hdd | s3_garage
  remote_name: archive-raw         # canonical rclone remote alias
  remote_root: cianfhoghlaim_raw
  crypt:
    enabled: true                  # mandatory true for 3rd-party clouds with personal/vault data
    remote_name: archive-crypt     # wraps archive-raw:<remote_root>/encrypted
    filename_encryption: standard
    directory_name_encryption: true
    secret_ref: infisical://dev-baile/archive-storage/rclone_crypt_password
    salt_ref: infisical://dev-baile/archive-storage/rclone_crypt_salt
  local_hdd:
    mount_path: /Volumes/merged_harddrives  # used when provider == external_hdd
  s3_garage:
    endpoint: http://lakehouse-garage:3900
    bucket: archive
  retention:
    oci_local_days: 7              # matches bonneagar/scripts/backup-oci-to-mac.sh line 67
    archive_daily_days: 14
    archive_weekly_weeks: 8
    archive_monthly_months: 12
    archive_yearly_years: 3
```

**Backward-compatible env overrides:** `CIANFHOGHLAIM_ARCHIVE_PROVIDER`, `CIANFHOGHLAIM_ARCHIVE_REMOTE` (fallback: `CIANFHOGHLAIM_GDRIVE_REMOTE`), `CIANFHOGHLAIM_ARCHIVE_ROOT` (fallback: `CIANFHOGHLAIM_GDRIVE_RAW_ROOT`), `CIANFHOGHLAIM_ARCHIVE_CRYPT_REMOTE`.

---

## 4. Pre-Deployment Bootstrap Flow ("Pick Your Archive Provider First")

A new operator selects and verifies their archive provider **before** deploying `arm1-oci` or lakehouse stacks (`mise run devops:oci:data-services:up` or `mise run lakehouse:up`). Wire these 4 tasks in `mise.toml`, delegating to existing `raw:drive:*` (`mise.toml:2504-2526`), `secrets:google-oauth` (`mise.toml:2397`), `data:lakehouse:backup-to-mac` (`mise.toml:579`), and `scripts/import_google_oauth_client.py`:

| Command | Phase | Behavior |
| :--- | :--- | :--- |
| **`mise run archive:bootstrap`** | Pre-deploy | Reads `deployment-choice.yaml` (or prompts `gdrive \| onedrive \| external_hdd \| s3_garage`), checks `rclone` binary, configures `[archive-raw]` (OAuth helper for `gdrive`, interactive `rclone config` for `onedrive`/`s3_garage`, mount path check for `external_hdd`), generates `[archive-crypt]`, and stores keys in Infisical `/archive-storage/*` + `stedding/credentials/` (`0600`). |
| **`mise run archive:verify`** | Pre-deploy smoke test | Writes a 1 KB canary via `archive-raw` (and `archive-crypt` when enabled), confirms ciphertext on `archive-raw` does not match plaintext, runs `rclone check --one-way`, and deletes the canary. |
| **`mise run archive:sync -- <src> <tier:public\|personal>`** | Day-2 offload | Wraps `rclone copy` with provider-specific flags, `--fast-list`, `--skip-links`, and `DEFAULT_VAULT_EXCLUDES`; automatically routes `personal` through `archive-crypt:`. Extend `bonneagar/scripts/backup-oci-to-mac.sh` to push `stedding/backups/oci/<YYYY-MM-DD>/` → `archive-crypt:backups/oci/<YYYY-MM-DD>/` (7d local on MacBook; 14d / 8w / 12m / 3y in archive). |
| **`mise run archive:mount`** | Day-2 read-only triage | Optional FUSE mount (never primary hot DB), following `bonneagar/komodo/stacks/storage-r2.toml` (lines 1–58): `rclone mount archive-crypt: /Volumes/cianfhoghlaim_archive --vfs-cache-mode writes --read-only`. |

For parity audits after sync:
```bash
rclone check --one-way <src> <remote> --checkers 16 --fast-list
```

---

## 5. Plane 4: `$280` Modal Serverless GPU Architecture & Code Drift Fixes

### Per-Second Reference Rates & Guardrails
Keep functions **unpinned by region** (avoids Modal's `1.15×–1.75×` region multiplier) and avoid `snapshot=True` paused sandboxes (paused snapshots accrue storage billing). "All-in `$/hr`" below includes ~12% CPU/RAM container overhead:
- **`L4` (24 GB, Ada SM89 native `bf16`):** `$0.74/hr` base → **`~$0.85/hr` all-in** (`EmbeddingGemma-2`, `olmOCR-2-7b` / `dots-ocr` / `docling`, `PyLaia`, Whisper/Wav2Vec2 ASR, RAGAS).
- **`L40S` (48 GB, Ada SM89 native `bf16`):** `$1.99/hr` base → **`~$2.20/hr` all-in** (`gemma-4-E4B` Vision QLoRA, 50k-line VLM CER/WER sweeps, FIBO / `flux2-dev` batch generation).
- **`A100-80GB`:** `$2.69/hr` base → **`~$3.00/hr` all-in**.
- **`H100` (80 GB):** `$4.29/hr` base → **`~$4.75/hr` all-in** (reserved strictly for `unsloth/gemma-4-26B-A4B-it` Vision/Text `QLoRA r=16..64` at `4096` context).

### `$280.00` Modal GPU Credit Allocation Table (Zone-A Public Workloads Only)

| Pipeline / `sruth` | Concrete Burst Workload | Modal GPU Breakdown | Planned Hours | Budget (USD) | Why Modal Instead of MacBook M4 Max (48 GB) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Track 1 — Education** (`cianfhoghlaim` + public `leabharlann` OER) | Full 14 GB+ 8-subnation (`ie`, `eng`, `ni`, `sct`, `wls`, `im`, `je`, `gg`) exam/syllabus PDF OCR (`docling` + `olmOCR-2-7b` / `dots-ocr` on math/diagrams) + 768-d `google/embeddinggemma-2` (`bf16`) bulk backfill | `L4` (30h) + `L40S` (10h) | **40 hrs** | **`$47.50`** | Parallel `@app.function.map` fan-out clears multi-day local OCR/embedding queues in `<2 hours` with zero MacBook SSD or thermal pressure. |
| **Track 2 — Public Celtic HTR** (`ciancheiltis`: 50k-line `duchas_cbes` `ga` + `hidden_heritages` `gd`/`ga`) | 1. `unsloth/gemma-4-26B-A4B-it` Vision QLoRA (`r=64`, `finetune_vision_layers=True` per `meaisinfhoghlaim/training/local/unsloth_config.py:293`)<br>2. `gemma-4-E4B` edge Vision QLoRA + full test-split CER/WER & `diplomatic_vs_caighdean_delta` benchmark sweeps<br>3. Classical `PyLaia` line-HTR baseline training | `H100` (12h) + `A100-80GB` (10h) + `L40S` (10h) + `L4` (8h) | **40 hrs** | **`$115.80`** | Vision-encoder + `r=64` QLoRA on 26B-A4B exceeds comfortable M4 Max 48 GB batch/throughput limits; produces flagship public Celtic HTR checkpoints & real CER/WER metrics (`scripts/hydrate_track2_htr.py:22`). |
| **Irish / Celtic Curriculum LLM & Phase 6 Oral Audio** | `meaisinfhoghlaim/training/modal_finetune/finetune_irish.py` (`unsloth/gemma-4-26B-A4B-it` `r=16..32` 6-Celtic-language curriculum SFT) + `whisper-large` / `wav2vec2-irish` oral pronunciation evaluation batches | `H100` (8h) + `L4` (12h) | **20 hrs** | **`$48.20`** | 8h `H100` completes full multi-epoch 26B-A4B SFT + quantized `Q4_K_M` `.gguf` export ready for local `llama-swap` serving on MacBook. |
| **Track 4 — Public `tuatha` Assets & Public `sruth` Research** | Batch `fibo` / `flux2-dev` 2D LC syllabus apparatus diagrams & 8-realm Tuatha PBR textures (`meaisinfhoghlaim/media_studio/fibo/assets.py`) + public `cianchosaint_politics` / `tuatha_atlas` / `deep_research` embedding & RAGAS sweeps | `L40S` (14h) + `L4` (10h) | **24 hrs** | **`$39.30`** | Burst-renders static curriculum/game asset packs once to 20 TB archive so local diffusion daemons stay off on MacBook. |
| **Safety Buffer & Ephemeral Scratch (~10.4%)** | Cold-start variance, transient `modal.Volume` storage between runs, pre-release re-runs (enforce spend alerts at `$100` / `$200` / `$250`) | Reserve | — | **`$29.20`** | Prevents mid-training preemption from credit exhaustion. |
| **TOTAL** | | | **124 GPU hrs** | **`$280.00`** | |

### Two-Stage Celtic HTR Privacy Split & Cryptographic Exclusion of Modal
1. **Two-Stage Track 2 HTR Split:** Train the base 50k-line Celtic HTR model on **Modal** strictly over `PUBLIC_ORIGINS = {"duchas_cbes", "hidden_heritages"}` (`scripts/hydrate_track2_htr.py:56`). Pull the finished public adapter/GGUF to MacBook M4 Max, and run **Stage-2 personal `lc_exam_ipad` LoRA adaptation locally on M4 Max Metal** via `meaisinfhoghlaim/training/modal_finetune/finetune_unsloth_local.py` (`QLoRA r=8..16`, `$0`, zero cloud egress). All `dlithe_vault` (5.2 GB), `chosaint_vault` (398 MB), `stedding/identity/` (338 MB, per `agents/adk/apps/operator_hub/agent.py:51`), and Track 3 Apple Photos (`23,531` items) remain **100% on MacBook M4 Max Metal**.
2. **Cryptographic Defense-in-Depth (`cianfhoghlaim-modal-burst` secret):** Provision `modal.Secret.from_name("cianfhoghlaim-modal-burst")` with **ONLY**:
   - Scoped PlanetScale `PS-5` TLS credentials (`modal_worker` Postgres role restricted to `sensitivity_tier = 'public'` rows in `handoff_ledger`).
   - Scoped `archive-raw` `rclone` credentials (`cianfhoghlaim_raw/public/...`) and/or short-TTL presigned Garage S3 URLs.
   - **NEVER `archive-crypt` keys (`rclone_crypt_password` / `salt`)** — Modal containers are cryptographically incapable of decrypting any `personal` or `vault_local_only` data.
3. **Warm Weight Cache & Split-Sink Output:** Use one shared `modal.Volume("hf-model-cache")` so 15–50 GB base weights download only once, and `modal.Volume("ephemeral-checkpoints")` (`save_total_limit=2`, deleted on run completion after SHA-256 verification) for preemption recovery. Push heavy artifacts (`>50 MB` weights/GGUFs/FIBO packs) directly to `archive-raw:public/ml/...` and compact queryable Parquet/768-d vectors via presigned URL to `arm1-oci` Garage S3.

### Existing Modal Bugs & Code Drift to Fix Before Dispatching Jobs

| Existing Repo Path | Current State | Concrete Bug / Drift to Fix |
| :--- | :--- | :--- |
| `meaisinfhoghlaim/training/modal_finetune/finetune_irish.py:1-407` | App `"irish-llm-finetune"` (`gpu="H100"`, 8h) + `evaluate_model` (`gpu="A10G"`, 1h) for `unsloth/gemma-4-26B-A4B-it` (`QLoRA r=16`) | 1. **`fp16=True` overflow bug (line 245):** Gemma 4 overflows in `fp16`; switch to `bf16=True, fp16=False`.<br>2. **200 GB SSD disk-bomb bug (line 281):** `mlflow.log_artifact(f"{output_dir}/final")` uploads multi-GB weights into `arm1-oci` Garage S3 (`s3://mlflow-artifacts/`) instead of pushing weights to 20 TB `archive-raw:` and logging only scalar metrics + `cold_archive_uri` to MLflow.<br>3. Uses Python `3.11` container image (line 53) instead of monorepo `3.12`. |
| `meaisinfhoghlaim/training/modal_finetune/embed_batch.py:1-441` | App `"curriculum-embeddings"` (`gpu="T4"`) running `google/embeddinggemma-2` | 1. **`gpu="T4"` dtype bug (lines 80, 171, 401):** T4 (Turing SM75) lacks native `bfloat16`, while `google/embeddinggemma-2` overflows in `float16` (`cocoindex_flows/_shared/embedder.py:8,64`). Switch to **`gpu="L4"`** (Ada SM89 native `bf16`, `$0.74/hr`, >2.5× faster → lower `$/1M` chunks).<br>2. **Stale sink (lines 176, 265–274):** Hardcodes `lancedb-cloud` (`db://cianfhoghlaim`) instead of `arm1-oci` Garage S3 / Parquet shard handoff.<br>3. **Prompt prefix drift (line 419):** Uses `"query: "` instead of EmbeddingGemma-2 `prompt_name="SearchQuery"` / `"Document"`. |
| `meaisinfhoghlaim/training/modal_finetune/finetune_unsloth_local.py:1-258` | Local MacBook M4 Max 48 GB counterpart (`QLoRA r=8, alpha=16`) | Writes `./checkpoints/irish-gemma4` inside the Git working tree by default (line 116) instead of `stedding/`. |
| `meaisinfhoghlaim/training/modal_finetune/__init__.py:1-40` | Legacy `$280` docstring (`$100` A10G, `$80` T4, `$60` image, `$40` Whisper) | Update stale CLI paths (`modal run cianfhoghlaim.modal.*`, lines 11–17) and pre-Gemma-4 GPU sizing to the table above. |
| `meaisinfhoghlaim/training/local/htr_training.py`, `meaisinfhoghlaim/training/local/llm_training.py`, `meaisinfhoghlaim/training/local/unsloth_config.py`, `meaisinfhoghlaim/models/registry.py:382` | `UnslothConfig.for_modal_cloud()` defines Gemma 4 Vision QLoRA (`r=64`, 5 epochs); `meaisinfhoghlaim/models/registry.py:382` tombstoned `qwen3-vl-30b-a3b` | Dagster assets `trained_htr_model` and `llm_training` are currently `status: "pending"` stubs; wire them to Dagster Pipes + PlanetScale `PS-5` leases. |
| `.agents/skills/modal/SKILL.md:1-258` | Burst pattern reference | Quotes `~$3/hr` H100 (actual base is `$4.29/hr`) and cites two stale non-existent paths (`cianfhoghlaim/agents/meaisinfhoghlaim/ocr/ensemble_gradio.py` at line 257 and `infrastructure/stacks/modal/` at line 248). |
| `pyproject.toml`, `mise.toml`, `deployment-choice.yaml` | No `modal` extra or tasks yet | Add optional `modal = ["modal>=0.73"]` dependency group, `modal:*` tasks in `mise.toml`, and `modal_burst:` budget block in `deployment-choice.yaml`. |

---

## 6. Plane 5: PlanetScale `PS-5` (`$171` / ~34.2 Months) vs. `arm1-oci` Postgres vs. MacBook DuckDB

### Hardware Envelope Guardrail (`PS-5` Limits vs. ADR 0005)
Per [`openspec/architecture-decisions/0005-planetscale-postgres-centralisation.md`](../../openspec/architecture-decisions/0005-planetscale-postgres-centralisation.md) (lines 1–124) and [`openspec/specs/planetscale-postgres-data-strategy/spec.md`](../../openspec/specs/planetscale-postgres-data-strategy/spec.md) (lines 1–220), PlanetScale PostgreSQL (`eu-west-3.pg.psdb.cloud`, DB `bunchloch`, already wired in `bonneagar/stacks/bytebase/bytebase-config.yaml:5-18` and `bonneagar/stacks/vikunja/secrets.env:14`) enforces TLS (`?sslmode=verify-full`), PgBouncer transaction pooling on `:6543` (`:5432` direct), and `pg_strict` (rejects `UPDATE`/`DELETE` without explicit `WHERE`).

Because the active **`PS-5` single-node plan (`$5/mo` → `$171` = 34.2 months runway)** provides **`1/16 vCPU`, `512 MB RAM`, `10 GB SSD` (+ 2× backup storage), and `100 GB/mo` egress** (`~$0.06/GB` overage):
- **Do NOT migrate all internal Docker daemons onto `PS-5`:** High-chatter internal services (`dagster_local` 1s sensor polling, `infisical-db` 34 Locket watch loops, `langfuse` trace firehose, `litellm` call logs, `cognee` `pgvector` HNSW indexes) would thrash 512 MB shared buffers and burn storage/egress overages, whereas `arm1-oci` already has **14 GiB free RAM, 4 Ampere cores, and `$0/GB` local Docker loopback**. (Note: CocoIndex v1.4 at `cocoindex_flows/_shared/_lifespan.py:100-115,212-235` uses local LMDB memo state + `LANCEDB_URI` and needs no Postgres.)
- **Use `PS-5` strictly as the 24/7 TLS Cross-Plane Coordination & Zone-A Catalog Hub:** Connects `arm1-oci`, ephemeral **Modal** GPU sandboxes, **GitHub Actions** (`.github/workflows/codeolas-upstream-hydrate.yaml:53-86`), **Cloudflare Workers / Hyperdrive** (`web/apps/cianfhoghlaim-nua/wrangler.toml:1-38`), and the roaming **MacBook M4 Max** — **with zero public ports opened on `arm1-oci` and zero SSH tunnel keys (`dlt_sources/common/tunnel_env.py:1-88`) handed to Modal, GHA, or Cloudflare**.

### Three-Database Placement Split

| Database Plane | Connection & Budget Envelope | Exact Schemas / Workloads Placed Here | Why Here (and What Is Forbidden) |
| :--- | :--- | :--- | :--- |
| **1. PlanetScale `PS-5`** (`eu-west-3.pg.psdb.cloud`, DB `bunchloch`) | `:6543` PgBouncer (`sslmode=verify-full`) for Modal / GHA / Cloudflare Hyperdrive; `:5432` direct for `arm1-oci` DDL & DuckLake attach. Target **`< 6 GB / 10 GB` disk, `< 20 GB / 100 GB` mo egress** (preserves full 34.2-month runway). | 1. **`handoff_ledger`** *(new)*: Cross-plane shard state machine, leases & artifact manifests (`< 50 MB` for 100k+ shards).<br>2. **`codeolas`**: Add `"postgres"` destination in `packages/codeolas/src/cianfhoghlaim/codeolas/store.py:88-108,243-253` so 6h GitHub Actions write durable `sources`/`changes`/`articles` fingerprints (multi-MB HTML bodies go to `archive-raw:`), replacing ephemeral `actions/cache@v4`.<br>3. **`ducklake_public`**: Zone-A public BIEP/Track-1/Track-4 DuckLake metadata catalog (`dlt_sources/destinations/ducklake.py:81-110,139-176,331-383`, `CIANFHOGHLAIM_DUCKLAKE_POSTGRES`) **with `data_inlining=False`** (KB-scale Parquet pointers only).<br>4. **Low-write Bytebase/Edge schemas**: `vikunja`, `glance`, `calcom`, and read-only curriculum catalog views via Cloudflare Hyperdrive. | **FORBIDDEN on `PS-5`:** Any Zone-B vault filename/text/PII (`ciandlithe`, `chosaint_vault`, `identity`, personal Photos, personal `lc_exam_ipad`), `pgvector` bulk embeddings, `langfuse`/`litellm` firehose logs, or `data_inlining=True` blob rows. |
| **2. `arm1-oci` Local Postgres** (4 private clusters: `lakehouse-postgres`, `infisical-db`, `komodo-postgres`, `pangolin-postgres`) | Private Docker networks (`newt_default` / `lakehouse`, `:5432`), `0` public ports, `$0` egress, `14 GiB` free host RAM (`bonneagar/stacks/lakehouse/init-db.sql:1-161`, `db_manifest.yaml:1-87`, `bonneagar/stacks/infisical/compose.oci.yaml:1-18`). | • **`infisical-db`** (34 Locket sidecars), **`pangolin-postgres`**, **`komodo-postgres`** (`postgres-documentdb:17` required by FerretDB v2 per ADR 0005 R8).<br>• **`lakehouse-postgres`** (14 internal DBs): `dagster_local` *(resolve drift between `bonneagar/stacks/dagster/secrets.env:34-39` & `compose.oci.yaml:27-30,64-67` by keeping daemon run-queue local!)*, `mlflow`, `langfuse`, `litellm`, `cognee_cianfhoghlaim` (`pgvector`), `lakekeeper`, `olake_state`, `olake_source`, `nimtable`, internal `ducklake_*`. Keep `PLANETSCALE_DATABASE_URL` in `lakehouse/compose.yaml`, `mlflow/secrets.env:41`, `langfuse/secrets.env:43` as opt-in only. | Keeps high-IOPS daemon heartbeats and `pgvector` HNSW indexes on free 24 GB RAM + local loopback. |
| **3. MacBook M4 Max Local DuckDB** (`stedding/`) | Local APFS SSD (`0600`), air-gapped, `ZeroEgressViolationError`-guarded. | • `stedding/lakehouse/hitl_reviews.duckdb` (1.8 MB)<br>• `stedding/photos_export/metadata_index.duckdb` (2.3 MB, `cloud_egress_allowed: false`)<br>• `stedding/ai_provider_exports/*.duckdb` *(when hydrated)*<br>• All `dlithe_vault`, `chosaint_vault`, and `identity/` catalogs & air-gapped lease queues. | Strict zero-egress air-gap: private legal, policing, identity, and Photos catalogs **never** replicate to `PS-5` or `arm1-oci`. |

### Cross-Plane Dataset Stage & Handoff Ledger DDL (`PS-5` `handoff_ledger`)
`pg_strict`-compliant Postgres 17 schema tracking every batch from Stage A (`RAW_ARCHIVED`) → Stage B (`READY_FOR_GPU`) → Stage C (`GPU_LEASED` / `GPU_COMPLETE`) → Stage D (`PROMOTED`):

```sql
CREATE SCHEMA IF NOT EXISTS handoff_ledger;

-- 1. Dataset Shards: tracks each bounded batch (500–2,000 items) across the 6 planes
CREATE TABLE handoff_ledger.dataset_shards (
    shard_id            TEXT PRIMARY KEY,                 -- deterministic SHA-256 hex (never raw private path!)
    track_id            TEXT NOT NULL,                    -- 'track1_biep' | 'track2_htr' | 'track4_sruth' | 'tuatha_fibo'
    sruth_vertical      TEXT NOT NULL,                    -- 'oideachais' | 'ciancheiltis' | 'tuatha' | 'opaque_vault'
    sensitivity_tier    TEXT NOT NULL CHECK (sensitivity_tier IN ('public', 'personal_crypt', 'vault_local_only')),
    execution_target    TEXT NOT NULL CHECK (execution_target IN ('modal', 'colab', 'bunchloch_metal')),
    stage_status        TEXT NOT NULL DEFAULT 'RAW_ARCHIVED' CHECK (
        stage_status IN ('RAW_ARCHIVED', 'READY_FOR_GPU', 'GPU_LEASED', 'GPU_COMPLETE', 'PROMOTED', 'QUARANTINED')
    ),
    raw_archive_uri     TEXT NOT NULL,                    -- archive-raw://cianfhoghlaim_raw/... or archive-crypt://...
    staged_shard_uri    TEXT,                             -- Stage B output (.tar.zst / .parquet) on archive-raw or Garage S3
    input_sha256        CHAR(64) NOT NULL,
    item_count          INTEGER NOT NULL DEFAULT 0,
    byte_size           BIGINT NOT NULL DEFAULT 0,
    priority            SMALLINT NOT NULL DEFAULT 100,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    -- Hard database-level Zero-Egress guardrails: neither Modal nor Colab can claim non-public shards!
    CONSTRAINT chk_zero_egress_modal CHECK (
        sensitivity_tier = 'public' OR execution_target NOT IN ('modal', 'colab')
    ),
    CONSTRAINT chk_zero_egress_cloud_gpu CHECK (
        sensitivity_tier = 'public' OR execution_target = 'bunchloch_metal'
    ),
    CONSTRAINT chk_crypt_uri_for_non_public CHECK (
        sensitivity_tier = 'public' OR raw_archive_uri LIKE 'archive-crypt://%'
    )
);
CREATE INDEX idx_shards_claim ON handoff_ledger.dataset_shards (execution_target, stage_status, priority, created_at)
    WHERE stage_status = 'READY_FOR_GPU';

-- 2. Processing Leases: lock-free concurrent claiming via PgBouncer (:6543) for Modal, Colab & MacBook workers
CREATE TABLE handoff_ledger.processing_leases (
    lease_id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    shard_id            TEXT NOT NULL REFERENCES handoff_ledger.dataset_shards(shard_id) ON DELETE CASCADE,
    worker_plane        TEXT NOT NULL CHECK (worker_plane IN ('arm1-oci', 'modal', 'colab', 'bunchloch_metal', 'gha')),
    worker_instance_id  TEXT NOT NULL,                    -- Modal container/call ID, Colab session, MacBook host, or Dagster run_id
    gpu_class           TEXT,                             -- 'L4' | 'L40S' | 'A100-80GB' | 'H100' | 'M4-Max-Metal-48GB' | 'CPU-ARM'
    attempt_no          SMALLINT NOT NULL DEFAULT 1,
    leased_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    heartbeat_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at          TIMESTAMPTZ NOT NULL,             -- auto-reclaimed if preemptible Modal worker dies
    released_at         TIMESTAMPTZ,
    outcome             TEXT CHECK (outcome IN ('RUNNING', 'SUCCEEDED', 'FAILED', 'EXPIRED')),
    modal_cost_usd_est  NUMERIC(8, 4) NOT NULL DEFAULT 0,
    error_summary       TEXT
);
CREATE INDEX idx_leases_active ON handoff_ledger.processing_leases (expires_at) WHERE outcome = 'RUNNING';

-- 3. Artifact Manifests: immutable promotion receipts & scratch-prune audit trail
CREATE TABLE handoff_ledger.artifact_manifests (
    artifact_id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    shard_id                TEXT NOT NULL REFERENCES handoff_ledger.dataset_shards(shard_id) ON DELETE CASCADE,
    lease_id                UUID REFERENCES handoff_ledger.processing_leases(lease_id),
    artifact_kind           TEXT NOT NULL CHECK (
        artifact_kind IN ('parquet_table', 'lance_vectors_768d', 'lora_checkpoint', 'eval_metrics', 'fibo_pack')
    ),
    cold_archive_uri        TEXT NOT NULL,                -- permanent 20 TB archive-raw:// or archive-crypt:// URI
    hot_lakehouse_uri       TEXT,                         -- s3://ducklake/... or s3://lance/... on arm1-oci (NULL for cold weights)
    mlflow_run_id           TEXT,
    output_sha256           CHAR(64) NOT NULL,
    byte_size               BIGINT NOT NULL,
    row_count               BIGINT,
    promoted_to_ducklake_at TIMESTAMPTZ,
    scratch_pruned_at       TIMESTAMPTZ,                  -- confirms /tmp & Garage staging deleted in Stage D
    created_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

### Atomic Lease-Claim Pattern (PgBouncer `:6543` + `pg_strict` Safe)
Workers on Modal (`embed_batch.py` / `finetune_irish.py`) or MacBook (`metal_lease_worker.py`, proposed) claim batches in one short transaction without holding open idle connections:
```sql
SELECT shard_id
FROM handoff_ledger.dataset_shards
WHERE execution_target = $1
  AND (
    stage_status = 'READY_FOR_GPU'
    OR (
      stage_status = 'GPU_LEASED'
      AND NOT EXISTS (
        SELECT 1 FROM handoff_ledger.processing_leases l
        WHERE l.shard_id = dataset_shards.shard_id
          AND l.outcome = 'RUNNING'
          AND l.expires_at > now()
      )
    )
  )
ORDER BY priority, created_at
LIMIT $2
FOR UPDATE SKIP LOCKED;
-- Follow in same txn with explicit PK WHERE update (`WHERE shard_id = ANY($claimed_ids)`) + INSERT INTO processing_leases.
```
*(Air-gapped Zone-B vaults run the equivalent table schema locally inside DuckDB/SQLite on MacBook if zero-hash cloud contact is required.)*

### Zero-Lock-In Exit & 15-Minute Credit-Exhaustion Cutover (~Month 34)
1. **Standard Postgres 17 Only:** Vanilla SQL + `pgcrypto`/`gen_random_uuid()` behind Infisical refs (`infisical://dev-baile/planetscale/{direct_url,pooler_url}`).
2. **Nightly Encrypted Off-Cloud Backup (~5–50 MB compressed):** Append to `bonneagar/scripts/backup-oci-to-mac.sh` (or `arm1-oci` nightly cron):
   ```bash
   pg_dump --format=custom --compress=6 --no-owner --no-privileges "$PLANETSCALE_DIRECT_URL" \
     | rclone rcat archive-crypt:backups/planetscale/bunchloch-$(date -u +%F).pgdump
   ```
3. **15-Minute Cutover to `arm1-oci`:** Before `$171` credits expire (~month 33), add `bunchloch_ps` to `bonneagar/stacks/lakehouse/db_manifest.yaml` + `init-db.sql`, run `pg_restore -d postgresql://lakekeeper@lakehouse-postgres:5432/bunchloch_ps`, expose PgBouncer strictly via Pangolin mTLS / Service Token (`pg-coord.cianfhoghlaim.ie`), and rotate `infisical://dev-baile/planetscale/pooler_url` — **zero application code changes**.

---

## 6B. Plane 6: Google Colab (AI Ultra) + Native 20 TB Drive Mount & `notebooks/colab/` Suite

Google AI Ultra provides both the **20 TB Google Drive storage pool** and **Colab GPU/TPU compute units (`L4`, `A100`)**. Adding `notebooks/colab/` ([`notebooks/colab/README.md`](../../notebooks/colab/README.md), [`notebooks/colab/_colab_bootstrap.py`](../../notebooks/colab/_colab_bootstrap.py)) turns Colab into **Plane 6 (Interactive Cloud GPU & Pedagogical Lab)** without competing with Marimo, Modal, or local Apple Silicon:

1. **Zero-Egress 20 TB Local Mount (`/content/drive`):** Inside Colab, `mount_archive_drive()` mounts `MyDrive/cianfhoghlaim_raw/public/...` directly over Google's internal storage fabric (`$0` egress, `0 B` MacBook SSD cost), saving the `$280` Modal pool strictly for headless multi-container `@app.function.map` fan-out and unattended multi-hour `H100`/`A100` runs.
2. **Dual-Notebook Separation (`notebooks/*.py` vs. `notebooks/colab/*.ipynb`):**
   - **Marimo (`notebooks/*.py`, 75+ apps):** Reactive DAG production operator consoles, live dashboards, and local HITL review workbenches.
   - **Colab Jupyter (`notebooks/colab/00`–`05`):** Literate, narrative-first `.ipynb` labs teaching exact package verbiage (`dlt`, `Dagster`, `Pydantic v2` + `google-genai`, `DuckLake`/`Ibis`, `CocoIndex`/`LanceDB`, `Cognee`/`Graphiti`, `Unsloth` Gemma 4 Vision HTR, `google-genai`/`Google ADK`) with `"Open in Colab"` badges and offline DuckDB demo fallbacks.
3. **Three-Layer Cryptographic & Programmatic Zone-A Guard:**
   - **Bootstrap guard (`notebooks/colab/_colab_bootstrap.py`):** `assert_colab_zone_a_only()` and `get_secret()` unconditionally raise `ZeroEgressViolationError` (`PermissionError`) on `archive-crypt`, `dlithe_vault`, `chosaint_vault`, `identity`, `photos_export`, `Photos Library.photoslibrary`, `lc_exam_ipad`, or crypt secret names.
   - **Colab `userdata` allowlist (`bonneagar/config/archive_storage.example.yaml`):** Only `PLANETSCALE_POOLER_URL`, `GEMINI_API_KEY`, and `HF_TOKEN` are permitted; `rclone_crypt_password` / `salt` are never uploaded (`forbid_crypt_secrets: true`).
   - **Postgres DDL guard (`bonneagar/sql/planetscale_handoff_ledger.sql`):** `chk_zero_egress_modal` and `chk_zero_egress_cloud_gpu` enforce `sensitivity_tier = 'public'` for both `execution_target = 'modal'` and `execution_target = 'colab'`.

---

## 7. Komodo v2.4+ vs. Docker Swarm Verdict & 4-Stage Cross-Plane Handoff Workflow

### Engineering Verdict: **REJECT Docker Swarm Across the 5-Plane Pool**
The repo already runs **Komodo Core v2.4+ 24/7 on `arm1-oci:9120`** (`bonneagar/stacks/komodo/compose.yaml` + `compose.oci.yaml` on `newt_default` with FerretDB v2 + `komodo-postgres` 17 DocumentDB) managing outbound mutual-PKI Periphery v2 agents (`bonneagar/komodo/servers/servers.toml`) on `arm1-oci` (`bonneagar/stacks/komodo/periphery.yaml`, `bonneagar/iac/commands/enroll-komodo-periphery-oci.ts`) and `bunchloch` (`bonneagar/stacks/komodo/compose.bunchloch-periphery.yaml` — `PeripheryToCore` outbound Ed25519 + post-quantum `ML-DSA-65` via `komodo_client@2.4.0` at `bonneagar/iac/clients/komodo-client.ts`, zero inbound laptop ports), backed by `bonneagar/iac/commands/wire-komodo-gitops.ts`, `bonneagar/komodo/resource-syncs/{arm1-oci,bunchloch,storage-infrastructure}.toml`, 65 procedures in `bonneagar/komodo/procedures/`, 116 stack TOMLs in `bonneagar/komodo/stacks/`, and 13 typed models in `bonneagar/iac/models/komodo.ts` (**zero `Swarm` resources**).

Spanning a Docker Swarm cluster across `arm1-oci`, MacBook `bunchloch`, and Modal is rejected for **5 hard systems reasons**:
1. **Raft Quorum & Sleeping/Roaming Laptop Split-Brain:** Swarm requires Raft consensus (`2377/tcp`), gossip (`7946/tcp+udp`), and VXLAN (`4789/udp`). Joining a lid-closed, roaming-NAT laptop (`bunchloch`) causes constant node-down churn, DNS stalls, or quorum loss in a 2-node cluster the instant the MacBook sleeps.
2. **Linux VM Boundary Blocks Apple Metal GPU / ANE / PhotoKit:** OrbStack/Docker on macOS runs inside a Linux VM (15.66 GiB cap / 6.7 GB RSS) that **cannot expose Apple Metal (`MPS`), MLX, CoreML/ANE, or PhotoKit to Linux Swarm containers**. `llama-server -ngl 99` (`bonneagar/scripts/start-local-metal-vlm.sh` on `127.0.0.1:8888`), Unsloth MPS training, and `osxphotos` **must execute natively on the macOS host**.
3. **Serverless & Managed Planes Cannot Join Swarm:** Modal executes ephemeral Python microVMs via `modal run` / `@app.function` (no persistent `docker swarm join` daemon); PlanetScale `PS-5` and 20 TB Google Drive are managed external state/storage planes.
4. **Hard Zero-Egress Security Boundary (`ZeroEgressViolationError`):** Swarm treats worker nodes as fungible slots; explicit host-pinned Komodo `server_id` (`"arm1-oci"` vs. `"bunchloch"`) guarantees Zone-B vault containers never schedule onto cloud nodes.
5. **Zero Failover Gain on One Cloud VPS:** With a single 24/7 cloud node (`arm1-oci`), Swarm adds VXLAN MTU overhead over WireGuard with zero real HA benefit. *(Future exception: only if `>=3` homogeneous 24/7 Linux VPS nodes are added later should Komodo v2.4+ `Swarm` mode be enabled, strictly for stateless replicas like `hono-api` or `crawl4ai` — still keeping stateful Lakehouse DBs, MacBook Metal, and Modal outside Swarm.)*

### Canonical Control-Plane Split

| Layer | Canonical Tool & Primitives | Responsibility Across the 5 Planes |
| :--- | :--- | :--- |
| **Infra & Container Lifecycle** | **Komodo Core v2.4+ (`arm1-oci:9120`)** + Outbound PKI **Periphery** (`arm1-oci`, `bunchloch`) + `Stack` + `ResourceSync` | Declarative GitOps (`arm1-oci.toml`, `bunchloch.toml`); keeps 24/7 stacks running on `arm1-oci`; keeps `bunchloch` containers **stopped by default** (`on-demand` profiles) so OrbStack drops from 6.7 GB RSS toward ~0 GB when idle. |
| **Cross-Host Hygiene & On-Demand Wake** | **Komodo `Action` + `Procedure` + `Schedule` + `Monitor`/`Alert`** | Verify `bunchloch` Periphery connection before waking local OCR stacks (`ocr-router`, `docling-serve`); auto-stop after batch completion; run scheduled `PruneSystem` (`km prune-system --yes`) above 70–75% disk; alert on `unhealthy` containers (`dagster-daemon`, `litellm`). |
| **Private Mesh & Secrets** | **Pangolin + Newt WireGuard** + **Infisical (`arm1-oci`) + Locket `tmpfs`** | Zero-public-port mesh between `arm1-oci` and `bunchloch`; ephemeral secret injection (`bonneagar/komodo/schedules/secrets-env-refresh-15min.toml` fallback for offline MacBook vault work). |
| **Cross-Plane Data/ML DAG & Lease Queue** | **Dagster (`arm1-oci:3335`)** + **PlanetScale `PS-5` Postgres** (`:6543` TLS) | Dagster sensors/assets orchestrate Stages A→D; `PS-5` hosts `handoff_ledger` for `arm1-oci`, Modal, GitHub Actions, and MacBook native Metal workers. |

### End-to-End 4-Stage Cross-Plane Pipeline Handoff Workflow

#### Stage A — Direct-to-Archive Raw Ingestion (`0 Bytes` MacBook SSD)
- **Where:** `arm1-oci` (Dagster schedule / ChangeDetection webhook / Komodo `hydrate-codeolas-arm1-oci` procedure) or GitHub Actions (`codeolas`). *Zone-B exception:* personal/vault exports and external HDDs (`mise run raw:drive:sync`) encrypt client-side on MacBook directly to `archive-crypt:` with zero local copy.
```bash
# Stream public corpora (BIEP PDFs, Dúchas, gov.ie) on arm1-oci directly to 20 TB archive-raw:
rclone copy --fast-list /tmp/ingest_batch/ archive-raw:cianfhoghlaim_raw/stage_a/${DATASET}/${RUN_ID}/
# Proposed ledger CLI registration (status = 'RAW_ARCHIVED'):
uv run python -m packages.storage.ledger register-raw --dataset "$DATASET" --run-id "$RUN_ID" \
  --uri "archive-raw://cianfhoghlaim_raw/stage_a/${DATASET}/${RUN_ID}/" --zone public
rm -rf /tmp/ingest_batch/
```

#### Stage B — 24/7 CPU Normalization & Content-Addressed Sharding on `arm1-oci`
- **Where:** `arm1-oci` (14 GiB free RAM, 4 ARM cores, 24/7, no GPU required), triggered by Dagster sensor polling `stage_status = 'RAW_ARCHIVED'` in `PS-5`.
- **Work:** Stream one bounded `2–5 GB` window into `/tmp/stage_b/`, run CPU tasks (PDF page splitting/preflight, HTML/TEI XML parsing, SHA-256 deduplication, Caighdeán Oifigiúil normalization, `100–500 MB` Parquet / WebDataset `.tar.zst` sharding of ~500–2,000 items/shard), push shards to `archive-raw:public/shards/...` (or short-TTL `s3://cianfhoghlaim/modal-staging/`), insert `READY_FOR_GPU` rows into `PS-5`, and delete `/tmp/stage_b/`.
```bash
rclone copy archive-raw:cianfhoghlaim_raw/stage_a/${DATASET}/${RUN_ID}/ /tmp/stage_b/${RUN_ID}/
# Proposed CPU sharder entrypoint:
uv run python scripts/stage_b_cpu_shard.py --input /tmp/stage_b/${RUN_ID} \
  --out-rclone "archive-raw:cianfhoghlaim_raw/public/shards/${DATASET}/${RUN_ID}" \
  --ledger-dsn "$PLANETSCALE_PS5_DSN"
rm -rf /tmp/stage_b/${RUN_ID}
```

#### Stage C — Dual-Path GPU Execution (`C1` Modal `$280` Burst vs. `C2` Native MacBook Metal)
- **Branch C1 — Zone-A Public Heavy GPU (`execution_target = 'modal'`):** Triggered directly from `arm1-oci` Dagster worker (zero MacBook involvement) once `READY_FOR_GPU` shards reach batch threshold:
  ```bash
  uv run modal run meaisinfhoghlaim/training/modal_finetune/embed_batch.py --run-id "$RUN_ID"
  # Modal worker claims lease in PS-5 (:6543 SKIP LOCKED), pulls shard to /tmp/shards + weights from
  # modal.Volume("hf-model-cache"), pushes >50MB weights to archive-raw: & hot Parquet to Garage S3, marks GPU_COMPLETE.
  ```
- **Branch C2 — Zone-B Zero-Egress Vaults & Opportunistic Metal (`execution_target = 'bunchloch_metal'`):** Mandatory for `dlithe_vault`, `chosaint_vault`, `identity`, personal `lc_exam_ipad`, and Track 3 Apple Photos; optional free-compute stealer for public shards when MacBook is on AC power & `<50%` memory pressure. Runs **natively on macOS outside Docker** via a lightweight `launchd` agent (`com.cianfhoghlaim.metal-lease-worker`, every 5 min on AC) or manual `mise run ai:metal:drain-queue` *(proposed task)*:
  ```bash
  # 1. Start native Metal VLM on 127.0.0.1:8888 (bonneagar/scripts/start-local-metal-vlm.sh) + optional OCR containers:
  mise run ai:local-vlm:up
  # 2. Claim bunchloch_metal lease (PS-5 or local air-gapped DuckDB), pull from archive-crypt: -> /tmp/metal_work/,
  #    execute Metal inference / finetune_unsloth_local.py, push encrypted output -> archive-crypt: (proposed worker):
  uv run python scripts/metal_lease_worker.py --max-leases 4 --scratch /tmp/metal_work
  # 3. Tear down VLM & on-demand OCR containers immediately so 48 GB RAM returns to idle:
  mise run ai:local-vlm:down
  ```

#### Stage D — Promotion to 24/7 Hot Lakehouse & Aggressive Auto-Prune
- **Where:** `arm1-oci` Dagster promotion sensor polling `stage_status = 'GPU_COMPLETE'` in `PS-5`.
- **Work:** Promote compact Parquet tables, 768-d Lance vectors, entity triples, and scalar run metrics into `arm1-oci` DuckLake (`s3://ducklake/`), LanceDB (`s3://lance/`), Cognee/Graphiti, and MLflow (`:5000`); record `artifact_manifests` (`stage_status = 'PROMOTED'`, `scratch_pruned_at = now()`); delete transient Garage staging & `/tmp` scratch; trigger Komodo `PruneSystem` whenever disk exceeds 70%.

---

## 8. Concrete ADK, MLflow, Dagster, Garage, HTR & Media Offload Seams

### Top 8 Reproducible Offload Seams

| # | Workload / Surface | Exact Source Path(s) | Current Size / Growth | Target Archive Seam |
| :--- | :--- | :--- | :--- | :--- |
| 1 | **Education raw PDFs** (Track 1) | `stedding/downloads/british_isles/` (`scripts/hydrate_track1_education.py:46-48,546-642`) | **14 GB** (`england` 7.2G, `republic_of_ireland` 6.3G, `northern_ireland` 40M, `scotland` 4.4M, `wales` 1.9M, Crown Deps 0B) | After DuckLake + `s3://lance/cianfhoghlaim/track1_education_chunks_768d` hydration, archive PDFs to `archive-raw:public/education/british_isles/`; retain SHA-256 manifest + hot Parquet/Lance on `arm1-oci`. |
| 2 | **Retired & point-in-time backups** | `stedding/backups/` (`opencode-retired-2026-12-06` 3.1G, `sister-git-bundles-*` 299M, `web-apps-pre-v6-*` 253M, `oci` 174M, `kings_college_galway_*` 169M) | **4.1 GB** | Offload via `rclone move --checksum` to `archive-crypt:backups/` (crypt mandatory for any DB/OCI dumps); retain 0 GB on MacBook. |
| 3 | **Comics & visual captures** | `stedding/comics/` (6.3 GB), `stedding/comic_captures/` (1.4 GB) (`meaisinfhoghlaim/media_studio/local_image_server.py:1329-1330`) | **7.7 GB** | Archive CBZ/CBR/PDFs & captures to `archive-crypt:media/comics/` once `stedding/lakehouse/media_comics.duckdb` (1.8 MB) and CocoIndex embeddings are hydrated on `arm1-oci`. Pull titles on demand. |
| 4 | **MLflow large artifacts & checkpoints** | `s3://mlflow-artifacts/` (`bonneagar/stacks/mlflow/compose.oci.yaml:18-35`, `scripts/seed-infisical-vault.py:138`), Modal volume `irish-llm-checkpoints` (`meaisinfhoghlaim/training/modal_finetune/finetune_irish.py:73-96`) | Growing (currently `hydrate_track{1,2,4}.py` log params/metrics only) | Keep tracking DB (`lakehouse-postgres:5432/mlflow`), params, metrics, and manifests on `arm1-oci`. Route `>50 MB` LoRA/merged weights & GGUFs to `archive-raw:public/ml/{mlflow-artifacts,checkpoints}/` (`archive-crypt:` if private). |
| 5 | **Track 2 HTR image shards** | `stedding/datasets/celtic_htr_v1/` (`scripts/hydrate_track2_htr.py:51-52,309-388`, `meaisinfhoghlaim/datasets/celtic_exam_htr_dataset.py:1-19`, `meaisinfhoghlaim/datasets/irish_htr_dataset.py:1-24`) | **224 KB** pilot → **50k+ manuscript line images** | Keep `manifest.json`, `croissant.json`, split index Parquet, and `hitl_reviews.duckdb` (1.8 MB) hot; sync versioned `images/`, `pylaia/`, `huggingface/*.parquet` shards to `archive-raw:ml/datasets/celtic_htr_v1/` (**`archive-crypt:`** for personal `lc_exam_ipad` slices). |
| 6 | **Garage S3 bulk media buckets** | `bonneagar/stacks/lakehouse/compose.oci.yaml:14-60`, `bonneagar/stacks/lakehouse/garage_init.py:48-60` (`tg4-media`, `langfuse-media`, `langfuse-exports`) | Shared on 200 GB `arm1-oci` SSD | Keep `lakehouse-garage` (`dxflrs/garage:v2.4.1` in `bonneagar/stacks/lakehouse/compose.yaml:68`, `garage.toml:1-66`) scoped to hot `ducklake`, `lance`, `iceberg`, and small `mlflow-artifacts`. Tier cold media to `archive-raw:s3-cold/{tg4-media,langfuse-media,langfuse-exports}/`. |
| 7 | **Dagster compute logs** | `bonneagar/stacks/dagster/compose.oci.yaml:36-42,84-87`, `bonneagar/stacks/dagster/dagster.yaml:17-53` (`48-51`) | Currently `NoOpComputeLogManager` | When enabling logs, wire an S3/archive compute log manager targeting Garage with lifecycle offload to `archive-raw:ops/dagster-logs/` — never unbounded local Docker volumes. |
| 8 | **Generated FIBO assets & HF weights** | `meaisinfhoghlaim/media_studio/fibo/assets.py:213` (`data/assets/{subject}`), `cocoindex_flows/_shared/embedder.py:20-79`, `~/.cache/huggingface` (**6.3 GB**), `~/.unsloth` (**3.5 GB**), `stedding/huggingface` (0 B) | **~9.8 GB+** local | Redirect FIBO output to `STEDDING_ROOT/artifacts/fibo/` and archive completed packs to `archive-raw:media/fibo/`. Keep only active weights (`google/embeddinggemma-2`, active Gemma 4 GGUF/LoRA) locally; archive unused GGUFs/FLUX checkpoints to `archive-raw:ml/weights/`. |

### Consolidated Repo Drift & Security Gaps Checklist (Phase 1 + Phase 2)
1. **Backrest (`bonneagar/stacks/backrest/`):** `secrets.env:7` exports `RESTIC_REPO_PASSWORD`, while `README.md:40` documents `RESTIC_PASSWORD`. Mount `env_file: /run/secrets/locket/secrets.env` from `sidecar.yaml:43-48` in `compose.yaml:1-48` (per `bonneagar/stacks/locket/README.md:1-60`).
2. **Garage buckets (`bonneagar/stacks/lakehouse/garage_init.py:48-60`):** Add `"backrest"` and `"archive"` to the 11 provisioned `LAKEHOUSE_BUCKETS` (note: no standalone `bonneagar/stacks/garage/` or `bonneagar/stacks/backup/` exists, and no `scripts/backup*` exists at repo root).
3. **MLflow version & file-store drift (`bonneagar/stacks/mlflow/`):** Align `compose.oci.yaml` (**`v3.12.0`**) with `compose.yaml:47-55` (**`v3.15.1`**) and review `compose.yaml:61` (`MLFLOW_ALLOW_FILE_STORE: "true"`).
4. **ADK router bypass & local paths (`agents/adk/`):** Refactor `agents/adk/infra_orchestrator_agent.py:19` to use `make_litellm_agent()` (`agents/adk/litellm_agent.py:1-117`) instead of raw `os.environ.get("ADK_DEFAULT_MODEL", "gemini-2.5-flash")`; update `agents/adk/config.py:55-73` (`58-73`) defaults from `./storage/data/...` to `arm1-oci` tunnel/REST URIs; extend `ZERO_EGRESS_VAULT_MARKERS` in `agents/adk/tools/infra_and_document_tools.py:29-64` (`30-34`) with `"photos_export"`, `"Photos Library.photoslibrary"`, and `"lc_exam_ipad"`.
5. **Komodo GitOps & topology docs (`bonneagar/komodo/`):** Update `bonneagar/komodo/README.md:10-12` (still describes retired v2.2 MacBook-Core topology instead of 24/7 `arm1-oci` Core per `bonneagar/stacks/komodo/compose.bunchloch-periphery.yaml:5-8`), repoint `bonneagar/komodo/resource-syncs/cross-cutting.toml:30-31` from legacy `cianfhoghlaim/bonneagar` (`forgejo`) to `cianfhoghlaim/cianfhoghlaim` (`github`), and wire Komodo `Monitor`/`Alert` checks for `dagster-daemon` and `litellm`.
6. **Dagster Postgres target (`bonneagar/stacks/dagster/`):** Reconcile `bonneagar/stacks/dagster/secrets.env:34-39` (`README.md:1-43`) vs. `bonneagar/stacks/dagster/compose.oci.yaml:27-30,64-67` — keep high-chatter `dagster_local` daemon queue on local `lakehouse-postgres` while passing `PLANETSCALE_PS5_DSN` separately for `handoff_ledger` and `ducklake_public`.
7. **Modal & Archive substrate:** Fix `finetune_irish.py` (`bf16=True`, remove `mlflow.log_artifact` weight upload) and `embed_batch.py` (`gpu="L4"`, `arm1-oci` sink, `prompt_name`), generalize `RcloneBlobConfig.provider` in `dlt_sources/destinations/gdrive_rclone.py`, and add `archive_storage:` + `modal_burst:` to `deployment-choice.yaml`.

---

## 9. Prioritized Immediate Reclamation Playbook

> [!CAUTION]
> **Documentation only — verify checksums before removing any local copy.** Always run `rclone copy` + `rclone check --one-way` before pruning source files. Never touch `leabharlann/`, and never upload `stedding/{dlithe_vault,chosaint_vault,identity}/` without `archive-crypt`.

### A. MacBook RAM Hogs (Reclaim ~15–20 GB for ML/VLMs)
1. **Firefox (~11.2 GB RSS):** `plugin-container` (9.36 GB) + `gpu-helper` (1.10 GB) + `firefox` (0.73 GB). Close/suspend heavy tabs before local LoRA/VLM runs.
2. **OrbStack VM (~6.7 GB host RSS; 15 containers / ~3.1 GB active):**
   - Stop/remove duplicate **`infisical-{backend,db,redis}`** (~740 MiB) — use canonical Infisical on `arm1-oci`.
   - Stop crash-looping local **`litellm`** until fixed or routed via Pangolin/`arm1-oci`.
   - Switch document/scrape stack to on-demand Komodo profile or relocate to `arm1-oci` (**14 GiB RAM free**): `stirling-pdf` (812 MiB), `docling-serve` (763 MiB), `crawl4ai` (292 MiB), `docuseal` (170 MiB), `ocr-router` (149 MiB).
3. **`pyrefly` LSP (4.1–5.3 GB RSS):** Restart or narrow workspace scope when running local ML jobs.

### B. MacBook Disk Hogs (Reclaim ~200+ GB — currently 21 GiB free / 98% full)
1. **Personal media & backups → `archive-crypt:` (~139 GB reclaimed):**
   - `~/Documents/iphone` (**41 GB**)
   - `~/Pictures` (**42 GB**: Photo Booth Library 31 GB + Photos Library 11 GB)
   - `~/dev/OneDrive_Cache_Backup` (**24 GB**)
   - `~/Downloads` media/archives (**~20 GB** of 25 GB total)
   - `~/dev/stedding/comics` (**6.3 GB**) + `~/dev/stedding/comic_captures` (**1.4 GB**)
   - `~/dev/stedding/backups` (**4.1 GB**)
   ```bash
   # Example non-destructive copy + parity check (repeat per path):
   rclone copy ~/dev/stedding/backups archive-crypt:backups --fast-list --progress
   rclone check --one-way ~/dev/stedding/backups archive-crypt:backups --checkers 16 --fast-list
   ```
2. **Duplicate / cold repo & build artifacts (~39.5 GB reclaimed):**
   - `~/dev/cianfhoghlaim/docs/BitCraftPublic` (**15 GB**) — archive to `archive-raw:`
   - `~/dev/stedding/downloads/british_isles` (**14 GB**) — already duplicated on `arm1-oci` + archive
   - `~/dev/cianfhoghlaim/sruth/tuatha/target` (**5.4 GB** Rust build cache) — regenerable via `cargo clean`
   - `~/dev/stedding/stedding` (**1.6 GB** nested duplicate dir) — inspect & remove/archive
   - `~/dev/stedding/repos` (**3.5 GB**) — archive cold clones
3. **MacBook Docker (~10–30 GB reclaimed):**
   - Remove 23 exited duplicate containers (`lakehouse-*`, `komga*`, `codex*`, `mylar3*`), unused images (2.4 GB+ reclaimable, more once duplicates removed), and **5.52 GB** build cache:
   ```bash
   # Inspect first before running prune commands:
   docker system df
   docker container prune
   docker builder prune
   docker image prune
   ```

### C. `arm1-oci` Quick Wins (Reclaim ~22–36 GB — currently 56 GB free / 72% used)
1. **Reclaimable Docker build cache:** **10.05 GB** (out of 17.57 GB total build cache) via `docker builder prune` on `arm1-oci`.
2. **Archive `/opt/backup` (12 GB):** Push Aug 2026 pangolin/system backups to `archive-crypt:backups/oci-opt/`.
3. **Cold `/srv/stedding/downloads` (14 GB):** Archive `british_isles` raw PDFs to `archive-raw:public/education/british_isles/` once DuckLake + LanceDB indexes are verified, keeping `arm1-oci` comfortably under **60% disk**.
4. **Investigate unhealthy `dagster-daemon`:** Check logs (`docker logs dagster-daemon --tail 100`) alongside the reclamation pass.
