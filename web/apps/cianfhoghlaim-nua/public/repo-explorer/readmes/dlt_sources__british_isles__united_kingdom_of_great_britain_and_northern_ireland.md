# `dlt_sources/british_isles/united_kingdom_of_great_britain_and_northern_ireland/`

> **United Kingdom four-nation DLT ingestion suite** covering **England**, **Northern Ireland**, **Scotland**, and **Wales** across education, Celtic/regional vernaculars, legislation, health, and official statistics.

## Sub-nations & Key Entrypoints

| Sub-nation | Python Files | Notable `@dlt.source` Entrypoints | Official Scope |
|---|---:|---|---|
| `england/` | 45 | `all_exam_boards_source`, `aqa_syllabus_source`, `aqa_qualifications_source`, `edexcel_qualifications_source`, `ocr_syllabus_source`, `ocr_qualifications_source`, `pearson_syllabus_source`, `national_curriculum_source`, `ncce_learning_graphs_source`, `england_gov_source`, `ofsted_source`, `gias_source` | DfE/Ofqual National Curriculum, AQA/OCR/Edexcel/Pearson exam boards, NCCE CS learning graphs, Ofsted, GIAS |
| `northern_ireland/` | 22 | `ccea_syllabus_source`, `ccea_qualifications_source`, `ccea_secondary_corpus_source`, `ni_curriculum_source`, `ni_full_lifecycle_education_source`, `education_ni_source`, `etini_source`, `irish_medium_ni_source`, `ulster_scots_ni_source`, `ulster_scots_vernacular_source`, `ni_departments_source`, `ni_legislation_source` | CCEA specs & secondary corpus, DENI, ETI, Irish-medium & Ulster-Scots vernaculars, NI departments, legislation, NIDirect, NISRA |
| `scotland/` | 21 | `curriculum_for_excellence_source`, `sqa_syllabus_source`, `sqa_qualifications_source`, `gaelic_curriculum_source`, `scottish_gaelic_vernacular_source`, `scots_curriculum_source`, `insight_source`, `sct_legislation_source`, `nhs_scotland_source`, `sct_departments_source`, `gov_scot_source` | Curriculum for Excellence (CfE), SQA qualifications, Gàidhlig & Scots curricula, Scottish legislation, NHS Scotland, `gov.scot` / SIMD |
| `wales/` | 19 | `curriculum_for_wales_source`, `wjec_syllabus_source`, `wjec_qualifications_source`, `welsh_medium_source`, `welsh_vernacular_source`, `estyn_source`, `wls_legislation_source`, `nhs_wales_source`, `statswales_source`, `wls_departments_source` | Curriculum for Wales, WJEC qualifications, Cymraeg medium & vernacular, Estyn, Welsh legislation, NHS Wales, StatsWales |

*(Counts reflect active `.py` modules excluding `__pycache__`.)*

## Downstream Wiring

- **Extraction & Crosswalks:** `schemas_src/` typed extractors + `meaisinfhoghlaim/` PDF/OCR factory + `cocoindex_flows/` incremental embedding flows.
- **Orchestration & Storage:** `orchestration/` Dagster L1–L3 assets → DuckLake / DuckDB + LanceDB (offline-first `USE_LOCAL_SCRAPES=true`, idempotent `write_disposition="merge"`).
- **Public Demo:** Feeds `/demo#education` (8-subnation coverage & cross-jurisdiction crosswalks) and `/repo?path=dlt_sources/british_isles/united_kingdom_of_great_britain_and_northern_ireland`.
