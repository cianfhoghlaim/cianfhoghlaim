# `observability/` — Unified Observability & Multimodal Evaluation Plane

> **Single-source-of-truth bridge (`5bfad132f`):** Root `observability/` stays mapped under `cianfhoghlaim.observability` via `pyproject.toml`, and appends `packages/observability/src/cianfhoghlaim/observability/` to `__path__` so both `from observability import ...` and `from cianfhoghlaim.observability import ...` resolve the exact same modules with zero duplication.

## Core Modules

| Module | Purpose |
| :--- | :--- |
| `env_config.py` | Canonical `CIANFHOGHLAIM_*` env-var matrix (LiteLLM, Langfuse, MLflow, FalkorDB, LanceDB, Logfire, Cognee). |
| `platform_tracer.py` | `PlatformTracer` facade cascading Langfuse → MLflow → Logfire. |
| `langfuse_config.py` | Self-hosted Langfuse v4 tracing (`langfuse.cianfhoghlaim.ie:3000`). |
| `mlflow_config.py` | Self-hosted MLflow 3 tracking & `LoggedModel` (`models:/{model_id}`) registration (`mlflow.cianfhoghlaim.ie:5000`). |
| `ragas_evaluator.py` | RAGAS quality evaluation helpers. |
| `run_lineage.py` | Run lineage tracking for ingestion & extraction pipelines. |
| `dataset_provenance.py` *(bridged)* | `SensitivityTier`, `DatasetVersionSpec` (semver + SHA-256), `compute_field_provenance_hash()`, and fail-closed `assert_cloud_eval_allowed()`. |
| `mlflow_logged_model.py` *(bridged)* | `LoggedModelSpec`, `build_logged_model_uri()` (rejects `runs:/`), `validate_pickle_free_format()`, `build_presigned_s3_env()`, and step-level deterministic scorers (`score_cer_wer`, `score_bundle_completeness`, `score_asymmetric_counterfeit_f1`). |
| `langfuse_multimodal.py` *(bridged)* | `LangfuseMediaRef` (`@@@langfuseMedia:…@@@` tokens, zero direct `langfuse` imports), `build_experiment_config()`, and `verify_in_memory_experiment_summary()`. |

## Documentation & Architecture
- [`docs/OBSERVABILITY.md`](../docs/OBSERVABILITY.md) — Langfuse v4, MLflow 3.18, Logfire OTLP fan-out & multimodal dataset evaluation
- [`docs/DATA-LAKEHOUSE-AND-PIPELINES.md`](../docs/DATA-LAKEHOUSE-AND-PIPELINES.md) — Lakehouse post-prune master plan & storage map
- [`docs/MONOREPO-AND-SRUTH.md`](../docs/MONOREPO-AND-SRUTH.md) — Root vs. `sruth` v7 refactor ADR
