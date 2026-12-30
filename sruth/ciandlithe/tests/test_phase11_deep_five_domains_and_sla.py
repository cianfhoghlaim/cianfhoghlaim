"""Phase 11 Verification Suite — Deep Five-Domain Extraction, `12/12` SLA & 8-Section Proceeding Plans."""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

import duckdb
import pymupdf as fitz

from sruth.ciandlithe.case_studies.av_forensic_prober import probe_vault_av_exhibits
from sruth.ciandlithe.case_studies.email_iso_backfill import backfill_email_iso_dates
from sruth.ciandlithe.case_studies.five_domain_dossier_builder import build_five_domain_master_dossiers
from sruth.ciandlithe.case_studies.five_domain_forensics_engine import run_five_domain_forensics
from sruth.ciandlithe.case_studies.messaging_chat_parser import parse_instagram_json_capture
from sruth.ciandlithe.case_studies.multimodal_extractor import (
    extract_pdf_local_fast_spans,
    extract_structured_file_spans,
)
from sruth.ciandlithe.case_studies.private_case_engine import _init_schema


def _make_minimal_xlsx(path: Path) -> None:
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr(
            "xl/sharedStrings.xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            "<si><t>Contract Deliverable</t></si><si><t>10 Percent Split</t></si></sst>",
        )
        zf.writestr(
            "xl/worksheets/sheet1.xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<sheetData><row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c></row></sheetData>'
            "</worksheet>",
        )


def test_structured_json_csv_xlsx_and_fast_pdf_spans(tmp_path: Path) -> None:
    jpath = tmp_path / "spec.json"
    jpath.write_text(json.dumps({"agreement": "shared smart contract repo", "city": "Galway"}), encoding="utf-8")
    jspans = extract_structured_file_spans(jpath, artifact_id="a_j", case_id="eric_employer_breach", sha256="sha_j")
    assert len(jspans) == 1 and "shared smart contract repo" in jspans[0].text_content

    cpath = tmp_path / "ledger.csv"
    cpath.write_text("date,milestone\n2024-03-01,Initial Solidity Audit\n", encoding="utf-8")
    cspans = extract_structured_file_spans(cpath, artifact_id="a_c", case_id="eric_employer_breach", sha256="sha_c")
    assert len(cspans) == 1 and "Initial Solidity Audit" in cspans[0].text_content

    xpath = tmp_path / "schedule.xlsx"
    _make_minimal_xlsx(xpath)
    xspans = extract_structured_file_spans(xpath, artifact_id="a_x", case_id="eric_employer_breach", sha256="sha_x")
    assert len(xspans) == 1 and "Contract Deliverable | 10 Percent Split" in xspans[0].text_content

    ppath = tmp_path / "sample.pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Synthetic HSE clinical negligence medical record note for Dunne audit.")
    doc.save(str(ppath))
    doc.close()
    pspans = extract_pdf_local_fast_spans(ppath, artifact_id="a_p", case_id="roi_hse_clinical_negligence_and_family_iatrogenic_harm", sha256="sha_p")
    assert len(pspans) == 1 and "Dunne audit" in pspans[0].text_content

    ig_path = tmp_path / "eric_instagram_sept_2024" / "capture.json"
    ig_path.parent.mkdir(parents=True)
    ig_path.write_text(json.dumps({"messages": [{"sender_name": "Peer", "timestamp_ms": 1726358400000, "content": "Threat to life warning in London"}]}), encoding="utf-8")
    ig_rows = parse_instagram_json_capture(ig_path, case_id="eric_employer_breach")
    assert len(ig_rows) == 1 and ig_rows[0]["track_isolation"] == "CRIMINAL_HOLD"


def test_multiline_email_iso_backfill_av_prober_and_8_section_dossiers(tmp_path: Path) -> None:
    db_path = tmp_path / "vault.duckdb"
    opus_file = tmp_path / "PTT-20240914-WA0009.opus"
    opus_file.write_bytes(b"OggS\x00\x02dummy_opus")

    con = duckdb.connect(str(db_path))
    try:
        _init_schema(con)
        con.execute(
            "INSERT INTO ciandlithe_private.case_evidence_artifacts VALUES "
            "('av_1', 'eric_employer_breach', 'audio', 'PTT-20240914-WA0009.opus', ?, 'sha_opus_123456', 'visual_av_exhibit', '.opus', 16, 1, '[]', '[]', '', '2026-12-30T00:00:00Z')",
            [str(opus_file)],
        )
        # 1) Non-email software repo template (should be purged)
        # 2) Wrapped multiline Sent:\n14 October 2025 11:23 in body_excerpt
        # 3) Sibling turn in same PDF inheriting verified dated sibling anchor
        con.execute(
            """
            INSERT INTO ciandlithe_private.case_email_chronology VALUES
            ('t_tmpl', 'eric_employer_breach', 'a0', 'repo', '/tmp/swagger.html', 'swagger.html', 'html_email_capture', 0, '', '', '', '', '[]', '', NULL, 'swagger ui', 10, '[]', '[]', FALSE),
            ('t_wrap', 'roi_hse_clinical_negligence_and_family_iatrogenic_harm', 'a1', 'hse', '/tmp/15.pdf', '15.pdf', 'printed_email_pdf', 0, 'records', 'Re: records', 'patient@example.org', 'example.org', '[]', 'Sent:', NULL, 'Sent:\n14 October 2025 11:23\nTo: Claddagh', 45, '[]', '[]', FALSE),
            ('t_sib_dated', 'uog_dean_of_students_and_mgo', 'a2', 'uog', '/tmp/thread.pdf', 'thread.pdf', 'printed_email_pdf', 0, 'qa611', 'QA611', 'dean@universityofgalway.ie', 'universityofgalway.ie', '[]', '2025-07-01', '2025-07-01T20:04:00+00:00', 'top msg', 10, '[]', '[]', TRUE),
            ('t_sib_undated', 'uog_dean_of_students_and_mgo', 'a2', 'uog', '/tmp/thread.pdf', 'thread.pdf', 'printed_email_pdf', 1, 'qa611', 'Re: QA611', 'student@example.org', 'example.org', '[]', 'From:', NULL, 'quoted reply without date line', 30, '[]', '[]', FALSE)
            """
        )
    finally:
        con.close()

    bf = backfill_email_iso_dates(db_path)
    assert bf["purged_non_email_html_templates"] == 1
    assert bf["undated_after"] == 0
    assert bf["iso_fill_pct_after"] == 100.0

    av_res = probe_vault_av_exhibits(db_path=db_path)
    assert av_res["av_files_probed"] == 1

    run_five_domain_forensics(db_path=db_path)
    dos_res = build_five_domain_master_dossiers(db_path=db_path, output_root=tmp_path / "domains")
    assert dos_res["dossiers_written"] == 5

    for fname in (
        "01_MEDICAL_MALPRACTICE_HSE_AND_NI_HSC_DOSSIER.md",
        "02_EDUCATIONAL_MALPRACTICE_QUB_AND_NUIG_DOSSIER.md",
        "03_BANGOR_CASTLE_COURT_13_BELFAST_RD_56_DUFFERIN_DOSSIER.md",
        "04_NIHE_HOMELESSNESS_LICENSEE_AND_DDA_S21D_DOSSIER.md",
        "05_ERIC_CASE_GALWAY_LONDON_BELFAST_DUAL_TRACK_DOSSIER.md",
    ):
        txt = (tmp_path / "domains" / fname).read_text(encoding="utf-8")
        for sec_no in range(1, 9):
            assert f"## Section {sec_no} —" in txt, f"Missing Section {sec_no} in {fname}"
