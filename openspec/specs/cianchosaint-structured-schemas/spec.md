# cianchosaint-structured-schemas Capability

## Purpose

`cianchosaint-structured-schemas` captures the contract for the 12+ Pydantic v2 Structured Output
extraction functions that author the per-constituency vertical
extraction layer. The wholesale-copied 4-tier client chain at
`schemas_src/clients.py` (per `cianchosaint-bootstrap-v2`) is the
canonical transport; this spec captures the
**per-vertical extraction contract** + the per-jurisdiction enum +
the conservative-posture guard + the Pydantic v2 Structured Output runtime validation gate.

## Background

Cianchosaint has 7 per-constituency verticals (Irish law, UK 43
forces, PSNI + NI Justice, UK military, Defence Forces of Ireland,
intelligence oversight, shared political-party). Each vertical
needs a Pydantic v2 Structured Output extraction function that takes raw press-release /
statute / doctrine HTML/Markdown and returns a typed Pydantic /
Pydantic v2 Structured Output class.

The wholesale-copied `schemas_src/clients.py` already declares the
4-tier client chain. This spec authors the per-vertical classes +
the `Extract<X>` functions + the conservative-posture enforcement
+ the Pydantic v2 Structured Output runtime validation gate.

## Requirements

### Requirement: The 7 per-vertical Pydantic v2 Structured Output extraction schemas

The system SHALL provide 7 per-vertical Pydantic v2 Structured Output extraction schemas at
`schemas_src/cianchosaint/processing/` (or `schemas_src/cianchosaint/politics/`
for the political-party + Reform UK dossiers):

1. **Irish law** (`irish_legal_extraction.py`) — `ExtractCourtJudgment` +
   `ExtractStatuteReference` + `ExtractFOIARequest`
2. **UK 43 police forces via data.police.uk** (`met_police_extraction.py`) —
   `ExtractMETPressRelease` + `ExtractStopAndSearchRecord` +
   `ExtractCrimeStatistics`
3. **PSNI + NI Justice + NI Policing Board** (`psni_extraction.py`) —
   `ExtractPSNIPressRelease` + `ExtractNIJustice` + `ExtractPolicingBoardReport`
4. **UK military doctrine** (`uk_military_extraction.py`) —
   `ExtractMODPressRelease` + `ExtractRAFDoctrine` +
   `ExtractRoyalNavyDoctrine` + `ExtractBritishArmyDoctrine` +
   `ExtractJSPDoctrine` + `ExtractJDPDoctrine`
5. **Defence Forces of Ireland** (`ireland_defence_forces_extraction.py`) —
   `ExtractIDFPressRelease` + `ExtractIDFWhitePaper`
6. **Intelligence oversight** (`intelligence_oversight_extraction.py`) —
   `ExtractISCReport` + `ExtractIPCOReport` + `ExtractIPTDecision` +
   `ExtractInvestigatoryPowersBillEvidence`
7. **Shared political-party** (`political_party_extraction.py`) —
   `ExtractPartyPressRelease` (the SHARED schema for all 24 parties)
8. **Reform UK pilot dossier** (`reform_uk_dossier_extraction.py`) —
   `ExtractReformUkDossier` (refines the wholesale-copied pilot)

#### Scenario: Every Pydantic v2 Structured Output extraction function uses the 4-tier client chain

- **WHEN** the operator inspects any of the 8 NEW Pydantic v2 Structured Output files
- **THEN** every function SHALL declare `client Primary` (or a named
  variant of the 4-tier chain from `schemas_src/clients.py`)
- **AND** SHALL NOT declare a new client (the 4-tier chain is the
  canonical source of truth)

#### Scenario: Every Pydantic v2 Structured Output extraction function declares the conservative posture

- **WHEN** the operator inspects any of the 8 NEW Pydantic v2 Structured Output files
- **THEN** every class SHALL include the conservative-posture fields
  (`osint_ceiling_enforced: bool`, `licence_posture: string`,
  `analyst_review_required: bool`) with sensible defaults
- **AND** every function prompt SHALL explicitly forbid inventing new
  factual claims

### Requirement: The per-jurisdiction enum + per-vertical BranchType

The system SHALL define consistent jurisdiction enums (`UK`, `IRELAND`,
`NI`, `SCOTLAND`, `WALES`, `JERSEY`, `GUERNSEY`, `IOM`) and BranchType
enums (`MetropolitanPolice`, `PSNI`, `AnGarda`, `UKMoD`, `DefenceForcesOfIreland`)
across the 8 NEW Pydantic v2 Structured Output files, ensuring downstream CocoIndex flows can
filter by jurisdiction + branch type.

#### Scenario: Per-jurisdiction enum covers all 8 British Isles jurisdictions

- **WHEN** the operator inspects the per-vertical Pydantic v2 Structured Output classes
- **THEN** every class that records jurisdiction SHALL use the canonical
  8-value British Isles enum
- **AND** SHALL NOT introduce new jurisdiction enums for non-British
  Isles geographies

### Requirement: Conservative-posture guard on every extraction

The system SHALL enforce the conservative-posture contract
(per `LICENSE.md` + the `cianchosaint-bootstrap-v2` spec) on every
Pydantic v2 Structured Output extraction function:

- `osint_ceiling_enforced` SHALL be `true` by default
- `licence_posture` SHALL be `"BUSL-1.1 v2 (British-Isles-only)"`
- `analyst_review_required` SHALL be `true` by default
- Functions SHALL NOT invent new factual claims that are not in the
  input; lists SHALL be left empty rather than hallucinated

