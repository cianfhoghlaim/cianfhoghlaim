// Zero-Egress NI Primary Care, EHR Probity Fork & HSC MCHP Lexical Firewall (`BLIP-NI-2026-014`).
// Pinned strictly to local loopback `UnslothVaultOnly` (http://127.0.0.1:8888/v1).
// NEVER send PRIVATE_VAULT clinical or SAR records to external cloud LLM APIs.

enum NiPrimaryCareActorRole {
  GP_PARTNER
  SESSIONAL_LOCUM_GP
  GP_REGISTRAR_TRAINEE
  PRACTICE_MANAGER
  RECEPTION_ADMIN
  SEHSCT_OOH_CLINICIAN
  PHARMACIST_REG225
  BSO_REGISTRATION_OFFICER
  NIHE_HOMELESSNESS_OFFICER
  DFC_NI_DECISION_MAKER
  PATIENT_CLAIMANT
}

enum RegistrationAssertion {
  REGISTERED_CONFIRMED
  CONDITIONAL_PAPER_DEMANDED
  REFUSED_UNREGISTERED
  ROUTINE_APPOINTMENT_OFFERED
  TRANSFER_PENDING_BSO
  NOT_STATED
}

enum EhrActionType {
  VIEW_ATTACHMENT
  WRITE_NOTE
  CODE_ENTRY
  VIEW_RECORD
  MODIFY_PRIOR_ENTRY
}

enum NiRedressTargetForum {
  FORUM_PRACTICE_MCHP_STAGE1_2
  FORUM_SPPG_HONEST_BROKER
  FORUM_SPPG_CONTRACT_PARA107
  FORUM_SPPG_PERFORMERS_RO
  FORUM_NIMDTA_REGISTRAR_RO
  FORUM_NIPSO_S15_S16
  FORUM_ICO_DPA2018_S165
  FORUM_ECNI_S28_DDA_S25_COUNTY_COURT
  FORUM_DFC_NI_UC_PIP
  FORUM_NIHE_PART_II_DDA
}

class NiClinicalCommunicationArtifact {
  artifact_id string
  source_modality string @description("SMS_SCREENSHOT | EMAIL_PDF | LETTER_SCAN | PORTAL_MSG")
  sender_name string?
  sender_role NiPrimaryCareActorRole
  iso_timestamp string @description("ISO-8601 UTC or Europe/Belfast timestamp")
  registration_assertion RegistrationAssertion
  offers_in_person_appointment bool
  appointment_offered_iso string?
  demands_in_person_paper_docs bool
  references_uploaded_roi_report bool
  psni_incident_ref string?
  verbatim_quote string
}

class NiClinicalTimelineEvent {
  event_id string
  iso_timestamp string
  event_category string @description("REG225_SUPPLY | BSO_TRANSFER | GMS_DOUBLE_BIND | ACUTE_SEIZURE_REFUSAL | SAR_DEFAULT | NIHE_TRANSFER_DEMAND")
  witnessed_acute_seizure bool
  clinician_verbal_read_claim bool
  clinical_barriers_present string[] @description("COGNITIVE_REFLEX_EPILEPSY, CPTSD, CERVICAL_SKULL_INJURY, TMJ_NERVE, UNILATERAL_HEARING_LOSS_VOLUME")
  linked_artifact_ids string[]
}

class EhrAuditLogEntry {
  log_row_id string
  ehr_platform string @description("EMIS_WEB | VISION")
  user_id string
  user_display_name string?
  clinician_role NiPrimaryCareActorRole
  action_type EhrActionType
  target_attachment_name string?
  snomed_code string?
  snomed_term string?
  event_iso_timestamp string
  timestamp_delta_seconds int @description("Delta relative to consultation time: negative if prior, positive if post-consultation")
}

class ProbityForkEvaluation {
  consultation_iso_timestamp string
  clinician_role NiPrimaryCareActorRole
  verbal_claim_read_roi_report bool
  prior_view_attachment_found bool
  matched_audit_log_ids string[]
  active_branch string @description("BRANCH_A_PROBITY_DISHONESTY | BRANCH_B_ACTUAL_DISABILITY_KNOWLEDGE")
  engaged_gmc_gmp_2024_paras int[]
  performers_list_ro_target NiRedressTargetForum
  uk_gdpr_art16_remedy string @description("FACTUAL_RECTIFICATION_ADDENDUM | SUPPLEMENTARY_NOTICE_OF_DISPUTE")
  evidentiary_rationale string
}

class NiStatutoryBreachClaim {
  claim_id string
  ni_instrument_citation string @assert(no_gb_equality_act, {{ not ("Equality Act 2010" in this) }})
  exact_provision string
  target_forum NiRedressTargetForum
  factual_predicates string[]
  elements_of_proof_satisfied bool
  dda_burden_mechanism string? @description("DDA 1995 s. 21D(2)(b) justification onus | s. 56 questionnaire inference | s. 58(1)-(3) partnership agency liability")
  respondent_defences_defeated string[]
  limitation_deadline_iso string?
  vento_band_2026_classification string? @description("LOWER_1300_12600 | MIDDLE_12600_37700 | UPPER_37700_62900 | EXCEPTIONAL_GT_62900")
}

class MchpComplianceCheck {
  intended_forum NiRedressTargetForum
  contains_litigation_freeze_tokens bool
  detected_forbidden_tokens string[]
  mentions_financial_damages_or_civil_bill bool
  preserves_gms_clinical_evidentiary_demands bool
  safe_to_dispatch bool @assert(mchp_freeze_guard, {{
    this == false or (
      _.contains_litigation_freeze_tokens == false and
      _.mentions_financial_damages_or_civil_bill == false
    )
  }})
  remediation_rewrite_instructions string?
}

function ExtractNiClinicalCommunicationArtifact(img: image) -> NiClinicalCommunicationArtifact {
  client UnslothVaultOnly
  prompt #"
    Extract structured evidentiary metadata from this Northern Ireland clinical or administrative screenshot/document.
    Preserve verbatim quotes accurately. Do not infer timestamps not visible in the image.
    {{ ctx.output_format }}
    {{ img }}
  "#
}

function ExtractEhrAuditTable(page_img: image, consultation_iso: string) -> EhrAuditLogEntry[] {
  client UnslothVaultOnly
  prompt #"
    Extract every system-generated EMIS Web or Vision EHR access audit trail row from this SAR image.
    Reference consultation start timestamp: {{ consultation_iso }}.
    Compute timestamp_delta_seconds = (row_epoch - consultation_epoch).
    {{ ctx.output_format }}
    {{ page_img }}
  "#
}

function AuditOutboundMchpDraft(draft_text: string, forum: NiRedressTargetForum) -> MchpComplianceCheck {
  client UnslothVaultOnly
  prompt #"
    Inspect this outbound correspondence draft intended for {{ forum }} under the 1 January 2026 Northern Ireland HSC Model Complaints Handling Procedure (MCHP).
    Flag ANY explicit or implied threat of civil court action, County Court proceedings, Civil Bill, Writ, Pre-Action Protocol, DDA Section 25 lawsuit, DPA Section 167 court order, or damages claim.
    Statutory requests for UK GDPR Art. 15 records, GMS Schedule 5 contractual compliance, and SPPG/NIPSO administrative review are PERMITTED provided no court action is threatened.
    {{ ctx.output_format }}
    Draft:
    ---
    {{ draft_text }}
    ---
  "#
}
