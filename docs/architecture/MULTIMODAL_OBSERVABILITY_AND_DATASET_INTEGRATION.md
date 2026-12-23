# Multimodal Observability & Dataset Integration (`cianfhoghlaim`)

> **Canonical guide for replacing DagsHub/DVC/Argilla/Pixeltable with a self-hosted DuckLake 1.0 + Garage S3 + LanceDB v2 + MLflow 3.18+ + Langfuse v4 observability plane.**
> Helper package: [`packages/observability/src/cianfhoghlaim/observability/`](../../packages/observability/src/cianfhoghlaim/observability/__init__.py) · Lakehouse map: [`DATA_STORAGE_AND_LAKEHOUSE_MAP.md`](DATA_STORAGE_AND_LAKEHOUSE_MAP.md)

---

## 1. Why DagsHub, DVC, DataChain, Pixeltable, and Argilla Are Skipped

DagsHub is winding down (Dec 12, 2026 announcement → Feb 2027 shutdown). Adding DVC, DataChain, Pixeltable, or Argilla would introduce redundant metadata catalogs, brittle pointer files, and extra cloud egress paths.

| Retired / Skipped Tool | Cianfhoghlaim Replacement | Role |
| :--- | :--- | :--- |
| **DagsHub / DVC** | **DuckLake 1.0 + Garage S3** (`s3://cianfhoghlaim/`, `s3://ducklake/`) | ACID table snapshots, time-travel, SHA-256 content-addressed blobs |
| **DataChain / Pixeltable** | **`dlt_sources/` + `cocoindex_flows/` + LanceDB v2** | Incremental Python pipelines, multimodal vector + FTS RRF search |
| **File/row lineage hashes** | **Metaxy-style `compute_field_provenance_hash()`** | Deterministic SHA-256 hash over sorted field dicts |
| **Argilla** | **`/media` HITL Review Route + MLflow Review Queues** | Native human-in-the-loop verification & golden dataset curation |

All provenance and eval helpers live in pure-stdlib, zero-egress modules under [`cianfhoghlaim.observability`](../../packages/observability/src/cianfhoghlaim/observability/__init__.py):

- [`dataset_provenance.py`](../../packages/observability/src/cianfhoghlaim/observability/dataset_provenance.py) — `SensitivityTier`, `DatasetVersionSpec`, `compute_field_provenance_hash()`, `build_dataset_eval_tags()`, `assert_cloud_eval_allowed()`
- [`mlflow_logged_model.py`](../../packages/observability/src/cianfhoghlaim/observability/mlflow_logged_model.py) — `LoggedModelSpec`, `build_logged_model_uri()`, `build_presigned_s3_env()`, `validate_pickle_free_format()`, `score_cer_wer()`, `score_bundle_completeness()`, `score_asymmetric_counterfeit_f1()`
- [`langfuse_multimodal.py`](../../packages/observability/src/cianfhoghlaim/observability/langfuse_multimodal.py) — `LangfuseMediaRef`, `build_langfuse_media_token()`, `build_experiment_config()`, `verify_in_memory_experiment_summary()`

---

## 2. Observability Plane Architecture

```mermaid
flowchart LR
    Ingest["dlt_sources/<br/>(SHA-256 + SensitivityTier)"]
    Extract["baml_src/<br/>(Typed Extraction)"]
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

### Zone-B Air-Gap Enforcement (Fail-Closed)

Before **any** cloud evaluator, LLM judge, or external trace exporter runs, call:

```python
from cianfhoghlaim.observability import SensitivityTier, assert_cloud_eval_allowed

assert_cloud_eval_allowed(tier, source_uri)
```

This raises `PermissionError` whenever `tier is SensitivityTier.VAULT` or `source_uri` matches protected markers (`stedding/chosaint_vault`, `stedding/dlithe_vault`, `stedding/identity`, `photos_export`, `stedding/photos`). Zone-B assets MUST route exclusively to local Tier-3 Unsloth Studio Gemma 4 on `:8888`.

---

## 3. MLflow `>= 3.18.0` Setup (`bonneagar/stacks/mlflow/`)

Current baseline in [`bonneagar/stacks/mlflow/compose.yaml`](../../bonneagar/stacks/mlflow/compose.yaml): `ghcr.io/mlflow/mlflow:v3.15.1` (host port `127.0.0.1:${MLFLOW_PORT:-5050}:5000`, public `https://mlflow.cianfhoghlaim.ie`).

### Required Configuration

1. **`LoggedModel` URIs only** — use `models:/{model_id}` via `build_logged_model_uri(model_id)`. Legacy `runs:/{run_id}/model` paths are rejected by the helper.
2. **Pickle-free serialization enforcement** — `validate_pickle_free_format()` accepts only `safetensors`, `onnx`, `gguf`, `parquet`, `json`, `mlmodel_json`, and `torch_export`; rejects `pickle`, `pkl`, `joblib`, `dill`, `cloudpickle`, and `pytorch_pickle`.
3. **Proxy-less presigned Garage S3 artifact URLs** — generate env config via:
   ```python
   from cianfhoghlaim.observability import build_presigned_s3_env

   env = build_presigned_s3_env("http://lakehouse-garage:3900", "mlflow-artifacts")
   # Sets MLFLOW_ENABLE_PROXY_MULTIPART_UPLOAD="false", MLFLOW_SERVE_ARTIFACTS="false",
   # AWS_S3_FORCE_PATH_STYLE="true", AWS_DEFAULT_REGION="garage"
   ```
