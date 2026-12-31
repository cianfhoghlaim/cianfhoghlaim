# Orchestration — Dagster layer

> The canonical Dagster layer for the Cianfhoghlaim platform: a
> component-based pipeline that walks a corpus from raw disk to an
> agent-consumable, semantically-indexed artifact.

## What this is

`orchestration/` is a single Dagster code-location (`dg.toml` →
`orchestration.definitions`) that loads a mix of hand-written
`@asset`/`@sensor`/`@asset_check` Python decorators and YAML-declared
Dagster Components. Post-v7 flattening this module IS the Dagster
layer — there is no nested `cianfhoghlaim/dagster/` package.

## Architecture

Assets, sensors, and foundation partitions are organised strictly into
numbered stage directories under `orchestration/defs/`:

```
0_foundation/       canonical partitions (`partitions.py`) + 18 change-detection & registry sensors (`sensors/`)
1_ingestion/        DLT sources → DuckLake raw (incl. tertiary, media_intel L1 & instagram_case_study)
2_materials/        Pydantic v2 + HF Transformers/Docling extraction → typed structures (including tertiary & media_intel L2)
3_model_lifecycle/  CocoIndex 1.4 embedding + Cognee cognify + `sync_health` (`sync_assets.py`)
4_asset_generation/ marimo dashboards + thesis figures + TanStack pages + oRPC routes
4_budget/           nightly scraping budget tracking
4_memory/           docs-index polyglot memory job
5_agent_ops/        the agent fleet (adk/agno/custom/meaisinfhoghlaim/media_intel)
```

`4_budget/` and `4_memory/` sit alongside `4_asset_generation/` as
siblings, not sub-stages — the numbering is "stage 4-ish", not
strictly sequential.

Each stage has a matching `Component` class in `orchestration/components/`
that `dg`-style YAML `defs.yaml` files instantiate:

| Component | File |
|:--|:--|
| `CelticIngestionComponent` | `components/layer1_ingestion.py` |
| `CelticMaterialsComponent` | `components/layer2_materials.py` |
| `CelticModelLifecycleComponent`, `CelticFederatedOcrComponent` | `components/layer3_model_lifecycle.py` |
| `CelticAssetGenerationComponent` | `components/layer4_asset_generation.py` |
| `CelticAgentOpsComponent` | `components/layer5_agent_ops.py` |
| `BIEPSubjectComponent` (base) | `components/biep_subject_component.py` |
| `EnglandBoardSubjectComponent` | `components/england_board_subject_component.py` |
| `EnglandCrossBoardComparatorComponent` | `components/england_cross_board_comparator_component.py` |
| `JuniorCycleSubjectComponent`, `JuniorCycleShortCourseComponent`, `JuniorCycleCBAComponent` | `components/junior_cycle_subject_component.py` |
| `KCGCognifyComponent`, `CognifyIngestSensorsComponent`, `KCGSubjectPilotFactoryComponent` | `components/kcg_cognify_component.py` |
| `BIEPOCREnsembleComponent` | `components/biep_ocr_ensemble_component.py` |

`orchestration/components/__init__.py` is the registry surface —
every class instantiated from `defs.yaml` via `type:` must be
re-exported there, or Dagster raises `DagsterUnresolvableSymbolError`
at load time. Its own comments document three past rounds of exactly
that bug.

## Implementation decisions

- **Components over hand-written `@asset` per pipeline** — one
  `dg.Component` subclass per stage means a new per-jurisdiction or
  per-subject pipeline is a YAML `defs.yaml` entry, not a new Python
  file. `JurisdictionAssetsBase` (`defs/2_materials/_base/
  jurisdiction_assets_base.py`) takes this further: each of the 10
  British Isles jurisdictions becomes a ~30-line subclass instead of
  a ~380-line hand-written asset file.
- **R1–R4 static conformance checks at scaffold time** — before
  `CelticModelLifecycleComponent` emits a CocoIndex v1 App asset, it
  statically inspects the target module's source text for 4 required
  patterns (shared lifespan import, canonical ContextKeys, module-scope
  `coco.App(...)`, at least one `@coco.fn`) and raises
  `ConformanceViolation` with the exact rule + fix instructions if any
  are missing — catching a broken CocoIndex flow before Dagster ever
  tries to run it, not after.
- **Unified sensor & partition foundation (`0_foundation/`)** — all 18
  jurisdiction registry, change-feed, OCR completion, and health sensors
  live together in `orchestration/defs/0_foundation/sensors/`, paired
  with consolidated 4-cycle & BIEP v3 `scope x year` partitions in
  `orchestration/defs/0_foundation/partitions.py` (re-exported at
  `orchestration/partitions.py`, with lazy `MetaPathFinder` aliases in
  `orchestration/__init__.py` preserving `orchestration.partitions_v2`,
  `orchestration.defs.sensors*`, `orchestration.defs.sync_assets`, and
  `orchestration.defs.{uog_*,nui_federation,british_isles_tertiary,media_intel}`).

## Layout

| Path | Purpose |
|:--|:--|
| `orchestration/definitions.py` | The `Definitions` entry point (`dg.load_defs()` with a walker fallback) |
| `orchestration/components/` | The 11 Component classes |
| `orchestration/defs/<stage>/` | Per-stage YAML `defs.yaml` + Python assets |
| `orchestration/resources.py` | Shared Dagster resources (DuckLake, LanceDB, secrets) |
| `orchestration/defs/0_foundation/sensors/` | Consolidated registry, DuckLake change-feed, Garage PDF, and health sensors |
| `orchestration/defs/1_ingestion/instagram_case_study/` | Auto-discovered `instagram_profile_case_study` assets, attribution `@asset_check`, `STOPPED` sensor & Mon 06:00 schedule (OCI: `OIDEACHAIS_IG_MEDIA_DIR=/srv/stedding/lakehouse/instagram_media`, `OIDEACHAIS_IG_DUCKDB_PATH=/opt/dagster/storage/instagram_case_study.duckdb`) |
| `orchestration/cli.py` | The real dev CLI: `dev`, `list-assets`, `materialise-leabharlann` |

## Run it

```bash
mise run dagster:dev          # http://localhost:3000 — the real entry point
uv run dg check yaml          # validate all Dagster Component YAML definitions
uv run dg check defs          # validate the full Dagster 1.13+ Definitions graph
uv run dg list defs           # inspect loaded assets, checks, jobs, sensors, schedules
uv run python -m orchestration.cli list-assets
uv run python -m orchestration.cli materialise-leabharlann
```

`dagster-dg-cli` (`dg` 1.13+) is installed in the workspace `.venv` alongside `orchestration/cli.py` and `dg.toml` at the repository root.

## Take it independently

`JurisdictionAssetsBase` + `make_jurisdiction_assets()` is the
cleanest piece to lift: point `pipeline_factory` at your own dlt
pipeline and you get an `AssetsDefinition` with the right group name
and partitioning for free. See
[`docs/MONOREPO-AND-SRUTH.md`](../docs/MONOREPO-AND-SRUTH.md)
for the fuller per-area breakdown.

## Known gaps

- `orchestration/defs/1_ingestion/` has placeholder YAMLs under
  paths for nations absorbed into the v3 generic jurisdiction pattern.

## Cross-references

- `.agents/skills/dagster/SKILL.md` — Dagster 1.13+ patterns
- `.agents/skills/dlt/SKILL.md` — DLT integration
- `.agents/skills/agent-fleet-orchestration/SKILL.md` — the agent fleet
- `openspec/specs/dagster-5-layer-component-architecture/spec.md`
