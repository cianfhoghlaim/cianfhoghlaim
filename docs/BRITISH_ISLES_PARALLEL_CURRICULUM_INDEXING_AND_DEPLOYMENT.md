# British Isles & European Parallel Curriculum: Indexing & Deployment Architecture

> **Canonical Platform Document**  
> **Status:** Live & Implemented  
> **Target Release:** Cianfhoghlaim v6 / BIEP v3 Convergence  
> **Validated OpenSpec:** [`2026-11-13-british-isles-curriculum-parallel-processing-v1`](openspec/changes/2026-11-13-british-isles-curriculum-parallel-processing-v1/)

---

## 1. Executive Overview & Strategic Vision

The **Cianfhoghlaim Educational Platform** integrates official curriculum specifications, examination papers, marking schemes, and pedagogical teacher guides across all **8 British Isles subnations** (Republic of Ireland, England, Scotland, Wales, Northern Ireland, Isle of Man, Jersey, and Guernsey) alongside cross-national European qualification pipelines (specifically **Ukraine**).

This architecture unifies **19,915 official educational documents** (12.45 GB) into a zero-duplication local lakehouse, pairing structured BAML schemas with LanceDB hybrid vector search and Dagster automated change-detection.

```
                           ┌────────────────────────────────────────────────────────┐
                           │          Official Upstream Authorities                 │
                           │  SEC (examinations.ie) • NCCA (curriculumonline.ie)   │
                           │  UK NCCE (teachcomputing.org) • AQA • Edexcel • OCR    │
                           │  Ukraine MESU (mon.gov.ua) • CBAC • Education Scotland │
                           └───────────────────────────┬────────────────────────────┘
                                                       │
                                   Firecrawl v3 Sensors & Scrapers
                                                       │
                                                       ▼
                           ┌────────────────────────────────────────────────────────┐
                           │            Ingestion & Storage Bridge                  │
                           │  • External Downloads Queue: 19,915 files (12.45 GB)   │
                           │  • Parquet Manifest: stedding/ingest_queue/unified_... │
                           │  • Zero-Duplication Local Storage Policy               │
                           └───────────────────────────┬────────────────────────────┘
                                                       │
                           ┌───────────────────────────┴────────────────────────────┐
                           ▼                                                        ▼
         ┌───────────────────────────────────┐                    ┌───────────────────────────────────┐
         │     BAML Typed Extraction         │                    │    LanceDB & DuckLake Data Plane  │
         │  • Chemistry 2027 (60/40 AAC)     │                    │  • BAAI/bge-m3 1024-d Embeddings  │
         │  • NCCE Computing (PRIMM)         │                    │  • BM25 Full-Text Search Indices  │
         │  • Ukraine Cross-National (570)   │                    │  • DuckLake / MotherDuck SQL OLAP │
         │  • Celtic Subnation Vernaculars   │                    │  • Cognee Graphiti Knowledge Graph│
         └─────────────────┬─────────────────┘                    └─────────────────┬─────────────────┘
                           │                                                        │
                           └───────────────────────────┬────────────────────────────┘
                                                       │
                                                       ▼
                           ┌────────────────────────────────────────────────────────┐
                           │               Downstream Stakeholder Surfaces          │
                           │  • Cianfhoghlaim-Nua TanStack Start & CopilotKit UI   │
                           │  • Tuatha Formative Assessment MMO (Media & Gameplay)  │
                           │  • Marimo Reactive Analytics Dashboards                │
                           └────────────────────────────────────────────────────────┘
```

---

## 2. Priority Curricular Tracks

Processing priority is arranged according to pedagogical document structure and pressing educational parity requirements:

### 2.1 Computing Track (England NCCE & SEC Parity)
* **Curriculum Authority:** National Centre for Computing Education (UK NCCE) & SEC Leaving Certificate Computer Science.
* **Core Artifacts:** KS2–KS4 Teacher Guides, Learning Graphs, Scratch/Python lesson plans, and PRIMM (Predict, Run, Investigate, Modify, Make) Quick Reads.
* **BAML Contract:** [`baml_src/british_isles/uk_ncce/learning_graph.baml`](baml_src/british_isles/uk_ncce/learning_graph.baml)
  * `enum PRIMMStage`: `PREDICT`, `RUN`, `INVESTIGATE`, `MODIFY`, `MAKE`.
  * `class NCCEComputingLessonPlan`: Extracts lesson learning objectives, structured activities, and formative checks.
  * `function ExtractNCCEComputingLessonPlan(...) -> NCCEComputingLessonPlan`.
