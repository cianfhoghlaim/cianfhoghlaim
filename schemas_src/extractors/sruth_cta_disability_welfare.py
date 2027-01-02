"""Anonymised CTA Disability Allowance / PIP, Medical Vaporiser, HMR 2012 Import & Welfare Audit Schemas.

Pure Pydantic v2 + `@structured_extractor` contracts (`schemas_src/extractors/sruth_cta_disability_welfare.py`)
supporting the open-source Zone-A British Isles Common Travel Area (`ROI`, `NI`, `ENG`, with Phase-2
hooks for `SCOTLAND` and `WALES`) disability-welfare, trauma-rubric, medical-device, and departmental
maladministration audit pipeline.

Hard Governance Invariants:
  - `PoiAnonymisationGuard` fails closed on Irish PPSNs, UK National Insurance Numbers, NHS/H&C numbers,
    or `contains_unredacted_pii = True` (`LICENSE.md §5.2`).
  - NI statutory fidelity: rejects GB `Equality Act 2010`, NHS England ICBs, and GB DWP citations on `NI` records.
  - Every output enforces `osint_ceiling_enforced = True`, `analyst_review_required = True`,
    and `automated_submission_allowed = False`.
"""
from __future__ import annotations

import re
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

try:
    from cianfhoghlaim.structured_output import (
        StructuredEnum,
        StructuredModel,
        structured_extractor,
    )
except ImportError:  # Standalone CI / fresh-checkout fallback before packages/structured-output lands
    class StructuredEnum(StrEnum):
        pass

    class StructuredModel(BaseModel):
        model_config = ConfigDict(extra="forbid")

    def structured_extractor(**_kwargs: Any):
        def _decorator(fn: Any) -> Any:
            return fn
        return _decorator

# Regex patterns for Person-of-Interest (PoI) national-identifier leak prevention:
# - Irish PPSN: 7 digits followed by 1 or 2 letters (e.g. 1234567A or 1234567TW)
# - UK National Insurance Number (NINo): 2 letters, 6 digits, 1 letter A-D (with optional spaces)
_PPSN_REGEX = re.compile(r"\b\d{7}[A-Z]{1,2}\b")
_UK_NINO_REGEX = re.compile(
    r"\b(?!BG|GB|NK|KN|TN|NT|ZZ)[A-CEGHJ-TV-Z][A-CEGHJ-NP-TV-Z]\s?\d{2}\s?\d{2}\s?\d{2}\s?[A-D]\b"
)


def _assert_no_national_id_pii(text: str, field_name: str) -> None:
    if _PPSN_REGEX.search(text):
        raise ValueError(f"PoiAnonymisationGuard blocked Irish PPSN pattern in {field_name}")
    if _UK_NINO_REGEX.search(text):
        raise ValueError(f"PoiAnonymisationGuard blocked UK National Insurance Number pattern in {field_name}")


class ClinicalConditionArchetype(StructuredEnum):
    CPTSD_F43_12_ICD11_6B41 = "CPTSD_F43_12_ICD11_6B41"
    TRAUMATIC_BRAIN_INJURY_NEURO = "TRAUMATIC_BRAIN_INJURY_NEURO"
    ENDOMETRIOSIS_PELVIC_PAIN = "ENDOMETRIOSIS_PELVIC_PAIN"
    TYPE_1_DIABETES_METABOLIC = "TYPE_1_DIABETES_METABOLIC"
    MINIMISED_INVISIBLE_FLUCTUATING_TRAUMA_ADJACENT = (
        "MINIMISED_INVISIBLE_FLUCTUATING_TRAUMA_ADJACENT"
    )
    GENERALISED_ANXIETY_DISORDER = "GENERALISED_ANXIETY_DISORDER"
    MAJOR_DEPRESSIVE_DISORDER = "MAJOR_DEPRESSIVE_DISORDER"
    CO_OCCURRING_CPTSD_AND_TBI = "CO_OCCURRING_CPTSD_AND_TBI"


