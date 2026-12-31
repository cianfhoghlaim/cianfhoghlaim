# British Isles Curriculum Architecture & BIEP v3 Handbook (`cianfhoghlaim`)

> **Canonical curriculum & operator handbook covering the 8 British Isles subnations, 7 vernacular languages, Ukrainian cross-national parity, the 5-step per-subject pipeline, the 5-tile syllabus provenance contract, BIEP v3 systematic download/storage/cron schedules, FAQs, and the cross-nation content & 39-endpoint health audits.**
> Navigation: [`docs/README.md`](README.md) · [`Root README`](../README.md) · Companion Handbooks: [`DATA-LAKEHOUSE-AND-PIPELINES.md`](DATA-LAKEHOUSE-AND-PIPELINES.md) · [`MODELS-SCHEMAS-AND-OCR.md`](MODELS-SCHEMAS-AND-OCR.md) · [`ANTIGRAVITY-AND-ECOSYSTEM.md`](ANTIGRAVITY-AND-ECOSYSTEM.md) · [`INFRASTRUCTURE-AND-DEPLOYMENT.md`](INFRASTRUCTURE-AND-DEPLOYMENT.md) · [`SECURITY-SECRETS-AND-EDGE.md`](SECURITY-SECRETS-AND-EDGE.md) · [`OBSERVABILITY.md`](OBSERVABILITY.md) · [`ONBOARDING-AND-CHEATSHEET.md`](ONBOARDING-AND-CHEATSHEET.md)

---

## Table of Contents