* **Embedding App:** [`cocoindex_flows/british_isles/england/ncce_computing_embedding.py`](cocoindex_flows/british_isles/england/ncce_computing_embedding.py) targeting LanceDB table `cianfhoghlaim.england.ncce.computing.pedagogy_chunks`.

### 2.2 Chemistry Track (Ireland Senior Cycle 2025/2027 Reform)
* **Curriculum Authority:** National Council for Curriculum and Assessment (NCCA) & State Examinations Commission (SEC).
* **Specification Change:** Transition from legacy 100% written terminal exam to the **60/40 Specification** (60% Written Exam + 40% Practical Coursework Investigation / Additional Assessment Component).
* **BAML Contract:** [`baml_src/british_isles/ireland/education/marking/chemistry_investigation_2027.baml`](baml_src/british_isles/ireland/education/marking/chemistry_investigation_2027.baml)
  * `enum ChemistryInvestigationCriterion`: Inquiry, Safety/Methodology, Data Analysis, Error Evaluation, Societal Application.
  * `class ChemistryInvestigationReport`: Tracks experimental hypothesis, report marks (out of 160), error percentages, and authentication verification.
* **CocoIndex Factory:** [`cocoindex_flows/biep_parity/ireland_lc_factory.py`](cocoindex_flows/biep_parity/ireland_lc_factory.py) extended with `coursework_track="practical_investigation_2027"` alongside legacy exam paper chunks.

### 2.3 Ukrainian Cross-National Track (Ireland SEC 570 & UK AQA Parity)
* **Authorities:** Ukraine Ministry of Education and Science (MESU / NUSh), Ireland SEC (Leaving Certificate Subject 570), UK Department for Education (DfE), and AQA.
* **Strategic Context:** Ensuring full educational parity, language maintenance, and reciprocal qualification recognition for displaced Ukrainian students.
* **BAML Contract:** [`baml_src/british_isles/_cross/ukraine_sec570_aqa_parity.baml`](baml_src/british_isles/_cross/ukraine_sec570_aqa_parity.baml)
  * `enum UkrainianCurriculumSystem`: `UKRAINE_MES_NUSH`, `IRELAND_SEC_SUBJECT_570`, `UK_AQA_GCSE_UKRAINIAN`.
  * `enum CEFRLevel`: A1 through C2 European language standards.
  * `class CrossNationalUkrainianAssessment`: Trilingual assessment metadata (`uk`, `en`, `ga`) mapping listening, reading, oral interaction, and written production.
* **DLT Change Monitoring:** [`dlt_sources/british_isles/england/education/aqa_qualifications.py`](dlt_sources/british_isles/england/education/aqa_qualifications.py) with resource `aqa_ukrainian_qualification_monitor`.

### 2.4 Mathematics Track
* **Curriculum Authority:** NCCA & SEC Leaving Certificate Mathematics (Higher & Ordinary Level).
* **Core Artifacts:** Paper 1 & Paper 2 past exam papers (1990–2026), official marking schemes with credit scales (H1–H7, O1–O7), step-by-step worked solutions, and formula booklet bindings.
* **BAML Contract:** [`baml_src/british_isles/ireland/education/marking/mathematics_marking.baml`](baml_src/british_isles/ireland/education/marking/mathematics_marking.baml) with error classification (`MathCommonMistake`: sign errors, arithmetic slips, missing constraints).

### 2.5 Celtic Subnation Primary Vernaculars Track
* **Curricula:** 
  * Irish Gaeilge (T1 Immersion & T2 English-Medium, Primary Language Curriculum & Junior/Senior Cycle)
  * Scottish Gaelic (Gàidhlig - Education Scotland)
  * Welsh (Cymraeg - Curriculum for Wales / CBAC)
  * Manx (Gaelg - Isle of Man Department of Education, Sport and Culture)
  * Cornish (Kernewek - Cornwall Council Education)
  * Breton (Brezhoneg - Brittany / Ofis Publik ar Brezhoneg)
  * Ulster Scots (Northern Ireland CCEA)