4. **Multimodal Tracing & Review Queues** — attach content-addressed Garage S3 image/PDF refs inline inside traces (no raw base64 bloat in Postgres) and route low-confidence items into MLflow Review Queues for human verification.
5. **MemAlign-calibrated Multimodal Judges** — calibrate LLM judges against `/media` HITL golden labels before promoting new prompt or LoRA revisions.
6. **Dataset name + SHA-256 binding** — attach `build_dataset_eval_tags(spec)` to every run so `dataset.name`, `dataset.version`, `dataset.sha256`, `dataset.source_uri`, and `dataset.sensitivity_tier` are queryable.
7. **Deterministic Code-Based Scorers** — run before LLM judges to catch regressions cheaply:
   - `score_cer_wer(reference, hypothesis)` for HTR / OCR.
   - `score_bundle_completeness(required_fields, payload)` for BAML structured extraction.
   - `score_asymmetric_counterfeit_f1(y_true, y_pred, fn_weight=5.0)` for counterfeit X-ray QA (heavily penalizing missed counterfeits).

---

## 4. Langfuse v4 Setup (`bonneagar/stacks/langfuse/`)

Current baseline in [`bonneagar/stacks/langfuse/compose.yaml`](../../bonneagar/stacks/langfuse/compose.yaml): `langfuse/langfuse-worker:4.7.0`, Garage S3 buckets `langfuse-events` and `langfuse-media`, ClickHouse at `http://lakehouse-clickhouse:8123`.

### ClickHouse `26.4+` Upgrade Checklist (6 Steps)

1. **Snapshot state**: Back up ClickHouse data volume and Postgres metadata before bumping image tags.
2. **Verify deletion mode**: Confirm `CLICKHOUSE_LIGHTWEIGHT_DELETE_MODE=lightweight_update` and `CLICKHOUSE_USE_LIGHTWEIGHT_UPDATE=true` in `compose.yaml`.
3. **Bump ClickHouse image**: Upgrade `lakehouse-clickhouse` to `26.4+` and wait for healthy ping on `:8123`.
4. **Bump Langfuse images**: Upgrade `langfuse` and `langfuse-worker` to `>= 4.10.0` (with Python SDK `langfuse>=4.10.0,<5.0` and JS SDK `@langfuse/client>=5.6.0`).
5. **Validate `events_full` migrations**: Confirm `CLICKHOUSE_MIGRATION_URL=clickhouse://lakehouse-clickhouse:9000` completes cleanly and `events_full` table accepts writes.
6. **Smoke test multimodal ingestion**: Upload a synthetic non-vault PNG via `langfuse-media`, run one `client.run_experiment()` call, verify in-memory summary with `verify_in_memory_experiment_summary()`, and call `langfuse.flush()`.

### SDK Contract

- **Content-addressed media tokens**: Build `@@@langfuseMedia:type=...|id=...|source=...@@@` via `LangfuseMediaRef.to_token()` or `build_langfuse_media_token()`. Never inline raw vault bytes.
- **No deprecated `update_current_trace()`**: Use `propagate_attributes()` (enforced as `deprecated_update_current_trace_allowed: False` in `build_experiment_config()`).
- **In-memory assertion + flush**: Always pass the `client.run_experiment()` result through `verify_in_memory_experiment_summary(summary, required_metrics=[...], min_items=1)` before calling `langfuse.flush()`.

---

## 5. Target Multimodal Datasets End-to-End Flow

| Dataset | Sensitivity Tier | Ingestion (`dlt_sources/`) | Extraction (`baml_src/`) | Storage & Indexing | HITL & Golden Eval |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1. iOS Photo Exports** | `VAULT` (local-only) | `osxphotos` + SHA-256 dedupe; never cloud-evaluated | Local Gemma 4 E4B/26B (`:8888`) + PaddleOCR/dots-ocr | Local DuckLake + LanceDB v2 (`stedding/photos/`) | `/media` local review; `score_bundle_completeness()` |
| **2. Celtic HTR** (PAGE-XML / ALTO) | `INTERNAL` / `PUBLIC` | Archive manifest + PAGE-XML/ALTO line crops | PyLaia (`:8881`) vs Gemma 4 LoRA comparison | `s3://cianfhoghlaim/` + DuckLake + LanceDB v2 | `/media` transcription diff; `score_cer_wer()` + MemAlign judge |
| **3. iPhone Counterfeit X-Ray** (greenfield) | `VAULT` (Zone-B isolated) | Air-gapped ingest into `stedding/chosaint_vault/` | Local vision model (`:8888`), zero external API calls | Encrypted local store; `assert_cloud_eval_allowed()` blocks cloud | Expert QA queue; `score_asymmetric_counterfeit_f1(fn_weight=5.0)` |

---

## 6. `pyproject.toml` Version Bump Checklist

Update root [`pyproject.toml`](../../pyproject.toml) when upgrading runtime services:

- [ ] Line 42: `"langfuse>=4.7.0,<5.0"` → `"langfuse>=4.10.0,<5.0"`
- [ ] Line 46: `"mlflow>=3.0.0"` → `"mlflow>=3.18.0"`
- [ ] `web/` TypeScript package(s): `@langfuse/client` → `>=5.6.0`
- [ ] `bonneagar/stacks/mlflow/compose.yaml`: `ghcr.io/mlflow/mlflow:v3.15.1` → `>=v3.18.0`
- [ ] `bonneagar/stacks/langfuse/compose.yaml`: `langfuse/langfuse-worker:4.7.0` → `>=4.10.0` (with ClickHouse `26.4+`)

---

## 7. Verification Commands (Offline-Safe)

```bash
# 1. Lint packages/observability
uv run ruff check packages/observability

# 2. Smoke import & assertions (zero network / zero egress)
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
