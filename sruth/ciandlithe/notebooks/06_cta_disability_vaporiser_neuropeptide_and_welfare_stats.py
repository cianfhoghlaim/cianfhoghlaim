# /// script
# requires-python = ">=3.11"
# dependencies = ["marimo>=0.13.0", "duckdb>=1.5.5", "pandas>=2.2.0", "altair>=5.0.0"]
# ///
"""CIANDLITHE 06 — Anonymised CTA Disability Allowance / PIP, Medical Vaporiser, HMR 2012 & Welfare Stats.

Five-tab zero-egress reactive workbench covering:
  1. Intergenerational Trauma & Clinical-to-Statutory Mapper (`ROI DA s. 210` + `NI PIP S.R. 2016/217` parallel)
  2. CTA Medical Vaporiser (`VENTY`/`Medic` + EU/UK CBD Hemp) & `HMR 2012` (`Cerebrolysin`) Legal Matrix + Ava Barry Precedent
  3. Comparative Departmental Maladministration Analyser (`ROI DSP/SWAO` vs `NI DfC Jobs & Benefits` vs `England DWP/HMCTS`)
  4. Dual Claimant & Deciding-Officer Remedial Statutory Discretion Auditor
  5. Agentic IaC Deep-Research Prompt Exporter

Strictly Zone-A anonymised (`LICENSE.md §5.2`): zero personal identifiers, zero `stedding/` reads,
and `automated_submission_allowed = False`.
"""
import marimo

__generated_with = "0.14.10"
app = marimo.App(
    width="full",
    app_title="CIANDLITHE 06 — CTA Disability Allowance / PIP, Medical Vaporiser & Welfare Maladministration",
)


@app.cell
def _setup():
    import sys
    from pathlib import Path

    import altair as alt
    import duckdb
    import marimo as mo
    import pandas as pd

    repo_root = Path(__file__).resolve().parents[3]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    from schemas_src.extractors.sruth_cta_disability_welfare import (
        ClinicalConditionArchetype,
        CtaJurisdictionScope,
        SubstanceRegulatoryCategory,
    )
    from sruth.ciandlithe.case_studies.cta_disability_welfare_engine import (
        AIGNE_TRAUMA_RUBRIC_MANIFEST,
        CTA_STATUTORY_RULES_MANIFEST,
        audit_departmental_discretion,
        build_anonymised_claim_archetype_dossier,
        compute_comparative_welfare_maladministration_metrics,
        evaluate_cta_vaporiser_and_medicine_pathway,
        init_cta_welfare_duckdb,
        render_agentic_iac_deep_research_prompt,
    )

    con = init_cta_welfare_duckdb(duckdb.connect(":memory:"))
    stats_df = con.execute(
        "SELECT * FROM ciandlithe_cta_public.departmental_welfare_stats ORDER BY jurisdiction, year"
    ).df()
    comparative_summary = compute_comparative_welfare_maladministration_metrics(con)

    return (
        AIGNE_TRAUMA_RUBRIC_MANIFEST,
        CTA_STATUTORY_RULES_MANIFEST,
        ClinicalConditionArchetype,
        CtaJurisdictionScope,
        SubstanceRegulatoryCategory,
        alt,
        audit_departmental_discretion,
        build_anonymised_claim_archetype_dossier,
        comparative_summary,
        evaluate_cta_vaporiser_and_medicine_pathway,
        mo,
        pd,
        render_agentic_iac_deep_research_prompt,
        stats_df,
    )


@app.cell
def _controls(
    ClinicalConditionArchetype,
    CtaJurisdictionScope,
    SubstanceRegulatoryCategory,
    mo,
):
    archetype_ui = mo.ui.dropdown(
        options=[e.value for e in ClinicalConditionArchetype],
        value=ClinicalConditionArchetype.CO_OCCURRING_CPTSD_AND_TBI.value,
        label="Condition Archetype (Anonymised)",
    )
    jurisdiction_ui = mo.ui.dropdown(
        options=[e.value for e in CtaJurisdictionScope],
        value=CtaJurisdictionScope.ROI.value,
        label="Primary Audit Jurisdiction (5 Nations + CTA)",
    )
    substance_ui = mo.ui.dropdown(
        options=[e.value for e in SubstanceRegulatoryCategory],
        value=SubstanceRegulatoryCategory.EU_UK_COMPLIANT_CBD_HEMP_NON_CONTROLLED.value,
        label="CTA Device / Medicine Pathway",
    )
    device_box_ui = mo.ui.checkbox(
        value=True,
        label="Medical Vaporiser (VENTY / Medic) Documented in Medical Report Prescription Box",
    )
    supply_months_ui = mo.ui.slider(
        start=1.0,
        stop=6.0,
        step=0.5,
        value=3.0,
        label="Personal Clinical Supply Duration (Months)",
    )
    return (
        archetype_ui,
        device_box_ui,
        jurisdiction_ui,
        substance_ui,
        supply_months_ui,
    )