* **BAML Contracts:** [`baml_src/celtic/sources.baml`](baml_src/celtic/sources.baml) and [`baml_src/celtic/curriculum/celtic_curriculum.baml`](baml_src/celtic/curriculum/celtic_curriculum.baml) with `SubnationVernacularDiscriminator`.

---

## 3. Current Deployment Capabilities

The deployment posture operates on a **Local-First Workload Tier** (`bunchloch` - Apple Silicon M4) coupled with an **OCI Control Plane** (`arm1-oci`):

```
+-----------------------------------------------------------------------------------------+
|                                bunchloch (Workload Tier)                                |
|                                                                                         |
|  +--------------------+  +--------------------+  +------------------+  +-------------+  |
|  | Infisical (:8081)  |  | Postgres (:5433)   |  | Garage S3 (3900) |  | LanceDB     |  |
|  | - dev-baile vault  |  | - 14 databases     |  | - 9 buckets      |  | - rest:8182 |  |
|  | - 54 secrets seeded|  | - ducklake_...     |  | - iceberg/lance  |  | - viewer    |  |
|  +---------+----------+  +---------+----------+  +--------+---------+  +------+------+  |
|            |                       |                      |                   |         |
|            +-----------------------+----------------------+-------------------+         |
|                                    |                                                    |
|                                    v                                                    |
|                   +----------------------------------+                                  |
|                   |  Locket Sidecar Shim (tmpfs)     |                                  |
|                   |  - litellm, langfuse, openclaw   |                                  |
|                   |  - cognee, unsloth-serve         |                                  |
|                   +-----------------+----------------+                                  |
|                                     |                                                   |
|                                     v                                                   |
|                   +----------------------------------+                                  |
|                   |  AI & Observability Fleet        |                                  |
|                   |  - LiteLLM (:4000)               |                                  |
|                   |  - Langfuse (:3001)              |                                  |
|                   |  - Cognee (:8100)                |                                  |
|                   |  - Marimo (:2718)                |                                  |
|                   +----------------------------------+                                  |
+-----------------------------------------------------------------------------------------+
                                      ▲
                                      │ WireGuard / Headscale (100.96.x.x)
                                      ▼
+-----------------------------------------------------------------------------------------+
|                                arm1-oci (Control Plane)                                 |
|  • Fossorial Pangolin Ingress Reverse Proxy & OAuth2 Gateway                            |
|  • Pocket ID Identity Provider (OIDC)                                                  |
|  • Komodo GitOps Resource Orchestration & Stack Procedures                             |
+-----------------------------------------------------------------------------------------+
```

### 3.1 Local Stack Inventory (16 Containers Verified)
1. **`infisical-backend` (`8081`), `infisical-db`, `infisical-redis`:** Local dev secrets vault serving the `dev-baile` environment.
2. **`lakehouse-postgres` (`5433`):** Central relational lakehouse with 14 provisioned databases (`ducklake_cianfhoghlaim`, `lakekeeper`, `langfuse`, `litellm`, `mlflow`, `cognee_cianfhoghlaim`, etc.).
3. **`lakehouse-garage` (`3900–3904`):** Self-hosted S3-compatible engine hosting buckets for Iceberg metadata, Lance tables, DuckLake Parquet, and media assets.
4. **`lakehouse-lance-namespace` (`8182`) & `lakehouse-lancedb-viewer` (`8088`):** High-performance vector storage and management interface.
5. **`lakehouse-clickhouse` (`8123`):** Columnar analytics backing Langfuse trace evaluation and telemetry.
6. **`lakehouse-redis` (`6381`):** High-speed queue for data pipelines and background tasks.
7. **`lakehouse-memgraph` (`7687`), `lakehouse-falkordb` (`6379`):** Graph database engines supporting knowledge graph traversals.
8. **`cianfhoghlaim-cognee` (`8100`):** Graph-based cognitive layer over curriculum documentation.
9. **`litellm` (`4000`):** Unified LLM proxy routing to AI Studio Gemini, Vertex AI Gemini, and Unsloth Studio Gemma 4.
10. **`langfuse-web` (`3001`) & `langfuse-worker`:** Trace evaluation, prompt versioning, and cost tracking.
11. **`mlflow` (`5050`):** Machine learning lifecycle and model evaluation registry.
12. **`marimo` (`2718`):** Reactive Python analytics and interactive curriculum exploration dashboards.

