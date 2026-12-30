## ADDED Requirements

### Requirement: Seven-Platform Official Policy Offline-First DLT and Codeolas Pipeline
The open `cianfhoghlaim` backend SHALL provide a Códeolas catalog (`packages/codeolas/catalog/platform_policies.yaml`) and an offline-first DLT source (`dlt_sources/platform_policies.py`, registered as `platform_official_policies`) covering official public policy, privacy, E2EE security, reporting, and law-enforcement guideline documents across Discord, Meta (Facebook), Instagram, Telegram, Signal, WhatsApp, and Apple iMessage using idempotent `merge` write disposition.

#### Scenario: Offline DLT materialisation across all seven platforms
- **WHEN** a user runs `platform_official_policies_source(use_local_scrapes=True)` into a DuckDB or DuckLake pipeline
- **THEN** `platform_policy_documents` and `platform_disclosure_matrix` SHALL populate deterministic rows for `discord`, `meta_facebook`, `instagram`, `telegram`, `signal`, `whatsapp`, and `apple_imessage` without issuing external network requests
- **AND** every resource SHALL declare `write_disposition="merge"` with explicit primary keys

### Requirement: Typed Pydantic Schemas and CocoIndex Hybrid Search for Platform Policies
The repository SHALL expose pure Pydantic v2 models and `@structured_extractor` callables in `schemas_src/` alongside an R1–R4 + R6 conformant CocoIndex 1.4 App (`cocoindex_flows/local/platform_policy_indexing.py`) indexing platform policy chunks into LanceDB with vector and BM25 full-text indexes.

#### Scenario: Schema lint and CocoIndex R1-R6 conformance
- **WHEN** `uv run python -m schemas_src.cli lint` and `uv run python -m cocoindex_flows.local.cocoindex_v1_conformance` are executed
- **THEN** both validators SHALL exit 0 with zero `baml_py` or self-import violations and full R1–R4 + R6 compliance
- **AND** `cocoindex_flows/_shared/dlt_coverage.py` SHALL map `dlt_sources/platform_policies.py` to `cocoindex_flows.local.platform_policy_indexing`

### Requirement: Four Reproducible Paid-Researcher Radicalisation Case-Study Tangents
The open backend SHALL provide zero-PII, deterministic analytical case-study engines in `meaisinfhoghlaim/nlp/radicalisation_case_studies.py`, a reactive Marimo workbench (`notebooks/27_platform_policies_and_radicalisation_tangents.py`), and a canonical reference handbook (`docs/PLATFORM-POLICIES-AND-RADICALISATION-CASE-STUDIES.md`).

#### Scenario: Distinguishing covert shared-router interception from benign parental controls
- **WHEN** `analyze_coercive_parenting_router_and_funnel_case()` evaluates household device supervision versus covert DNS/MITM filtering on a shared multi-occupant router paired with coercive conversion practices
- **THEN** transparent OS-level parental controls (such as Apple Screen Time) SHALL be classified as lawful/benign supervision
- **AND** covert multi-occupant router filtering without consent and conversion-therapy coercion SHALL trigger computer-misuse/interception, coercive-control, and safeguarding-inversion indicators

#### Scenario: Two-server cryptocurrency exit-liquidity statistical detection
- **WHEN** `detect_two_server_exit_liquidity_manipulation()` analyses inner-circle dated buy/sell directives against outer-group retail buy prompts and OHLCV volume ticks
- **THEN** it SHALL compute deterministic pre-pump volume Z-scores, pre-signal accumulation ratios, exit-liquidity divergence indices, and keyword-sanitized propaganda risk scores
- **AND** it SHALL separate high-confidence front-running regimes from organic retail control series

#### Scenario: Northern Ireland vigilante false-accusation and block escalation
- **WHEN** `analyze_vigilante_false_accusation_block_case()` evaluates an anonymized target blocked after requesting particulars of a false accusation on a vigilante Facebook group
- **THEN** it SHALL emit zero personal data while detailing evidentiary-blindness mitigations, 90-day preservation hold urgency, EU DSA / UK OSA / Meta defamation notice paths, and Northern Ireland statutory frameworks

### Requirement: CIANCHOSAINT Seven-Platform Statutory Production Controller Parity
`sruth/cianchosaint/meaisinfhoghlaim/investigator_workbench/platform_production_and_spo.py` SHALL support statutory production dossier drafting across `meta`, `instagram`, `discord`, `telegram`, `signal`, `whatsapp`, and `imessage` (alongside `tiktok`) while preserving `auto_submitted: False`, `BUSL-1.1` licence compliance, and E2EE / cloud-backup evidentiary warnings.

#### Scenario: E2EE and iCloud Advanced Data Protection warnings on statutory dossiers
- **WHEN** `draft_lawful_platform_production_dossier()` is invoked for `signal`, `whatsapp`, or `imessage`
- **THEN** the returned dossier SHALL warn that wire-transit E2EE prevents provider-side message-content decryption, specify server-retained metadata boundaries and iCloud ADP vs non-ADP backup rules, and set `auto_submitted` to `False`
- **AND** `python3 sruth/cianchosaint/scripts/lint_license.py` SHALL exit 0
