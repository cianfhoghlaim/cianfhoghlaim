## ADDED Requirements

### Requirement: Códeolas Multi-Modal Legislative Video, Treaty, and Public-Opinion Source Catalog
Códeolas SHALL track official British Isles legislative video/YouTube channels, verbatim Hansard/Official Report feeds, primary treaties, electoral commissions, and scientific public-opinion archives (`BES`, `INES`, `NILT`, `BSA`, `Eurobarometer`, `BPC`).

#### Scenario: Legislative video, debate, treaty, and opinion catalog passes schema validation
- **WHEN** `codeolas validate` inspects `packages/codeolas/catalog/british_isles_events_legislatures_and_opinion.yaml`
- **THEN** all `youtube_channel`, `docs_site`, `blog_feed`, and `wikipedia_page` entries validate cleanly with zero duplicate IDs

### Requirement: Pre-1993 EEC Council Weighted Votes and 1993–2027 Multi-Perspective Critical-Event DLT Pipeline
The platform SHALL materialize an offline-first 5-table DLT source quantifying UK and Ireland's 1973–2020 EEC/EU Council voting weights and indexing 1972–2027 constitutional, `PSN` VPN, public-order riot, and Galway/all-island CNI disruption events across 4 attributed perspectives with zero partisan rankings.

#### Scenario: EEC and EU Council voting weights quantify joint UK-Ireland QMV and blocking-minority shares
- **WHEN** `eu_council_uk_ireland_voting_weights_resource()` runs offline with `USE_LOCAL_SCRAPES=true`
- **THEN** it yields treaty snapshots from `1973_eec_9` (`13/58 = 22.41%` combined weight) through `2014_lisbon_double_majority_eu28` and `2020_post_brexit_eu27`

#### Scenario: Every critical event links multi-perspective statements and methodologically disclosed public opinion
- **WHEN** `critical_events_1972_2027_and_elections_source()` materializes into DuckDB
- **THEN** every critical event carries primary-source attributions, executive-vs-party separation, and sample-size/MoE metadata on survey records

### Requirement: Six-Channel Party Evidence and Four-Horizon All-Perspective Election Readiness
The political data layer SHALL support 6 public evidence channels (`website`, `instagram`, `deep_research`, `legislative_debate`, `executive_statement`, `public_opinion_survey`), Shannon perspective-balance diagnostics, and read-only DuckDB/ADK readiness queries across Liverpool, Northern Ireland, England/UK, and Republic of Ireland upcoming elections.

#### Scenario: Six-channel ingestion preserves backwards compatibility and rejects non-public rows
- **WHEN** `unified_party_evidence_source` ingests `legislative_debate`, `executive_statement`, and `public_opinion_survey` items alongside legacy 3-channel inputs
- **THEN** `PUBLIC` records merge deterministically while non-`PUBLIC` rows are excluded

#### Scenario: Four upcoming election horizons expose all contesting party perspectives neutrally
- **WHEN** `upcoming_elections_all_perspectives_resource()` and read-only ADK tools query Liverpool, NI, England/UK, and ROI horizons
- **THEN** all contesting parties, electoral math rules (`FPTP` vs `PR-STV` Droop), and Shannon perspective-balance metrics return with zero partisan rankings
