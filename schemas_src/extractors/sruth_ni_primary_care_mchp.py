"""Zero-Egress NI Primary Care, EHR Probity Fork & HSC MCHP Lexical Firewall (`BLIP-NI-2026-014`).

Canonical Pydantic v2 + HF Transformers schema module for NI primary-care & MCHP enforcement.
Pinned strictly to local loopback `UnslothVaultOnly` (`http://127.0.0.1:8888/v1`).
NEVER send PRIVATE_VAULT clinical or SAR records to external cloud LLM APIs.
"""
from __future__ import annotations

from typing import Any

from pydantic import Field, field_validator, model_validator

from cianfhoghlaim.structured_output import (
    ImageInput,
    StructuredEnum,
    StructuredModel,
    structured_extractor,
)


class NiPrimaryCareActorRole(StructuredEnum):
    GP_PARTNER = "GP_PARTNER"
    SESSIONAL_LOCUM_GP = "SESSIONAL_LOCUM_GP"
    GP_REGISTRAR_TRAINEE = "GP_REGISTRAR_TRAINEE"
    PRACTICE_MANAGER = "PRACTICE_MANAGER"
    RECEPTION_ADMIN = "RECEPTION_ADMIN"
    SEHSCT_OOH_CLINICIAN = "SEHSCT_OOH_CLINICIAN"
    PHARMACIST_REG225 = "PHARMACIST_REG225"
    BSO_REGISTRATION_OFFICER = "BSO_REGISTRATION_OFFICER"
    NIHE_HOMELESSNESS_OFFICER = "NIHE_HOMELESSNESS_OFFICER"
    DFC_NI_DECISION_MAKER = "DFC_NI_DECISION_MAKER"
    PATIENT_CLAIMANT = "PATIENT_CLAIMANT"


class RegistrationAssertion(StructuredEnum):
    REGISTERED_CONFIRMED = "REGISTERED_CONFIRMED"
    CONDITIONAL_PAPER_DEMANDED = "CONDITIONAL_PAPER_DEMANDED"
    REFUSED_UNREGISTERED = "REFUSED_UNREGISTERED"
    ROUTINE_APPOINTMENT_OFFERED = "ROUTINE_APPOINTMENT_OFFERED"
    TRANSFER_PENDING_BSO = "TRANSFER_PENDING_BSO"
    NOT_STATED = "NOT_STATED"


class EhrActionType(StructuredEnum):
    VIEW_ATTACHMENT = "VIEW_ATTACHMENT"
    WRITE_NOTE = "WRITE_NOTE"
    CODE_ENTRY = "CODE_ENTRY"
    VIEW_RECORD = "VIEW_RECORD"
    MODIFY_PRIOR_ENTRY = "MODIFY_PRIOR_ENTRY"


class NiRedressTargetForum(StructuredEnum):
    FORUM_PRACTICE_MCHP_STAGE1_2 = "FORUM_PRACTICE_MCHP_STAGE1_2"
    FORUM_SPPG_HONEST_BROKER = "FORUM_SPPG_HONEST_BROKER"
    FORUM_SPPG_CONTRACT_PARA107 = "FORUM_SPPG_CONTRACT_PARA107"
    FORUM_SPPG_PERFORMERS_RO = "FORUM_SPPG_PERFORMERS_RO"
    FORUM_NIMDTA_REGISTRAR_RO = "FORUM_NIMDTA_REGISTRAR_RO"
    FORUM_NIPSO_S15_S16 = "FORUM_NIPSO_S15_S16"
    FORUM_ICO_DPA2018_S165 = "FORUM_ICO_DPA2018_S165"
    FORUM_ECNI_S28_DDA_S25_COUNTY_COURT = "FORUM_ECNI_S28_DDA_S25_COUNTY_COURT"
    FORUM_DFC_NI_UC_PIP = "FORUM_DFC_NI_UC_PIP"
    FORUM_NIHE_PART_II_DDA = "FORUM_NIHE_PART_II_DDA"


