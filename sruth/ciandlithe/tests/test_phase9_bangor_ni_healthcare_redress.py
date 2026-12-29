"""Phase 9 Verification Suite — Bangor Case Cluster & NI Healthcare Redress (`BLIP-NI-2026-014`)."""
from __future__ import annotations

import json
from pathlib import Path

import duckdb

from sruth.ciandlithe.agents.adk.agent_registry import get_litigation_agent
from sruth.ciandlithe.agents.verifiers.mchp_lexical_firewall import (
    ActorRole,
    EhrActionType,
    EhrAuditLogEntry,
    ProbityForkEvaluator,
    TargetForum,
    classify_vento_band_2026,
    compute_dda_s25_hard_deadline,
    deterministic_mchp_lint,
)
from sruth.ciandlithe.case_studies.bangor_clinical_forensics import (
    BANGOR_CASE_IDS,
    init_clinical_forensics_schema,
    run_bangor_clinical_forensics,
)
from sruth.ciandlithe.case_studies.bangor_cluster_pipeline import (
    build_bangor_cluster_representation_packs,
)
from sruth.ciandlithe.case_studies.litigation_reference_models import (
    APPLICATION_PROCEDURAL_TRACKS,
)
from sruth.ciandlithe.case_studies.private_case_engine import (
    _is_extensionless_text_artifact,
    _iter_case_files,
    hydrate_private_case_studies,
    resolve_case_id_alias,
)
from sruth.ciandlithe.dlt_sources.ciandlithe.northern_ireland.medicine.ni_primary_care_welfare import (
    LEGISLATION_MANIFEST,
    REGULATORY_GUIDANCE_URLS,
    ni_primary_care_welfare_source,
)


def test_ni_primary_care_manifest_and_offline_source() -> None:
    doc_ids = {item["doc_id"] for item in LEGISLATION_MANIFEST}
    assert {
        "nisr_2004_140_body",
        "nisr_2004_140_sch5",
        "nia_2022_3",
        "nisr_2022_109",
        "nisr_2004_149",
        "nisr_2008_434",
        "nisr_2010_376",
        "nisr_2010_222",
        "ukpga_1995_50_ni",
        "nisi_2006_312",
        "nia_2016_4",
        "ukpga_2018_12_sar",
        "uksi_2012_1916_reg225",
        "nisr_2010_55_med_ev",
        "nisr_2016_216_uc",
        "nisr_2016_217_pip",
        "nisr_2016_221_da",
        "nisr_2019_77_cta",
        "nisi_1988_1990_housing",
    }.issubset(doc_ids)
    assert len(REGULATORY_GUIDANCE_URLS) == 6
    src = ni_primary_care_welfare_source(use_local_scrapes=True)
    rows = list(src.resources["statutory_instruments_xml"])
    assert len(rows) == len(LEGISLATION_MANIFEST)
    assert all(r["osint_ceiling_enforced"] is True for r in rows)
    assert all(r["automated_submission_allowed"] is False for r in rows)


def test_mchp_lexical_firewall_and_dda_deadline_and_vento() -> None:
    bad_draft = (
        "Unless resolved we will issue a County Court Civil Bill seeking damages "
        "quantified against the Vento bands under Section 25."
    )
    hits = deterministic_mchp_lint(bad_draft, TargetForum.FORUM_PRACTICE_MCHP_STAGE1_2)
    assert len(hits) >= 4
    # Same text is permitted on Compartment C (non-MCHP forum)
    assert deterministic_mchp_lint(bad_draft, TargetForum.FORUM_ECNI_S28_DDA_S25_COUNTY_COURT) == []

    clean_draft = (
        "We request a Stage 2 review under the 1 January 2026 HSC MCHP regarding "
        "S.R. 2004 No. 140 Regulation 15(6) and Schedule 5 paragraph 107, alongside "
        "our UK GDPR Article 15 SAR pursuant to DPA 2018 Schedule 2 Part 3 paragraph 17."
    )
    assert deterministic_mchp_lint(clean_draft, TargetForum.FORUM_PRACTICE_MCHP_STAGE1_2) == []

    assert compute_dda_s25_hard_deadline("2026-11-10") == "2027-05-09"
    assert classify_vento_band_2026(5000.0) == "LOWER_1300_12600"
    assert classify_vento_band_2026(20000.0) == "MIDDLE_12600_37700"
    assert classify_vento_band_2026(45000.0) == "UPPER_37700_62900"
    assert classify_vento_band_2026(75000.0) == "EXCEPTIONAL_GT_62900"


