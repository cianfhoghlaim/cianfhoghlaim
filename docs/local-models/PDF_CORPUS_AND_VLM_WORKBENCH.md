# PDF Corpus & VLM Workbench — Standalone Developer Handbook

> **Audit date:** 2026-12-21  
> **Primary jurisdiction:** Republic of Ireland (`jurisdiction="ie"` — Leaving Certificate & Junior Cycle)  
> **Lateralization targets:** Northern Ireland (`"ni"`), England (`"eng"`), plus `"sct"`, `"wls"`, `"im"`, `"je"`, `"gg"`  
> **Companion hardware/model guide:** [`UNSLOTH_GEMMA4_MACBOOK_M4_MAX_GUIDE.md`](./UNSLOTH_GEMMA4_MACBOOK_M4_MAX_GUIDE.md)

This handbook is written so you can inspect, audit, organize, and compare PDF extraction pipelines **directly from your terminal without an AI agent**. Every path, table name, and count below was verified read-only on disk on 2026-12-21.

---

## 1. One-Command Corpus Stocktake (Start Here)

Run the read-only stocktake CLI to see exactly what PDFs exist on disk, how they group into Subject Bundles, what has actually been processed, and which slots are missing:

```bash
cd /Users/cianmacandeisigh/dev/cianfhoghlaim

# Full Republic of Ireland (LC/JC/SC/Aistear) report in Markdown
uv run python scripts/pdf_corpus_stocktake.py --jurisdiction ie --format markdown

# Inspect one subject in detail (e.g., chemistry, geography, mathematics, computer_science, gaeilge)
uv run python scripts/pdf_corpus_stocktake.py --jurisdiction ie --subject chemistry --format table

# List exact missing bundle slots (exam papers without matching marking schemes, missing syllabi, etc.)
uv run python scripts/pdf_corpus_stocktake.py --jurisdiction ie --check-missing --format table

# Export machine-readable JSON for notebooks or CI
uv run python scripts/pdf_corpus_stocktake.py --jurisdiction ie --format json --output /tmp/ie_stocktake.json

# Lateralize to Northern Ireland or England with the same command
uv run python scripts/pdf_corpus_stocktake.py --jurisdiction ni --format table
uv run python scripts/pdf_corpus_stocktake.py --jurisdiction eng --format table
```

> **Optional deeper classification:** Add `--peek-headers` to open opaque `examinations.ie` filenames with PyMuPDF and inspect page-1 header text. It is slower (~10–20s extra) than the default metadata scan, so it is opt-in.

> **Safety guarantee:** `scripts/pdf_corpus_stocktake.py` and `notebooks/_shared/pdf_observability.py` are **100% read-only** (`read_only=True`, `followlinks=False`). They never move, copy, delete, or overwrite raw PDFs or `stedding/` files.

---

## 2. Exact On-Disk Storage Map (Verified 2026-12-21)

### 2.1 Raw PDF Directories (`stedding/` — Gitignored Local Storage)

| Jurisdiction | Directory | Regular PDFs (no symlinks) | Size | Subfolders |
| :--- | :--- | ---: | ---: | :--- |
| **Republic of Ireland (`ie`)** | `/Users/cianmacandeisigh/dev/stedding/downloads/british_isles/republic_of_ireland/` | **5,003** | **6,119.2 MB** | `curriculumonline.ie/`, `examinations.ie/`, `ncca.ie/`, `oide.ie/`, `pdf_corpus/`, `leaving_certificate/`, `junior_cycle/`, `senior_cycle/`, `aistear/`, `primary/` |
| **Northern Ireland (`ni`)** | `/Users/cianmacandeisigh/dev/stedding/downloads/british_isles/northern_ireland/` | **56** | **37.7 MB** | `a_level/`, `gcse/`, `ks3/`, `deni_circulars/` |
| **England (`eng`)** | `/Users/cianmacandeisigh/dev/stedding/downloads/british_isles/england/` | **129** | **116.0 MB** | `a_level/`, `gcse/`, `gov_policies/`, `lesson_plans/`, `statistics/` |
| **Wales (`wls`) / Scotland (`sct`)** | `/Users/cianmacandeisigh/dev/stedding/downloads/british_isles/{wales,scotland}/` | 4 / 3 (manifest) | 1.9 / 4.4 MB | Seeded stubs |
| **Crown Dependencies (`im`/`je`/`gg`)** | `/Users/cianmacandeisigh/dev/stedding/downloads/british_isles/{isle_of_man,jersey,guernsey}/` | 0 | — | Pending ingestion |