class NiClinicalCommunicationArtifact(StructuredModel):
    artifact_id: str
    source_modality: str = Field(description="SMS_SCREENSHOT | EMAIL_PDF | LETTER_SCAN | PORTAL_MSG")
    sender_name: str | None = None
    sender_role: NiPrimaryCareActorRole
    iso_timestamp: str = Field(description="ISO-8601 UTC or Europe/Belfast timestamp")
    registration_assertion: RegistrationAssertion
    offers_in_person_appointment: bool
    appointment_offered_iso: str | None = None
    demands_in_person_paper_docs: bool
    references_uploaded_roi_report: bool
    psni_incident_ref: str | None = None
    verbatim_quote: str


class NiClinicalTimelineEvent(StructuredModel):
    event_id: str
    iso_timestamp: str
    event_category: str = Field(
        description="REG225_SUPPLY | BSO_TRANSFER | GMS_DOUBLE_BIND | ACUTE_SEIZURE_REFUSAL | SAR_DEFAULT | NIHE_TRANSFER_DEMAND"
    )
    witnessed_acute_seizure: bool
    clinician_verbal_read_claim: bool
    clinical_barriers_present: list[str] = Field(
        default_factory=list,
        description="COGNITIVE_REFLEX_EPILEPSY, CPTSD, CERVICAL_SKULL_INJURY, TMJ_NERVE, UNILATERAL_HEARING_LOSS_VOLUME",
    )
    linked_artifact_ids: list[str] = Field(default_factory=list)


class EhrAuditLogEntry(StructuredModel):
    log_row_id: str
    ehr_platform: str = Field(description="EMIS_WEB | VISION")
    user_id: str
    user_display_name: str | None = None
    clinician_role: NiPrimaryCareActorRole
    action_type: EhrActionType
    target_attachment_name: str | None = None
    snomed_code: str | None = None
    snomed_term: str | None = None
    event_iso_timestamp: str
    timestamp_delta_seconds: int = Field(
        description="Delta relative to consultation time: negative if prior, positive if post-consultation"
    )


class ProbityForkEvaluation(StructuredModel):
    consultation_iso_timestamp: str
    clinician_role: NiPrimaryCareActorRole
    verbal_claim_read_roi_report: bool
    prior_view_attachment_found: bool
    matched_audit_log_ids: list[str] = Field(default_factory=list)
    active_branch: str = Field(description="BRANCH_A_PROBITY_DISHONESTY | BRANCH_B_ACTUAL_DISABILITY_KNOWLEDGE")
    engaged_gmc_gmp_2024_paras: list[int] = Field(default_factory=list)
    performers_list_ro_target: NiRedressTargetForum
    uk_gdpr_art16_remedy: str = Field(
        description="FACTUAL_RECTIFICATION_ADDENDUM | SUPPLEMENTARY_NOTICE_OF_DISPUTE"
    )
    evidentiary_rationale: str


class NiStatutoryBreachClaim(StructuredModel):
    claim_id: str
    ni_instrument_citation: str
    exact_provision: str
    target_forum: NiRedressTargetForum
    factual_predicates: list[str] = Field(default_factory=list)
    elements_of_proof_satisfied: bool
    dda_burden_mechanism: str | None = Field(
        default=None,
        description="DDA 1995 s. 21D(2)(b) justification onus | s. 56 questionnaire inference | s. 58(1)-(3) partnership agency liability",
    )
    respondent_defences_defeated: list[str] = Field(default_factory=list)
    limitation_deadline_iso: str | None = None
    vento_band_2026_classification: str | None = Field(
        default=None,
        description="LOWER_1300_12600 | MIDDLE_12600_37700 | UPPER_37700_62900 | EXCEPTIONAL_GT_62900",
    )

    @field_validator("ni_instrument_citation")
    @classmethod
    def no_gb_equality_act(cls, value: str) -> str:
        if "Equality Act 2010" in value:
            raise ValueError("Northern Ireland statutory citation must NOT cite GB Equality Act 2010")
        return value


