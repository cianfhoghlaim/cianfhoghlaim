# Data Storage & Lakehouse Connection Map (`cianfhoghlaim`)

> **Canonical developer & operator guide answering: where are the gigabytes of scraped/downloaded PDFs stored, how are they organised by sub-nation, and how do they connect into Garage S3, DuckLake Postgres, LanceDB, and the Flagship UI?**
> Live Inspector: `http://localhost:3087/ops` → **Storage & PDF-to-Lakehouse Map** · API: `GET /api/ops/storage-map` · Sync CLI: [`scripts/sync_british_isles_corpus_to_lakehouse.py`](../../scripts/sync_british_isles_corpus_to_lakehouse.py)

---

## 1. Where Every Gigabyte Lives (Physical Storage Roots)

> [!IMPORTANT]
> **Nothing inside `../stedding/` or `../leabharlann/` is committed to Git.**
> - `../stedding/` is the gitignored local data, download, vault, and DuckDB workspace.
> - `../leabharlann/` is a strictly **read-only** research corpus worktree (**never mutate or delete files here**).
> - `cianfhoghlaim/storage/` and `cianfhoghlaim/data/` contain **0 PDFs** — all scraped education corpora live in `../stedding/downloads/british_isles/`.

| Physical Root | Role | Measured Size | PDF Count | Notes |
| :--- | :--- | ---: | ---: | :--- |
| **`../stedding/downloads/british_isles/`** | **Primary Scraped British Isles Education Corpus** | **13.5 GB** | **5,185 PDFs** (21,351 files) | Canonical input to DLT / Dagster / `sync_british_isles_corpus_to_lakehouse.py` |
| `../stedding/downloads/british_isles/republic_of_ireland/` | Tier 1: ROI (NCCA, SEC, DoE, Oide) | **6.3 GB** | **5,003 PDFs** (20,234 files) | `pdf_corpus/` (5.4G), `leaving_certificate/` (240M, 18 subjects), `junior_cycle/` (179M), `aistear/` (157M), `ncca.ie/` (148M), `curriculumonline.ie/` (73M), `oide.ie/` (58M), `examinations.ie/` (31M) |
| `../stedding/downloads/british_isles/england/` | Tier 1: England (DfE, NCCE, AQA/Edexcel/OCR) | **7.2 GB** | **129 PDFs** (939 files) | `statistics/` (6.9G DfE/ONS/UCAS), `lesson_plans/computing/` (260M NCCE). **0 GCSE / 0 A-Level board PDFs yet (Wave 2)** |
| `../stedding/downloads/british_isles/northern_ireland/` | Tier 1: NI (CCEA, DENI) | **39 MB** | **53 PDFs** (178 files) | `a_level/` (21M, 7–8 subjects), `gcse/` (17M, 11 subjects), `ks3/` (24K), `deni_circulars/` (0 B — Wave 2) |
| `../stedding/downloads/british_isles/{scotland,wales,isle_of_man,jersey,guernsey}/` | Tier 2: Transfer Sub-Nations | **0 B** | **0 PDFs** | Directories created; English-medium SQA/WJEC/DESC downloaders scheduled for Wave 2 |
| `../stedding/gemini_hackathon_data/` | Legacy Multi-Subnation Pilot Samples | **241 MB** | Mixed | `ireland/` (222M), `England/` (9.8M), `Scotland/` (2.7M), `Wales/` (1.5M), `Northern Ireland/` (1.4M), `Isle of Man/` (120K) |
| `../stedding/lakehouse/` | Local DuckDB & LanceDB Workbenches | **54 MB** | 12 `.duckdb` files | `tuatha_workbench.duckdb`, `observability_lineage.duckdb`, `hitl_reviews.duckdb`, `infra_catalog.duckdb`, `british_isles_corpus_manifest.duckdb` |
| `sruth/tuatha/sources/duckdb/` | Official Documents Seed DuckDB | **1.3 MB** | 1 `.duckdb` file | `tuatha_official_documents.duckdb` |
| `../leabharlann/` | **Read-Only** Research & Zotero Corpus | **3.5 GB** | **1,366 PDFs** | `ollscoil_na_gaillimhe/` (2.2G), `gaeilge/` (621M), `zotero/` (381M), `mata/` (146M) — Phase 3 deferred |

