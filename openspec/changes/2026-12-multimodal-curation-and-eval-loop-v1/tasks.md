# Tasks: Multimodal Curation & Evaluation Loop v1

## P0 — Unbreak Stale Pruned Imports

- [ ] Repoint **77** pruned `cocoindex_flows.*` and **30** old `dlt_sources.*` references in `orchestration/defs/` and `orchestration/pipelines/*/defs.yaml` using [`cocoindex_flows/LEGACY_ALIASES.md`](../../../cocoindex_flows/LEGACY_ALIASES.md) and [`dlt_sources/LEGACY_ALIASES.md`](../../../dlt_sources/LEGACY_ALIASES.md).
- [ ] Repoint **7** `dlt_sources.cultural_heritage.*` imports in `meaisinfhoghlaim/datasets/{irish_htr_dataset,celtic_exam_htr_dataset}.py`.
- [ ] Repoint **4** `cocoindex_flows.*` references in `agents/{tools/curriculum.py,adk/subjects/lc/mathematics.py,adk/tools/image_generation.py}`.
- [ ] Repoint **3** `cocoindex_flows.*` imports in `notebooks/{29_4_stage_plane_demo.py,13_official_media_02_email_inbox_triage.py}`.
- [ ] Repoint **2** `dlt_sources.cultural_heritage.*` imports in `observability/hitl_ops_service.py:1183-1184`.
- [ ] Repoint `web/hono-api/src/routes/sruth/_sruth_bridge.py:350` (`dlt_sources.raw_files.gemini_deep_research`) and update `web/hono-api/src/routes/copilotkit/image-generation.ts:231`.
- [ ] Verify `dg list defs` passes with 0 load errors and `mise run agents:smoke && mise run agents:audit` pass.

## P1 — MLflow 3.18+, Langfuse v4.10+, Provenance & Coverage

- [ ] Bump root `pyproject.toml` pins: `langfuse>=4.10.0,<5.0` and `mlflow>=3.18.0`.
- [ ] Bump `meaisinfhoghlaim/training/modal_finetune/{embed_batch,finetune_irish}.py` from `mlflow>=2.10.0` / `langfuse>=2.0.0` to `mlflow>=3.18.0` / `langfuse>=4.10.0,<5.0`.
- [ ] Bump inline PEP 723 `"mlflow>=2.13"` headers in `notebooks/{12_uog_exam_papers,13_nui_federation,14_uog_students_union,15_personal_archive}.py` to `"mlflow>=3.18.0"`.
- [ ] Replace legacy `runs:/` in `observability/mlflow_config.py:478` with `models:/{model_id}` (`LoggedModel`).
- [ ] Dedicated infra PR: upgrade `bonneagar/stacks/lakehouse/compose.yaml:227` ClickHouse `25.8` → `26.4+`, `bonneagar/stacks/langfuse/compose.yaml:36,126` `4.7.0` → `>=4.10.0`, and `bonneagar/stacks/mlflow/{compose.yaml,compose.oci.yaml}` `v3.15.1` → `>=v3.18.0`.
- [ ] Wire Metaxy-style `field_provenance_hash` into DuckLake snapshot metadata and add Dagster check calling `cocoindex_flows._shared.dlt_coverage`.
- [ ] Refresh stale slash-path markdown references in `notebooks/`, `baml_src/` comments, `bonneagar/docs/`, and `bonneagar/stacks/*/README.md`.

## P2 — Multimodal Golden Sets & CI Gates

- [ ] Wire Celtic HTR (`PAGE-XML/ALTO`) evaluation comparing PyLaia (`:8881`) vs Gemma 4 LoRA using `score_cer_wer` and MLflow `LoggedModel`.
- [ ] Wire iOS photo exports → `/media` HITL review → immutable versioned golden eval datasets with Zone-B egress guard (`assert_cloud_eval_allowed()`).
- [ ] Scaffold greenfield iPhone counterfeit X-ray evaluation loop strictly isolated inside `stedding/chosaint_vault/` using `score_asymmetric_counterfeit_f1`.
- [ ] Add CI lint gate failing on pruned `cocoindex_flows.*` paths, old `dlt_sources.*` paths, `runs:/`, or `update_current_trace`.
