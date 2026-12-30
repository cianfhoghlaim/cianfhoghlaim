"""CIANDLITHE FunctionTool for Anonymised CTA Disability, Medical Vaporiser/HMR 2012 & Welfare Audit.

Exposes the zero-PII Common Travel Area (`ROI`, `NI`, `ENG`) disability-welfare, trauma-rubric,
medical-device/personal-import, and comparative maladministration engine to Google ADK agents
and `/ciandlithe/self-rep` & `/ciandlithe/legal-aid` persona surfaces.

Enforces `osint_ceiling_enforced = True`, `analyst_review_required = True`, and
`automated_submission_allowed = False` (`LICENSE.md §3.8 & §5.1-§5.2`).
"""
from __future__ import annotations

from typing import Any

from schemas_src.extractors.sruth_cta_disability_welfare import (
    ClinicalConditionArchetype,
    CtaJurisdictionScope,
    SubstanceRegulatoryCategory,
)

from ....case_studies.cta_disability_welfare_engine import (
    audit_departmental_discretion,
    build_anonymised_claim_archetype_dossier,
    compute_comparative_welfare_maladministration_metrics,
    evaluate_cta_vaporiser_and_medicine_pathway,
    render_agentic_iac_deep_research_prompt,
)


def cta_disability_welfare_tool(
    condition_archetype: str = "CO_OCCURRING_CPTSD_AND_TBI",
    jurisdiction: str = "ROI",
    substance_category: str = "EU_UK_COMPLIANT_CBD_HEMP_NON_CONTROLLED",
    device_documented_in_medical_report_box: bool = True,
    supply_duration_months: float = 3.0,
) -> dict[str, Any]:
    """Generate an anonymised CTA disability-welfare, device/import compliance & deciding-officer audit bundle."""
    cond = ClinicalConditionArchetype(condition_archetype)
    jur = CtaJurisdictionScope(jurisdiction)
    sub = SubstanceRegulatoryCategory(substance_category)

    dossier = build_anonymised_claim_archetype_dossier(
        condition_archetype=cond,
        jurisdiction=jur,
    )
    compliance_primary = evaluate_cta_vaporiser_and_medicine_pathway(
        substance_category=sub,
        condition_archetype=cond,
        device_documented_in_medical_report_box=device_documented_in_medical_report_box,
        supply_duration_months=supply_duration_months,
    )
    cerebrolysin_reference = evaluate_cta_vaporiser_and_medicine_pathway(
        substance_category=SubstanceRegulatoryCategory.NON_CONTROLLED_PEPTIDERGIC_POM_CEREBROLYSIN,
        condition_archetype=cond,
        device_documented_in_medical_report_box=device_documented_in_medical_report_box,
        supply_duration_months=supply_duration_months,
    )
    audit = audit_departmental_discretion(
        jurisdiction=jur,
        condition_archetype=cond,
    )
    comparative_stats = compute_comparative_welfare_maladministration_metrics()
    meta_prompt = render_agentic_iac_deep_research_prompt(
        condition_archetype=cond,
        target_jurisdictions=("ROI", "NI", "ENGLAND"),
    )

    return {
        "anonymised_trauma_functional_dossier": dossier.model_dump(),
        "selected_device_or_medicine_pathway": compliance_primary.model_dump(),
        "hmr2012_cerebrolysin_cta_reference": cerebrolysin_reference.model_dump(),
        "departmental_discretion_audit": audit.model_dump(),
        "comparative_welfare_maladministration": comparative_stats,
        "agentic_iac_deep_research_prompt": meta_prompt,
        "reference_only": True,
        "osint_ceiling_enforced": True,
        "analyst_review_required": True,
        "automated_submission_allowed": False,
    }


__all__ = ["cta_disability_welfare_tool"]
