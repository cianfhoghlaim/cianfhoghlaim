# `dlt_sources/british_isles/republic_of_ireland/`

> **Republic of Ireland (Éire) DLT ingestion suite** powering the flagship BIEP v3 education, tertiary, law, medicine, government, and statistics pipelines.

## Sub-modules & Key Entrypoints

| Sub-module | Notable `@dlt.source` / `@dlt.resource` Entrypoints | Purpose |
|---|---|---|
| `education/` | `aistear_curriculum`, `curriculumonline_syllabi_source`, `curriculum_source`, `examinations_source`, `examinations_lc6_source`, `examinations_ie_papers_source`, `examinations_ie_marking_source`, `edcolearning_source`, `ireland_tertiary_cao_source`, `agentic_discovery_source`, `deep_research_source`, `ireland_jurisdiction_pipeline` | Early Childhood (Aistear), Primary, Junior Cycle (subjects, CBAs, short courses), Leaving Certificate (NCCA syllabi, SEC papers/marking schemes, Oide, EdcoLearning audio), CAO/QQI tertiary, and University of Galway sources |
| `education/university/` | `uog_students_union_source`, `uog_oss_catalogue_source`, `personal_archive_source` (`_university_deep_factory.py`), `university_of_galway_deep_source` | University of Galway module catalogue, Students' Union, official docs, and personal archive factory |
| `law/` | `irish_statute_book_source`, `courts_source`, `courts_ie_source`, `court_rules_source`, `judgements_source`, `doj_source`, `gov_ie_law_source`, `lawreform_source`, `legal_aid_source`, `workplace_relations_source`, `citizensinformation_source`, `injuries_ie_source`, `piab_source` | Irish Statute Book, Courts Service, judgments, WRC decisions, Law Reform Commission, Legal Aid Board, and Citizens Information |
| `medicine/` | `doh_source`, `hpsc_source`, `hse_source`, `medical_council_source` | Department of Health, HPSC, HSE, and Medical Council public pages |
| `statistics/` | CSO Small Areas, GeoHive, Met Office helpers | Irish statistical & geospatial boundary helpers |
| Top-level | `ie_departments_source` (`departments_scrape.py`), `ie_government_source` (`government_scrape.py`), `ncca_root_pdfs` (`ncca_root_pdfs.py`) | Departmental, government, and root-level NCCA programme PDFs |

## Upstream Official Public Sources

- **Curriculum & Exams:** NCCA (`curriculumonline.ie`), State Examinations Commission (`examinations.ie`), Oide, `gov.ie` education circulars, CAO, QQI
- **Law & Governance:** Irish Statute Book, Courts Service (`courts.ie`), Department of Justice, Workplace Relations Commission, Law Reform Commission, Citizens Information
- **Health & Stats:** Department of Health, HSE, HPSC, Medical Council, CSO, GeoHive

## Downstream Wiring

- **Extraction & Indexing:** `schemas_src/` typed schemas + `meaisinfhoghlaim/` OCR/PDF extraction + `cocoindex_flows/` (`embeddinggemma-2`).
- **Orchestration & Storage:** `orchestration/` Dagster assets (Layer 1–3) → DuckLake / DuckDB + LanceDB hybrid indices (all `@dlt.resource` tables use `write_disposition="merge"` with explicit primary keys and `USE_LOCAL_SCRAPES=true` offline-first caching).
- **Public Demo:** Surfaced under `/demo#pipeline`, `/demo#education`, and `/demo#research`.
