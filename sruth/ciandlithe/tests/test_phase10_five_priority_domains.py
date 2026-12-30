"""Phase 10 Verification Suite — Five Priority Domains (`HSE`, `QUB`/`NUIG`, Bangor, `NIHE`, `eric_case`)."""
from __future__ import annotations

import json
from pathlib import Path

import duckdb

from sruth.ciandlithe.case_studies.case_statistical_planner import _default_track_for_case
from sruth.ciandlithe.case_studies.five_domain_dossier_builder import build_five_domain_master_dossiers
from sruth.ciandlithe.case_studies.five_domain_forensics_engine import run_five_domain_forensics
from sruth.ciandlithe.case_studies.litigation_reference_models import APPLICATION_PROCEDURAL_TRACKS
from sruth.ciandlithe.case_studies.messaging_chat_parser import (
    parse_messaging_exports,
    parse_telegram_json_file,
    parse_whatsapp_txt_file,
)
from sruth.ciandlithe.case_studies.multimodal_extractor import (
    extract_text_note_multimodal_spans,
)
from sruth.ciandlithe.case_studies.private_case_engine import (
    CURATED_CASE_PROFILES,
    DOMAIN_PILLAR_CASE_MAP,
    _init_schema,
    hydrate_private_case_studies,
    reconcile_canonical_catalog_and_spans,
)


def test_five_domain_profiles_and_statutory_tracks() -> None:
    assert "roi_hse_clinical_negligence_and_family_iatrogenic_harm" in CURATED_CASE_PROFILES
    assert "ni_hsc_rvh_bch_clinical_malpractice" in CURATED_CASE_PROFILES
    assert set(DOMAIN_PILLAR_CASE_MAP.keys()) == {
        "medical_malpractice",
        "educational_malpractice",
        "bangor_cluster",
        "nihe_housing",
        "cross_border_eric_threat_and_contract",
    }
    for track_id in (
        "roi_hse_clinical_negligence_high_court",
        "ni_higher_education_sendo_pid_nipso",
        "roi_higher_education_equal_status_ombudsman_jr",
        "ni_nihe_licensee_homelessness_dda_jr",
        "cross_border_galway_london_belfast_harassment_and_contract",
    ):
        assert track_id in APPLICATION_PROCEDURAL_TRACKS

    assert _default_track_for_case("roi_hse_clinical_negligence_and_family_iatrogenic_harm", "IE") == "roi_hse_clinical_negligence_high_court"
    assert _default_track_for_case("qub_equality_act_nipso", "UK-NIR") == "ni_higher_education_sendo_pid_nipso"
    assert _default_track_for_case("uog_dean_of_students_and_mgo", "IE") == "roi_higher_education_equal_status_ombudsman_jr"
    assert _default_track_for_case("belfast_nihe_homelessness_intimidation", "UK-NIR") == "ni_nihe_licensee_homelessness_dda_jr"
    assert _default_track_for_case("eric_employer_breach", "CROSS_BORDER_NI_ROI") == "cross_border_galway_london_belfast_harassment_and_contract"


def test_whatsapp_and_telegram_parsers_track_isolation(tmp_path: Path) -> None:
    wa = tmp_path / "whatsapp_chat_text" / "_chat.txt"
    wa.parent.mkdir(parents=True)
    wa.write_text(
        "[12/09/2024, 21:15:00] PartyA: We agreed 10% equity split on the smart contract repo.\n"
        "[14/09/2024, 02:30:10] PartyB: Watch your back, threat to life in London <attached: PTT-001.opus>\n",
        encoding="utf-8",
    )
    wa_rows = parse_whatsapp_txt_file(wa, case_id="eric_employer_breach")
    assert len(wa_rows) == 2
    assert wa_rows[0]["track_isolation"] == "CIVIL_CONTRACT_QUANTUM_MERUIT"
    assert wa_rows[0]["safety_hold"] is False
    assert wa_rows[1]["track_isolation"] == "CRIMINAL_HOLD"
    assert wa_rows[1]["safety_hold"] is True
    assert wa_rows[1]["attachment_ref"] == "PTT-001.opus"
    assert "London" in json.loads(wa_rows[1]["location_hints_json"])

    tg = tmp_path / "Telegram Desktop" / "result.json"
    tg.parent.mkdir(parents=True)
    tg.write_text(
        json.dumps(
            {
                "messages": [
                    {"type": "message", "date": "2024-03-01T10:00:00", "from": "Alice", "text": "Shared github repo in Galway"},
                ]
            }
        ),
        encoding="utf-8",
    )
    tg_rows = parse_telegram_json_file(tg, case_id="eric_employer_breach")
    assert len(tg_rows) == 1
    assert tg_rows[0]["track_isolation"] == "CIVIL_CONTRACT_QUANTUM_MERUIT"