> **Why symlinks are skipped:** `scripts/organize_ireland_pdf_corpus.py --apply` creates non-destructive symlinks inside `leaving_certificate/<subject>/` and `junior_cycle/<subject>/` pointing back to `pdf_corpus/`. The stocktake scanner uses `followlinks=False` and skips `is_symlink()` so those aliases are never double-counted.

### 2.2 Manifests, Lakehouse Tables & Vector Indexes

| Layer | Exact Path | Key Tables & Live Row Counts |
| :--- | :--- | :--- |
| **ROI Scrape Manifest (DuckDB)** | `../stedding/downloads/british_isles/republic_of_ireland/scrape_manifest.duckdb` | `main.curriculum_endpoints` (`19,666` rows, `4,469` PDFs), `main.scrape_files` (`16,650` rows) |
| **ROI Scrape Manifest (Parquet/JSONL)** | `../stedding/downloads/british_isles/republic_of_ireland/key_curriculum_endpoints.parquet` | Pre-filtered key curriculum endpoints (fast DuckDB/Polars reads) |
| **British Isles Corpus Manifest** | `../stedding/lakehouse/british_isles_corpus_manifest.duckdb` | `corpus_manifest.british_isles_pdfs` (`5,194` rows: `ie=5,006`, `en=125`, `ni=56`, `wl=4`, `sc=3`) |
| **Local Lakehouse (Extraction Log)** | `../stedding/lakehouse/local_lake.duckdb` | `cianfhoghlaim.extracted_documents` (`2` rows), `cianfhoghlaim.ie_documents` (`1`), `cianfhoghlaim.ni_documents` (`1`), `education.subjects` (`720`) |
| **Unified Curriculum DLT DB** | `data/curriculum_unified.duckdb` | `curriculum.curriculum_pdfs` (`26`), `curriculum.pdf_extracted_text` (`14`, all `backend='paddleocr'`, `model_id='paddleocr-v4'`) |
| **NI + ROI Secondary Lakehouse** | `data/ni_roi_secondary_lakehouse.duckdb` | `cianfhoghlaim.roi_corpus_manifest` (`19,167`), `cianfhoghlaim.ni_secondary_documents` (`72`), `cianfhoghlaim.document_chunks` (`1,765`), `cianfhoghlaim.english_deep_dive` (`30`), `cianfhoghlaim.cross_border_equivalency` (`56`), `cianfhoghlaim.subject_registry` (`126`) |
| **Local LanceDB Vector Indexes** | `../stedding/lakehouse/lancedb/` | `deep_research_chunks.lance`, `leabharlann_chunks.lance` *(Note: ROI LC/JC PDF chunks are not yet indexed into a dedicated LanceDB table here.)* |

---

## 3. Source Scrapers & Processing Layers

### 3.1 Where the Scrapers Live (`dlt_sources/`)

| Jurisdiction | Directory | Notes |
| :--- | :--- | :--- |
| **Republic of Ireland (`ie`)** | `dlt_sources/british_isles/republic_of_ireland/education/` + `ncca_root_pdfs.py` | 50+ modules covering NCCA, CurriculumOnline, SEC (`examinations.ie`), Oide, and subject-specific PDFs |
| **Northern Ireland (`ni`)** | `dlt_sources/british_isles/northern_ireland/education/` | CCEA GCSE / A-Level / KS3 specifications & DENI circulars |
| **England (`eng`)** | `dlt_sources/british_isles/england/education/` | DfE / Ofqual / exam-board specifications & computing/art corpora |
| **Shared schemas** | `dlt_sources/british_isles/_cross/curriculum_schemas.py` | Cross-jurisdiction curriculum schemas |
| **Non-destructive organizer** | `scripts/organize_ireland_pdf_corpus.py` | Creates symlinks in `leaving_certificate/` and `junior_cycle/` (`--dry-run` / `--apply`) |

### 3.2 The 4 Processing Layers (and What Has Actually Run Today)