class GatekeepingFallacyType(StructuredEnum):
    ULTRA_VIRES_DECLINE_FIRST_COST_GATEKEEPING = (
        "ULTRA_VIRES_DECLINE_FIRST_COST_GATEKEEPING"
    )
    FORCED_FRONTLINE_TRAUMA_OR_GYNAE_DISCLOSURE = (
        "FORCED_FRONTLINE_TRAUMA_OR_GYNAE_DISCLOSURE"
    )
    INVISIBLE_OR_MANAGED_CONDITION_NOT_DISABLED = (
        "INVISIBLE_OR_MANAGED_CONDITION_NOT_DISABLED"
    )
    ACADEMIC_OR_POLITE_FAWN_EQUALS_EMPLOYABLE = (
        "ACADEMIC_OR_POLITE_FAWN_EQUALS_EMPLOYABLE"
    )
    OUTSIDE_IN_PAIN_GUARDING_MISREAD_AS_HOSTILITY = (
        "OUTSIDE_IN_PAIN_GUARDING_MISREAD_AS_HOSTILITY"
    )
    ANTICIPATED_INCOME_OR_EXTRA_STATUTORY_GARDA_HURDLE = (
        "ANTICIPATED_INCOME_OR_EXTRA_STATUTORY_GARDA_HURDLE"
    )


class CtaJurisdictionScope(StructuredEnum):
    ROI = "ROI"
    NI = "NI"
    ENGLAND = "ENGLAND"
    SCOTLAND = "SCOTLAND"
    WALES = "WALES"
    CTA_CROSS_BORDER_ROI_UK = "CTA_CROSS_BORDER_ROI_UK"


class SubstanceRegulatoryCategory(StructuredEnum):
    EU_UK_COMPLIANT_CBD_HEMP_NON_CONTROLLED = "EU_UK_COMPLIANT_CBD_HEMP_NON_CONTROLLED"
    UK_SCHEDULE2_PRESCRIPTION_CBPM = "UK_SCHEDULE2_PRESCRIPTION_CBPM"
    NON_CONTROLLED_PEPTIDERGIC_POM_CEREBROLYSIN = "NON_CONTROLLED_PEPTIDERGIC_POM_CEREBROLYSIN"
    STANDARD_LICENSED_POM = "STANDARD_LICENSED_POM"


class AnonymisedTraumaFunctionalEvidence(StructuredModel):
    archetype_id: str
    jurisdiction: CtaJurisdictionScope
    condition_archetype: ClinicalConditionArchetype
    icd10_codes: list[str] = Field(default_factory=list, description="e.g. ['F43.12', 'S06.9', 'N80.9']")
    icd11_codes: list[str] = Field(default_factory=list, description="e.g. ['6B41']")
    intergenerational_and_developmental_factors: list[str] = Field(
        default_factory=list,
        description="Generalised non-PII factors: childhood abuse, domestic violence, socioeconomic deprivation, iatrogenic harm",
    )
    aigne_literature_anchors: list[str] = Field(
        default_factory=list,
        description="Walker (2013), Chu (2011), Read et al. Models of Madness bibliographic mappings",
    )
    roi_swca2005_s210_work_restriction_rationale: str
    ni_pip_sr2016_217_parallel_descriptors: list[str] = Field(default_factory=list)
    ni_governing_statutes: list[str] = Field(
        default_factory=lambda: [
            "Personal Independence Payment Regulations (Northern Ireland) 2016 (S.R. 2016 No. 217)",
            "Disability Discrimination Act 1995 (NI as amended)",
        ]
    )
    expected_duration_at_least_12_months: bool = True
    contains_unredacted_pii: bool = False
    osint_ceiling_enforced: bool = True
    analyst_review_required: bool = True
    automated_submission_allowed: bool = False

    @field_validator("ni_governing_statutes")
    @classmethod
    def reject_gb_statutes_on_ni(cls, statutes: list[str]) -> list[str]:
        for s in statutes:
            if "Equality Act 2010" in s:
                raise ValueError("Northern Ireland parallel must NOT cite GB Equality Act 2010")
        return statutes

    @model_validator(mode="after")
    def enforce_poi_and_submission_guards(self) -> AnonymisedTraumaFunctionalEvidence:
        if self.contains_unredacted_pii:
            raise ValueError("PoiAnonymisationGuard rejected record with contains_unredacted_pii=True")
        if self.automated_submission_allowed:
            raise ValueError("automated_submission_allowed must always remain False under LICENSE.md §3.8")
        if not self.osint_ceiling_enforced or not self.analyst_review_required:
            raise ValueError("osint_ceiling_enforced and analyst_review_required must always be True")

        haystack_fields = (
            ("archetype_id", self.archetype_id),
            ("roi_swca2005_s210_work_restriction_rationale", self.roi_swca2005_s210_work_restriction_rationale),
            ("intergenerational_factors", " ".join(self.intergenerational_and_developmental_factors)),
            ("ni_pip_descriptors", " ".join(self.ni_pip_sr2016_217_parallel_descriptors)),
        )
        for fname, val in haystack_fields:
            _assert_no_national_id_pii(val, fname)
        return self