---

## 2. How Local Disk Connects to the Deployed Lakehouse

```mermaid
flowchart LR
    Disk["1. Local Scraped PDFs<br/>../stedding/downloads/british_isles/<br/>(13.5 GB · 5,185 PDFs)"]
    Sync["2. Manifest & S3 Mirror<br/>scripts/sync_british_isles_corpus_to_lakehouse.py<br/>(SHA-256 deduplicated)"]
    Garage["3. Garage S3 (:3900)<br/>s3://cianfhoghlaim/{subnation}/{qual}/{subject}/<br/>s3://ducklake/ (Parquet)"]
    PG["4. DuckLake Postgres (:5433)<br/>db: ducklake_cianfhoghlaim<br/>subject_registry · *_documents · cross_border_equivalency"]
    Extract["5. Docling / PyMuPDF4LLM + BAML<br/>ExtractCurriculumSyllabus + ExtractFIBOSyllabusDiagram<br/>CocoIndex bge-m3 -> LanceDB (:8182)"]
    UI["6. Flagship UI (:3087) & Marimo (:2719)<br/>/provenance · /hitl · /ops"]

    Disk --> Sync --> Garage --> Extract
    Sync --> PG --> UI
    Extract --> PG
```

### Deployed Lakehouse Services (`bonneagar/stacks/lakehouse/compose.yaml`)

| Service | Host Endpoint | Container | Role |
| :--- | :--- | :--- | :--- |
| **DuckLake Postgres 16** | `localhost:5433` (`db: ducklake_cianfhoghlaim`) | `lakehouse-postgres` | Canonical DuckLake metadata catalog (`ie_curriculum_cohorts`, `ie_documents`, `ni_curriculum_cohorts`, `ni_documents`, `extracted_documents`, `education.subjects`, `subject_registry`) |
| **Garage S3 v2.4.1** | `http://localhost:3900` (admin `:3903`) | `lakehouse-garage` | S3-compatible object store holding raw PDFs (`cianfhoghlaim`, `oideachais`), DuckLake Parquet (`ducklake`), Iceberg (`iceberg`), and Lance vectors (`lance`) |
| **Lakekeeper Iceberg REST** | `http://localhost:8181` | `lakehouse-lakekeeper` | Apache Iceberg REST catalog backed by Postgres + Garage S3 |
| **Lance Namespace Sidecar** | `http://localhost:8182` | `lakehouse-lance-namespace` | Vector table mount (`BAAI/bge-m3` 1024-d embeddings) |
| **Cognee & Graphiti** | `http://localhost:8100` & `:8101` | `lakehouse-cognee`, `lakehouse-graphiti` | Knowledge graph & bi-temporal memory layers (FalkorDB `:6381`, Memgraph `:7687`) |

---

## 3. Operator Commands (Inspect, Dry-Run, Sync)

```bash
# 1. Inspect live storage + Garage S3 + DuckLake sync gap in terminal
uv run python -c "import json; from observability.storage_inventory_service import get_storage_and_lakehouse_map; print(json.dumps(get_storage_and_lakehouse_map(), indent=2))"

# 2. Dry-run classification of all 5,185 local PDFs (zero writes)
uv run python scripts/sync_british_isles_corpus_to_lakehouse.py --subnation all --dry-run

# 3. Write canonical manifest to ../stedding/lakehouse/british_isles_corpus_manifest.duckdb
uv run python scripts/sync_british_isles_corpus_to_lakehouse.py --subnation all --write-duckdb

# 4. Mirror raw PDFs into Garage S3 (s3://cianfhoghlaim/...) with SHA-256 deduplication
uv run python scripts/sync_british_isles_corpus_to_lakehouse.py --subnation ie --write-duckdb --upload-s3
```

> [!CAUTION]
> Always use `--keep-volumes` when stopping the local lakehouse (`bash scripts/lakehouse_unified_down.sh --keep-volumes`) so Postgres catalog state and Garage S3 objects are preserved.
