## ADDED Requirements

### Requirement: Bi-Temporal DLT and Codeolas Pipeline for Stock, Software Update Docs, and Captive UX Changes
The open `cianfhoghlaim` backend SHALL provide `packages/codeolas/catalog/dating_and_attention_economy.yaml` and an offline-first DLT source (`dlt_sources/platform_ux_temporal_graph.py`, registered as `platform_ux_temporal_graph`) materializing bi-temporal stock regimes, software-update docs, captive UX changes, countermeasures, nodes, and edges with `write_disposition="merge"`.

#### Scenario: Offline DLT materialisation of bi-temporal nodes and edges
- **WHEN** `platform_ux_temporal_graph_source(use_local_scrapes=True)` is executed into a DuckDB or DuckLake pipeline
- **THEN** `stock_and_arpu_regimes`, `software_update_docs`, `captive_ux_changes`, `regulatory_and_defensive_countermeasures`, `temporal_graph_nodes`, and `temporal_graph_edges` SHALL populate deterministic rows across Tinder (`MTCH`), Grindr (`GRND`), Snapchat (`SNAP`), Hinge, OkCupid, and Bumble (`BMBL`) with `valid_from`, `valid_until`, `recorded_at`, and `ingested_at` timestamps without external network calls
- **AND** every resource SHALL declare `write_disposition="merge"` with explicit primary keys

### Requirement: Point-in-Time Bi-Temporal Graph Queries and Graphiti Episode Synchronization
The repository SHALL provide `agents/meaisinfhoghlaim/memory/platform_ux_temporal_graph_sync.py` to persist bi-temporal triples in DuckDB, evaluate point-in-time `as_of` graph slices, compute stock-to-UX lead-lag days and doc-euphemism divergence scores, and sync `EpisodeType.json` episodes to `GraphitiMemoryStore` with offline fallback.

#### Scenario: Point-in-time graph comparison between pre-gamification utility and hyper-paywalled regimes
- **WHEN** `query_temporal_graph_as_of()` is invoked at `2013-06-01` versus `2025-06-01` for `grindr`, `tinder`, or `snapchat`
- **THEN** the historical slice SHALL reflect bounded local proximity or pre-paywall mechanics active during `[valid_from, valid_until)`
- **AND** the later slice SHALL surface active stock/ARPU regimes, superseding software-update docs, captive UX paywall edges, and UK, Republic of Ireland, and EU countermeasures

### Requirement: Typed Pydantic Schemas and CocoIndex Hybrid Search for Temporal UX Audits
The repository SHALL expose pure Pydantic v2 models (`PlatformTemporalGraphNode`, `PlatformTemporalGraphEdge`, `CaptiveUxVsStockTemporalFinding`) and `@structured_extractor` callables in `schemas_src/` alongside an R1–R4 + R6 conformant CocoIndex 1.4 App (`cocoindex_flows/local/platform_ux_temporal_indexing.py`) mapped in `cocoindex_flows/_shared/dlt_coverage.py`.

#### Scenario: Schema lint and CocoIndex R1-R6 conformance
- **WHEN** `uv run python -m schemas_src.cli check` and `uv run python -m cocoindex_flows.local.cocoindex_v1_conformance` are executed
- **THEN** both validators SHALL exit 0 with zero legacy DSL imports and full R1–R4 + R6 compliance

### Requirement: Deterministic Stock-vs-Changelog-vs-Harm Analytics and Trauma-Informed De-Entrapment Workbench
The open backend SHALL provide zero-PII analytical engines in `meaisinfhoghlaim/nlp/dating_and_ephemeral_ux_audit.py`, a reference handbook (`docs/PLATFORM-UX-STOCK-AND-CHANGELOG-TEMPORAL-GRAPH.md`), and a Marimo workbench (`notebooks/47_platform_ux_stock_temporal_graph.py`) comparing stock pressure, update-doc euphemisms, captive UX harms, `ICD-11 6B41` c-PTSD `DSO` impacts, and statutory defences.

#### Scenario: Detecting stock-motivated UX degradation and update-doc euphemism divergence
- **WHEN** `analyze_temporal_stock_doc_ux_alignment()` evaluates Tinder (`MTCH`), Grindr (`GRND`), Snapchat (`SNAP`), and Instagram (`META`) across the temporal graph
- **THEN** it SHALL compute stock/ARPU pressure lead-lag links, quantify divergence between euphemistic software-update documentation and user capability loss, map `ICD-11 6B41` `DSO` and safeguarding impacts, and return zero-PII statutory and defensive-UX de-entrapment actions

### Requirement: Zero-Egress GDPR Data-Portability Takeout Self-Audit Comparator
The repository SHALL provide a local, zero-egress, PII-redacting DLT source (`dlt_sources/gdpr_app_takeout_self_audit.py`, registered as `gdpr_app_takeout_self_audit`) auditing Tinder, Grindr, and Snapchat GDPR Art. 15/20 JSON exports against active corporate stock/ARPU regimes.

#### Scenario: Offline zero-PII GDPR takeout self-audit
- **WHEN** `audit_local_gdpr_takeout_directory()` parses either synthetic reference fixtures or a local GDPR takeout folder
- **THEN** it SHALL drop all personal identifiers and message bodies, join behavioral throttling and dilution ratios to the active corporate stock regime, and set `pii_redacted_local_only` to `True`
