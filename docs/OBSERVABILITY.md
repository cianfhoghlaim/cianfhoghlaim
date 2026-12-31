# Observability & Multimodal Dataset Evaluation Handbook

> **Navigation:** [Docs Index (`docs/README.md`)](README.md) · [Root README (`../README.md`)](../README.md)
>
> Canonical guide for the Cianfhoghlaim observability plane (**Langfuse v4 `>= 4.10.0`**, **MLflow `>= 3.18.0`**, and **Pydantic Logfire** OpenTelemetry fan-out), the 62-variable environment contract, self-hosted multimodal dataset provenance & evaluation (`packages/observability/`), and fail-closed Zone-B air-gap enforcement.
>
> **Architecture routing note:** Looking for sibling architecture guides? Storage roots, DuckLake 1.0 post-prune alignment, and `codeolas` source planning live in [`DATA-LAKEHOUSE-AND-PIPELINES.md`](DATA-LAKEHOUSE-AND-PIPELINES.md); the Root vs `sruth/*` vertical ADR lives in [`MONOREPO-AND-SRUTH.md`](MONOREPO-AND-SRUTH.md); and the syllabus provenance pipeline lives in [`CURRICULUM-AND-BIEP.md`](CURRICULUM-AND-BIEP.md).

## Table of Contents