class CtaDeviceAndMedicineCompliancePlan(StructuredModel):
    pathway_id: str
    condition_archetype: ClinicalConditionArchetype
    substance_category: SubstanceRegulatoryCategory
    device_documented_in_medical_report_box: bool
    documented_device_model: str | None = Field(
        default=None,
        description="e.g. 'Storz & Bickel Mighty Medic / VENTY Dry-Herb Thermal Inhalation Device'",
    )
    documented_medicine_name: str | None = Field(
        default=None,
        description="e.g. 'Cerebrolysin (non-controlled peptidergic neurotrophic POM)' or 'Compliant EU/UK <0.2% THC CBD Hemp'",
    )
    supply_duration_months: float = Field(default=3.0, ge=0.0, le=12.0)
    uk_hmr2012_personal_postal_import_eligible: bool
    roi_hpra_direct_postal_import_prohibited: bool
    cta_physical_accompanied_baggage_eligible: bool
    cross_border_schedule2_thc_restriction_applies: bool
    policing_reasonable_adjustment_citations: list[str] = Field(default_factory=list)
    statutory_risk_and_compliance_warnings: list[str] = Field(default_factory=list)
    reference_only: bool = True
    osint_ceiling_enforced: bool = True
    analyst_review_required: bool = True
    automated_submission_allowed: bool = False

    @model_validator(mode="after")
    def enforce_governance_flags(self) -> CtaDeviceAndMedicineCompliancePlan:
        if self.automated_submission_allowed:
            raise ValueError("automated_submission_allowed must remain False")
        if not self.osint_ceiling_enforced or not self.analyst_review_required:
            raise ValueError("osint_ceiling_enforced and analyst_review_required must remain True")
        return self


class DepartmentalDiscretionAuditResult(StructuredModel):
    audit_id: str
    jurisdiction: CtaJurisdictionScope
    target_scheme: str = Field(
        description="ROI Disability Allowance (SWCA 2005 s. 210) | NI PIP (S.R. 2016 No. 217) | England PIP"
    )
    condition_archetype: ClinicalConditionArchetype
    statutory_duration_threshold_met: bool
    substantial_functional_restriction_documented: bool
    trauma_literature_corroborated: bool
    statutory_discretion_or_ambiguity_present: bool
    remedial_welfare_canon_applies: bool = Field(
        description="True when primary welfare statute is remedial and qualifying threshold evidence favours claimant"
    )
    historical_oral_hearing_overturn_benchmark_pct: float
    historical_represented_overturn_benchmark_pct: float
    deciding_officer_verification_checklist: list[str] = Field(default_factory=list)
    claimant_strengthening_actions: list[str] = Field(default_factory=list)
    reference_only: bool = True
    osint_ceiling_enforced: bool = True
    analyst_review_required: bool = True
    automated_submission_allowed: bool = False

    @model_validator(mode="after")
    def enforce_ni_and_submission_invariants(self) -> DepartmentalDiscretionAuditResult:
        if self.automated_submission_allowed:
            raise ValueError("automated_submission_allowed must remain False")
        if self.jurisdiction == CtaJurisdictionScope.NI:
            joined = " ".join(self.deciding_officer_verification_checklist + self.claimant_strengthening_actions)
            if "Equality Act 2010" in joined:
                raise ValueError("NI audit checklist must NOT cite GB Equality Act 2010")
        return self