def test_probity_fork_branch_a_branch_b_and_nimdta_routing() -> None:
    # Branch A: zero prior VIEW_ATTACHMENT + verbal claim -> GMC 81-82 + NIMDTA RO for registrar
    post_view = EhrAuditLogEntry(
        log_row_id="r1",
        ehr_platform="EMIS_WEB",
        user_id="u_reg",
        clinician_role=ActorRole.GP_REGISTRAR_TRAINEE,
        action_type=EhrActionType.VIEW_ATTACHMENT,
        target_attachment_name="RoI_Neuro_Report.pdf",
        event_iso_timestamp="2026-11-10T15:00:00+00:00",
    )
    res_a = ProbityForkEvaluator.evaluate(
        [post_view],
        consultation_iso="2026-11-10T10:30:00+00:00",
        clinician_role=ActorRole.GP_REGISTRAR_TRAINEE,
        verbal_claim_read_roi_report=True,
    )
    assert res_a.active_branch == "BRANCH_A_PROBITY_DISHONESTY"
    assert 81 in res_a.engaged_gmc_gmp_2024_paras and 82 in res_a.engaged_gmc_gmp_2024_paras
    assert res_a.performers_list_ro_target == TargetForum.FORUM_NIMDTA_REGISTRAR_RO
    assert res_a.uk_gdpr_art16_remedy == "FACTUAL_RECTIFICATION_ADDENDUM"

    # Branch B: prior VIEW_ATTACHMENT -> actual notice + SPPG RO for locum
    prior_view = EhrAuditLogEntry(
        log_row_id="r2",
        ehr_platform="VISION",
        user_id="u_locum",
        clinician_role=ActorRole.SESSIONAL_LOCUM_GP,
        action_type=EhrActionType.VIEW_ATTACHMENT,
        target_attachment_name="RoI_Neuro_Report.pdf",
        event_iso_timestamp="2026-11-10T09:15:00+00:00",
    )
    res_b = ProbityForkEvaluator.evaluate(
        [prior_view],
        consultation_iso="2026-11-10T10:30:00+00:00",
        clinician_role=ActorRole.SESSIONAL_LOCUM_GP,
        verbal_claim_read_roi_report=True,
    )
    assert res_b.active_branch == "BRANCH_B_ACTUAL_DISABILITY_KNOWLEDGE"
    assert res_b.performers_list_ro_target == TargetForum.FORUM_SPPG_PERFORMERS_RO
    assert res_b.uk_gdpr_art16_remedy == "SUPPLEMENTARY_NOTICE_OF_DISPUTE"