class MchpComplianceCheck(StructuredModel):
    intended_forum: NiRedressTargetForum
    contains_litigation_freeze_tokens: bool
    detected_forbidden_tokens: list[str] = Field(default_factory=list)
    mentions_financial_damages_or_civil_bill: bool
    preserves_gms_clinical_evidentiary_demands: bool
    safe_to_dispatch: bool
    remediation_rewrite_instructions: str | None = None

    @model_validator(mode="after")
    def mchp_freeze_guard(self) -> MchpComplianceCheck:
        if self.safe_to_dispatch and (
            self.contains_litigation_freeze_tokens or self.mentions_financial_damages_or_civil_bill
        ):
            raise ValueError(
                "mchp_freeze_guard violated: safe_to_dispatch cannot be True when litigation freeze tokens or damages/civil bill appear"
            )
        return self


@structured_extractor(
    name="ExtractNiClinicalCommunicationArtifact",
    output_type=NiClinicalCommunicationArtifact,
    client="UnslothVaultOnly",
    prompt_template=(
        "Extract structured evidentiary metadata from this Northern Ireland clinical or administrative screenshot/document.\n"
        "Preserve verbatim quotes accurately. Do not infer timestamps not visible in the image.\n"
        "{{ img }}"
    ),
)
def ExtractNiClinicalCommunicationArtifact(img: ImageInput | Any = None) -> NiClinicalCommunicationArtifact:
    """Zero-egress extractor for NI clinical communication artifacts (Tier-3 local only)."""


@structured_extractor(
    name="ExtractEhrAuditTable",
    output_type=list[EhrAuditLogEntry],
    client="UnslothVaultOnly",
    prompt_template=(
        "Extract every system-generated EMIS Web or Vision EHR access audit trail row from this SAR image.\n"
        "Reference consultation start timestamp: {{ consultation_iso }}.\n"
        "Compute timestamp_delta_seconds = (row_epoch - consultation_epoch).\n"
        "{{ page_img }}"
    ),
)
def ExtractEhrAuditTable(
    page_img: ImageInput | Any = None,
    consultation_iso: str = "",
) -> list[EhrAuditLogEntry]:
    """Zero-egress extractor for EMIS Web / Vision EHR audit trail rows (Tier-3 local only)."""


@structured_extractor(
    name="AuditOutboundMchpDraft",
    output_type=MchpComplianceCheck,
    client="UnslothVaultOnly",
    prompt_template=(
        "Inspect this outbound correspondence draft intended for {{ forum }} under the 1 January 2026 "
        "Northern Ireland HSC Model Complaints Handling Procedure (MCHP).\n"
        "Flag ANY explicit or implied threat of civil court action, County Court proceedings, Civil Bill, Writ, "
        "Pre-Action Protocol, DDA Section 25 lawsuit, DPA Section 167 court order, or damages claim.\n"
        "Statutory requests for UK GDPR Art. 15 records, GMS Schedule 5 contractual compliance, and SPPG/NIPSO "
        "administrative review are PERMITTED provided no court action is threatened.\n"
        "Draft:\n---\n{{ draft_text }}\n---"
    ),
)
def AuditOutboundMchpDraft(
    draft_text: str = "",
    forum: NiRedressTargetForum = NiRedressTargetForum.FORUM_PRACTICE_MCHP_STAGE1_2,
) -> MchpComplianceCheck:
    """Zero-egress MCHP outbound correspondence compliance guard (Tier-3 local only)."""


__all__ = [
    "AuditOutboundMchpDraft",
    "EhrActionType",
    "EhrAuditLogEntry",
    "ExtractEhrAuditTable",
    "ExtractNiClinicalCommunicationArtifact",
    "MchpComplianceCheck",
    "NiClinicalCommunicationArtifact",
    "NiClinicalTimelineEvent",
    "NiPrimaryCareActorRole",
    "NiRedressTargetForum",
    "NiStatutoryBreachClaim",
    "ProbityForkEvaluation",
    "RegistrationAssertion",
]