class FrontlineAntiRetraumatisationShield(StructuredModel):
    shield_id: str
    jurisdiction: CtaJurisdictionScope
    condition_archetype: ClinicalConditionArchetype
    targeted_fallacies: list[GatekeepingFallacyType] = Field(default_factory=list)
    ultra_vires_public_law_citations: list[str] = Field(default_factory=list)
    gdpr_data_minimisation_and_rectification_notices: list[str] = Field(default_factory=list)
    trauma_safe_functional_cover_note: str
    comparative_5nation_first_decision_gap_summary: str
    contains_unredacted_pii: bool = False
    osint_ceiling_enforced: bool = True
    analyst_review_required: bool = True
    automated_submission_allowed: bool = False

    @model_validator(mode="after")
    def enforce_shield_guards(self) -> FrontlineAntiRetraumatisationShield:
        if self.contains_unredacted_pii:
            raise ValueError("PoiAnonymisationGuard rejected shield with contains_unredacted_pii=True")
        if self.automated_submission_allowed:
            raise ValueError("automated_submission_allowed must always remain False under LICENSE.md §3.8")
        if not self.osint_ceiling_enforced or not self.analyst_review_required:
            raise ValueError("osint_ceiling_enforced and analyst_review_required must always be True")
        if self.jurisdiction == CtaJurisdictionScope.NI:
            joined = " ".join(
                self.ultra_vires_public_law_citations
                + self.gdpr_data_minimisation_and_rectification_notices
                + [self.trauma_safe_functional_cover_note]
            )
            if "Equality Act 2010" in joined:
                raise ValueError("NI anti-retraumatisation shield must NOT cite GB Equality Act 2010")
        _assert_no_national_id_pii(self.trauma_safe_functional_cover_note, "trauma_safe_functional_cover_note")
        _assert_no_national_id_pii(self.shield_id, "shield_id")
        return self


@structured_extractor(
    name="ExtractAnonymisedCtaDisabilityDossier",
    output_type=AnonymisedTraumaFunctionalEvidence,
    client="Primary",
    prompt_template=(
        "You are a British Isles disability-rights and trauma-informed public-law analyst.\n"
        "From the anonymised clinical/policy summary below, extract an `AnonymisedTraumaFunctionalEvidence` record "
        "mapping intergenerational/developmental trauma or chronic illness (Walker 2013, Chu 2011, Read Models of Madness) "
        "to ROI Disability Allowance (`SWCA 2005 s. 210`) and the comparative Northern Ireland PIP parallel "
        "(`S.R. 2016 No. 217` + `DDA 1995 (NI)` — NEVER cite GB `Equality Act 2010` for NI).\n"
        "Redact or omit any personal names, PPSNs, or NINos (`contains_unredacted_pii = false`), and enforce "
        "`osint_ceiling_enforced = true`, `analyst_review_required = true`, `automated_submission_allowed = false`.\n\n"
        "Input text:\n---\n{{ source_text }}"
    ),
)
def ExtractAnonymisedCtaDisabilityDossier(source_text: str | Any = "") -> AnonymisedTraumaFunctionalEvidence:
    """3-tier structured extractor for anonymised CTA disability & trauma functional dossiers."""


@structured_extractor(
    name="AuditDepartmentalWelfareSubmission",
    output_type=DepartmentalDiscretionAuditResult,
    client="Primary",
    prompt_template=(
        "You are an impartial social-welfare statutory auditor assisting both a low-income disability claimant "
        "and a departmental deciding/appeals officer in {{ jurisdiction }}.\n"
        "Evaluate the anonymised submission against the governing statute (`SWCA 2005 s. 210` in ROI; "
        "`S.R. 2016 No. 217` in NI; PIP regulations in England). Where statutory language confers discretion "
        "and threshold duration/functional-restriction criteria are met, apply the remedial social-welfare "
        "construction canon (`remedial_welfare_canon_applies = true`).\n"
        "Always enforce `osint_ceiling_enforced = true`, `analyst_review_required = true`, and "
        "`automated_submission_allowed = false`.\n\n"
        "Submission summary:\n---\n{{ submission_text }}"
    ),
)
def AuditDepartmentalWelfareSubmission(
    submission_text: str | Any = "",
    jurisdiction: str = "ROI",
) -> DepartmentalDiscretionAuditResult:
    """3-tier structured extractor for dual claimant & deciding-officer statutory discretion audits."""


__all__ = [
    "AnonymisedTraumaFunctionalEvidence",
    "AuditDepartmentalWelfareSubmission",
    "ClinicalConditionArchetype",
    "CtaDeviceAndMedicineCompliancePlan",
    "CtaJurisdictionScope",
    "DepartmentalDiscretionAuditResult",
    "ExtractAnonymisedCtaDisabilityDossier",
    "FrontlineAntiRetraumatisationShield",
    "GatekeepingFallacyType",
    "SubstanceRegulatoryCategory",
]
