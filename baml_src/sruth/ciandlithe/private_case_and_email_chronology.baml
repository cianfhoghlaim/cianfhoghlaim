// BAML Schema: Private Legal Case Email Chronology & Disability Accommodation Assessment (sruth/ciandlithe)
// Strictly ZERO-EGRESS: Routed to local Tier-3 Unsloth Gemma 4 (:8888) on PRIVATE_VAULT files.
// Never sends stedding/dlithe_vault/ text to external cloud LLM APIs.

class PrintedEmailTurnExtraction {
  sender string
  recipients string[]
  sent_at_iso string?
  subject string
  summary_one_line string
  case_references string[]
  procedural_or_statutory_flags string[]
  key_verbatim_quote string?
}

class ReconstructedCaseEmailThread {
  case_id string
  thread_title string
  turns PrintedEmailTurnExtraction[]
  actors_involved string[]
  third_party_misinformation_indicators string[]
  procedural_fairness_issues string[]
  confidence float
}

class DisabilityAccommodationAssessment {
  case_id string
  statutes_engaged string[] @description("Equal Status Acts 2000-2018, Disability Act 2005, Universities Act 1997, QA611, UNCRPD, UK Equality Act 2010")
  medical_or_disability_context_summary string
  accommodation_gaps_identified string[]
  recommended_evidentiary_exhibits string[]
  analyst_review_required bool
}

function ExtractCaseEmailChronology(
  case_id: string,
  printed_email_text: string
) -> ReconstructedCaseEmailThread {
  client UnslothVaultOnly
  prompt #"
    {{ _.role("user") }}
    Reconstruct the chronological email turns, actors, case reference IDs, and
    procedural fairness / statutory compliance flags from this local vault correspondence.
    Preserve exact dates and verbatim quotes; do not invent facts.

    {{ ctx.output_format }}

    Case ID: {{ case_id }}
    Document text:
    {{ printed_email_text }}
  "#
}

function AssessDisabilityAndProceduralFairness(
  case_id: string,
  email_chronology_summary: string,
  disability_context_summary: string,
  deep_research_titles: string[]
) -> DisabilityAccommodationAssessment {
  client UnslothVaultOnly
  prompt #"
    {{ _.role("user") }}
    Cross-reference the chronological institutional correspondence with the linked
    disability/medical context and statutory research titles. Identify applicable
    Irish/UK/EU statutory duties and procedural fairness gaps for human legal review.

    {{ ctx.output_format }}

    Case ID: {{ case_id }}
    Correspondence summary: {{ email_chronology_summary }}
    Disability context: {{ disability_context_summary }}
    Supporting research: {{ deep_research_titles }}
  "#
}

class SearchEntityCandidate {
  entity_kind "CONTACT_EMAIL" | "SENDER_DOMAIN" | "SUSPECT_OR_COUNTERPARTY" | "CRIMINAL_ASSOCIATE_HOLD" | "INSTITUTIONAL_BODY" | "REFERENCE_NUMBER" | "ADDRESS_OR_POSTCODE" | "CLAIMANT_ALIAS" | "VERNACULAR_PHRASE" | "INCAPACITY_DATE_WINDOW"
  value string
  track_isolation "CIVIL_PRIMARY" | "CRIMINAL_HOLD" | "SHARED_FACT"
  safety_hold bool
  rationale string
}

class CaseSearchIntelligence {
  case_id string
  entities SearchEntityCandidate[]
  gmail_queries string[]
  outlook_m365_kql_queries string[]
  osint_ceiling_enforced bool
  analyst_review_required bool
}

function ExtractCaseSearchIntelligence(
  case_id: string,
  evidence_text: string
) -> CaseSearchIntelligence {
  client UnslothVaultOnly
  prompt #"
    {{ _.role("user") }}
    Extract high-specificity search entities from this air-gapped legal case evidence
    to discover overlooked emails across Hotmail/Outlook, Gmail, iCloud, and M365.
    Tag any dangerous criminal associates or threat-to-life suspects as
    CRIMINAL_ASSOCIATE_HOLD with track_isolation = CRIMINAL_HOLD and safety_hold = true.
    Preserve exact reference IDs, postcodes, street addresses, bilingual name aliases,
    and medical-incapacity date windows. Never invent facts.

    {{ ctx.output_format }}

    Case ID: {{ case_id }}
    Evidence text:
    {{ evidence_text }}
  "#
}
