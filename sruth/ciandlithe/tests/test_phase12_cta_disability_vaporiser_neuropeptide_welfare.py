"""Unit & governance tests for Phase 12 Anonymised CTA Disability, Vaporiser/HMR 2012 & Welfare Engine.

Verifies:
  1. `osint_audit()` passes with 0 errors across all `sruth/ciandlithe/dlt_sources/ciandlithe/**` files.
  2. Offline DLT source `cta_disability_meds_and_welfare_stats_source` emits all 4 resources cleanly.
  3. `PoiAnonymisationGuard` blocks Irish PPSNs, UK NINos, `contains_unredacted_pii=True`, and `automated_submission_allowed=True`.
  4. NI statutory fidelity: zero GB `Equality Act 2010` citations on NI PIP / DfC / PSNI outputs.
  5. CTA Vaporiser (`VENTY`/`Medic` + non-controlled CBD hemp vs Schedule 2 CBPM border lock) and
     `Cerebrolysin` (`UK HMR 2012` <=3-month personal import + CTA accompanied baggage vs `ROI HPRA` postal ban) rules.
  6. DuckDB comparative maladministration metrics (`ROI DSP/SWAO` vs `NI DfC Jobs & Benefits` vs `ENG DWP/HMCTS`)
     and Deciding Officer remedial-discretion audit rubric.
  7. Documentation hygiene: zero broken `fatal: path 'checkpoints/` git-stash strings under `docs/case-studies/`.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

REPO_ROOT = Path(__file__).resolve().parents[3]
CIANDLITHE_ROOT = REPO_ROOT / "sruth" / "ciandlithe"
if str(CIANDLITHE_ROOT) not in sys.path:
    sys.path.insert(0, str(CIANDLITHE_ROOT))
if str(REPO_ROOT) in sys.path:
    sys.path.remove(str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT))

from schemas_src.extractors.sruth_cta_disability_welfare import (
    AnonymisedTraumaFunctionalEvidence,
    ClinicalConditionArchetype,
    CtaJurisdictionScope,
    SubstanceRegulatoryCategory,
)
from sruth.ciandlithe.agents.ciandlithe.tools.cta_disability_welfare_tool import (
    cta_disability_welfare_tool,
)
from sruth.ciandlithe.case_studies.cta_disability_welfare_engine import (
    audit_departmental_discretion,
    build_anonymised_claim_archetype_dossier,
    compute_comparative_welfare_maladministration_metrics,
    evaluate_cta_vaporiser_and_medicine_pathway,
    render_agentic_iac_deep_research_prompt,
)
from sruth.ciandlithe.case_studies.litigation_reference_models import (
    APPLICATION_PROCEDURAL_TRACKS,
)
from sruth.ciandlithe.dlt_sources.ciandlithe.common.osint_audit import (
    lint_dlt_source_file,
    osint_audit,
)
from sruth.ciandlithe.dlt_sources.ciandlithe.cross.cta_disability_meds_and_welfare_stats import (
    cta_disability_meds_and_welfare_stats_source,
)


class TestOsintAllowlistAndDltSource:
    def test_zone_a_ciandlithe_osint_audit_passes(self) -> None:
        dlt_root = CIANDLITHE_ROOT / "dlt_sources" / "ciandlithe"
        dlt_file = dlt_root / "cross" / "cta_disability_meds_and_welfare_stats.py"
        assert lint_dlt_source_file(dlt_file) == []
        assert osint_audit() == 0

    def test_dlt_source_emits_all_four_resources_offline(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("USE_LOCAL_SCRAPES", "true")
        src = cta_disability_meds_and_welfare_stats_source()
        resources = {r.name: list(r) for r in src.resources.values()}
        assert set(resources) == {
            "cta_statutory_disability_and_medicine_rules",
            "cta_departmental_welfare_statistics",
            "aigne_intergenerational_trauma_rubric",
            "cqc_rqia_regulated_cbpm_clinic_governance_standards",
        }
        assert len(resources["cta_statutory_disability_and_medicine_rules"]) >= 8
        assert len(resources["cta_departmental_welfare_statistics"]) == 13
        assert len(resources["aigne_intergenerational_trauma_rubric"]) >= 4
        for rows in resources.values():
            for row in rows:
                assert row["osint_ceiling_enforced"] is True
                assert row["analyst_review_required"] is True
                assert row["automated_submission_allowed"] is False


class TestPoiAnonymisationAndNiStatutoryFidelity:
    @pytest.mark.parametrize(
        "leaked_text",
        [
            "Claimant PPSN 1234567TW submitted to Longford.",
            "Claimant NINo AB 12 34 56 C submitted to Belfast.",
            "Claimant NINo QQ 12 34 56 C submitted to Belfast.",
        ],
    )
    def test_poi_guard_blocks_ppsn_and_uk_nino(self, leaked_text: str) -> None:
        with pytest.raises(ValidationError, match="PoiAnonymisationGuard"):
            AnonymisedTraumaFunctionalEvidence(
                archetype_id="test-leak",
                jurisdiction=CtaJurisdictionScope.ROI,
                condition_archetype=ClinicalConditionArchetype.CPTSD_F43_12_ICD11_6B41,
                roi_swca2005_s210_work_restriction_rationale=leaked_text,
            )

    def test_rejects_gb_equality_act_on_ni_governing_statutes(self) -> None:
        with pytest.raises(ValidationError, match="Equality Act 2010"):
            AnonymisedTraumaFunctionalEvidence(
                archetype_id="test-ni-bad-statute",
                jurisdiction=CtaJurisdictionScope.NI,
                condition_archetype=ClinicalConditionArchetype.CPTSD_F43_12_ICD11_6B41,
                roi_swca2005_s210_work_restriction_rationale="Substantial work restriction.",
                ni_governing_statutes=["Equality Act 2010 s. 20"],
            )

    @pytest.mark.parametrize("cond", list(ClinicalConditionArchetype))
    def test_all_six_condition_archetypes_build_cleanly(
        self, cond: ClinicalConditionArchetype
    ) -> None:
        dossier = build_anonymised_claim_archetype_dossier(
            condition_archetype=cond,
            jurisdiction=CtaJurisdictionScope.CTA_CROSS_BORDER_ROI_UK,
        )
        assert dossier.contains_unredacted_pii is False
        assert dossier.automated_submission_allowed is False
        assert all("Equality Act 2010" not in s for s in dossier.ni_governing_statutes)


class TestCtaVaporiserAndHmr2012CerebrolysinRules:
    def test_cerebrolysin_hmr2012_vs_roi_hpra_postal_asymmetry(self) -> None:
        plan_3mo = evaluate_cta_vaporiser_and_medicine_pathway(
            substance_category=SubstanceRegulatoryCategory.NON_CONTROLLED_PEPTIDERGIC_POM_CEREBROLYSIN,
            supply_duration_months=3.0,
        )
        assert plan_3mo.roi_hpra_direct_postal_import_prohibited is True
        assert plan_3mo.uk_hmr2012_personal_postal_import_eligible is True
        assert plan_3mo.cta_physical_accompanied_baggage_eligible is True
        assert plan_3mo.cross_border_schedule2_thc_restriction_applies is False

        plan_6mo = evaluate_cta_vaporiser_and_medicine_pathway(
            substance_category=SubstanceRegulatoryCategory.NON_CONTROLLED_PEPTIDERGIC_POM_CEREBROLYSIN,
            supply_duration_months=6.0,
        )
        assert plan_6mo.uk_hmr2012_personal_postal_import_eligible is False
        assert plan_6mo.cta_physical_accompanied_baggage_eligible is False

    def test_documented_vaporiser_with_cbd_hemp_vs_schedule2_cbpm_border_lock(self) -> None:
        cbd_plan = evaluate_cta_vaporiser_and_medicine_pathway(
            substance_category=SubstanceRegulatoryCategory.EU_UK_COMPLIANT_CBD_HEMP_NON_CONTROLLED,
            device_documented_in_medical_report_box=True,
            supply_duration_months=2.0,
        )
        assert cbd_plan.cta_physical_accompanied_baggage_eligible is True
        assert cbd_plan.cross_border_schedule2_thc_restriction_applies is False
        assert any("Kanavape" in w for w in cbd_plan.statutory_risk_and_compliance_warnings)

        sch2_plan = evaluate_cta_vaporiser_and_medicine_pathway(
            substance_category=SubstanceRegulatoryCategory.UK_SCHEDULE2_PRESCRIPTION_CBPM,
            device_documented_in_medical_report_box=True,
        )
        assert sch2_plan.cross_border_schedule2_thc_restriction_applies is True
        assert sch2_plan.cta_physical_accompanied_baggage_eligible is False


class TestWelfareMaladministrationStatsAndAuditTool:
    def test_comparative_metrics_confirm_five_nation_coverage_and_ni_scot_advantages(self) -> None:
        res = compute_comparative_welfare_maladministration_metrics()
        by_jur = res["summary_by_jurisdiction"]
        assert set(by_jur) == {"ROI", "NI", "ENGLAND", "SCOTLAND", "WALES"}
        assert by_jur["ROI"]["avg_oral_hearing_overturn_pct"] > 60.0
        assert by_jur["ENGLAND"]["avg_oral_hearing_overturn_pct"] > 65.0
        assert by_jur["WALES"]["avg_represented_overturn_pct"] >= 73.0
        assert by_jur["NI"]["avg_represented_overturn_pct"] >= 71.0
        assert by_jur["NI"]["has_statutory_mitigations"] is True
        assert by_jur["SCOTLAND"]["has_statutory_mitigations"] is True
        assert by_jur["SCOTLAND"]["avg_initial_refusal_pct"] < by_jur["ENGLAND"]["avg_initial_refusal_pct"]
        adv = res["ni_jobs_and_benefits_structural_advantages"]
        assert adv["lower_initial_refusal_vs_roi_pp"] > 10.0
        assert adv["lower_initial_refusal_vs_england_pp"] > 5.0

    def test_remedial_discretion_audit_and_adk_tool_contract(self) -> None:
        for jur in (
            CtaJurisdictionScope.ROI,
            CtaJurisdictionScope.NI,
            CtaJurisdictionScope.ENGLAND,
            CtaJurisdictionScope.SCOTLAND,
            CtaJurisdictionScope.WALES,
        ):
            audit_res = audit_departmental_discretion(
                jurisdiction=jur,
                condition_archetype=ClinicalConditionArchetype.CPTSD_F43_12_ICD11_6B41,
            )
            assert audit_res.remedial_welfare_canon_applies is True
            assert audit_res.automated_submission_allowed is False
            if jur == CtaJurisdictionScope.NI:
                assert all(
                    "Equality Act 2010" not in item
                    for item in audit_res.deciding_officer_verification_checklist
                )

        bundle = cta_disability_welfare_tool()
        assert bundle["osint_ceiling_enforced"] is True
        assert bundle["analyst_review_required"] is True
        assert bundle["automated_submission_allowed"] is False
        assert "roi_dsp_disability_allowance_s301_swao_oral" in APPLICATION_PROCEDURAL_TRACKS
        assert "ni_dfc_pip_mr_and_appeals_service_ni" in APPLICATION_PROCEDURAL_TRACKS
        prompt_md = render_agentic_iac_deep_research_prompt()
        assert "PoiAnonymisationGuard" in prompt_md


class TestCaseStudiesDocsHygiene:
    def test_zero_broken_git_stash_placeholders_remain(self) -> None:
        case_studies_dir = CIANDLITHE_ROOT / "docs" / "case-studies"
        md_files = list(case_studies_dir.rglob("*.md"))
        assert len(md_files) >= 24
        for md in md_files:
            content = md.read_text(encoding="utf-8")
            assert "fatal: path 'checkpoints/" not in content, f"Stash stub left in {md}"
            assert "exists on disk, but not in 'stash@" not in content, f"Stash stub left in {md}"
