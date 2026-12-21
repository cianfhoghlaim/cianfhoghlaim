// Centralized, non-partisan British Isles political provenance & attribution schema.
//
// Auto-discovered by `notebooks/_shared/schema.py:list_baml_classes()`.
// Grounds the tri-jurisdictional `cianchosaint_politics.*` DuckDB/DuckLake tables
// (`stedding/lakehouse/british_isles_politics.duckdb`) and the unbiased multi-jurisdiction
// Google ADK analyst (`agents/adk/apps/political_analyst/`).
//
// Strict Neutrality Invariant:
//   - Every factual claim MUST carry explicit `PoliticalSourceProvenance[]` citations.
//   - Contains ZERO partisan ranking, rating, endorsement, or ideological-score fields.
//   - All outputs require human analyst review (`analyst_review_required: true`).
//
// Licence: BUSL-1.1-v2-cianchosaint (per sruth/cianchosaint/LICENSE.md)

enum PoliticalJurisdiction {
  IE
  NI
  ENG
  SC
  WL
  BI_SHARED
}

class PoliticalSourceProvenance {
  doc_id string @description("Stable document identifier (e.g. Drive doc ID or deterministic slug)")
  title string @description("Canonical document title")
  jurisdiction PoliticalJurisdiction
  year int? @description("Publication or research vintage year (YYYY)")
  origin_surface string @description("Source surface (e.g. leabharlann_pdf, gdrive_deep_research, official_register)")
  source_url_or_path string @description("Public URL or repository-relative corpus path")
  sha256 string? @description("SHA-256 content digest for chain-of-custody verification")
}

class PoliticalAdvisorRecord {
  advisor_id string
  name string
  role_title string
  jurisdiction PoliticalJurisdiction
  register_source string @description("Official SpAd / Oireachtas / NI Assembly / Holyrood register name")
  principal_or_department string?
  appointed_period string?
  sources PoliticalSourceProvenance[]
  analyst_review_required bool
}

class PoliticalFunderInterestRecord {
  record_id string
  entity_name string
  entity_type string @description("donor | psc_company | declared_interest | party_entity")
  jurisdiction PoliticalJurisdiction
  register_source string @description("Electoral Commission UK/IE, EONI, Companies House PSC, or Register of Interests")
  declared_amount_text string? @description("Exact verbatim amount/band from the official register")
  reporting_period string?
  sources PoliticalSourceProvenance[]
  analyst_review_required bool
}

class PoliticalEventRecord {
  event_id string
  title string
  event_type string @description("general_election | assembly_election | by_election | referendum | policy_milestone")
  jurisdiction PoliticalJurisdiction
  event_date_or_window string @description("ISO date or statutory window (e.g. 2027-05, 2027-2029)")
  constituency_or_scope string?
  linked_doc_ids string[]
  sources PoliticalSourceProvenance[]
  analyst_review_required bool
}

class NeutralAttributedClaim {
  statement string @description("Objective, non-evaluative factual statement attributed to cited sources")
  jurisdiction PoliticalJurisdiction
  entity_ids string[]
  sources PoliticalSourceProvenance[] @description("Mandatory non-empty list of cited sources")
  publication_year int? @description("Primary publication year of the supporting source")
  contested_claim bool @description("True when multiple cited sources disagree or interpret facts differently")
  confidence_note string? @description("Plain-language caveat on source scope, vintage, or data gaps")
  analyst_review_required bool @description("Always true — human review required before external use")
}

function ExtractNeutralAttributedClaims(input: string) -> NeutralAttributedClaim[] {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Extract strictly neutral, non-evaluative factual claims from the provided public-sector
    British Isles political research text.

    Mandatory rules:
    - Attribute EVERY claim to at least one entry in `sources` with `doc_id`, `title`,
      `jurisdiction` (IE | NI | ENG | SC | WL | BI_SHARED), `year`, `origin_surface`,
      and `source_url_or_path`.
    - Do NOT assign partisan scores, quality rankings, endorsements, or voting recommendations.
    - Set `contested_claim` to true whenever claims reflect disputed interpretations or allegations.
    - Always set `analyst_review_required` to true.

    {{ ctx.output_format }}

    Input text:
    {{ input }}
  "#
}
