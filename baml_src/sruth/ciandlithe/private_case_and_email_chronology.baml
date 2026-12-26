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