#### Scenario: The extraction never invents new factual claims

- **WHEN** a per-persona agent invokes a Pydantic v2 Structured Output extraction function with
  content that does NOT mention a specific entity
- **THEN** the returned class's `mentions_entities` (or equivalent list
  field) SHALL be empty
- **AND** the function SHALL NOT cite any source URL that is NOT on
  the OSINT allowlist at
  `dlt_sources/cianchosaint/common/osint_allowlist.yaml`

### Requirement: Pydantic v2 Structured Output runtime validation gate

The system SHALL provide a Pydantic v2 Structured Output runtime validation gate that:

1. Validates every Pydantic v2 Structured Output file under `schemas_src/` against the Pydantic v2 Structured Output
   schema (when `schemas_src.cli` is available)
2. Validates that every function's `client` references one of the
   4 named clients in `schemas_src/clients.py` (`Primary`,
   `Fallback`, `Emergency`, `LastResort`)
3. Validates that every class includes the conservative-posture
   fields

#### Scenario: The Pydantic v2 Structured Output runtime validates every extraction

- **WHEN** the operator runs `schemas_src.cli validate schemas_src/cianchosaint/`
- **THEN** the Pydantic v2 Structured Output runtime SHALL validate every class + function
  against the Pydantic v2 Structured Output schema
- **AND** SHALL exit with code 0 if all extractions are well-formed

#### Scenario: The conservative-posture gate fires on missing fields

- **WHEN** a developer adds a NEW Pydantic v2 Structured Output class without the
  conservative-posture fields
- **THEN** the Pydantic v2 Structured Output runtime (when wired to the `mise run
  schema:lint-extractions` task) SHALL raise a
  `ConservativePostureViolation`
- **AND** SHALL exit with code 1

### Requirement: Politician extraction schemas

The system SHALL provide a `Politician` Pydantic v2 Structured Output class plus 7 supporting classes + 4 extraction functions in `schemas_src/cianchosaint/politics/politician_extraction.py`.

#### Scenario: The Politician class schema

- **WHEN** the operator inspects `schemas_src/cianchosaint/politics/politician_extraction.py`
- **THEN** the file SHALL define a `Politician` class with the canonical fields: `canonical_name`, `honorific`, `party_id`, `party_name`, `jurisdiction`, `constituency`, `electoral_commission_id?`, `theyworkforyou_id?`, `parliament_member_id?`, `mla_id?`, `msp_id?`, `official_website?`, `party_profile_url`, `social_handles[]`, `hansard_url?`, `electoral_commission_url?`, `companies_house_url?`, `charity_commission_url?`, `public_metrics[]`, `extraction_source`, `source_urls[]`, `extracted_at`, `extraction_confidence`, `osint_ceiling_enforced: bool = true`, `analyst_review_required: bool = true`

#### Scenario: The 7 supporting classes

- **WHEN** the operator inspects the same Pydantic v2 Structured Output file
- **THEN** it SHALL also define `SocialHandle` (platform + handle + url + verified), `PublicFollowerMetrics` (platform + followers_count + following_count + posts_count + observed_at + source_url + cache_hit), `Advisor` (advisor_id + canonical_name + role + employing_politician_ids[] + start_date + end_date + cabinet_office_registered_at? + gov_uk_publication_url? + source_urls[]), `Funder` (funder_id + canonical_name + donor_type + donations[] + total_donations_gbp? + declared_interests[] + apparent_discrepancies[] + source_urls[]), `Donation` (date + amount_gbp + receiving_party_id + receiving_politician_id + electoral_commission_id + source_url), `HistoricalAssociation` (association_id + subject_canonical_name + type + description + start_date? + end_date? + source_urls[] + extraction_confidence), `WikipediaArchives` (wikipedia_archives_id + subject_canonical_name + wikidata_qid + wikipedia_title_en + wikipedia_title_ga? + wikipedia_title_cy? + wikipedia_title_gd? + wikidata_statements[] + wikipedia_categories[] + wikidata_last_updated + commons_category_url? + source_url)

#### Scenario: The 4 extraction functions use the Langfuse prompt resolver

- **WHEN** the operator inspects the Pydantic v2 Structured Output functions
- **THEN** each of `ExtractPoliticianFromPDF`, `ExtractPoliticianFromWebPage`, `ExtractAdjacentContextFromPDF`, `ExtractAdjacentContextFromWebPage` SHALL declare `resolver "langfuse"` + `resolver_args { prompt_name "<canonical>" }`

## Cross-references

- [`../../LICENSE.md`](../../LICENSE.md) — the load-bearing legal document
- [`../../AGENTS.md`](../../AGENTS.md) — the canonical agent routing
- [`./AGENTS.md`](./AGENTS.md) — the per-spec agent routing
- [`../cianchosaint-bootstrap-v2/spec.md`](../cianchosaint-bootstrap-v2/spec.md) —
  the wholesale-copy umbrella spec (source of the 4-tier client chain)
- [`../cianchosaint-pipeline/spec.md`](../cianchosaint-pipeline/spec.md) —
  the data pipeline umbrella
- [`../cianchosaint-source-catalogue/spec.md`](../cianchosaint-source-catalogue/spec.md) —
  the 17-domain British Isles source catalogue
- [`../cianchosaint-reform-uk-pilot-workflow/spec.md`](../cianchosaint-reform-uk-pilot-workflow/spec.md) —
  the Reform UK pilot (uses `ExtractReformUkDossier`)