| Layer | Tools / Engines | Purpose | Live ROI Status (2026-12-21) |
| :--- | :--- | :--- | :--- |
| **0. Raw Disk & Manifest** | Scrapers + `organize_ireland_pdf_corpus.py` + `pdf_corpus_stocktake.py` | Discover, hash (`sha256`), organize, and audit gaps | **5,003** real PDFs on disk (`SHA-256` tracked for all `5,003`) |
| **1. Fast Native / Classical OCR** | `PyMuPDF` / `pymupdf4llm`, `docling-serve` (`:5001`), `paddleocr` (`:8891`), `tesseract` (`:8889`), `unstract` (`:8002`) | Fast text/markdown extraction for digital PDFs & baseline OCR comparison | **`4`** matched in live IE extraction tables (`14` total `paddleocr-v4` rows in `curriculum_unified.duckdb`, `2` seed rows in `local_lake.duckdb`) |
| **2. Local Multimodal VLM** | Unsloth Studio Gemma 4 (`26B-A4B`, `12B`, `E4B` on `:8888/v1`), `PaddleOCR-VL-1.6`, `dots.ocr`, `Molmo2` | Diagrams, scanned/handwritten exams, Gaeilge fadas/Seanchló, maps, formulas, marking-scheme rubrics | **`0` `vlm_done`** (`1,471` `vlm_pending` priority PDFs; awaiting model weight download — see companion hardware guide) |
| **3. Structured BAML Extraction** | `baml_src/` (`ExtractCurriculumSyllabus`, `ExtractExamPaperLayout`, `ExtractMarkingSchemeGuideline`, etc.) | Typed Pydantic/Zod JSON into DuckLake & Convex | **`0` `baml_extracted`** |

> **Honesty rule:** Never mark un-run PDFs as extracted. The stocktake CLI reports `raw_only=3,528`, `vlm_pending=1,471`, `classical_ocr_done=4`, `vlm_done=0`, `baml_extracted=0` strictly from the live DuckDB tables above.

---

## 4. Subject Bundles & Extraction Archetypes

A **Subject Bundle** groups every related PDF for a subject by `(jurisdiction, stage, subject, level, language, year)` across canonical slots:

- `syllabus_spec` — Official syllabus / specification / curriculum framework
- `exam_paper` — Past or live examination paper (`HL` / `OL` / `FL` / `CL`, `en` / `ga`)
- `marking_scheme` — Matching SEC / CCEA / board marking scheme
- `chief_examiner` — Chief Examiner's Report
- `teacher_guidelines` — Teacher advice / assessment guidelines
- `sample_deferred` — Sample or deferred examination papers
- `practical_brief` — Practical / project / coursework / CBA brief
- `experiment_guide` — Mandatory experiment / lab manual
- `circular` — Official schools circular (`gov.ie`, DENI)

Each subject is also tagged with **Extraction Archetypes** so downstream VLM and asset-gen pipelines choose the right prompt/model strategy:

| Example ROI LC Subject | Files (2026-12-21) | Syllabus / Exam / Marking / Examiner | Archetypes | Current Gaps Flagged |
| :--- | ---: | :--- | :--- | :--- |
| **`LC:geography`** | 20 | `8 / 10 / 2 / 0` (**100%** core) | `written_exam`, `geospatial_maps` | — *(still needs VLM for OS maps/aerial photos)* |
| **`LC:chemistry`** | 17 | `12 / 4 / 0 / 1` (67% core) | `written_exam`, `experiment_lab` | `experiment_guide`, `marking_scheme` |
| **`LC:mathematics`** | 17 | `6 / 10 / 0 / 1` (67% core) | `written_exam`, `computational` | `marking_scheme` |
| **`LC:gaeilge`** | 47 | `41 / 5 / 0 / 1` (67% core) | `written_exam`, `oral_aural` | `marking_scheme` |
| **`LC:computer_science`** | 11 | `3 / 8 / 0 / 0` (67% core) | `written_exam`, `computational`, `practical_project` | `marking_scheme`, `practical_brief` |

> **Tip:** The ROI `marking_scheme` count above is low (`4` across the corpus) without `--peek-headers` because many `examinations.ie` PDFs use opaque filenames like `misc-doc_EN-EX-12345.pdf`. Re-run with `--peek-headers` before triggering new downloads to verify which marking schemes are already on disk under opaque names.

### Reusable Python API (`notebooks/_shared/pdf_observability.py`)

All existing public functions remain 100% backwards-compatible, plus 4 new generalized helpers:

```python
from notebooks._shared.pdf_observability import (
    scan_jurisdiction_pdfs,        # Returns typed PyArrow Table (read-only)
    build_subject_bundle_matrix,   # Groups by (jurisdiction, stage, subject, level, language, year)
    classify_subject_archetype,    # Maps subject -> list[archetype]
    find_missing_bundle_slots,     # Flags missing syllabus, marking_scheme, lab/practical guides
    render_bundle_completeness_svg # Self-contained inline <svg> heatmap
)

inv = scan_jurisdiction_pdfs("../stedding/downloads/british_isles", subnation="ie")
matrix = build_subject_bundle_matrix(inv, jurisdiction="ie")
gaps = find_missing_bundle_slots(matrix)
svg_html = render_bundle_completeness_svg(matrix, title="ROI Subject Bundle Completeness")
```

