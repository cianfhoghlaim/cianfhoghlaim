// BAML Schema: NI (Primary) & ROI (Secondary/Cross-Border) Civil Litigation Vault Labeling
// STRICT ZERO-EGRESS: References `UnslothVaultOnly` declared once in
// `baml_src/clients/ciandlithe_vault.baml`. Do NOT re-declare `client<llm> UnslothVaultOnly`
// here or route any Zone-B function to a cloud client.

enum JurisdictionScope {
  NI_PRIMARY          @description("Northern Ireland High Court KBD / County Court / OITFET")
  ROI_SECONDARY       @description("Republic of Ireland High/Circuit Court / PIAB / WRC")
  CROSS_BORDER_NI_ROI @description("Cross-border tort, employment, enforcement, or dual-domicile facts")
  UK_ENG_ANCILLARY    @description("Ancillary England & Wales statutory/regulatory records")
}

enum TrackIsolation {
  CIVIL_PRIMARY  @description("Disclosable or pleading-relevant in NI/ROI civil damages action")
  CRIMINAL_HOLD  @description("Quarantined for PSNI/PPS NI or Garda referral; EXCLUDED from routine civil bundle")
  SHARED_FACT    @description("Underlying primary exhibit usable in civil track and sealed criminal pack under separate redaction")
}

enum PrivilegeClass {
  NONE
  LEGAL_ADVICE_PRIVILEGE  @description("Confidential solicitor/counsel legal advice — Order 24 Part II")
  LITIGATION_PRIVILEGE    @description("Dominant purpose litigation preparation / expert instruction — Order 24 Part II")
  WITHOUT_PREJUDICE       @description("Genuine settlement negotiation correspondence")
  PUBLIC_INTEREST_SAFETY  @description("Safety-sensitive third-party/associate material flagged for solicitor protective-order review")
}

enum PoIRedactionTier {
  TIER_0_SEALED_MASTER       @description("Unredacted original hash-verified exhibit for court/PSNI sealed master only")
  TIER_1_CIVIL_DISCLOSURE    @description("Order 24 Part I civil disclosure — non-party PII & safety-hold identifiers redacted")
  TIER_2_COUNSEL_BRIEF       @description("Pseudonymized criminal-associate tokens & redacted personal contact coordinates")
  TIER_3_CLOUD_SAFE_ABSTRACT @description("Zero names, dates, refs, or excerpts — structural/legal categories only")
}

enum ActorRole {
  CLAIMANT
  FORMER_CEO_DEFENDANT
  CORPORATE_EMPLOYER_ENTITY
  DANGEROUS_CRIMINAL_ASSOCIATE
  TREATING_CLINICIAN_EXPERT
  INSTITUTIONAL_OFFICER
  WITNESS_THIRD_PARTY
  LEGAL_REPRESENTATIVE
  LAW_ENFORCEMENT_REGULATOR
}

class DisabilityHarmCausalLink {
  condition_domain string @description("e.g., T1D glycemic autonomy, TBI/neurological, C-PTSD/psychiatric exacerbation")
  pre_conduct_baseline_summary string
  alleged_ceo_conduct_or_omission string
  post_conduct_exacerbation_delta string
  thin_skull_foreseeability_note string @description("Eggshell-skull / talem qualem causal mechanism")
  supporting_span_anchors string[] @description("artifact_id#p=<page>&bbox=<...> or #t=<start_ms>-<end_ms>")
  clinical_corroboration_level "CLINICAL_RECORD" | "CONTEMPORANEOUS_REPORT" | "SELF_REPORT_ONLY"
}

class ContradictionFlag {
  contradiction_type "DATE_MISMATCH" | "PRIOR_INCONSISTENT_STATEMENT" | "METADATA_VS_ASSERTED_DATE" | "POLICY_VS_CONDUCT"
  statement_a_anchor string
  statement_b_anchor string
  analytic_explanation string
  impeachment_value "HIGH" | "MEDIUM" | "LOW"
}

class ClaimElementMapping {
  jurisdiction JurisdictionScope
  cause_of_action "NI_DDA_1995" | "NI_HARASSMENT_ORDER_1997" | "NEGLIGENCE_PERSONAL_INJURY" | "WILKINSON_V_DOWNTON_TORT" | "BREACH_OF_CONTRACT_IMPLIED_TRUST" | "ROI_EQUAL_STATUS_EMPLOYMENT_EQUALITY" | "ROI_CIVIL_LIABILITY_PI"
  legal_element "DUTY_OR_STATUTORY_SCOPE" | "BREACH_OR_COURSE_OF_CONDUCT" | "CAUSATION_THIN_SKULL" | "REMOTENESS_KNOWLEDGE" | "QUANTIFIABLE_LOSS_DAMAGE"
  strength_score float
  rationale string
  span_anchors string[]
}

// Aligns with Master Plan §4.3 (`VaultExhibitLitigationLabel`)
class VaultExhibitLabelResult {
  artifact_id string
  jurisdiction_scope JurisdictionScope
  track_isolation TrackIsolation
  privilege_class PrivilegeClass
  poi_redaction_tier PoIRedactionTier
  safety_hold bool
  asserted_event_date_iso string?
  actors ActorRole[]
  claim_elements ClaimElementMapping[]
  disability_causal_links DisabilityHarmCausalLink[]
  contradictions ContradictionFlag[]
  green_book_or_jc_bracket_hint string?
  osint_ceiling_enforced bool
  analyst_review_required bool
}

function LabelVaultExhibitZeroEgress(
  artifact_id: string,
  modality: string,
  metadata_json: string,
  extracted_spans_text: string
) -> VaultExhibitLabelResult {
  client UnslothVaultOnly
  prompt #"
    {{ _.role("user") }}
    Analyze this air-gapped vault exhibit for Northern Ireland (primary) and Republic of Ireland
    (secondary/cross-border) civil litigation preparation and track isolation.
    Cite exact span anchors, never fabricate dates or quotes, flag criminal-associate safety risks
    under CRIMINAL_HOLD, enforce NI DDA 1995 (not GB Equality Act 2010) for NI_PRIMARY claims,
    and set analyst_review_required = true.

    {{ ctx.output_format }}

    Artifact ID: {{ artifact_id }} ({{ modality }})
    Metadata: {{ metadata_json }}
    Extracted Spans:
    {{ extracted_spans_text }}
  "#
}