1. [Executive Overview & Current Platform Posture](#1-executive-overview--current-platform-posture)
2. [Priority Curricular Tracks & Vernacular Matrix](#2-priority-curricular-tracks--vernacular-matrix)
3. [Per-Subject End-to-End Pipeline Pattern](#3-per-subject-end-to-end-pipeline-pattern)
4. [Syllabus-First 5-Tile Provenance Pipeline](#4-syllabus-first-5-tile-provenance-pipeline)
5. [BIEP v3 Systematic Download, 8-Jurisdiction Matrix & Quickstart](#5-biep-v3-systematic-download-8-jurisdiction-matrix--quickstart)
6. [BIEP v3 7-Layer Storage Layout & 4-Cadence Cron Schedule](#6-biep-v3-7-layer-storage-layout--4-cadence-cron-schedule)
7. [BIEP v3 Operator FAQ](#7-biep-v3-operator-faq)
8. [Cross-Nation Content Audit & 39-Endpoint Health Snapshot](#8-cross-nation-content-audit--39-endpoint-health-snapshot)

---

## 1. Executive Overview & Current Platform Posture

The **Cianfhoghlaim Educational Platform** unifies official curriculum specifications, examination papers, marking schemes, government circulars, and pedagogical teacher guides across all **8 British Isles subnations** (**Republic of Ireland, England, Scotland, Wales, Northern Ireland, Isle of Man, Jersey, and Guernsey**), **7 vernacular language traditions**, and cross-national European qualification pipelines (**Ukraine MESU ↔ Ireland SEC Subject 570 ↔ UK AQA**).

### 1.1 Live Runtime, Scraping, Embedding & Agent Posture (`HEAD`)

- **Zero-Duplication Ingestion Queue:** **19,915 official educational documents** (**12.45 GB**; **5,185 PDFs / 13.5 GB** in `../stedding/downloads/british_isles/`) are indexed via `scripts/bridge_external_downloads.py` into `stedding/ingest_queue/unified_manifest.parquet`. DLT sources read local Parquet manifests first (`USE_LOCAL_SCRAPES=true`) before falling back to live **Crawl4AI `0.9.6`** (`:11235/mcp`; legacy Firecrawl is optional via `USE_FIRECRAWL_FALLBACK=1`).
- **CocoIndex v1.4 Hybrid Embeddings:** Active flows use **`google/embeddinggemma-2`** (768-d Matryoshka, `bfloat16` via `cocoindex_flows/_shared/_lifespan.py`), with `BAAI/bge-m3` (1024-d multilingual) retained for earlier BIEP v3 tables. All LanceDB tables declare dual vector + BM25 full-text search (FTS) indices for Reciprocal Rank Fusion (RRF).
- **3-Tier Model Routing & Agent Fleet (`agents/`):**
  1. **Tier 1 (Google AI Ultra / Gemini API):** `gemini-4-carbon-aistudio` (architecture/reasoning), `gemini-4-neon-aistudio` (default multimodal/OCR/Pydantic v2 + HF Transformers), `gemini-4-hydrogen-aistudio` (high-fan-out sweeps).
  2. **Tier 2 (Cloud Fallback):** Vertex AI Gemini (`GOOGLE_CLOUD_PROJECT` + ADC).
  3. **Tier 3 (Zero-Egress Local):** Unsloth Studio Gemma 4 on `:8888` (`unsloth/gemma-4-26B-A4B-it-GGUF`, `unsloth/gemma-4-E4B-it-GGUF`, `local/ocr/gemma-4-26B-A4B-vision`).
  - **Surfaces:** Paseo (`:6767`, `https://paseo.cianfhoghlaim.ie`, driving `agy acp`) · ADK Web (`:8020`, `https://adk.cianfhoghlaim.ie`) · LiteLLM + Pangolin AI Gateway (`:4000`, `https://ai.cianfhoghlaim.ie/v1`). Quick checks: `mise run ml:agents:smoke`, `mise run ml:agents:audit`, `mise run ml:agents:reproduce`.
- **Two-Node Deployment Split:** Since 2026-12-18, `arm1-oci` runs the **ClickHouse-free 24/7 Lakehouse** + Fossorial Pangolin OIDC ingress + Pocket ID + Komodo GitOps, while `bunchloch` (Apple Silicon M4) runs the Metal GPU AI workload tier (Unsloth Studio Gemma 4 `:8888`, LiteLLM `:4000`, Langfuse `:3001`, MLflow `:5050`, Crawl4AI, Marimo `:2718`, and local 16-container dev lakehouse hydrated via Locket `tmpfs` `/run/secrets/locket`). See [`INFRASTRUCTURE-AND-DEPLOYMENT.md`](INFRASTRUCTURE-AND-DEPLOYMENT.md) and [`SECURITY-SECRETS-AND-EDGE.md`](SECURITY-SECRETS-AND-EDGE.md).

```mermaid
flowchart TD
    Auth["Official Upstream Authorities<br/>SEC (examinations.ie) · NCCA (curriculumonline.ie)<br/>UK NCCE (teachcomputing.org) · AQA · Edexcel · OCR<br/>SQA · WJEC/CBAC · CCEA · Crown Deps · Ukraine MESU"]
    Bridge["Ingestion & Storage Bridge<br/>Crawl4AI 0.9.6 + ChangeDetection Sensors<br/>Parquet Queue: stedding/ingest_queue/unified_manifest.parquet (19,915 files · 12.45 GB)"]
    Pydantic v2 + HF Transformers["Pydantic v2 + HF Transformers Typed Extraction (schemas_src/)<br/>Chemistry 2027 (60/40 AAC) · NCCE Computing (PRIMM)<br/>Ukraine Cross-National (570) · 8-Jurisdiction Taxonomies"]
    Data["DuckLake & LanceDB Data Plane<br/>DuckLake / MotherDuck SQL OLAP (md:cianfhoghlaim)<br/>LanceDB Vector + BM25 FTS RRF · Cognee & Graphiti Graphs"]
    Surf["Downstream Stakeholder Surfaces<br/>Cianfhoghlaim-Nua (TanStack Start + CopilotKit + A2UI)<br/>Tuatha Formative Assessment MMO · Marimo Dashboards"]

    Auth --> Bridge
    Bridge --> Pydantic v2 + HF Transformers --> Data --> Surf
    Bridge --> Data
```

### 1.2 Cross-Cutting OpenSpec & Stakeholder Impact Matrix

| OpenSpec Capability / Skill | Integration Architecture | Concrete Stakeholder Outcome |
| :--- | :--- | :--- |
| `british-isles-education-pipeline` ([`per-jurisdiction-education-pdf-ingestion`](../.agents/skills/per-jurisdiction-education-pdf-ingestion/SKILL.md)) | Multi-jurisdiction extraction across 8 subnations, 60+ core subjects, and 36 exam years | Full qualification parity across Irish LC/JC, UK GCSE/A-Levels, and Scottish Highers |
| `european-nations-ukraine-pipeline` | Trilingual (`uk`/`en`/`ga`) schema mapping Ukraine MESU NUSh ↔ SEC Subject 570 ↔ UK AQA GCSE | CEFR A1–C2 benchmarking and reciprocal qualification transfer for displaced Ukrainian learners |
| `centralized-schema-registry` & `centralized-model-registry` ([`MODELS-SCHEMAS-AND-OCR.md`](MODELS-SCHEMAS-AND-OCR.md)) | `schemas_src/*.py` single source of truth generating Pydantic + TS clients routed via `client Primary` | Eliminates duplicate hand-written models; seamless Gemini 4 ↔ Gemma 4 switching |
| `deployment-control-panel` | Subject toggles, dataset switches, and embedder selection in `notebooks/00_control_panel.py` | Operators toggle active curriculum tracks directly into `deployment-choice.yaml` |
| [`cianfhoghlaim-nua-v6-era`](../.agents/skills/cianfhoghlaim-nua-v6-era/SKILL.md) | Bridges extracted syllabi, learning graphs, and marking schemes into `@cianfhoghlaim/a2ui` | Powers study planner, dialect-aware oral exam simulator, and revision UI in `web/apps/cianfhoghlaim-nua/` |
| [`tuatha`](../.agents/skills/tuatha/SKILL.md) | Supplies Gate-G7 verified syllabus diagrams, concepts, and rubrics to the Formative Assessment MMO | Maps chemistry titrations and computing algorithms into interactive labs with 1.5× Celtic vernacular multiplier |
| [`knowledge-sync-loop`](../.agents/skills/knowledge-sync-loop/SKILL.md) | Synchronizes Layer 6 (Dagster), Layer 7 (Pydantic v2 + HF Transformers), Layer 9 (DLT), Layer 10 (Agents), and Layer 11 (Notebooks) | Continuous drift detection across schemas, pipelines, skills, and vector tables |

---

## 2. Priority Curricular Tracks & Vernacular Matrix

### 2.1 Computing Track (England NCCE & SEC LC Computer Science Parity)
- **Authorities:** UK National Centre for Computing Education (`teachcomputing.org`) & SEC Leaving Certificate Computer Science.
- **Artifacts:** KS2–KS4 Teacher Guides, Learning Graphs, Scratch/Python lesson plans, and **PRIMM** (`PREDICT`, `RUN`, `INVESTIGATE`, `MODIFY`, `MAKE`) Quick Reads.
- **Pydantic v2 + HF Transformers Contract:** `schemas_src/british_isles/uk_ncce/learning_graph.py` (`enum PRIMMStage`, `class NCCEComputingLessonPlan`, `ExtractNCCEComputingLessonPlan`).
- **CocoIndex App:** `cocoindex_flows/british_isles/united_kingdom_of_great_britain_and_northern_ireland/england/education/ncce_computing.py` → LanceDB `cianfhoghlaim.england.ncce.computing.pedagogy_chunks`.

### 2.2 Chemistry Track (Ireland Senior Cycle 2025/2027 60/40 Reform)
- **Authorities:** NCCA & SEC. Models the transition from 100% terminal written exam to **60% Written Exam + 40% Practical Coursework Investigation (AAC)**.
- **Pydantic v2 + HF Transformers Contract:** `schemas_src/british_isles/republic_of_ireland/education/marking/chemistry_investigation_2027.py` (`enum ChemistryInvestigationCriterion`: Inquiry, Safety/Methodology, Data Analysis, Error Evaluation, Societal Application; `class ChemistryInvestigationReport` scored out of 160 with authentication verification).
- **Lifecycle Factory:** `orchestration/defs/3_model_lifecycle/cocoindex_v1/ireland_lc_factory/` with `coursework_track="practical_investigation_2027"`.

### 2.3 Ukrainian Cross-National Track (Ukraine MESU ↔ SEC 570 ↔ UK AQA)
- **Authorities:** Ukraine MESU (`mon.gov.ua` / NUSh), Ireland SEC (Subject 570), UK DfE, and AQA.
- **Pydantic v2 + HF Transformers Contract:** `schemas_src/british_isles/_cross/ukraine_sec570_aqa_parity.py` (`enum UkrainianCurriculumSystem`: `UKRAINE_MES_NUSH`, `IRELAND_SEC_SUBJECT_570`, `UK_AQA_GCSE_UKRAINIAN`; `enum CEFRLevel` A1–C2; trilingual `CrossNationalUkrainianAssessment` across listening, reading, oral interaction, and written production).
- **DLT Monitor:** `dlt_sources/british_isles/united_kingdom_of_great_britain_and_northern_ireland/england/education/aqa_qualifications.py` (`aqa_ukrainian_qualification_monitor`).

### 2.4 Mathematics Track (NCCA & SEC LC Higher/Ordinary 1990–2026)
- **Artifacts:** Paper 1 & Paper 2 past papers, official marking schemes (H1–H7, O1–O8 credit scales), worked solutions, and formula booklet bindings.
- **Pydantic v2 + HF Transformers Contract:** `schemas_src/british_isles/republic_of_ireland/education/marking/mathematics_marking.py` (`MathCommonMistake`: sign errors, arithmetic slips, missing constraints).

### 2.5 The 7 Vernacular & Celtic Subnation Languages Matrix

Managed under `schemas_src/ciancheiltis/` (`SubnationVernacularDiscriminator`), `dlt_sources/ciancheiltis/`, and `cocoindex_flows/ciancheiltis/`:

| Language / Vernacular | ISO / Code | Primary Jurisdiction(s) & Authority | Curricular Scope |
| :--- | :--- | :--- | :--- |
| **Irish (Gaeilge)** | `ga` | Republic of Ireland (NCCA / SEC) & Northern Ireland (CCEA Irish-Medium) | T1 Gaeltacht/Gaelscoil immersion & T2 English-medium across Primary, JC, LC, GCSE & A-Level |
| **Welsh (Cymraeg)** | `cy` | Wales (Curriculum for Wales 2022 / WJEC & CBAC) + England Eduqas MFL | Statutory parallel `en`/`cy` GCSE & A-Level specifications + Welsh-medium (`Ysgolion Cymraeg`) |
| **Scottish Gaelic (Gàidhlig)** | `gd` | Scotland (Education Scotland / SQA `Foghlam tron Ghàidhlig`) | National 5, Higher & Advanced Higher Gàidhlig + Gaelic-medium course materials |
| **Manx (Gaelg)** | `gv` | Isle of Man (DESC / Bunscoill Ghaelgagh) | Manx language GCSE/A-Level equivalencies & immersion materials |
| **Cornish (Kernewek)** | `kw` | Cornwall / England (Cornwall Council Education) | Cornish heritage & language proficiency frameworks |
| **Breton (Brezhoneg)** | `br` | Brittany cross-Celtic corpus (Ofis Publik ar Brezhoneg) | Comparative Brythonic lexicography & pedagogical corpus |
| **Channel Islands Norman & Ulster Scots** | `nrf` (`roa-jersey` / Guernésiais) & `sco` | Jersey (Jèrriais), Guernsey (Guernésiais), Northern Ireland (CCEA Ulster Scots) | Regional vernacular modules (7 non-Irish/English vernacular tracks alongside bilingual EN+GA baseline) |

---

## 3. Per-Subject End-to-End Pipeline Pattern

Every jurisdiction and subject follows the **5-step ingestion-to-UI pattern** ([`.agents/skills/per-jurisdiction-education-pdf-ingestion/SKILL.md`](../.agents/skills/per-jurisdiction-education-pdf-ingestion/SKILL.md)) mapped onto 6 live root directories:

| Step / Layer | Live Root Directory | Responsibility |
| :--- | :--- | :--- |
| **1. Raw Capture & DLT Resource** | `dlt_sources/british_isles/` | Cache-first (`USE_LOCAL_SCRAPES=true`) read from `stedding/ingest_queue/unified_manifest.parquet`, falling back to Crawl4AI `0.9.6`; filters HL-only (`APPM`) or bilingual (`en/` + `ga/`) corpora |
| **2. Typed Pydantic v2 + HF Transformers Schema** | `schemas_src/british_isles/` | Subject enums, Pydantic/Zod-mirrored classes (`schemas_src/` + `@cianfhoghlaim/contracts/`), and `Extract*` / `Generate*` functions via `client Primary` |
| **3. Dagster Asset Graph** | `orchestration/` | Materialization assets, asset checks, and ChangeDetection/sitemap sensors (underscore `group_name` convention) |
| **4. CocoIndex v1.4 Hybrid App** | `cocoindex_flows/british_isles/` | Shared `_lifespan.py` (`google/embeddinggemma-2` 768-d), mounting LanceDB with `declare_vector_index` + `declare_full_text_search_index` |
| **5. ADK Specialist Agent** | `agents/adk/` & `agents/meaisinfhoghlaim/` | Subject `LlmAgent` with 5–10 routing keywords, LO citation rules, graduated hints, and Pydantic v2 + HF Transformers `FunctionTool`s |
| **6. Reactive Surfaces** | `notebooks/` & `web/apps/cianfhoghlaim-nua/` | Dual-mode Marimo teacher dashboards + Convex / `@cianfhoghlaim/a2ui` student surfaces |

### Standard Per-Subject Pydantic v2 + HF Transformers Contract
- **Enums (3–5):** `<Subject>NCCALevel`, `<Subject>TopicArea`, `<Subject>ItemType`, `<Subject>FeedbackChannel`.
- **Classes (7):** `<Subject>BilingualText`, `<Subject>EvidenceLink`, `<Subject>NCCALearningOutcome`, `<Subject>FormativeItem`, `<Subject>ScoreBreakdown`, `<Subject>QuestPack`, `<Subject>QuestPackValidation`.
- **Functions (`client Primary`):** `Generate<Subject>QuestPack`, `Extract<Subject>LOStatement`, `Generate<Subject>FormativeItem`, `Score<Subject>FormativeResponse`, `Validate<Subject>QuestPack`.

```bash
# Verify per-subject schema, CocoIndex conformance & offline data gates
mise run schemas_src.cli check && mise run schema:generate
mise run core:cocoindex:scan
mise run data:verify
```

---

## 4. Syllabus-First 5-Tile Provenance Pipeline

Live UI: `http://localhost:3087/provenance` · API: `GET /api/provenance/syllabus/:subject` · Engine: `observability/syllabus_provenance_service.py`.

### 4.1 Strategic Sequencing (English-First Educational Accuracy)

| Stage | Status | Scope | Accuracy Gate |
| :--- | :--- | :--- | :--- |
| **Stage 1 — Primary** | **Active (Hero)** | English-first official syllabus PDFs (NCCA / SEC / CCEA) → text + relevant diagram extraction → DuckLake + LanceDB indexing → typed Pydantic v2 schemas (`schemas_src/`) → citation-verified experiments, worked examples, and marking rubrics across **all subjects** | **RAGAS Faithfulness ≥ 0.85** + Deterministic validator (Stoichiometry / SymPy / Python AST / Rubric Sum) + **Zero ungrounded claims** |
| **Stage 2 — Secondary** | **Downstream** | Interactive subject labs (Babylon.js 3D Chemistry Titration Bench, PixiJS 2.5D Chromebook client) and optional `shippable=false` game visual inspiration (Media-Intel / ANAM) | Strictly consumes Gate-G7 verified `*_desc` tables from Stage 1; cosmetics never alter pedagogy |
| **Stage 3 — Research Roadmap** | **Deferred (Opt-In)** | Handwritten Text Recognition (iPad annotated LC scripts, Dúchas/HiddenHeritages Seanchló across EN/GA/GD) and Zotero tertiary research | Unlocked once Stage 1 syllabus accuracy & schema coverage ≥ 95%; preserved under opt-in Roadmap drawer in `/hitl` |

### 4.2 The Generalised 5-Tile Provenance Contract

```mermaid
flowchart LR
    T1["Tile 1: Official Syllabus PDF<br/>Page Regions: Relevant Text +<br/>Relevant Diagrams vs Filtered Chrome"]
    T2["Tile 2: Multi-Engine Indexing<br/>Docling / PyMuPDF4LLM<br/>CocoIndex + DuckLake"]
    T3["Tile 3: Typed Pydantic v2 + HF Transformers Schema<br/>ExtractCurriculumSyllabus +<br/>ExtractFIBOSyllabusDiagram"]
    T4["Tile 4: Provenance-Linked GenAI<br/>Click-to-Cite Experiment / Rubric<br/>+ RAGAS & Deterministic Gate"]
    T5["Tile 5 (Secondary): Subject Lab<br/>& Optional Game Graphics<br/>(Gate-G7 *_desc, shippable=false)"]

    T1 -->|"Kept Regions Only"| T2 --> T3 --> T4
    T4 -.->|"Exact Page + Quote + Diagram BBox"| T1
    T4 -->|"RAGAS >= 0.85"| T5
```

1. **Tile 1 (Official Syllabus Page & Relevance Filtering):** Every element carries `(source_pdf, page_number, sha256_8, region_id, bbox, kind)`. Decorative headers, ISBN barcodes, and watermarks are tagged `irrelevant_filtered` with `filter_reason` so they never pollute LLM context.
2. **Tile 2 (Multi-Engine Indexing):** Only `relevant_text` and `relevant_diagram` regions enter Docling/PyMuPDF4LLM Markdown, CocoIndex vector chunks (`cianfhoghlaim.lc.<subject>.hl_en`), and DuckLake (`cianfhoghlaim.leaving_cert.<subject>_syllabus`).
3. **Tile 3 (Typed Pydantic v2 + HF Transformers Schema):** `ExtractCurriculumSyllabus` and `ExtractFIBOSyllabusDiagram` enforce deterministic `diagram_id = sha256(subject + page_number + caption)[:16]` and `NEVER fabricate diagrams` guards.
4. **Tile 4 (Provenance-Linked Generation & Goodhart's Law Protection):** Every generated experiment step, apparatus item, formula, or rubric criterion must include `citation_region_ids[]` and `structured_field_path` pointing back to Tiles 1 & 3, verified by RAGAS faithfulness + deterministic validators (`stoichiometry_balance_check`, `sympy_derivative_equivalence`, `python_ast_parse_and_trace`, `pclm_rubric_weight_sum`).
5. **Tile 5 (Secondary Downstream Render):** Visual layers (`tuath-realm::*_desc`) only accept Gate-G7 verified payloads from Tile 4.

Validation: `uv run pytest tests/test_syllabus_provenance_service.py tests/test_antigravity_guard.py -v && python3 scripts/_antigravity_validate.py` (fan-out workflow example in [`examples/README.md`](examples/README.md)).

---

## 5. BIEP v3 Systematic Download, 8-Jurisdiction Matrix & Quickstart

**BIEP v3** systematically downloads, extracts, embeds, logs, and analyses **1,116 cohorts across all 8 British Isles jurisdictions** (Milestones `M0`–`M10`) plus **30 sources across 2 general-purpose monthly scanner domains** (`filesystem` + `language` = **1,146 active items**).

### 5.1 First-30-Minutes Operator Quickstart

```bash
# 1. Bootstrap toolchain & bring up local Lakehouse stack
mise install && uv sync
docker compose -f bonneagar/stacks/lakehouse/compose.yaml up -d

# 2. One-command BIEP v3 setup (smoke-tests lakehouse, compiles Pydantic v2 + HF Transformers, seeds registry, creates Lance namespace, validates specs & skills)
mise run biep:v3:setup
mise run biep:v3:status

# 3. Run M0 Foundation + M1–M4 Core Milestones (Ireland & England)
mise run biep:v3:m0   # Foundation assets + 4 checks
mise run biep:v3:m1   # Ireland LC (12 cohorts, EN+GA)
mise run biep:v3:m2   # Ireland JC (88 cohorts, EN+GA)
mise run biep:v3:m3   # England A-Level (147 cohorts, AQA + OCR + Edexcel)
mise run biep:v3:m4   # England GCSE (129 cohorts, AQA + OCR + Edexcel)

# 4. Run M5–M10 Deferred Jurisdictions & Monthly Scanners
mise run biep:v3:m5   # Scotland (150 cohorts, SQA)
mise run biep:v3:m6   # Wales (160 cohorts, WJEC/CBAC)
mise run biep:v3:m7   # Northern Ireland (70 cohorts, CCEA)
mise run biep:v3:m8   # Jersey (120 cohorts)
mise run biep:v3:m9   # Guernsey (120 cohorts)
mise run biep:v3:m10  # Isle of Man (120 cohorts)
mise run biep:v3:filesystem:monthly:sync
mise run biep:v3:language:monthly:sync

# 5. Inspect reactive dashboards
uv run cianfhoghlaim-marimo edit 19_ireland_pipeline_dashboard
uv run cianfhoghlaim-marimo edit 23_8_jurisdiction_overview
```

### 5.2 Complete 8-Jurisdiction Rollout + 2 Scanner Domains Matrix

| Milestone / Domain | Jurisdiction / Scope | DLT Pipeline / Sources | Pydantic v2 + HF Transformers `Extract*` Function | Subjects | Cohorts | Cadence | Mise Task | ChangeDetection Sensor |
| :--- | :--- | :--- | :--- | ---: | ---: | :--- | :--- | :--- |
| **M1** | Ireland (Leaving Cert) | `ireland_jurisdiction_pipeline.py` | `ExtractCurriculumSyllabus` | 6 | **12** (6 × 2 langs) | Yearly | `biep:v3:m1` | `ncca_registry_sensor` |
| **M2** | Ireland (Junior Cycle) | `ireland_jurisdiction_pipeline.py` | `ExtractJCCurriculum` | 70 (18+16+36) | **88** (36+16+36) | Yearly | `biep:v3:m2` | `ncca_registry_sensor` |
| **M3** | England (A-Level) | `england_jurisdiction_pipeline.py` | `ExtractUKQualSpec` | 49 | **147** (49 × 3 boards) | Yearly | `biep:v3:m3` | `jcq_registry_sensor` |
| **M4** | England (GCSE) | `england_jurisdiction_pipeline.py` | `ExtractUKQualSpec` | 43 | **129** (43 × 3 boards) | Yearly | `biep:v3:m4` | `jcq_registry_sensor` |
| **M5** | Scotland | `scotland_jurisdiction_pipeline.py` | `ExtractScotlandSyllabus` | 50 | **150** (50 × 3 levels) | Yearly | `biep:v3:m5` | `sqa_registry_sensor` |
| **M6** | Wales | `wales_jurisdiction_pipeline.py` | `ExtractWalesSyllabus` | 80 | **160** (80 × 2 levels) | Yearly | `biep:v3:m6` | `wjec_registry_sensor` |
| **M7** | Northern Ireland | `northern_ireland_jurisdiction_pipeline.py` | `ExtractNIExamPaper` | 35 | **70** (35 × 2 levels) | Yearly | `biep:v3:m7` | `ccea_registry_sensor` |
| **M8** | Jersey | `jersey_jurisdiction_pipeline.py` | `ExtractJerseySyllabus` | 30 | **120** (30 × 4 levels) | Yearly | `biep:v3:m8` | `jersey_registry_sensor` |
| **M9** | Guernsey | `guernsey_jurisdiction_pipeline.py` | `ExtractGuernseySyllabus` | 30 | **120** (30 × 4 levels) | Yearly | `biep:v3:m9` | `guernsey_registry_sensor` |
| **M10** | Isle of Man | `isle_of_man_jurisdiction_pipeline.py` | `ExtractIsleOfManSyllabus` | 30 | **120** (30 × 4 levels) | Yearly | `biep:v3:m10` | `isle_of_man_registry_sensor` |
| **Scanner 1** | `filesystem` (cross-cutting) | 11 sources (`leabharlann_books`, `gemini_deep_research`, `google_takeout`, `takeout_v1`, `email_inbox`, `leaving_cert_source`, `university_of_galway`, `zotero`, `gemini_corpus_source`, `pdf_download_source`, `previews`) | Multi-path document extractors | — | 11 sources | Monthly | `biep:v3:filesystem:monthly:sync` | Per-source sensors (`filesystem_monthly_sync_flight`) |
| **Scanner 2** | `language` (cross-cutting) | 19 sources (`ainm`, `canuint`, `canuint_audio`, `canuint_dialect_summary`, `canuint_search`, `canuint_word_alignment`, `duchas`, `duchas_images`, `gaois`, `gaois_combined`, `heritage`, `hidden_heritages`, `local_documents_by_subject`, `local_education_documents`, `logainm`, `tearma`, `tearma_search`, `universal_dependencies`) | Lexicographic & HTR schemas | — | 19 sources | Monthly | `biep:v3:language:monthly:sync` | Per-source sensors (`language_monthly_sync_flight`) |

**BIEP v3 Footprint Summary:** **1,116 cohorts** · **285 seeded subjects** · **287 per-subject backfill jobs** · **80 core BIEP v3 Dagster assets & checks** (within the 1,159 repo-wide Dagster asset specs) · **18 Pydantic v2 + HF Transformers `Extract*` functions** · **380 CocoIndex Apps** · **14 MotherDuck Dives** · **12 MotherDuck Flights** (8 BIEP v3 + 4 pre-existing) · **9 ChangeDetection.io jurisdiction monitors**.

### 5.3 The 5-Phase Milestone Pattern & Canonical Contracts

Every milestone (`M1`–`M10`) executes the same 5 phases:
1. **Phase A — Ingestion:** DLT lands raw PDFs + HTML at `s3://garage/cianfhoghlaim/<jurisdiction>/<stage>/<subject>/<language>/<year>/<file>.pdf` with a sibling `<file>.meta.json` sidecar carrying 14 mandatory fields (`source_id`, `jurisdiction`, `stage`, `subject_slug`, `board`, `qualification_level`, `language`, `year`, `source_url`, `crawled_at`, `byte_size`, `page_count`, `content_hash_sha256`, `publisher`). `source_id` matches `^[a-z0-9]+(\.[a-z0-9]+){3,}$` (`mise run biep:v3:filename-validate` → `scripts/validate_snake_case_filenames.py`).
2. **Phase B — 4-Path Ensemble Extraction & RAGAS Voting:** `EnsembledExtractor.extract()` runs the 4-path OCR/VLM ensemble (Pydantic v2 + HF Transformers/Docling + Unstract + vision VLM + Gemma 4) followed by RAGAS `biep_extraction_consensus` voting. Per-path outputs land in `*.{structured_canonical,unstract_json,qwen3_vl,gemma4}` and the consensus row commits to `*.voted_canonical` only when `ragas_score >= 0.70`.
3. **Phase C — Embedding:** Per-jurisdiction CocoIndex Apps chunk and embed into LanceDB.
4. **Phase D — `ibis`-First Audit Logging:** Writes 1 audit row per cohort to `cianfhoghlaim.education.<jurisdiction>._audit.daily_sync_status`. All BIEP v3 Dagster assets, Marimo notebooks, and MotherDuck Dives **must** use `ibis.duckdb.connect("md:cianfhoghlaim")` (or the local DuckLake fallback via `notebooks._shared.db.connect_md()`); raw `duckdb.connect()` is blocked by `mise run biep:v3:lint` (`scripts/check_ibis_first.py`).
5. **Phase E — Analytics:** Marimo dashboards (`19`–`23`, `10_03`, `10_04`) + MotherDuck Dives render cohort matrices and RAGAS drill-downs.

| Operator Action | Script | Mise Command |
| :--- | :--- | :--- |
| Setup / Status / Foundation | `scripts/{biep_v3_setup,biep_v3_status,m0_foundation_unblock}.py` | `mise run biep:v3:{setup,status,m0}` |
| Milestones M1–M10 | `scripts/m{1..10}_*.py` | `mise run biep:v3:m<1..10>` |
| Milestone Gate Checks | `scripts/milestone_gate.py` | `mise run biep:v3:gate --milestone=m<N>` |
| Ibis & Filename Lints | `scripts/{check_ibis_first,validate_snake_case_filenames}.py` | `mise run biep:v3:{lint,filename-validate}` |

---

## 6. BIEP v3 7-Layer Storage Layout & 4-Cadence Cron Schedule

### 6.1 The 7-Layer Storage & Namespace Map

1. **Layer 1 — Lakehouse Compose Stack (`bonneagar/stacks/lakehouse/compose.yaml`):** Garage S3 (`:3900`, admin `:3903`, 7+ auto-initialized buckets: `iceberg`, `lance`, `ducklake`, `cianfhoghlaim`, `langfuse-*`, `mlflow-artifacts`), Lakekeeper Iceberg REST (`:8181`, metrics `:9100`), Lance Namespace (`:8182`, viewer `:8081`/`:8088`), DuckLake Postgres (`:5433`, `ducklake_cianfhoghlaim`), Redis (`:6379`/`:6381`), Nimtable (`:3018`). See [`DATA-LAKEHOUSE-AND-PIPELINES.md`](DATA-LAKEHOUSE-AND-PIPELINES.md).
2. **Layer 2 — DuckLake + DuckDB Analytical Namespaces (`md:cianfhoghlaim` or local `ducklake:postgres:...`):**
   - Extraction tables: `md:cianfhoghlaim.education.<jurisdiction>.<stage>.<subject>.<level>_<lang>.{structured_canonical,unstract_json,qwen3_vl,gemma4,voted_canonical}`
   - Audit tables: `md:cianfhoghlaim.education.{ireland,england,scotland,wales,northern_ireland,jersey,guernsey,isle_of_man,filesystem,language}._audit.daily_sync_status`
   - **Canonical `<stage>` values by jurisdiction:**
     - **Ireland:** `leaving_cycle`, `junior_cycle`, `junior_cycle.short_courses`, `junior_cycle.cbas`
     - **England / Wales / Northern Ireland:** `a_level`, `gcse`
     - **Scotland:** `national_5`, `higher`, `advanced_higher`
     - **Jersey:** `gcse`, `a_level`, `ib`, `french_bac`
     - **Guernsey / Isle of Man:** `gcse`, `a_level`, `ib`, `local`
3. **Layer 3 — LanceDB Vector Namespaces (`rest://lakehouse-lance-namespace:8182`):**
   - `cianfhoghlaim.ireland.leaving_cycle.<subject>.<level>_<lang>_chunks`
   - `cianfhoghlaim.ireland.junior_cycle.<subject>.<year>_<lang>_chunks`
   - `cianfhoghlaim.england.{a_level,gcse}.<board>.<subject>_{a_level,gcse}_chunks`
   - `cianfhoghlaim.{scotland,wales,northern_ireland,jersey,guernsey,isle_of_man}.<level>.<subject>_chunks`
   - `cianfhoghlaim.biep.{ga,ireland}.education_chunks`
4. **Layer 4 — MotherDuck (`motherduck/dives/` & `motherduck/flights/`):**
   - **14 BIEP v3 Dives:** `ireland_lc_syllabus_topics`, `ireland_jc_curriculum_topics`, `england_a_level_topics`, `england_a_level_complexity`, `england_gcse_topics`, `england_gcse_complexity`, `scotland_curriculum_topics`, `wales_curriculum_topics`, `northern_ireland_exam_paper_dive`, `jersey_curriculum_topics_v2`, `guernsey_curriculum_topics_v2`, `isle_of_man_curriculum_topics_v2`, `filesystem_sources_overview`, `language_sources_overview`.
   - **8 BIEP v3 Flights:** `ireland_lc_daily_sync_flight`, `ireland_jc_daily_sync_flight`, `england_a_level_daily_sync_flight`, `england_gcse_daily_sync_flight`, `sct_wls_ni_flight` (m5+m6+m7), `crown_dependencies_flight` (m8+m9+m10), `filesystem_monthly_sync_flight`, `language_monthly_sync_flight`.
5. **Layer 5 — Dagster Groups (`orchestration.definitions`):** `{1_ingestion,2_materials,3_model_lifecycle}_education_<jurisdiction>_{documents,extractions,embeddings}`, `{1_ingestion,2_materials,3_model_lifecycle}_{filesystem,language}_{documents,extractions,embeddings}`, and `5_agent_ops_biep_v3_m0_foundation`.
6. **Layer 6 — Pydantic v2 + HF Transformers (`schemas_src/british_isles/`):** 18 functions total — 8 Irish/foundational (`ExtractCurriculumSyllabus`, `ExtractJCCurriculum`, `ExtractJCSubjectSpec`, `ExtractCBADescriptor`, `ExtractJCShortCourse`, `ExtractExamPaperLayout`, `ExtractMarkingSchemeGuideline`, `ExtractPrimaryLearningOutcomes`) + 3 English board-specific (`ExtractAQAQualSpec`, `ExtractOCRQualSpec`, `ExtractEdexcelQualSpec`) + 1 generic UK (`ExtractUKQualSpec`) + 6 jurisdiction-specific (`ExtractScotlandSyllabus`, `ExtractWalesSyllabus`, `ExtractNIExamPaper`, `ExtractJerseySyllabus`, `ExtractGuernseySyllabus`, `ExtractIsleOfManSyllabus`). Historical `BIEPV3Extract` / `BIEPV3ExtractStrong` / `BIEPV3Vision` client aliases route through the canonical 3-tier Gemini 4 / Unsloth Studio Gemma 4 `:8888` registry (see [`MODELS-SCHEMAS-AND-OCR.md`](MODELS-SCHEMAS-AND-OCR.md)).
7. **Layer 7 — CocoIndex Apps (`cocoindex_flows/british_isles/`):** 380 apps (8 Ireland LC + 88 Ireland JC + 2 GA/IE parity + 147 England A-Level + 129 England GCSE + 6 cross-jurisdiction parity apps).

### 6.2 The 4-Cadence (+ Event-Driven) Scheduling Policy

Implemented in `orchestration/automation/biep_scheduling.py`: official exam papers, marking schemes, and syllabi refresh **yearly** at the start of the academic year, while circulars and general scanner domains refresh **monthly**.

| Cadence | Cron (UTC) | Scope & Triggered Assets | Mise / Sensor Surface |
| :--- | :--- | :--- | :--- |
| **1. Yearly** | `0 0 1 9 *` *(1st Sept 00:00)* | All 10 jurisdiction document ingestions (`{ireland,ireland_jc,england_a_level,england_gcse,scotland,wales,northern_ireland,jersey,guernsey,isle_of_man}_documents_ingested`) + 30 corresponding extraction & embedding assets | `mise run biep:v3:m1` .. `biep:v3:m10` |
| **2. Monthly** | `0 0 1 * *` *(1st of month 00:00)* | `gov.ie` education circulars + `filesystem_documents_ingested` & `language_documents_ingested` (+ extraction/embedding assets & `sct_wls_ni_flight` / `crown_dependencies_flight`) | `biep:v3:filesystem:monthly:sync`, `biep:v3:language:monthly:sync` |
| **3. Weekly** | `0 6 * * 1` *(Mon 06:00)* | 4 M0 foundation gates: `lakehouse_smoke_test`, `structured_codegen_gate`, `registry_seed_count`, `lance_namespace_ready` | `mise run biep:v3:m0`, `mise run schema:generate`, `biep:v3:registry:seed` |
| **4. Nightly** | `0 0 * * *` *(Daily 00:00)* | BIEP v3 RAGAS evaluation, 4-path OCR ensemble drift detection, and missed-window audit checks | Automated Dagster nightly job |
| **5. Event-Driven** | Eager webhook / poll | ChangeDetection.io → Dagster webhook → registry sensor (`{ncca,jcq,sqa,wjec,ccea,jersey,guernsey,isle_of_man}_registry_sensor.py` + `firecrawl_v3_curriculum_sensor.py`) → 4-path OCR ensemble → RAGAS vote → DuckLake → MotherDuck Dive | Dagster sensors (`max_age=86400000` 24h diff cache) |

---

## 7. BIEP v3 Operator FAQ

- **How do I add a new jurisdiction to BIEP v3?**
  1. Add `schemas_src/british_isles/<jurisdiction>/education/subject_taxonomy.py` (`enum <Jurisdiction>Level`, `enum <Jurisdiction>Subject`, `function Extract<Jurisdiction>Syllabus(...)` + `test` block) and run `mise run schema:generate`.
  2. Subclass `JurisdictionPipelineBase` in `dlt_sources/british_isles/<jurisdiction>/education/<jurisdiction>_jurisdiction_pipeline.py`.
  3. Add the 3 Dagster assets + 3 asset checks + backfill jobs under `orchestration/defs/2_materials/<jurisdiction>_education/` (using underscore `group_name`).
  4. Register `load_<jurisdiction>_subjects()` in `dlt_sources/british_isles/_cross/registry_loader.py` and add a `DiveSpec` in `motherduck/dives/<jurisdiction>_curriculum_dive.py`.
- **How do I add or test a new Pydantic v2 + HF Transformers `Extract*` function?**
  Add the function + a `test` block with sample syllabus/exam text in `subject_taxonomy.py`, then run `uv run schemas_src.cli generate --from schemas_src` and `uv run schemas_src.cli test` (details in [`MODELS-SCHEMAS-AND-OCR.md`](MODELS-SCHEMAS-AND-OCR.md)).
- **How do I modify cron cadences or add a change-detection sensor?**
  Edit `orchestration/automation/biep_scheduling.py` and run `mise run biep:v3:lint`. Add new incremental cursor `@sensor` definitions in `orchestration/` returning `RunRequest(run_key=..., tags={...})`.
- **How do I add a new general-purpose scan domain, MotherDuck Dive, or Marimo dashboard?**
  - *Scan domain:* Add `@dlt.source` modules under `dlt_sources/<domain>/`, generic Dagster assets, a monthly flight in `motherduck/flights/<domain>_monthly_sync_flight.py`, and an overview dive.
  - *MotherDuck Dive:* Define a `DiveSpec` in `motherduck/dives/<jurisdiction>_<topic>_dive.py` querying `*.voted_canonical` and exposing jurisdiction flags (`is_welsh_medium`, `is_french_bac`, `has_manx_language`, `is_local_qualification`).
  - *Marimo dashboard:* Create `notebooks/<NN>_<name>.py` using `notebooks._shared.db.connect_md()` (ibis-first) and the 8-cell pattern (intro, ibis conn, commands, cohort matrix, drill-down, schedule, asset check, dive link).
- **What if `mise run biep:v3:setup` or a milestone fails?**
  - Fails at Lakehouse smoke test → verify OrbStack/Docker (`docker compose -f bonneagar/stacks/lakehouse/compose.yaml ps`; see [`DATA-LAKEHOUSE-AND-PIPELINES.md`](DATA-LAKEHOUSE-AND-PIPELINES.md)).
  - Fails at Pydantic v2 + HF Transformers codegen → run `uv run schemas_src.cli generate --from schemas_src` to inspect schema diagnostics.
  - Fails at milestone asset check → run `mise run biep:v3:gate --milestone=m<N>` to view per-check stdout/stderr.
  - MotherDuck Dive returns 0 rows → verify `voted_canonical` exists in DuckLake and passed `ragas_score >= 0.70`.
- **How do I add secrets, author an OpenSpec change, or reset local BIEP state?**
  - *Secrets:* Add template keys to `.infisical.env` and hydrate via Infisical (`mise run secrets:init`; see [`SECURITY-SECRETS-AND-EDGE.md`](SECURITY-SECRETS-AND-EDGE.md)).
  - *OpenSpec:* Create `openspec/changes/<YYYY-MM-DD>-<name>-v1/{proposal.md,tasks.md,specs/...}` and run `openspec validate <id> --strict`.
  - *Reproducible reset:* `git revert <commit>` if needed, clear local DuckLake/LanceDB volumes, and re-run `mise run biep:v3:setup`.

---

## 8. Cross-Nation Content Audit & 39-Endpoint Health Snapshot

### 8.1 Cross-Nation Awarding Bodies, URL Layouts & Partition Patterns

| Jurisdiction | Awarding Body & Canonical URLs | Levels & Languages | Dagster `MultiPartitionsDefinition` Axes | Curricular & Linguistic Notes |
| :--- | :--- | :--- | :--- | :--- |
| **Republic of Ireland** | **NCCA** (`curriculumonline.ie`, `ncca.ie`) & **SEC** (`examinations.ie`) | JC / LC (Higher, Ordinary, Foundation) · `en`, `ga` | `(cycle, subject, level, language=["en","ga"])` | Baseline 6+ priority LC subjects, 2027 60/40 Chemistry AAC, T1/T2 Gaeilge, `gov.ie` circulars |
| **Scotland** | **SQA** (`sqa.org.uk/sqa/56983.html`, `/pastpapers/`) & **Education Scotland** (`education.gov.scot/curriculum-for-excellence/`) | National 5 (S4) / Higher (S5) / Advanced Higher (S6) · `en`, `gd` | `(cycle=["national_5","higher","advanced_higher"], subject, language=["en","gd"])` | 3-document CfE structure (Experiences & Outcomes + Benchmarks + Course Specs); `Foghlam tron Ghàidhlig` Gaelic-medium materials |
| **Wales** | **WJEC / CBAC** (`wjec.co.uk/media/...`, `cbac.co.uk/media/...`) | GCSE / A-Level · `en`, `cy` | `(cycle=["gcse","a_level"], subject, language=["en","cy"])` | Statutory parallel `en`/`cy` specs (Welsh Language Measure 2011); **Curriculum for Wales 2022** 6 AoLEs phasing in 2025–2028 |
| **England** | **AQA** (`filestore.aqa.org.uk`), **Pearson Edexcel** (`qualifications.pearson.com`), **OCR** (`ocr.org.uk`), **WJEC Eduqas** (`eduqas.co.uk`) | GCSE / A-Level / International GCSE (Pearson) · `en` | `(cycle=["gcse","a_level","international_gcse"], subject, board=["aqa","pearson","ocr","eduqas"], language=["en"])` | Multi-board `board` partition axis; Pearson iGCSE Maths closely aligns with Irish LC Ordinary Maths |
| **Northern Ireland** | **CCEA** (`ccea.org.uk/<level>/<subject>/`, `ccea.org.uk/irish-medium/`, `education-ni.gov.uk`) | GCSE / A-Level · `en`, `ga` | `(cycle=["gcse","a_level"], subject, language=["en","ga"])` | **Strongest cross-nation overlap with ROI**; direct SQL join on `(subject="gaeilge", language="ga")` across ROI H1–H7 and CCEA A*–G |
| **Crown Dependencies** *(IoM, Jersey, Guernsey)* | English boards (AQA / Edexcel / OCR) + local ministries (`gov.im`, `gov.je`, `gov.gg`) | GCSE / A-Level / IB / French Bac (JE) · `en` + `gv` (IoM), `fr` & `roa-jersey` (JE), `fr` (GG) | Re-uses England `board` matrix + local language axis | English National Curriculum aligned; Manx (`gv`) shares Goidelic family with Irish `ga` for `TranslateEducationalContent` |

### 8.2 Shared vs Nation-Specific 12-Topic Matrix

| Topic Area | Ireland (`IE`) | Scotland (`SC`) | Wales (`WA`) | England (`EN`) | Northern Ireland (`NI`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Algebra | LC Maths | N5 / Higher Maths | GCSE Maths | GCSE Maths | GCSE Maths |
| Probability & Statistics | LC Maths | N5 / Higher Maths | GCSE Maths | GCSE Maths | GCSE Maths |
| Calculus | LC Maths | Higher Maths | A-Level Maths | A-Level Maths | A-Level Maths |
| Mechanics | LC Maths / Applied Maths | N5 / Higher Maths | A-Level Maths | A-Level Maths | A-Level Maths |
| Atomic Structure | LC Chemistry | N5 / Higher Chemistry | GCSE Chemistry | GCSE Chemistry | GCSE Chemistry |
| Organic Chemistry | LC Chemistry | Higher Chemistry | A-Level Chemistry | A-Level Chemistry | A-Level Chemistry |
| British Political History | LC History | Higher History | GCSE / A-Level History | GCSE / A-Level History | GCSE / A-Level History |
| Irish Political History | LC History | *(no equivalent)* | *(no equivalent)* | *(no equivalent)* | GCSE History (cross-ref) |
| Physical Geography | LC Geography | Higher Geography | GCSE Geography | GCSE Geography | GCSE Geography |
| Fieldwork (Geography) | LC Geography | Higher Geography (mandatory) | GCSE Geography (mandatory) | GCSE Geography (mandatory) | GCSE Geography (mandatory) |
| Algorithm Design | LC Computer Science | N5 / Higher Computing Science | GCSE Computer Science | GCSE Computer Science | GCSE Computer Science |
| Text-Based Programming | LC Computer Science (Python) | N5 / Higher Computing (Python+) | GCSE Computer Science (Python+) | GCSE Computer Science (Python+) | GCSE Computer Science (Python+) |

- **Unique nation-specific tracks:** *IE-only:* Irish political history & LC Gaeilge (Litríocht/Úrscéal/Filíocht + oral). *SC-only:* SQA Gàidhlig specs & 3-doc CfE split (`ExtractSqaNationalQualification`). *WA-only:* Prescribed Welsh literature (`Cyfres y Llyfr Glas`) & CfW 6-AoLE lesson schema (`ExtractWelshMediumLesson`). *EN-only:* British imperial history 1688–2020 period study. *NI-only:* CCEA Irish-medium Gaeilge parity with ROI. *Crown-only:* Manx Gaelic (`gv`) & Jèrriais (`roa-jersey`).
- **Directly Reusable Cross-Nation Pydantic v2 + HF Transformers Functions (`multi_nation_curriculum.py` + `lc_extraction/`):** `ExtractCurriculumSyllabus`, `ExtractExamPaperLayout`, `ExtractMarkingSchemeGuideline`, `ExtractCrossLinguisticConcept`, `ExtractSyllabusDiagram`, `ExtractCircular`, `LinkCircularToSyllabus`, `ExtractCrossNationSpec`, `AlignOutcomes`, `CompareCurricula` (emits `CoverageMatrix` for MotherDuck Dives), `TranslateEducationalContent`, and `IdentifyResourceSharing`, plus `ExtractCrossSubjectTopics` extended with `SC_NATIONAL_5` / `SC_HIGHER` / `SC_ADVANCED_HIGHER`. Circular equivalents span `gov.ie`, `gov.scot`, `gov.wales`, `gov.uk`, and `education-ni.gov.uk`.

### 8.3 39 British Isles Upstream Endpoints Health Audit & Recovery Ladder

`dlt_sources/common/endpoint_recovery.py` implements the automated recovery ladder (`auto` → `stealth` WAF proxy on HTTP 403 → Wayback Machine fallback on persistent 403/timeout) and logs every probe into the `cianfhoghlaim.endpoint_health` DuckLake table via the 6-hourly Dagster L2 asset `endpoint_health_sink` (with Slack `#upstream-endpoints` alerts via `endpoint_health_alerts` after 2 consecutive non-200 probes).

```bash
# Re-run the 39-endpoint probe manually
uv run python -c "import asyncio, json; from dlt_sources.common.endpoint_recovery import probe_all_39; print(json.dumps(asyncio.run(probe_all_39()), indent=2))"
```

**Baseline Audit Summary (28/39 healthy out-of-the-box; 11 recovered via URL fix, `stealth`, or browser UA):**

| # | Nation | Domain | Source | URL | Baseline Status & Recovery | Strategy |
| --: | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Ireland | education | NCCA | `https://ncca.ie/en/` | 403 → recovers via stealth | `stealth` |
| 2 | Ireland | education | CurriculumOnline | `https://www.curriculumonline.ie/en/senior-cycle/senior-cycle-subjects` | 403 → recovers via stealth | `stealth` |
| 3 | Ireland | education | Examinations (SEC) | `https://www.examinations.ie/` | 200 | `auto` |
| 4 | Ireland | education | gov.ie circulars | `https://www.gov.ie/en/circulars/` | 200 (browser UA required) | `auto` |
| 5 | Ireland | law | courts.ie | `https://www.courts.ie/` | 200 | `auto` |
| 6 | Ireland | law | Irish Statute Book | `https://www.irishstatutebook.ie/` | 200 | `auto` |
| 7 | Ireland | law | justice.ie | `https://www.justice.ie/` | 200 (redirects to gov.ie) | `auto` |
| 8 | Ireland | law | Workplace Relations | `https://www.workplacerelations.ie/en/` | 200 | `auto` |
| 9 | Ireland | law | Citizens Information | `https://www.citizensinformation.ie/en/` | 200 (browser UA required) | `auto` |
| 10 | Ireland | medicine | HSE | `https://www.hse.ie/eng/` | 200 | `auto` |
| 11 | Ireland | medicine | HPSC | `https://www.hpsc.ie/` | 200 | `auto` |
| 12 | Ireland | medicine | Medical Council | `https://www.medicalcouncil.ie/` | 200 | `auto` |
| 13 | Ireland | statistics | CSO | `https://www.cso.ie/en/index.html` | 200 | `auto` |
| 14 | Ireland | statistics | Met Éireann | `https://www.met.ie/` | 200 | `auto` |
| 15 | Scotland | education | SQA | `https://www.sqa.org.uk/supporting-others/` | URL changed (404 → map discovery) | `firecrawl_map` |
| 16 | Scotland | education | CfE | `https://education.gov.scot/curriculum-for-excellence/` | 200 | `auto` |
| 17 | Scotland | law | legislation.gov.uk/asp | `https://www.legislation.gov.uk/asp` | 200 | `auto` |
| 18 | Scotland | medicine | NHS Scotland | `https://www.nhsinform.scot/` | 200 (browser UA required) | `auto` |
| 19 | Wales | education | WJEC | `https://www.wjec.co.uk/qualifications` | 200 | `firecrawl_map` |
| 20 | Wales | law | legislation.gov.uk/anaw | `https://www.legislation.gov.uk/anaw` | 200 | `auto` |
| 21 | Wales | medicine | Public Health Wales | `https://phw.nhs.wales/` | 200 | `auto` |
| 22 | England | education | AQA | `https://www.aqa.org.uk/find-past-papers-and-mark-schemes` | URL changed (404 → map discovery) | `firecrawl_map` |
| 23 | England | education | Pearson Edexcel | `https://qualifications.pearson.com/en/qualifications/edexcel-gcses.html` | 200 | `firecrawl_map` |
| 24 | England | law | legislation.gov.uk/ukpga | `https://www.legislation.gov.uk/ukpga` | 200 | `auto` |
| 25 | England | medicine | NHS England | `https://www.nhs.uk/` | 200 | `auto` |
| 26 | England | medicine | NICE | `https://www.nice.org.uk/` | 200 | `auto` |
| 27 | England | medicine | GMC | `https://www.gmc-uk.org/` | 403 → recovers via stealth | `stealth` |
| 28 | Northern Ireland | education | CCEA | `https://ccea.org.uk/about/what-we-do/curriculum` | 403 → recovers via stealth | `stealth` |
| 29 | Northern Ireland | education | DENI | `https://www.education-ni.gov.uk/` | 200 | `auto` |
| 30 | Northern Ireland | medicine | nidirect | `https://www.nidirect.gov.uk/` | 200 | `auto` |
| 31 | Northern Ireland | law | legislation.gov.uk/nisr | `https://www.legislation.gov.uk/nisr` | 200 | `auto` |
| 32 | Isle of Man | education | gov.im DESC | `https://www.gov.im/categories/education-training-and-careers/` | 403 → recovers via stealth | `stealth` |
| 33 | Isle of Man | law | legislation.gov.im | `https://legislation.gov.im/` | 200 | `auto` |
| 34 | Jersey | education | gov.je | `https://www.gov.je/Pages/default.aspx` | 200 (recovered via retry) | `auto` |
| 35 | Jersey | law | jerseylaw.je | `https://www.jerseylaw.je/Pages/default.aspx` | 200 (recovered via retry) | `auto` |
| 36 | Guernsey | education | gov.gg | `https://www.gov.gg/education` | 200 | `auto` |
| 37 | Guernsey | law | guernseylegalresources.gg | `https://www.guernseylegalresources.gg/legislation` | 403 → recovers via stealth | `stealth` |
| 38 | Guernsey | medicine | gov.gg health | `https://www.gov.gg/health-social-care` | 200 | `auto` |
| 39 | Ireland | law | courts.ie judgements | `https://www.courts.ie/search/judgements` | 200 (fixed `/judgements` → `/search/judgements`) | `url_fix` |