def test_shadow_span_rekey_forensics_and_five_domain_dossiers(tmp_path: Path) -> None:
    vault = tmp_path / "dlithe_vault"
    eric_dir = vault / "private_case_evidence" / "eric_case" / "whatsapp_chat_text"
    eric_dir.mkdir(parents=True)
    (eric_dir / "_chat.txt").write_text(
        "[01/05/2024, 12:00:00] Dev: Let's share the contract repo in Galway.\n",
        encoding="utf-8",
    )
    hse_dir = vault / "health" / "disability_allowance_application_26" / "hse"
    hse_dir.mkdir(parents=True)
    (hse_dir / "hse_direct_note.txt").write_text("Synthetic direct HSE record.", encoding="utf-8")
    sib_dir = vault / "private_case_evidence" / "university_of_galway"
    sib_dir.mkdir(parents=True)
    (sib_dir / "brother_misdiagnosis_malpractice_grievous_bodily_harm_2017_2026.pdf").write_bytes(b"%PDF-1.4\n")

    db_path = vault / "ciandlithe_private_cases.duckdb"
    hydrate_private_case_studies(
        vault_root=vault,
        db_path=db_path,
        leabharlann_dr=tmp_path / "no_dr",
        gdrive_dr=tmp_path / "no_gd",
        include_sibling_folders=False,
    )

    con = duckdb.connect(str(db_path))
    try:
        _init_schema(con)
        # Seed shadow catalog row + orphaned span under case_eric_case
        con.execute(
            "INSERT OR REPLACE INTO ciandlithe_private.case_studies_catalog "
            "(case_id, title, jurisdiction, institution, summary, statutes_json, artifact_count, email_turn_count, "
            "deep_research_link_count, disability_link_count, legacy_labels_imported, clearance_zone, updated_at_utc) "
            "VALUES ('case_eric_case', 'Shadow', 'IE', 'X', 'X', '[]', 1, 0, 0, 0, 0, 'PRIVATE_VAULT', '2026-12-30T00:00:00Z')"
        )
        con.execute(
            "INSERT INTO ciandlithe_private.case_multimodal_spans VALUES "
            "('sp_orphan_1', 'a1', 'case_eric_case', 'sha1', 'text_note', 1, NULL, NULL, NULL, 0,0,1,1, 'orphan span', 'local', 1.0, FALSE, '2026-12-30T00:00:00Z')"
        )
        rec = reconcile_canonical_catalog_and_spans(con)
        assert rec["rekeyed_spans"] == 1
        assert rec["pruned_shadow_catalog_rows"] == 1
        cnt = con.execute("SELECT COUNT(*) FROM ciandlithe_private.case_multimodal_spans WHERE case_id = 'eric_employer_breach'").fetchone()
        assert cnt and cnt[0] == 1
    finally:
        con.close()

    spans = extract_text_note_multimodal_spans(
        eric_dir / "_chat.txt", artifact_id="a_wa", case_id="eric_employer_breach", sha256="sha_wa"
    )
    assert len(spans) == 1

    msg_res = parse_messaging_exports(db_path=db_path, vault_root=vault)
    assert msg_res["messages_indexed"] == 1

    for_res = run_five_domain_forensics(db_path=db_path)
    assert for_res["standing_rows_written"] >= 2
    assert for_res["contradiction_chains_written"] == 7
    assert for_res["safeguarding_alerts_written"] == 8

    dos_res = build_five_domain_master_dossiers(db_path=db_path, output_root=tmp_path / "domains")
    assert dos_res["dossiers_written"] == 5
    assert dos_res["sar_packets_written"] == 4
    assert Path(dos_res["roadmap_path"]).is_file()