- [§1 — Unified Observability Plane & Self-Hosted Replacement Matrix](#1--unified-observability-plane--self-hosted-replacement-matrix)
  - [1.1 Why DagsHub, DVC, DataChain, Pixeltable & Argilla Are Skipped](#11-why-dagshub-dvc-datachain-pixeltable--argilla-are-skipped)
  - [1.2 End-to-End Multimodal Provenance & Eval Architecture](#12-end-to-end-multimodal-provenance--eval-architecture)
  - [1.3 Fail-Closed Zone-B Air-Gap Enforcement](#13-fail-closed-zone-b-air-gap-enforcement)
- [§2 — OpenTelemetry Fan-Out Architecture (Lakehouse & Cross-Stack `logfire-otel`)](#2--opentelemetry-fan-out-architecture-lakehouse--cross-stack-logfire-otel)
  - [2.1 Local Mode (`--profile otel`) vs Cross-Stack Mode (`logfire-otel:4317`)](#21-local-mode---profile-otel-vs-cross-stack-mode-logfire-otel4317)
  - [2.2 Traced Application Services & Required Fan-Out Variables](#22-traced-application-services--required-fan-out-variables)
- [§3 — Canonical 62-Variable Environment Contract (11 Groups)](#3--canonical-62-variable-environment-contract-11-groups)
  - [3.1 Core Observability Groups (Groups 1–4: 17 Variables)](#31-core-observability-groups-groups-14-17-variables)
  - [3.2 Data, Lakehouse, Embedder & OCR Groups (Groups 5–11: 45 Variables)](#32-data-lakehouse-embedder--ocr-groups-groups-511-45-variables)
  - [3.3 Secret Resolution Flow & Per-Stack Wireup Matrix](#33-secret-resolution-flow--per-stack-wireup-matrix)
- [§4 — MLflow `>= 3.18.0` Contract & Deterministic Scorers](#4--mlflow--3180-contract--deterministic-scorers)
- [§5 — Langfuse v4 (`>= 4.10.0`) & ClickHouse `26.4+` Contract](#5--langfuse-v4--4100--clickhouse-264-contract)
- [§6 — Target Multimodal Datasets & Version Upgrade Checklist](#6--target-multimodal-datasets--version-upgrade-checklist)
- [§7 — CI Gates & Offline Zero-Egress Verification](#7--ci-gates--offline-zero-egress-verification)
- [§8 — Cross-References](#8--cross-references)

---

## §1 — Unified Observability Plane & Self-Hosted Replacement Matrix

### 1.1 Why DagsHub, DVC, DataChain, Pixeltable & Argilla Are Skipped

Following DagsHub's wind-down announcement (Dec 12, 2026 → Feb 2027 shutdown), Cianfhoghlaim deliberately avoids external SaaS experiment trackers and secondary pointer-file tools (DVC, DataChain, Pixeltable, Argilla) that duplicate metadata catalogs and create cloud egress risk:

| Retired / Skipped Tool | Cianfhoghlaim Self-Hosted Replacement | Role |
|:--|:--|:--|
| **DagsHub / DVC** | **DuckLake 1.0 + Garage S3** (`s3://cianfhoghlaim/`, `s3://ducklake/`, `s3://ducklake-cianfhoghlaim/`) | ACID table snapshots, time-travel, SHA-256 content-addressed blobs |
| **DataChain / Pixeltable** | **`dlt_sources/` + `cocoindex_flows/` + LanceDB v2** | Incremental Python pipelines, multimodal vector + FTS RRF search |
| **File/row lineage pointers** | **Metaxy-style `compute_field_provenance_hash()`** | Deterministic SHA-256 digest over sorted field dicts |
| **Argilla** | **`/media` HITL Review Route + MLflow Review Queues** | Native human-in-the-loop verification & golden dataset curation |

All provenance, scoring, and multimodal trace helpers reside in pure-stdlib, zero-egress modules under [`../packages/observability/src/cianfhoghlaim/observability/`](../packages/observability/src/cianfhoghlaim/observability/__init__.py):

- [`dataset_provenance.py`](../packages/observability/src/cianfhoghlaim/observability/dataset_provenance.py) — `SensitivityTier`, `DatasetVersionSpec`, `compute_field_provenance_hash()`, `build_dataset_eval_tags()`, `assert_cloud_eval_allowed()`
- [`mlflow_logged_model.py`](../packages/observability/src/cianfhoghlaim/observability/mlflow_logged_model.py) — `LoggedModelSpec`, `build_logged_model_uri()`, `build_presigned_s3_env()`, `validate_pickle_free_format()`, `score_cer_wer()`, `score_bundle_completeness()`, `score_asymmetric_counterfeit_f1()`
- [`langfuse_multimodal.py`](../packages/observability/src/cianfhoghlaim/observability/langfuse_multimodal.py) — `LangfuseMediaRef`, `build_langfuse_media_token()`, `build_experiment_config()`, `verify_in_memory_experiment_summary()`

### 1.2 End-to-End Multimodal Provenance & Eval Architecture

```mermaid
flowchart LR
    Ingest["dlt_sources/<br/>(SHA-256 + SensitivityTier)"]
    Extract["schemas_src/<br/>(Typed Extraction)"]
    Lake["DuckLake 1.0 + Garage S3<br/>(:5433 / :3900)"]
    Vec["cocoindex_flows/ -> LanceDB v2<br/>(:8182)"]
    HITL["/media HITL & MLflow Review Queues"]
    Eval["Golden Eval Datasets<br/>(name@semver + SHA-256)"]
    MLflow["MLflow >= 3.18.0<br/>(models:/{model_id})"]
    Langfuse["Langfuse v4 >= 4.10.0<br/>(ClickHouse 26.4+ events_full)"]

    Ingest --> Extract --> Lake --> Vec --> HITL --> Eval
    Eval --> MLflow
    Eval --> Langfuse
```

### 1.3 Fail-Closed Zone-B Air-Gap Enforcement

Before **any** cloud evaluator, external LLM judge, or remote trace exporter executes, callers MUST invoke:

```python
from cianfhoghlaim.observability import SensitivityTier, assert_cloud_eval_allowed

assert_cloud_eval_allowed(tier, source_uri)
```

`assert_cloud_eval_allowed()` raises `PermissionError` whenever `tier is SensitivityTier.VAULT` or `source_uri` matches protected markers (`stedding/chosaint_vault`, `stedding/dlithe_vault`, `stedding/identity`, `photos_export`, `stedding/photos`). Zone-B assets route exclusively to local Tier-3 Unsloth Studio Gemma 4 on `:8888` (see [`MODELS-SCHEMAS-AND-OCR.md`](MODELS-SCHEMAS-AND-OCR.md)).

---

## §2 — OpenTelemetry Fan-Out Architecture (Lakehouse & Cross-Stack `logfire-otel`)

Application services emit OpenTelemetry traces over OTLP/gRPC (`:4317`) or OTLP/HTTP (`:4318`) to an OpenTelemetry Collector that **fans out** every trace across three complementary observability backends:

```text
[cognee + graphiti + falkordb + memgraph + lance-namespace + nimtable + olake + lakekeeper + dagster]
                                       │
                                       │ OTLP/gRPC (:4317) + OTLP/HTTP (:4318)
                                       ▼
                        ┌───────────────────────────────┐
                        │   OpenTelemetry Collector     │
                        │ (logfire-otel / otel-collector)│
                        └──────────────┬────────────────┘
                                       │
                 ┌─────────────────────┼─────────────────────┐
                 ▼                     ▼                     ▼
          ┌─────────────┐       ┌─────────────┐       ┌─────────────┐
          │   Logfire   │       │  Langfuse   │       │   MLflow    │
          │   (cloud)   │       │(self-hosted)│       │   (local)   │
          └─────────────┘       └─────────────┘       └─────────────┘
```

### 2.1 Local Mode (`--profile otel`) vs Cross-Stack Mode (`logfire-otel:4317`)

- **Local Lakehouse Mode (`--profile otel`):** Running `docker compose --profile otel up -d` inside [`../bonneagar/stacks/lakehouse/`](../bonneagar/stacks/lakehouse/) starts an in-project `otel-collector` service configured via `otel-collector.yaml` (`LAKEHOUSE_OTLP_ENDPOINT=http://otel-collector:4317`).
- **Cross-Stack Production Mode (`logfire` stack):** When [`../bonneagar/stacks/logfire/`](../bonneagar/stacks/logfire/) is deployed alongside `lakehouse`, services target `LAKEHOUSE_OTLP_ENDPOINT=http://logfire-otel:4317`, governed by [`../bonneagar/stacks/logfire/config/otelcol.yaml`](../bonneagar/stacks/logfire/config/otelcol.yaml).

### 2.2 Traced Application Services & Required Fan-Out Variables

Enforced by [`../scripts/lakehouse-stack-doctor.sh`](../scripts/lakehouse-stack-doctor.sh) (Check 9), every **application service** in the unified `lakehouse` stack MUST declare `OTEL_EXPORTER_OTLP_ENDPOINT` (excluding pure storage engines `garage`, `postgres`, `redis`, and read-only UIs `lancedb-viewer`, `memgraph-lab`):

1. **`lakekeeper`** — Iceberg REST Catalog spans
2. **`lance-namespace`** — Vector table registration spans
3. **`nimtable`** — Iceberg catalog UI spans
4. **`olake`** — CDC ingestion job spans
5. **`cognee`** — Knowledge graph builder spans
6. **`graphiti`** — Bi-temporal knowledge graph API spans
7. **`falkordb`** — Redis-protocol graph query spans
8. **`memgraph`** — Bolt protocol graph query spans
9. *(Collector destination: `otel-collector` / `logfire-otel`)*

Required fan-out variables (resolved from Infisical `dev-baile` — never commit real tokens):

```bash
LOGFIRE_TOKEN=infisical://dev-baile/logfire/write_token
LOGFIRE_PROJECT_NAME=oideachas-celtic-education
LOGFIRE_ENVIRONMENT=development
LANGFUSE_PUBLIC_KEY=infisical://dev-baile/langfuse/public_key
LANGFUSE_SECRET_KEY=infisical://dev-baile/langfuse/secret_key
LANGFUSE_AUTH_HEADER=infisical://dev-baile/logfire/auth_header   # base64(PUBLIC_KEY:SECRET_KEY)
MLFLOW_TRACKING_URI=http://mlflow:5000
```

---

## §3 — Canonical 62-Variable Environment Contract (11 Groups)

The platform environment contract partitions **62 canonical variables** into **4 core observability groups (17 variables)** and **7 data/lakehouse/OCR reference groups (45 variables)**. All production secrets resolve from `infisical://dev-baile/...` via `locket-shim:infisical-0.2.2` (see [`SECURITY-SECRETS-AND-EDGE.md`](SECURITY-SECRETS-AND-EDGE.md) §4).

### 3.1 Core Observability Groups (Groups 1–4: 17 Variables)

#### Group 1 — Langfuse SDK (4 vars)

| Variable | Type | Required? | Resolved From | Description |
|:--|:--|:--|:--|:--|
| `LANGFUSE_HOST` | URL | yes | `infisical://dev-baile/langfuse/host` | Canonical: `https://langfuse.cianfhoghlaim.ie` (external) or `http://langfuse:3000` (in-cluster). Never hardcode `localhost`. |
| `LANGFUSE_PUBLIC_KEY` | string | yes | `infisical://dev-baile/langfuse/public_key` | Project public key (`pk-lf-<project>-<random>`). |
| `LANGFUSE_SECRET_KEY` | string | yes | `infisical://dev-baile/langfuse/secret_key` | Project secret key (`sk-lf-<project>-<random>`). |
| `LANGFUSE_AUTH_HEADER` | string | collector only | `infisical://dev-baile/logfire/auth_header` | Base64 `PUBLIC_KEY:SECRET_KEY` (`echo -n "$PK:$SK" \| base64 -w0`) for `otlphttp/langfuse` in `otelcol.yaml`. |

#### Group 2 — MLflow Tracking (3 vars)

| Variable | Type | Required? | Resolved From | Description |
|:--|:--|:--|:--|:--|
| `MLFLOW_TRACKING_URI` | URL | yes | `infisical://dev-baile/mlflow/uri` | Canonical: `http://mlflow:5000` (in-cluster) or `https://mlflow.cianfhoghlaim.ie` (external). Avoid `localhost:5000` on macOS (collides with AirPlay Receiver; host port defaults to `:5050`). |
| `MLFLOW_EXPERIMENT_NAME` | string | no (`dlt-pipelines`) | `infisical://dev-baile/mlflow/experiment_name` | Default experiment name when `mlflow.set_experiment(...)` omits an explicit name. |
| `MLFLOW_S3_ENDPOINT_URL` | URL | yes (artifacts) | `infisical://dev-baile/lakehouse/s3_endpoint` | Canonical: `http://lakehouse-garage:3900` (Garage S3 backing `mlflow-artifacts`). |

#### Group 3 — Logfire + OpenTelemetry Fan-Out (7 vars)

| Variable | Type | Required? | Resolved From | Description |
|:--|:--|:--|:--|:--|
| `OTEL_EXPORTER_OTLP_ENDPOINT` | URL | yes | `infisical://dev-baile/logfire/otel_endpoint` | Canonical: `http://logfire-otel:4317` (gRPC) or `:4318` (HTTP). Fans out to Logfire + Langfuse (+ local MLflow). |
| `OTEL_EXPORTER_OTLP_PROTOCOL` | enum | no (`grpc`) | env block | `grpc` (preferred for Python OTel SDKs) or `http/protobuf`. |
| `OTEL_SERVICE_NAME` | string | yes | `compose.yaml` literal | Lowercase hyphenated service identifier matching the Compose service name. |
| `LOGFIRE_TOKEN` | string | yes (collector) | `infisical://dev-baile/logfire/write_token` | Pydantic Logfire write token consumed by the collector exporter. |
| `LOGFIRE_PROJECT_NAME` | string | no (`oideachas-celtic-education`) | env block | Resource attribute grouping spans in Logfire UI. |
| `LOGFIRE_ENVIRONMENT` | enum | no (`production`) | env block | Resource attribute (`production`, `staging`, `development`). |
| `LOGFIRE_SERVICE_NAME` | string | no (legacy) | env block | Legacy alias superseded by `OTEL_SERVICE_NAME`. |

#### Group 4 — Shared Cluster Identity (3 vars)

| Variable | Type | Required? | Resolved From | Description |
|:--|:--|:--|:--|:--|
| `INFISICAL_TOKEN` | string | operator CLI | `.env` only | Operator CLI Universal Auth token for `bun run scripts/init-vault.ts` (containers use `locket-shim` machine identities, never this token). |
| `INFISICAL_PROJECT_ID` | UUID | operator CLI | `.env` only | Workspace UUID for the `dev-baile` project in Infisical. |
| `INFISICAL_ENV` | string | no (`dev-baile`) | `.env` only | Canonical environment slug: `dev-baile`. |

### 3.2 Data, Lakehouse, Embedder & OCR Groups (Groups 5–11: 45 Variables)

#### Group 5 — Data Ingestion & Scraping (6 vars)

| Variable | Type | Required? | Resolved From | Description |
|:--|:--|:--|:--|:--|
| `USE_LOCAL_SCRAPES` | bool | no (`true`) | env block | Routes `dlt` extractions to `stedding/ingest_queue/` first for offline reproducibility and zero scraping cost. |
| `STEDDING_INGEST_QUEUE` | path | no (`stedding/ingest_queue/`) | env block | Local fixture root for offline extraction fallback. |
| `CRAWL4AI_ENABLED` | bool | no (`true`) | env block | Enables self-hosted Crawl4AI `0.9.6` (primary web scraper). |
| `FIRECRAWL_API_KEY` | string | optional/prod | `infisical://dev-baile/firecrawl/api_key` | Optional/legacy Firecrawl fallback API key (`USE_FIRECRAWL_FALLBACK=1`). |
| `BROWSERBASE_API_KEY` | string | optional/prod | `infisical://dev-baile/browserbase/api_key` | Browserbase hosted-browser API key. |
| `BROWSERBASE_PROJECT_ID` | string | optional/prod | `infisical://dev-baile/browserbase/project_id` | Browserbase project ID. |

#### Group 6 — DuckLake Write Path (9 vars)

| Variable | Type | Required? | Resolved From | Description |
|:--|:--|:--|:--|:--|
| `USE_DUCKLAKE` | bool | no (`true`) | env block | Selects DuckLake (production) vs standalone local DuckDB (dev). |
| `DLT_ENVIRONMENT` | enum | no (`local`) | env block | `local` or `production` destination factory selector. |
| `DUCKLAKE_BUCKET` | string | no (`ducklake-cianfhoghlaim`) | `infisical://dev-baile/lakehouse/bucket_name` | Canonical Garage S3 bucket provisioned by `garage_init.py`. |
| `DUCKLAKE_POSTGRES_HOST` | string | yes (prod) | `infisical://dev-baile/lakehouse/postgres_host` | Canonical: `lakehouse-postgres`. |
| `DUCKLAKE_POSTGRES_PORT` | int | no (`5432`) | env block | In-cluster Postgres port (`:5433` on host). |
| `DUCKLAKE_POSTGRES_USER` | string | no (`lakekeeper`) | `infisical://dev-baile/lakehouse/postgres_user` | Owner of the `ducklake_*` catalog databases. |
| `DUCKLAKE_POSTGRES_PASSWORD` | string | yes (prod) | `infisical://dev-baile/lakehouse/postgres_password` | Catalog owner password. |
| `DUCKLAKE_POSTGRES_DB` | string | per-namespace | `infisical://dev-baile/<namespace>/postgres_db` | Active catalog database (e.g. `ducklake_cianfhoghlaim` / domain catalogs). |
| `DUCKLAKE_POSTGRES_SSLMODE` | enum | no (`disable`) | env block | `disable` (in-cluster), `prefer` (workstation), `require` (managed). |

#### Group 7 — MotherDuck Federated Analytics (6 vars)

| Variable | Type | Required? | Resolved From | Description |
|:--|:--|:--|:--|:--|
| `MOTHERDUCK_TOKEN` | string | yes | `infisical://dev-baile/motherduck/token` | MotherDuck service-account PAT. |
| `MOTHERDUCK_MODE` | enum | no (`byob`) | `infisical://dev-baile/motherduck/mode` | `managed` / `byob` / `byoc`. |
| `MOTHERDUCK_DATABASE` | string | no (`cianfhoghlaim`) | `infisical://dev-baile/motherduck/database` | Canonical database alias: `md:cianfhoghlaim`. |
| `MOTHERDUCK_S3_BUCKET` | string | no (`ducklake-cianfhoghlaim`) | `infisical://dev-baile/motherduck/s3_bucket` | S3 bucket for `byob`/`byoc`. |
| `MOTHERDUCK_S3_ENDPOINT` | string | no (`http://lakehouse-garage:3900`) | `infisical://dev-baile/motherduck/s3_endpoint` | Garage S3 endpoint URL. |
| `MOTHERDUCK_ENABLED` | bool | no (`true`) | env block | Toggle for MotherDuck federated SQL queries. |

#### Group 8 — Vector Store / LanceDB (3 vars)

| Variable | Type | Required? | Resolved From | Description |
|:--|:--|:--|:--|:--|
| `LANCEDB_URI` | string | yes | `infisical://dev-baile/lancedb/uri` | Canonical: `rest://lakehouse-lance-namespace:8182`. |
| `LANCEDB_API_KEY` | string | yes (prod) | `infisical://dev-baile/lancedb/api_key` | Bearer token for Lance Namespace REST adapter. |
| `LANCEDB_VIEWER_ADMIN_TOKEN` | string | yes (prod) | `infisical://dev-baile/lakehouse/lancedb_viewer_admin_token` | Admin token for standalone LanceDB Viewer UI. |

#### Group 9 — S3 / Garage (9 vars)

| Variable | Type | Required? | Resolved From | Description |
|:--|:--|:--|:--|:--|
| `AWS_ACCESS_KEY_ID` | string | yes (prod) | `infisical://dev-baile/garage/access_key_id` | S3 access key for `lakehouse-garage`. |
| `AWS_SECRET_ACCESS_KEY` | string | yes (prod) | `infisical://dev-baile/garage/secret_access_key` | S3 secret key for `lakehouse-garage`. |
| `AWS_ENDPOINT_URL` | string | yes (prod) | `infisical://dev-baile/garage/s3_endpoint` | Canonical: `http://lakehouse-garage:3900`. |
| `AWS_REGION` | string | no (`garage`) | env block | Literal region string `garage`. |
| `AWS_DEFAULT_REGION` | string | no (`garage`) | env block | Fallback S3 region (`garage`). |
| `GARAGE_ACCESS_KEY_ID` | string | yes (prod) | `infisical://dev-baile/garage/access_key_id` | Backward-compatible alias for `AWS_ACCESS_KEY_ID`. |
| `GARAGE_SECRET_ACCESS_KEY` | string | yes (prod) | `infisical://dev-baile/garage/secret_access_key` | Backward-compatible alias for `AWS_SECRET_ACCESS_KEY`. |
| `GARAGE_RPC_SECRET` | string | yes (prod) | `infisical://dev-baile/lakehouse/rpc_secret` | Garage internal cluster RPC secret. |
| `GARAGE_ADMIN_TOKEN` | string | yes (prod) | `infisical://dev-baile/lakehouse/admin_token` | Garage v2 admin API token. |

#### Group 10 — Embedder & Model Registry (5 vars)

> **Embedder baseline note:** The original 2026-08 env-var contract recorded `BAAI/bge-m3` (`1024`-d); the live CocoIndex 1.4 shared `_lifespan.py` default embedder is now **`google/embeddinggemma-2` (`768`-d)** with `BAAI/bge-m3` (`1024`-d) retained for companion/legacy BIEP tables (see [`MODELS-SCHEMAS-AND-OCR.md`](MODELS-SCHEMAS-AND-OCR.md)).

| Variable | Type | Required? | Resolved From | Description |
|:--|:--|:--|:--|:--|
| `CIANFHOGHLAIM_EMBED_MODEL` | string | yes | `infisical://dev-baile/embed/model` | Shared embedder model ID read by `cocoindex_flows/_shared/_lifespan.py` (`google/embeddinggemma-2` default; `BAAI/bge-m3` fallback). |
| `CIANFHOGHLAIM_EMBED_DIM` | int | yes | `infisical://dev-baile/embed/dim` | Embedding dimension (`768` for `embeddinggemma-2`, `1024` for `bge-m3`). |
| `MLFLOW_EXPERIMENT_NAME` | string | no (`dlt-pipelines`) | env block | Shared experiment default across data pipelines (paired with Group 2). |
| `MLFLOW_S3_ENDPOINT_URL` | URL | yes (prod) | `infisical://dev-baile/lakehouse/s3_endpoint` | `http://lakehouse-garage:3900` (paired with Group 2). |
| `BIEP_REGISTRY_URI` | string | no (`md:cianfhoghlaim`) | env block | DuckDB/MotherDuck registry URI for BIEP notebooks. |

#### Group 11 — `meaisinfhoghlaim` & OCR Backends (14 vars)

| Variable | Type | Required? | Resolved From | Description |
|:--|:--|:--|:--|:--|
| `FALKORDB_HOST` | string | yes | env block | Canonical: `falkordb` (Redis-protocol graph host for Graphiti). |
| `FALKORDB_PORT` | int | yes (`6379`) | env block | In-cluster FalkorDB port (`6379`; `:6380` on host). |
| `FALKORDB_PASSWORD` | string | yes (prod) | `infisical://dev-baile/falkordb/password` | FalkorDB authentication password. |
| `CONFLUENT_API_KEY` | string | optional/prod | `infisical://dev-baile/confluent/api_key` | Kafka client API key (RisingWave / event streaming). |
| `CONFLUENT_API_SECRET` | string | optional/prod | `infisical://dev-baile/confluent/api_secret` | Kafka client API secret. |
| `CONFLUENT_BOOTSTRAP_SERVERS` | string | optional/prod | `infisical://dev-baile/confluent/bootstrap_servers` | Kafka bootstrap servers endpoint. |
| `PADDLEOCR_URL` | URL | yes | env block | Canonical: `http://paddleocr:8000/v1` (`forms` capability). |
| `DOCLING_URL` | URL | yes | env block | Canonical: `http://docling-serve:5001/v1` (`doctags` capability). |
| `DOTS_OCR_URL` | URL | yes | env block | Canonical: `http://dots-ocr:8001/v1` (`tesseract-fallback` capability). |
| `UNSTRACT_URL` | URL | yes | env block | Canonical: `http://unstract:8002/v1` (Unstract parser). |
| `HF_TOKEN` | string | yes (prod) | `infisical://dev-baile/huggingface/token` | Hugging Face Hub token for gated/on-demand model weights. |
| `SLACK_WEBHOOK_URL` | URL | no (optional) | `infisical://dev-baile/slack/webhook_url` | Optional Slack ops alert webhook (empty = graceful skip). |
| `OCR_WEBHOOK_URL` | URL | no (optional) | `infisical://dev-baile/ocr-router/webhook_url` | Optional OCR completion webhook (empty = graceful skip). |
| `LITELLM_BASE_URL` | URL | yes | env block | Canonical: `http://litellm:4000/v1` (unified OpenAI-compatible proxy). |

*(Out of scope of this 62-var table: per-service `LOG_LEVEL`/`OTEL_LOG_LEVEL` debug flags, per-LLM upstream provider keys such as `GEMINI_API_KEY`, and per-stack host port overrides.)*

### 3.3 Secret Resolution Flow & Per-Stack Wireup Matrix

```text
Operator .env (local, gitignored)
  │
  ▼
mise run secrets:init  ──►  Infisical dev-baile vault
                              │
                              ├─► locket-shim:infisical-0.2.2 (sidecar)
                              │     └─► /run/secrets/locket/secrets.env (tmpfs)
                              │           └─► service env (graphiti, cognee, mlflow, dagster, litellm)
                              │
                              └─► otelcol.yaml (logfire / lakehouse collector)
                                    ├─► Logfire exporter ──► Logfire Cloud
                                    └─► otlphttp/langfuse ──► langfuse-web:3000/api/public/otel
```

| Stack | `LANGFUSE_HOST` | `LANGFUSE_PUBLIC_KEY` | `LANGFUSE_SECRET_KEY` | `MLFLOW_TRACKING_URI` | `OTEL_EXPORTER_OTLP_ENDPOINT` | `OTEL_SERVICE_NAME` |
|:--|:-:|:-:|:-:|:-:|:-:|:-:|
| `graphiti` | ✓ L | ✓ L | ✓ L | — | ✓ L | `graphiti` |
| `cognee` | ✓ L | ✓ L | ✓ L | — | ✓ L | `cognee` |
| `mlflow` | — | — | — | ✓ L (server) | ✓ L | `mlflow` |
| `agent-os` | ✓ L | ✓ L | ✓ L | — | — | — |
| `dagster` | ✓ L | ✓ L | ✓ L | — | ✓ env | `dagster` |
| `litellm` | ✓ L | ✓ L | ✓ L | ✓ L | — | — |
| `logfire` (collector) | — | ✓ L | ✓ L | — | — | — |

*(Legend: **✓** = declared in `compose.yaml`; **L** = hydrated via Locket from `secrets.env`. Shared Python instrumentation package: [`../packages/observability/`](../packages/observability/).)*

---

## §4 — MLflow `>= 3.18.0` Contract & Deterministic Scorers

Stack path: [`../bonneagar/stacks/mlflow/compose.yaml`](../bonneagar/stacks/mlflow/compose.yaml) (host port `127.0.0.1:${MLFLOW_PORT:-5050}:5000`, Pangolin endpoint `https://mlflow.cianfhoghlaim.ie`).

1. **`LoggedModel` URIs Only:** Always address models via `models:/{model_id}` using `build_logged_model_uri(model_id)`. Legacy `runs:/{run_id}/model` URIs are rejected.
2. **Pickle-Free Serialization Enforcement:** `validate_pickle_free_format()` permits only `safetensors`, `onnx`, `gguf`, `parquet`, `json`, `mlmodel_json`, and `torch_export` — rejecting `pickle`, `pkl`, `joblib`, `dill`, `cloudpickle`, and `pytorch_pickle`.
3. **Proxy-Less Presigned Garage S3 Artifact URLs:**
   ```python
   from cianfhoghlaim.observability import build_presigned_s3_env

   env = build_presigned_s3_env("http://lakehouse-garage:3900", "mlflow-artifacts")
   # Sets MLFLOW_ENABLE_PROXY_MULTIPART_UPLOAD="false", MLFLOW_SERVE_ARTIFACTS="false",
   # AWS_S3_FORCE_PATH_STYLE="true", AWS_DEFAULT_REGION="garage"
   ```
4. **Multimodal Tracing & Review Queues:** Attach content-addressed Garage S3 image/PDF URIs inline inside traces (zero raw base64 bloat in Postgres) and route low-confidence extractions to MLflow Review Queues.
5. **MemAlign-Calibrated Multimodal Judges:** Calibrate LLM judges against `/media` HITL golden labels prior to promoting prompt or LoRA revisions.
6. **Dataset Name + SHA-256 Binding:** Attach `build_dataset_eval_tags(spec)` to every evaluation run (`dataset.name`, `dataset.version`, `dataset.sha256`, `dataset.source_uri`, `dataset.sensitivity_tier`).
7. **Deterministic Code-Based Scorers (Run Before LLM Judges):**
   - `score_cer_wer(reference, hypothesis)` — Character & Word Error Rate for HTR / OCR.
   - `score_bundle_completeness(required_fields, payload)` — Field coverage for Pydantic v2 + HF Transformers structured extraction.
   - `score_asymmetric_counterfeit_f1(y_true, y_pred, fn_weight=5.0)` — Heavily penalizes false negatives in counterfeit X-ray QA.

---

## §5 — Langfuse v4 (`>= 4.10.0`) & ClickHouse `26.4+` Contract

Stack path: [`../bonneagar/stacks/langfuse/compose.yaml`](../bonneagar/stacks/langfuse/compose.yaml) (Garage S3 buckets `langfuse-events`, `langfuse-media`, `langfuse-exports`).

### 5.1 ClickHouse `26.4+` & Langfuse `>= 4.10.0` Upgrade Checklist (6 Steps)

1. **Snapshot State:** Back up ClickHouse data volumes and Postgres metadata prior to bumping tags.
2. **Verify Lightweight Updates:** Confirm `CLICKHOUSE_LIGHTWEIGHT_DELETE_MODE=lightweight_update` and `CLICKHOUSE_USE_LIGHTWEIGHT_UPDATE=true` in `compose.yaml`.
3. **Upgrade ClickHouse:** Bump `lakehouse-clickhouse` (or Langfuse ClickHouse service) to `26.4+` and wait for healthy ping on `:8123`.
4. **Upgrade Langfuse & SDKs:** Bump `langfuse` and `langfuse-worker` to `>= 4.10.0` alongside Python SDK `langfuse>=4.10.0,<5.0` and JS SDK `@langfuse/client>=5.6.0`.
5. **Verify `events_full` Migrations:** Confirm `CLICKHOUSE_MIGRATION_URL=clickhouse://lakehouse-clickhouse:9000` completes cleanly and `events_full` accepts writes.
6. **Smoke Test Multimodal Experiment:** Upload a synthetic non-vault PNG via `langfuse-media`, run `client.run_experiment()`, validate with `verify_in_memory_experiment_summary()`, and call `langfuse.flush()`.

### 5.2 Langfuse v4 SDK Invariants

- **Content-Addressed Media Tokens:** Emit `@@@langfuseMedia:type=...|id=...|source=...@@@` tokens via `LangfuseMediaRef.to_token()` or `build_langfuse_media_token()`. Never inline raw vault bytes.
- **No Deprecated `update_current_trace()`:** Use `propagate_attributes()` (enforced via `deprecated_update_current_trace_allowed: False` in `build_experiment_config()`).
- **In-Memory Summary Assertion + Flush:** Validate every `client.run_experiment()` output with `verify_in_memory_experiment_summary(summary, required_metrics=[...], min_items=1)` before calling `langfuse.flush()`.

---

## §6 — Target Multimodal Datasets & Version Upgrade Checklist

### 6.1 Multimodal Datasets End-to-End Flow

| Dataset | Sensitivity Tier | Ingestion (`dlt_sources/`) | Extraction (`schemas_src/`) | Storage & Indexing | HITL & Golden Eval |
|:--|:--|:--|:--|:--|:--|
| **1. iOS Photo Exports** | `VAULT` (local-only) | `osxphotos` + SHA-256 dedupe; zero cloud eval | Local Gemma 4 E4B/26B (`:8888`) + PaddleOCR/dots-ocr | Local DuckLake + LanceDB v2 (`stedding/photos/`) | `/media` local review; `score_bundle_completeness()` |
| **2. Celtic HTR** (PAGE-XML / ALTO) | `INTERNAL` / `PUBLIC` | Archive manifest + PAGE-XML/ALTO line crops | PyLaia (`:8881`) vs Gemma 4 LoRA comparison | `s3://cianfhoghlaim/` + DuckLake + LanceDB v2 | `/media` transcription diff; `score_cer_wer()` + MemAlign judge |
| **3. iPhone Counterfeit X-Ray** | `VAULT` (Zone-B isolated) | Air-gapped ingest into `stedding/chosaint_vault/` | Local vision model (`:8888`), zero external API calls | Encrypted local store; `assert_cloud_eval_allowed()` blocks cloud | Expert QA queue; `score_asymmetric_counterfeit_f1(fn_weight=5.0)` |

### 6.2 Runtime & `pyproject.toml` Version Alignment Checklist

When bumping observability runtimes across [`../pyproject.toml`](../pyproject.toml), `web/`, and `bonneagar/stacks/`:

- `pyproject.toml`: `"langfuse>=4.10.0,<5.0"` and `"mlflow>=3.18.0"`
- `web/` packages: `@langfuse/client` `>= 5.6.0`
- `bonneagar/stacks/mlflow/compose.yaml`: `ghcr.io/mlflow/mlflow:>=v3.18.0`
- `bonneagar/stacks/langfuse/compose.yaml`: `langfuse/langfuse-worker:>=4.10.0` (paired with ClickHouse `26.4+`)

---

## §7 — CI Gates & Offline Zero-Egress Verification

```bash
# 1. Enforce secrets.env grammar & observability env-var wiring across stacks
mise run stack-doctor:strict
# (runs: bash scripts/stack-doctor.sh --strict --check-grammar)

# 2. Enforce OTEL_EXPORTER_OTLP_ENDPOINT on all unified lakehouse application services
bash scripts/lakehouse-stack-doctor.sh

# 3. Lint packages/observability
uv run ruff check packages/observability

# 4. Offline zero-egress smoke test of provenance, scorers, Zone-B guard & media tokens
PYTHONPATH=packages/observability/src uv run python -c "
from cianfhoghlaim.observability import (
    DatasetVersionSpec, SensitivityTier, assert_cloud_eval_allowed,
    build_dataset_eval_tags, compute_field_provenance_hash,
    LoggedModelSpec, build_logged_model_uri, build_presigned_s3_env,
    score_cer_wer, score_bundle_completeness, score_asymmetric_counterfeit_f1,
    LangfuseMediaRef, build_experiment_config, verify_in_memory_experiment_summary,
)
spec = DatasetVersionSpec(
    name='celtic-htr', version='1.0.0',
    content_digest='a' * 64, source_uri='s3://cianfhoghlaim/htr/',
    tier=SensitivityTier.INTERNAL,
)
assert_cloud_eval_allowed(spec.tier, spec.source_uri)
assert build_logged_model_uri('m-123') == 'models:/m-123'
assert score_cer_wer('dia duit', 'dia duit')['cer'] == 0.0
assert score_bundle_completeness(['a', 'b'], {'a': 'ok', 'b': ''})['score'] == 0.5
assert score_asymmetric_counterfeit_f1([1, 0], [0, 0])['fn'] == 1.0
print('OK', LangfuseMediaRef('image/png', 'id1').to_token())
"
```

---

## §8 — Cross-References

- Master indices: [`docs/README.md`](README.md) · [`Root README`](../README.md)
- Models, embedders, Pydantic v2 + HF Transformers & OCR fleet: [`MODELS-SCHEMAS-AND-OCR.md`](MODELS-SCHEMAS-AND-OCR.md)
- Lakehouse storage map, DuckLake 1.0 & `codeolas` pipelines: [`DATA-LAKEHOUSE-AND-PIPELINES.md`](DATA-LAKEHOUSE-AND-PIPELINES.md)
- Curriculum & syllabus provenance pipeline: [`CURRICULUM-AND-BIEP.md`](CURRICULUM-AND-BIEP.md)
- Monorepo layout & Root vs `sruth/*` ADR: [`MONOREPO-AND-SRUTH.md`](MONOREPO-AND-SRUTH.md)
- Infrastructure topology, Infisical & Locket secrets: [`INFRASTRUCTURE-AND-DEPLOYMENT.md`](INFRASTRUCTURE-AND-DEPLOYMENT.md) · [`SECURITY-SECRETS-AND-EDGE.md`](SECURITY-SECRETS-AND-EDGE.md)
- Per-stack catalog & observability package: [`stacks/README.md`](stacks/README.md) · [`../packages/observability/`](../packages/observability/)
