"""Tests for intranational British Isles cyber lessons & hidden-worksheet PII scrubber."""

from __future__ import annotations

import io
import zipfile

import pytest

from sruth.cianchosaint.dlt_sources.cianchosaint.cyber_defence import (
    assert_british_isles_url_allowlisted,
    audit_spreadsheet_or_csv_for_hidden_pii,
    british_isles_cyber_lessons,
)


def _make_xlsx_bytes(*, sheet_state: str = "visible", shared_strings: str = "Total,Summary") -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "xl/workbook.xml",
            f'<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            f'<sheets><sheet name="StaffRoster" sheetId="1" state="{sheet_state}"/></sheets>'
            f"</workbook>",
        )
        zf.writestr(
            "xl/sharedStrings.xml",
            f'<sst><si><t>{shared_strings}</t></si></sst>',
        )
    return buf.getvalue()


def test_all_british_isles_cyber_lessons_allowlisted() -> None:
    rows = list(british_isles_cyber_lessons(use_local_scrapes=True))
    assert len(rows) >= 5
    for row in rows:
        assert row["osint_ceiling_enforced"] is True
        assert len(row["custody_sha256"]) == 64
        assert_british_isles_url_allowlisted(row["source_url"])

    with pytest.raises(PermissionError):
        assert_british_isles_url_allowlisted("https://unapproved.example.com/")


def test_psni_style_veryhidden_sheet_and_roster_pii_blocked() -> None:
    clean = _make_xlsx_bytes(sheet_state="visible", shared_strings="Year,Incidents,Category")
    res_clean = audit_spreadsheet_or_csv_for_hidden_pii(clean, "annual_summary.xlsx")
    assert res_clean["safe_to_release"] is True

    leaked = _make_xlsx_bytes(sheet_state="veryHidden", shared_strings="Surname,Rank,Unit Location,Collar No")
    res_leaked = audit_spreadsheet_or_csv_for_hidden_pii(leaked, "foi_response.xlsx")
    assert res_leaked["safe_to_release"] is False
    assert "StaffRoster (veryHidden)" in res_leaked["hidden_sheets"]
    codes = {f["code"] for f in res_leaked["findings"]}
    assert "HIDDEN_WORKSHEET_DETECTED" in codes
    assert "SENSITIVE_PERSONNEL_MARKERS" in codes


def test_csv_personnel_headers_blocked() -> None:
    csv_bad = b"surname,forename,collar_no,unit_location\nDoe,Jane,12345,Belfast\n"
    res = audit_spreadsheet_or_csv_for_hidden_pii(csv_bad, "export.csv")
    assert res["safe_to_release"] is False
    assert res["findings"][0]["code"] == "SENSITIVE_CSV_HEADERS"
