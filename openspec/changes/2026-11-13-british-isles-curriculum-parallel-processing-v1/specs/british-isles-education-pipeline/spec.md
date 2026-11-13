## ADDED Requirements

### Requirement: Local Infrastructure & Secrets Foundation (Infisical + Locket + Lakehouse)

The system MUST ensure that the local developer infrastructure is fully hydrated and healthy before executing pipeline data ingestion:

1. **Local Infisical Stack**: Running `infisical/infisical:v0.161.12`, `postgres:16-alpine`, and `redis:7.4-alpine` on host port 8081 (`http://127.0.0.1:8081`).
2. **Hydrated Secret Vault**: The `dev-baile` environment MUST contain all 15 active secret folders (`lakehouse`, `litellm`, `langfuse`, `mlflow`, etc.) synced from `.env` and `.infisical.env` templates.
3. **Locket Secret Sidecar**: Using `ghcr.io/cianfhoghlaim/locket-shim:infisical-0.2.1`, mounting `/templates/secrets.env` and writing resolved secrets to tmpfs volume `lakehouse-secrets` at `/run/secrets/locket`.
4. **16-Service Lakehouse Data Plane**: Garage S3 (ports 3900–3904), Postgres (port 5433), Lakekeeper Apache Iceberg REST catalog (port 8181), ClickHouse (port 8123), and the 5 graph databases (Cognee, Graphiti, FalkorDB, Memgraph, Memgraph-Lab) MUST pass healthchecks.

#### Scenario: Developer verifies local infrastructure readiness

- **WHEN** `mise run core:lakehouse:health` or `python scripts/lakehouse/verify_bridge.py` runs
- **THEN** TCP+auth to `lakehouse-postgres:5433` succeeds
- **AND** the `ducklake_cianfhoghlaim` namespace exists
- **AND** the Locket sidecar is healthy and injecting secrets.

### Requirement: Priority 5 Core Subjects End-to-End Execution

The system MUST provide end-to-end ingestion, BAML extraction, LanceDB vector embedding, and Dagster orchestration for the 5 priority subjects sequenced by document processing feasibility:

1. **Computing**: Ingests NCCE teacher guides, learning graphs, and pedagogical patterns (PRIMM, Semantic Waves) via `baml_src/british_isles/uk_ncce/learning_graph.baml` and `cocoindex_flows/british_isles/england/ncce_computing_embedding.py`.
2. **Chemistry**: Models the 2025/2027 NCCA 60/40 specification via `baml_src/british_isles/ireland/education/marking/chemistry_investigation_2027.baml` (`ChemistryInvestigationReport`), supporting the 40% practical coursework investigation.
3. **Mathematics**: Extracts equation steps and step-mark rubric deductions via `baml_src/british_isles/ireland/education/marking/mathematics_marking.baml`.
4. **Irish (Gaeilge)**: Processes bilingual T1 and T2 syllabi and aural transcripts with Tearma.ie terminology validation.
5. **Ukrainian**: Provides trilingual (`uk`, `en`, `ga`) learning and examination support connecting Irish SEC Subject 570 (`LC570ALP000EV.pdf`) and the UK AQA GCSE Ukrainian qualification.

#### Scenario: Chemistry student submits a practical coursework investigation draft

- **WHEN** a student submits a laboratory investigation write-up for the 2027 Chemistry specification
- **THEN** the system extracts the hypothesis, variables, risk assessment, and kinetics data into a `ChemistryInvestigationReport`
- **AND** scores the submission against the SEC 40% coursework rubric criteria (200 marks).

#### Scenario: Computing teacher queries NCCE pedagogical patterns

- **WHEN** a teacher requests a lesson plan structure for Year 8 Python variables
- **THEN** the system retrieves the NCCE learning graph and PRIMM pedagogical sequence from `cianfhoghlaim.ncce.computing_pedagogy`
- **AND** generates an interactive lesson plan conforming to the pedagogical pattern.

### Requirement: External Download Corpus Manifest Bridge

The system MUST provide a manifest bridge `scripts/bridge_external_downloads.py` that indexes the 4,670+ external PDFs from `/Users/cianmacandeisigh/dev/united_kingdom_of_great_britain_and_northern_ireland/cianfhoghlaim/downloads/british_isles/` into `stedding/ingest_queue/unified_manifest.parquet` without duplicating storage.

#### Scenario: Pipeline indexes the external examinations.ie and ncca.ie corpora

- **WHEN** `python scripts/bridge_external_downloads.py` runs
- **THEN** all 4,670+ PDF paths, SHA-256 hashes, and metadata records are indexed into `stedding/ingest_queue/unified_manifest.parquet`
- **AND** DLT sources can stream directly from the indexed corpus.