@app.cell
def _render_tabs(
    AIGNE_TRAUMA_RUBRIC_MANIFEST,
    CTA_STATUTORY_RULES_MANIFEST,
    alt,
    archetype_ui,
    audit_departmental_discretion,
    build_anonymised_claim_archetype_dossier,
    comparative_summary,
    device_box_ui,
    evaluate_cta_vaporiser_and_medicine_pathway,
    jurisdiction_ui,
    mo,
    pd,
    render_agentic_iac_deep_research_prompt,
    stats_df,
    substance_ui,
    supply_months_ui,
):
    dossier = build_anonymised_claim_archetype_dossier(
        condition_archetype=archetype_ui.value,
        jurisdiction=jurisdiction_ui.value,
    )
    pathway = evaluate_cta_vaporiser_and_medicine_pathway(
        substance_category=substance_ui.value,
        condition_archetype=archetype_ui.value,
        device_documented_in_medical_report_box=device_box_ui.value,
        supply_duration_months=float(supply_months_ui.value),
    )
    cerebrolysin_plan = evaluate_cta_vaporiser_and_medicine_pathway(
        substance_category="NON_CONTROLLED_PEPTIDERGIC_POM_CEREBROLYSIN",
        condition_archetype=archetype_ui.value,
        device_documented_in_medical_report_box=device_box_ui.value,
        supply_duration_months=float(supply_months_ui.value),
    )
    audit = audit_departmental_discretion(
        jurisdiction=jurisdiction_ui.value,
        condition_archetype=archetype_ui.value,
    )
    meta_prompt = render_agentic_iac_deep_research_prompt(
        condition_archetype=archetype_ui.value,
    )

    overturn_chart = (
        alt.Chart(stats_df)
        .mark_line(point=True)
        .encode(
            x=alt.X("year:O", title="Year"),
            y=alt.Y("oral_hearing_overturn_pct:Q", title="Oral Hearing Overturn Rate (%)"),
            color=alt.Color("jurisdiction:N", title="Jurisdiction"),
            tooltip=[
                "jurisdiction",
                "year",
                "initial_refusal_rate_pct",
                "internal_revision_climbdown_pct",
                "oral_hearing_overturn_pct",
                "represented_hearing_overturn_pct",
                "median_appeal_wait_weeks",
            ],
        )
        .properties(title="Oral-Hearing Disability Appeal Overturn Rates (ROI SWAO vs NI TAS vs England HMCTS)", height=300)
    )

    tab1 = mo.vstack(
        [
            mo.md(f"### Archetype: `{dossier.condition_archetype.value}` (`ICD-10`: {', '.join(dossier.icd10_codes)} | `ICD-11`: {', '.join(dossier.icd11_codes)})"),
            mo.md(f"**ROI Disability Allowance (`SWCA 2005 s. 210`) Rationale:**\n\n{dossier.roi_swca2005_s210_work_restriction_rationale}"),
            mo.md("**Comparative Northern Ireland PIP Parallel (`S.R. 2016 No. 217`):**\n" + "\n".join(f"- {d}" for d in dossier.ni_pip_sr2016_217_parallel_descriptors)),
            mo.md("**`leabharlann/aigne` Bibliographic Trauma Anchors (Walker / Chu / Read):**\n" + "\n".join(f"- {a}" for a in dossier.aigne_literature_anchors)),
            mo.ui.table(pd.DataFrame(list(AIGNE_TRAUMA_RUBRIC_MANIFEST))),
        ]
    )

    tab2 = mo.vstack(
        [
            mo.md(f"### Selected Pathway: `{pathway.substance_category.value}` (`{pathway.supply_duration_months}` months)"),
            mo.md(
                f"- **UK `HMR 2012` Personal Postal Import Eligible**: `{pathway.uk_hmr2012_personal_postal_import_eligible}`\n"
                f"- **ROI `HPRA` Direct Postal Import Prohibited**: `{pathway.roi_hpra_direct_postal_import_prohibited}`\n"
                f"- **CTA Physical Accompanied-Baggage Eligible**: `{pathway.cta_physical_accompanied_baggage_eligible}`\n"
                f"- **Schedule 2 THC Cross-Border Lock**: `{pathway.cross_border_schedule2_thc_restriction_applies}`"
            ),
            mo.md("**Statutory Warnings & Frontline Policing Protections:**\n" + "\n".join(f"- {w}" for w in pathway.statutory_risk_and_compliance_warnings + pathway.policing_reasonable_adjustment_citations)),
            mo.md("#### Companion Case Study B — `Cerebrolysin` (`HMR 2012` -> CTA Accompanied Travel vs `HPRA` Postal Ban)"),
            mo.md("\n".join(f"- {w}" for w in cerebrolysin_plan.statutory_risk_and_compliance_warnings)),
            mo.ui.table(pd.DataFrame(list(CTA_STATUTORY_RULES_MANIFEST))),
        ]
    )

    ni_adv = comparative_summary["ni_jobs_and_benefits_structural_advantages"]
    tab3 = mo.vstack(
        [
            overturn_chart,
            mo.md(
                f"### Why Northern Ireland (`DfC Jobs & Benefits Offices`) Outperforms with Less Resources\n"
                f"- **Lower Initial Refusal Rate vs ROI (`DSP`)**: `-{ni_adv['lower_initial_refusal_vs_roi_pp']} pp`\n"
                f"- **Lower Initial Refusal Rate vs England (`DWP`)**: `-{ni_adv['lower_initial_refusal_vs_england_pp']} pp`\n"
                f"- **Faster Appeal Resolution vs England (`HMCTS`)**: `-{ni_adv['faster_appeal_resolution_vs_england_weeks']} weeks`\n"
                f"- **Represented Oral-Hearing Win Rate (`Advice NI` / `Law Centre NI`)**: `{ni_adv['ni_represented_hearing_win_rate_pct']}%`"
            ),
            mo.ui.table(stats_df),
        ]
    )

    tab4 = mo.vstack(
        [
            mo.md(f"### Remedial Statutory Discretion Audit — `{audit.target_scheme}`"),
            mo.md(
                f"- **Remedial Welfare Construction Canon Applies (`in dubio pro claimant`)**: `{audit.remedial_welfare_canon_applies}`\n"
                f"- **Historical Oral-Hearing Overturn Benchmark**: `{audit.historical_oral_hearing_overturn_benchmark_pct}%` "
                f"(`{audit.historical_represented_overturn_benchmark_pct}%` represented)"
            ),
            mo.md("**Deciding / Appeals Officer Verification Checklist:**\n" + "\n".join(f"- {c}" for c in audit.deciding_officer_verification_checklist)),
            mo.md("**Claimant / Clinic Strengthening Actions:**\n" + "\n".join(f"- {c}" for c in audit.claimant_strengthening_actions)),
        ]
    )

    tab5 = mo.vstack(
        [
            mo.md("### Reproducible Agentic IaC Deep-Research Prompt"),
            mo.md(f"```markdown\n{meta_prompt}\n```"),
        ]
    )

    return mo.vstack(
        [
            mo.md("# CIANDLITHE 06 — Anonymised CTA Disability, Medical Vaporiser / `HMR 2012` & Welfare Maladministration"),
            mo.callout(
                mo.md(
                    "**Zero-PII Zone-A Open-Source Reference (`LICENSE.md §5.2`)**: "
                    "`osint_ceiling_enforced=True` · `analyst_review_required=True` · `automated_submission_allowed=False`."
                ),
                kind="info",
            ),
            mo.hstack([archetype_ui, jurisdiction_ui, substance_ui], gap=1.5),
            mo.hstack([device_box_ui, supply_months_ui], gap=1.5),
            mo.ui.tabs(
                {
                    "1. Trauma & DA/PIP Mapper": tab1,
                    "2. CTA Vaporiser & HMR 2012 Matrix": tab2,
                    "3. DSP vs DfC vs DWP Statistics": tab3,
                    "4. Deciding Officer Audit Rubric": tab4,
                    "5. Agentic IaC Meta-Prompt": tab5,
                }
            ),
        ]
    )


if __name__ == "__main__":
    app.run()
