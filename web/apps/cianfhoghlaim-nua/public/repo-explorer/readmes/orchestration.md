# `orchestration/` — Declarative 5-Stage `Dagster dg 1.13+` Asset & Sensor Graph

> **Single Dagster code-location ([`../dg.toml`](../dg.toml) → `orchestration.definitions`) orchestrating `1,159` asset specs, `145` YAML `defs.yaml` Component declarations, `18` change-detection sensors, and `RAGAS` `@dg.asset_check` quality gates.**

---

## 1. 5-Stage Pipeline Architecture & Package Synergy

```mermaid
flowchart LR
    S0["0_foundation/\nPartitions + 18 ChangeDetection\n& Sitemap-Hash Sensors"] --> S1["1_ingestion/\ndlt 1.33+ + Crawl4AI 0.9.6\n-> DuckLake 1.5.5 Raw"]
    S1 --> S2["2_materials/\nLazyPDFFactory + 4-Path OCR\n+ Pydantic v2 @structured_extractor"]
    S2 --> S3["3_model_lifecycle/\nCocoIndex 1.4 EmbeddingGemma-2\n+ Cognee/Graphiti + RAGAS Checks"]
    S3 --> S4["4_asset_generation/\nJupyter / Marimo Snapshots\n+ Zod/Convex/TanStack Routes"]
    S4 --> S5["5_agent_ops/\nGoogle ADK 2.16 + Agno + Modal\n+ Unsloth / Flower Training"]
```

- **Declarative `dg.Component` YAML over Boilerplate (`components/`):** 11 reusable Component classes (`CelticIngestionComponent`, `CelticMaterialsComponent`, `CelticModelLifecycleComponent`, `BIEPSubjectComponent`, `BIEPOCREnsembleComponent`, `KCGCognifyComponent`, etc.) let each new jurisdiction or subject ship as a concise `defs.yaml` + ~30-line `JurisdictionAssetsBase` subclass.
- **Compile-Time CocoIndex R1–R6 AST Guard:** `CelticModelLifecycleComponent` statically verifies target `cocoindex_flows/` modules before Dagster materialization begins, catching broken lifespans or missing `@coco.fn` decorators at load time.

---

## 2. Commands

```bash
mise run dagster:dev                                    # Launch Dagster UI on http://127.0.0.1:3000
uv run dg check yaml && uv run dg check defs            # Validate all 145 Component YAMLs & 1,159 asset specs
uv run dg list defs                                     # List assets, checks, sensors & schedules
uv run python -m orchestration.cli list-assets
```

See [`../dlt_sources/README.md`](../dlt_sources/README.md), [`../cocoindex_flows/README.md`](../cocoindex_flows/README.md), and [`../docs/DATA-LAKEHOUSE-AND-PIPELINES.md`](../docs/DATA-LAKEHOUSE-AND-PIPELINES.md).