def test_extensionless_intake_bangor_forensics_views_and_packs(tmp_path: Path) -> None:
    assert resolve_case_id_alias("belfast_castle_park") == "bangor_castle_park_medical_redress"
    assert resolve_case_id_alias("belfast_dufferin_avenue") == "bangor_56_dufferin_avenue"
    assert resolve_case_id_alias("belfast_bangor_repo_tracked") == "bangor_shared_tenancy_and_council"

    # Synthetic vault containing extensionless belfast_road plain-text note
    vault_root = tmp_path / "dlithe_vault"
    belfast_dir = vault_root / "private_case_evidence" / "belfast"
    (belfast_dir / "castle_park").mkdir(parents=True)
    (belfast_dir / "dufferin_avenue").mkdir(parents=True)
    (belfast_dir / "bangor_repo_tracked").mkdir(parents=True)

    extless = belfast_dir / "belfast_road"
    extless.write_text("Synthetic disability speech accessibility harassment note.\n", encoding="utf-8")
    assert _is_extensionless_text_artifact(extless) is True
    assert any(p == extless for p, _ in _iter_case_files([extless]))

    (belfast_dir / "castle_park" / "guide.txt").write_text("Castle Park Medical synthetic fixture", encoding="utf-8")
    (belfast_dir / "dufferin_avenue" / "noise.txt").write_text("56 Dufferin Avenue synthetic fixture", encoding="utf-8")
    (belfast_dir / "bangor_repo_tracked" / "bangor.md").write_text("# Bangor Master Fixture", encoding="utf-8")

    db_path = vault_root / "test_private.duckdb"
    hydrate_private_case_studies(
        vault_root=vault_root,
        db_path=db_path,
        leabharlann_dr=tmp_path / "no_dr",
        gdrive_dr=tmp_path / "no_gdrive",
        include_sibling_folders=False,
    )

    # Verify clinical_forensics Views A & B against synthetic Double-Bind sequence
    con = duckdb.connect(str(db_path))
    try:
        init_clinical_forensics_schema(con)
        con.execute(
            """
            INSERT INTO clinical_forensics.communication_artifacts VALUES
            ('a0', 'bangor_castle_park_medical_redress', 'SMS', 'GP_PARTNER', '2026-11-01T09:00:00Z', 'REGISTERED_CONFIRMED', FALSE, FALSE, NULL, 'registered', 'sha0'),
            ('a1', 'bangor_castle_park_medical_redress', 'SMS', 'RECEPTION_ADMIN', '2026-11-01T12:00:00Z', 'CONDITIONAL_PAPER_DEMANDED', FALSE, TRUE, NULL, 'bring paper', 'sha1'),
            ('a3', 'bangor_castle_park_medical_redress', 'SMS', 'PRACTICE_MANAGER', '2026-11-14T10:00:00Z', 'ROUTINE_APPOINTMENT_OFFERED', TRUE, FALSE, NULL, 'appt offer', 'sha3')
            """
        )
        con.execute(
            """
            INSERT INTO clinical_forensics.timeline_events VALUES
            ('e2', 'bangor_castle_park_medical_redress', '2026-11-10T10:30:00Z', 'ACUTE_SEIZURE_REFUSAL', TRUE, TRUE, FALSE, '["COGNITIVE_REFLEX_EPILEPSY"]')
            """
        )
        row_a = con.execute("SELECT sch5_para21_defence_contradicted, CAST(dda_s25_county_court_hard_deadline AS VARCHAR) FROM clinical_forensics.v_gms_double_bind_and_sch5_para21_defeat").fetchone()
        assert row_a is not None
        assert row_a[0] is True
        assert row_a[1][:10] == "2027-05-09"
        row_b = con.execute("SELECT regulatory_fork_outcome FROM clinical_forensics.v_ehr_probity_fork_audit").fetchone()
        assert row_b is not None
        assert row_b[0] == "BRANCH_A_GMC_GMP2024_PARAS_81_82_PROBITY_BREACH"
    finally:
        con.close()

    forensics_res = run_bangor_clinical_forensics(db_path=db_path, graph_output_path=tmp_path / "graph.json")
    assert forensics_res["mchp_compartment_b_safe"] is True
    assert forensics_res["bangor_artifact_counts"]["bangor_13_belfast_road"] == 1

    packs_res = build_bangor_cluster_representation_packs(db_path=db_path, output_root=tmp_path / "packs")
    assert len(packs_res["packs_written"]) == len(BANGOR_CASE_IDS)
    comp_b_path = tmp_path / "packs" / "bangor_castle_park_medical_redress" / "compartments" / "compartment_b_mchp_sppg_nipso_linted.md"
    assert comp_b_path.is_file()
    assert deterministic_mchp_lint(comp_b_path.read_text(encoding="utf-8"), TargetForum.FORUM_PRACTICE_MCHP_STAGE1_2) == []
    assert Path(packs_res["master_dossier_path"]).is_file()
    assert json.loads((tmp_path / "graph.json").read_text(encoding="utf-8"))["spec_id"] == "BLIP-NI-2026-014"

    # Verify ADK agent & procedural tracks registered
    agent = get_litigation_agent("ni_healthcare_redress_strategist")
    assert agent.zero_egress is True and agent.auto_submit_enabled is False
    for track_id in (
        "ni_gms_primary_care_mchp_sppg_nipso",
        "ni_dda_1995_part3_healthcare_county_court",
        "ni_shared_tenancy_stalking_acoustic_harassment",
        "ni_cta_welfare_and_nihe_unblocking",
    ):
        assert track_id in APPLICATION_PROCEDURAL_TRACKS