---

## 5. How to Lateralize from `ie` → `ni` → `eng`

The stocktake CLI, bundle builder, archetype classifier, and SVG renderer all take `jurisdiction: str = "ie"` (`SUBNATION_SUBDIR_MAP` handles `"ie"`, `"roi"`, `"ni"`, `"eng"`, `"en"`, `"sct"`, `"sc"`, `"wls"`, `"wl"`, `"im"`, `"je"`, `"gg"`).

To lateralize a new jurisdiction cleanly:
1. **Verify raw PDFs & manifest:**
   ```bash
   uv run python scripts/pdf_corpus_stocktake.py --jurisdiction ni --format markdown
   uv run python scripts/pdf_corpus_stocktake.py --jurisdiction eng --format markdown
   ```
2. **Fill missing bundle slots** using the matching scraper under `dlt_sources/british_isles/{northern_ireland,england}/education/`.
3. **Reuse cross-border links:** `data/ni_roi_secondary_lakehouse.duckdb` already holds `cianfhoghlaim.cross_border_equivalency` (`56` rows) mapping ROI LC/JC subjects to NI CCEA A-Level/GCSE subjects.
4. **Keep the same archetype routing:** `chemistry` (`experiment_lab`), `geography` (`geospatial_maps`), `computer_science` / `digital_technology` (`computational`, `practical_project`), and `gaeilge` / `irish` (`oral_aural`) automatically get the same extraction profile across jurisdictions.

---

## 6. Notebooks & Local VLM-vs-Docker Comparison Workflow

### 6.1 Existing Observability Notebook

Open `notebooks/colab/07_roi_lc_jc_e2e_pdf_observability.ipynb` in Jupyter / VS Code / Google Colab:
- **Stage 0:** Pipeline map & live package versions (`pymupdf`, `pyarrow`, `duckdb`, `ducklake`).
- **Stage 1:** Full `5,003` ROI PDF filesystem & manifest inventory.
- **Stage 2:** Inline `<svg>` coverage matrices.
- **Stage 3:** Rendered PNG page thumbnails across every document class.
- **Stage 4:** Step-by-step `pymupdf4llm` extraction & chunking trace.
- **Stage 5:** Lakehouse & `arm1-oci` verification.
- **Stage 6:** Multi-subnation reuse card (`eng`, `ni`, `sct`, `wls`, `im`, `je`, `gg`).

### 6.2 Running Local VLM-vs-Docker Comparisons (Once Weights Are Downloaded)

Before downloading `gemma-4-26B-A4B-it-GGUF` (~14–16 GB), check disk space (`UNSLOTH_GEMMA4_MACBOOK_M4_MAX_GUIDE.md` notes the internal SSD had only ~11 GiB free on 2026-12-21 — use an external APFS NVMe SSD such as `/Volumes/ModelsSSD` or reclaim ≥25–40 GB first).

Once weights are available:

```bash
# 1. Start local Unsloth Studio natively on macOS for Metal GPU acceleration
unsloth studio -p 8888

# 2. (Optional) Check Docker classical OCR stack health
curl -sf http://127.0.0.1:5001/health && echo "docling-serve OK"
curl -sf http://127.0.0.1:8091/capabilities && echo "ocr-router OK"

# 3. Pick 3–5 diverse ROI PDFs using stocktake (e.g., LC Geography map, LC Chemistry exam, LC Gaeilge fada test)
uv run python scripts/pdf_corpus_stocktake.py --jurisdiction ie --subject geography --format json | jq '.subjects[0].sample_paths'

# 4. Run side-by-side extraction comparisons in the VLM-vs-Docker workbench notebook
#    (built by the companion workbench task under notebooks/colab/)
```

### 6.3 Quick Maintenance Commands

```bash
# Lint stocktake CLI + shared observability helpers
uv run ruff check scripts/pdf_corpus_stocktake.py notebooks/_shared/pdf_observability.py

# Dry-run non-destructive Ireland symlink organizer
uv run python scripts/organize_ireland_pdf_corpus.py --dry-run

# Inspect missing bundle slots for Chemistry, Geography, Maths, CS, Gaeilge
for subj in chemistry geography mathematics computer_science gaeilge; do
  uv run python scripts/pdf_corpus_stocktake.py --jurisdiction ie --subject "$subj" --check-missing --format table
done
```
