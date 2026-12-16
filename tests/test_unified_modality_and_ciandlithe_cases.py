"""Tests for Unified Modality Substrate, Two-Zone Deep Research Clearance & Ciandlithe Private Case Engine."""
from __future__ import annotations

from pathlib import Path

from cianfhoghlaim.dlt_common.modality_substrate import (
    ArtifactModality,
    ClearanceZone,
    ContextDomain,
    classify_clearance_and_domains,
    detect_modality,
)
from dlt_sources.raw_files.email_correspondence import split_printed_email_pdf_text
from sruth.ciandlithe.case_studies.private_case_engine import (
    export_case_evidence_schedule,
    get_private_case_detail,
    hydrate_private_case_studies,
    list_private_case_studies,
    save_case_hitl_annotation,
)


def test_two_zone_clearance_gate_fails_closed_on_personal_and_vault_paths() -> None:
    # 1. Explicit public thematic Deep Research in leabharlann -> PUBLIC
    pub_zone, _, pub_domains = classify_clearance_and_domains(
        Path("/Users/cianmacandeisigh/dev/leabharlann/gemini_deep_research/culture/celtic_language_digital_revitalization_strategy.pdf"),
        title="Celtic Language Digital Revitalization Strategy",
    )
    assert pub_zone == ClearanceZone.PUBLIC
    assert ContextDomain.TUATHA_CULTURE in pub_domains

    # 2. Personal legal/university/disability PDF in leabharlann -> PRIVATE_VAULT
    for p in (
        "/Users/cianmacandeisigh/dev/leabharlann/gemini_deep_research/law/challenging_university_rejection_and_ombudsman_decision.pdf",
        "/Users/cianmacandeisigh/dev/leabharlann/gemini_deep_research/medical/medical_records/notes.pdf",
        "/Users/cianmacandeisigh/dev/leabharlann/gemini_deep_research/medical/understate_disability.pdf",
        "/Users/cianmacandeisigh/dev/stedding/dlithe_vault/private_case_evidence/university_of_galway/Outlook.pdf",
        "/Users/cianmacandeisigh/dev/stedding/deep_research/gdrive_exports/my_research.md",
    ):
        zone, _, _ = classify_clearance_and_domains(Path(p))
        assert zone == ClearanceZone.PRIVATE_VAULT, f"Expected PRIVATE_VAULT for {p}"

    # 3. Body-level case ID override forces PRIVATE_VAULT even on allowlisted filename
    override_zone, reason, _ = classify_clearance_and_domains(
        Path("/Users/cianmacandeisigh/dev/leabharlann/gemini_deep_research/politics/stv_election_modeling_centrist_victory_path.pdf"),
        text_sample="Confidential reference OMB-152443-V2W8R5 included in body.",
    )
    assert override_zone == ClearanceZone.PRIVATE_VAULT
    assert reason == "personal_case_id_detected_in_body"


def test_printed_email_pdf_multi_turn_splitter_chronology() -> None:
    sample_pdf_text = """From: Dean of Students <deanofstudents@universityofgalway.ie>
Sent: Tuesday, 11 July 2025 14:22
To: student@universityofgalway.ie
Subject: Re: INT:2025:0305 QA611 Student Complaints Procedure

Following up regarding case INT:2025:0305 and Equal Status Acts reasonable accommodation.

From: Student <student@universityofgalway.ie>
Sent: Monday, 10 July 2025 09:15
To: deanofstudents@universityofgalway.ie
Subject: INT:2025:0305 QA611 Student Complaints Procedure

Please review my medical disability documentation under QA611 and Universities Act 1997.
"""
    turns = split_printed_email_pdf_text(
        sample_pdf_text,
        source_path="/tmp/Outlook.pdf",
        source_file_name="Outlook.pdf",
        page_count=2,
    )
    assert len(turns) == 2
    # Sorted chronologically oldest -> newest
    assert turns[0].sent_at_iso is not None and turns[0].sent_at_iso.startswith("2025-07-10")
    assert turns[1].sent_at_iso is not None and turns[1].sent_at_iso.startswith("2025-07-11")
    assert "INT:2025:0305" in turns[0].case_references
    assert "QA611" in turns[0].case_references
    assert turns[1].is_institutional is True
    assert detect_modality(Path("/tmp/Outlook.pdf"), text_sample=sample_pdf_text) == ArtifactModality.EMAIL_CORRESPONDENCE


def test_private_case_engine_end_to_end_isolated_fixture(tmp_path: Path) -> None:
    vault = tmp_path / "dlithe_vault"
    dean_dir = vault / "private_case_evidence" / "university_of_galway" / "university_of_galway_educational_malpractice" / "dean_of_students_case"
    dean_dir.mkdir(parents=True)
    (dean_dir / "PSA_email_INT_2025_0305.eml").write_text(
        "From: psa@universityofgalway.ie\n"
        "To: student@universityofgalway.ie\n"
        "Date: Fri, 11 Jul 2025 11:00:00 +0000\n"
        "Subject: INT:2025:0305 Student Review\n\n"
        "Reference QA611 and Equal Status Acts.\n",
        encoding="utf-8",
    )
    health_dir = vault / "health"
    health_dir.mkdir(parents=True)
    (health_dir / "cian_disability_2627.txt").write_text("Disability accommodation summary.", encoding="utf-8")

    dr_dir = tmp_path / "leabharlann_dr" / "law"
    dr_dir.mkdir(parents=True)
    (dr_dir / "challenging_university_rejection_and_ombudsman_decision.md").write_text("# Research\nOmbudsman & QA611.", encoding="utf-8")

    db_path = tmp_path / "cases.duckdb"
    res = hydrate_private_case_studies(
        vault_root=vault,
        db_path=db_path,
        leabharlann_dr=tmp_path / "leabharlann_dr",
        gdrive_dr=tmp_path / "gdrive_none",
    )
    assert res["ok"] is True
    assert res["clearance_zone"] == "PRIVATE_VAULT"
    assert res["zero_cloud_llm_calls"] is True
    assert res["total_email_turns"] >= 1
    assert res["total_deep_research_links"] >= 1

    listing = list_private_case_studies(db_path=db_path)
    assert listing["ok"] is True
    assert any(c["case_id"] == "uog_dean_of_students_and_mgo" for c in listing["cases"])

    detail = get_private_case_detail("uog_dean_of_students_and_mgo", db_path=db_path)
    assert detail["ok"] is True
    assert len(detail["email_chronology"]) == 1
    assert len(detail["deep_research_links"]) >= 1

    ann = save_case_hitl_annotation(
        case_id="uog_dean_of_students_and_mgo",
        artifact_id=detail["artifacts"][0]["artifact_id"],
        verified_event_date="2025-07-11",
        actor_role="Dean of Students",
        breach_tags=["QA611 Procedural Breach"],
        disability_context_linked=True,
        db_path=db_path,
    )
    assert ann["ok"] is True

    sched = export_case_evidence_schedule(
        case_id="uog_dean_of_students_and_mgo",
        db_path=db_path,
        output_dir=tmp_path / "schedules",
    )
    assert sched["ok"] is True
    assert Path(sched["markdown_path"]).is_file()