### 3.2 Locket Sidecar Shim Secret Injection
All production containers mount secrets via the Locket shim (`ghcr.io/cianfhoghlaim/locket-shim:infisical-0.2.1`). Secrets are resolved at runtime from `dev-baile` into non-root in-memory `tmpfs` mounts at `/run/secrets/locket`, ensuring zero plaintext secret leaks to persistent disks or Git history.

---

## 4. Ingestion & Indexing Pipeline Capabilities

### 4.1 Parquet Ingestion Queue Bridge
To process the 5.5 GB external downloads corpus without duplicating files or inflating Git repositories, [`scripts/bridge_external_downloads.py`](scripts/bridge_external_downloads.py) generates a unified Parquet manifest:
* **Target Queue:** `stedding/ingest_queue/unified_manifest.parquet`
* **Metrics:** 19,915 external files catalogued (12.45 GB total volume).
* **Metadata Schema:** Absolute file path, relative path, SHA-256 content hash, jurisdiction, educational authority, subject, level, and document type.
* **Hybrid Read Strategy:** DLT sources (e.g. [`_examinations_helpers.py`](dlt_sources/british_isles/republic_of_ireland/education/_examinations_helpers.py)) read from this local Parquet manifest first, yielding matched files instantly at zero network cost, and gracefully fall back to Firecrawl v3 for live delta scraping.

### 4.2 CocoIndex v1 Embedding & Vector Search
* **Embedder:** `BAAI/bge-m3` (1024-dimensional multilingual embeddings).
* **Framework:** CocoIndex v1 (`coco.App` + `@coco.fn` + `ContextKey` + `lancedb.mount_table_target`).
* **Hybrid Search Contract:** All mounted LanceDB tables declare dual vector and full-text search (FTS) indices:
  ```python
  target_table.declare_vector_index(column="embedding")
  target_table.declare_full_text_search_index(column="text")
  ```
  This enables reciprocal rank fusion (RRF) combining exact BM25 keyword matching (crucial for exact exam codes, Irish terminology, and chemical formulas) with semantic vector retrieval.

### 4.3 Automated Change-Detection Sensors
* **Sensor:** [`orchestration/defs/sensors/firecrawl_v3_curriculum_sensor.py`](orchestration/defs/sensors/firecrawl_v3_curriculum_sensor.py)
* **Operation:** Runs on an hourly/daily schedule within Dagster. Probes upstream sitemaps and search endpoints across `curriculumonline.ie`, `examinations.ie`, `teachcomputing.org`, and `aqa.org.uk`.
* **Caching & Diffing:** Employs Firecrawl v3 with a 24-hour cache layer (`max_age=86400000`) and diffs live hashes against `stedding/ingest_queue/unified_manifest.parquet` before triggering Dagster asset materialization jobs.

---

## 5. Integration with Key OpenSpec Threads

This curriculum implementation serves as the foundational data and schema substrate for several cross-cutting OpenSpec capabilities:

| OpenSpec Capability / Spec | Integration Architecture | Impact |
|:---|:---|:---|
| [`british-isles-education-pipeline`](openspec/specs/british-isles-education-pipeline/spec.md) | Supplies the core multi-jurisdiction extraction models, indexing 8 subnations and 60 subjects across 36 examination years. | Complete parity between Irish Leaving Cert, UK GCSE/A-Levels, and Scottish Highers. |
| [`european-nations-ukraine-pipeline`](openspec/specs/european-nations-ukraine-pipeline/spec.md) | Defines the trilingual qualification model mapping Ukraine MESU NUSh to Ireland Subject 570 and UK GCSE. | Direct educational support, CEFR benchmarking, and qualification transfer for Ukrainian students. |
| [`centralized-schema-registry`](openspec/specs/centralized-schema-registry/spec.md) | BAML `.baml` schemas serve as the single source of truth; Pydantic and TypeScript clients are generated via codegen. | Eliminates 96 hand-written duplicate models; guarantees type safety across Python agents and React frontends. |
| [`centralized-model-registry`](openspec/specs/centralized-model-registry/spec.md) | Connects BAML functions to the 52-model registry via the canonical `Primary` client and LiteLLM gateway. | Dynamic switching between AI Studio Gemini, Vertex AI Gemini, and Unsloth Studio Gemma 4 without code edits. |
| [`deployment-control-panel`](openspec/specs/deployment-control-panel/spec.md) | Exposes subject pipeline toggles, dataset switches, and embedding models in the Marimo control panel (`notebooks/00_control_panel.py`). | Enables operators to select active curriculum tracks and write configuration directly to `deployment-choice.yaml`. |
| [`cianfhoghlaim-nua-v6-era`](.agents/skills/cianfhoghlaim-nua-v6-era/SKILL.md) | Bridges extracted lesson plans, learning graphs, and marking schemes into `@cianfhoghlaim/a2ui` components. | Powers the interactive study planner, oral examination simulator, and student revision surfaces in TanStack Start. |
| [`tuatha-curriculum-media-saga`](.agents/skills/tuatha/SKILL.md) | Supplies real curriculum concepts, syllabus diagrams, and question banks to the Formative Assessment MMO. | Maps chemistry experiments and computing algorithms into interactive gameplay patterns and FIBO diagram generation. |
| [`knowledge-sync-loop`](.agents/skills/knowledge-sync-loop/SKILL.md) | Links Layer 7 (BAML), Layer 9 (DLT), Layer 10 (Agents), and Layer 12 (Firecrawl/CCC dual-search). | Preserves continuous drift detection and strict sync across code, docs, schemas, and vector stores. |

---

## 6. Stakeholder Benefits

```
+----------------------------------------------------------------------------------------------------+
|                                      Stakeholder Impact Matrix                                     |
+----------------------+-----------------------------------------------------------------------------+
| Stakeholder          | Concrete Capabilities & Outcomes                                            |
+----------------------+-----------------------------------------------------------------------------+
|                      | • Instant dual-track revision for Chemistry (both 60% exam & 40% practical) |
| Students             | • Trilingual access for Ukrainian learners with CEFR skill mapping          |
|                      | • Interactive PRIMM coding challenges in Python & Scratch                   |
|                      | • Clear grading rubrics & worked step-by-step solutions for Mathematics     |
+----------------------+-----------------------------------------------------------------------------+
|                      | • Ready-to-teach NCCE lesson plans with learning graphs & teacher guides    |
| Teachers             | • Automated alignment between Irish LC and UK GCSE/A-Level learning outcomes|
|                      | • Standardized investigation templates matching 2027 SEC laboratory rubrics |
|                      | • Immersion curriculum resources across all 6 Celtic languages              |
+----------------------+-----------------------------------------------------------------------------+
|                      | • Transparent visibility into educational progression and qualification equivalence|
| Parents              | • Confidence in language support and curriculum continuity during relocation|
|                      | • Direct access to syllabus guidelines, marking criteria, and study plans   |
+----------------------+-----------------------------------------------------------------------------+
```

---

## 7. Verification & Operational Health Check

To verify the end-to-end operational health of this architecture on any machine:

```bash
# 1. Verify Lakehouse Stack & Containers
mise run core:lakehouse:health
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

# 2. Verify Lakehouse Architecture Conformance
mise run data:stack-doctor

# 3. Verify BAML Frontmatter & Compile Generated Clients
mise run core:lint:baml
uv run baml-cli generate --from baml_src

# 4. Verify Parquet Manifest Queue
uv run python scripts/bridge_external_downloads.py

# 5. Run OpenSpec Strict Validation Gate
openspec validate 2026-11-13-british-isles-curriculum-parallel-processing-v1 --strict
```
