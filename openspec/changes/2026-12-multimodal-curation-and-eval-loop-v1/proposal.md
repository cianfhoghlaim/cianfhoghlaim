# Proposal: Multimodal Curation & Evaluation Loop v1

- **Change ID:** `2026-12-multimodal-curation-and-eval-loop-v1`
- **Status:** Phase 0 Proposal (Audit-Backed)
- **Master Plan:** [`docs/architecture/LAKEHOUSE_POST_PRUNE_MASTER_PLAN.md`](../../../docs/architecture/LAKEHOUSE_POST_PRUNE_MASTER_PLAN.md)

## Why

Following the `dlt_sources/` and `cocoindex_flows/` sovereign-domain reorganization, a live `rg` audit across all 11 adjacent repo areas found:
- **85 active/yaml dotted references to pruned `cocoindex_flows.*` paths** (`orchestration`: 77, `agents`: 4, `notebooks`: 3, `web`: 1).
- **40 dotted references to old `dlt_sources.*` paths** (`orchestration`: 30, `meaisinfhoghlaim`: 7, `observability`: 2, `web`: 1).
- **Legacy observability pins & URIs:** `pyproject.toml` pins `langfuse>=4.7.0,<5.0` and `mlflow>=3.0.0`; `observability/mlflow_config.py:478` uses legacy `runs:/`; `meaisinfhoghlaim/training/modal_finetune/` pins `mlflow>=2.10.0` / `langfuse>=2.0.0`; `notebooks/` PEP 723 headers pin `mlflow>=2.13`; `bonneagar/stacks/` runs `mlflow:v3.15.1`, `langfuse:4.7.0`, and `clickhouse-server:25.8`.

DagsHub is winding down (no DVC/DataChain/Pixeltable/Argilla additions). This change aligns the post-prune sovereign domains with a unified multimodal curation and evaluation loop built directly on **DuckLake 1.0 + Garage S3 + LanceDB v2 + MLflow 3.18+ + Langfuse v4.10+**.

## What Changes

1. **P0 — Unbreak Pruned Imports:** Repoint all stale `cocoindex_flows.*` and `dlt_sources.*` imports across `orchestration/`, `meaisinfhoghlaim/`, `agents/`, `notebooks/`, `observability/`, and `web/`.
2. **P1 — Observability & Provenance Plane:**
   - Standardize on `MLflow >= 3.18.0` (`LoggedModel` `models:/{model_id}`, pickle-free formats, presigned Garage S3 URLs).
   - Standardize on `Langfuse >= 4.10.0` (ClickHouse `26.4+` `events_full`, `LangfuseMedia` tokens, `propagate_attributes()`, SDK `run_experiment()`).
   - Enforce `assert_cloud_eval_allowed()` for Zone-B vault datasets (`stedding/chosaint_vault/`, `dlithe_vault/`, `identity/`, `photos_export/`).
   - Wire Metaxy-style `field_provenance_hash` and `cocoindex_flows._shared.dlt_coverage`.
3. **P2 — Three Multimodal Golden-Set Loops:**
   - Celtic HTR (`PAGE-XML/ALTO`, PyLaia `:8881` vs Gemma 4 LoRA, CER/WER scorer).
   - iOS Photos HITL curation → versioned golden sets.
   - Greenfield iPhone counterfeit X-ray (Zone-B isolated, asymmetric counterfeit F1 scorer).

## Non-Goals

- Do **not** add DagsHub, DVC, DataChain, Pixeltable, or Argilla.
- Do **not** mutate raw PDFs, `stedding/`, or `leabharlann/`.
- Do **not** allow Zone-B vault data to egress to cloud LLM/observability endpoints.
