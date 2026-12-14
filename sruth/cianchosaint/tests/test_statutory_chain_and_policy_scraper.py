"""Tests for the 7-stage UK/NI/ROI statutory chain, Firecrawl-free policy scraper, and citizen photo intake."""
from __future__ import annotations

import asyncio
from pathlib import Path

import duckdb
import pytest
from PIL import Image
from sruth.cianchosaint.agents.cianchosaint.tools.road_traffic_report_tools import (
    explain_statutory_investigation_chain,
    ingest_citizen_photo_incident,
)
from sruth.cianchosaint.dlt_sources.road_safety.official_policy_scraper import (
    OFFICIAL_STATUTORY_SOURCES,
    ingest_official_policing_policies,
    search_official_policing_policies,
    validate_official_policy_url,
)
from sruth.cianchosaint.dlt_sources.road_safety.statutory_investigation_chain import (
    build_statutory_investigation_roadmap,
    classify_witness_description_offences,
)


def test_official_policy_url_allowlist_enforced() -> None:
    """Allowlist accepts official UK/NI/ROI/EU domains and rejects social media or arbitrary domains."""
    for ok_url in (
        "https://www.psni.police.uk/about-us/our-publications-and-reports/cross-border-policing-strategy",
        "https://www.garda.ie/en/trafficwatchreport/",
        "https://www.legislation.gov.uk/ukpga/2018/9/contents",
        "https://www.irishstatutebook.ie/eli/2011/act/22/section/15/enacted/en/html",
        "https://eur-lex.europa.eu/eli/reg/2023/1543/oj",
    ):
        assert validate_official_policy_url(ok_url) == ok_url

    for blocked_url in (
        "https://www.facebook.com/groups/example",
        "https://www.instagram.com/explore/",
        "https://t.me/some_channel",
        "https://evil.example.org/scrape",
        "ftp://www.psni.police.uk/file",
    ):
        with pytest.raises(ValueError, match="OFFICIAL_POLICY_ALLOWED_DOMAINS|http"):
            validate_official_policy_url(blocked_url)


def test_firecrawl_free_policy_scraper_duckdb_and_lancedb(tmp_path: Path) -> None:
    """Offline digest ingestion populates DuckDB `official_policing_policies` and LanceDB hybrid search."""
    summary = ingest_official_policing_policies(vault_dir=tmp_path, live_fetch=False)
    assert summary["policies_ingested"] == len(OFFICIAL_STATUTORY_SOURCES)
    assert summary["policies_ingested"] >= 14
    assert summary["firecrawl_used"] is False
    assert summary["osint_allowlist_enforced"] is True

    con = duckdb.connect(str(tmp_path / "cianchosaint_road_lakehouse.duckdb"), read_only=True)
    try:
        cnt = con.execute("SELECT COUNT(*) FROM road_safety.official_policing_policies").fetchone()[0]
        assert cnt == len(OFFICIAL_STATUTORY_SOURCES)
    finally:
        con.close()

    hits = search_official_policing_policies(
        "EU e-Evidence Regulation laser pointer cross-border PSNI Garda",
        vault_dir=tmp_path,
        limit=5,
    )
    assert len(hits) >= 1
    hit_ids = {h["policy_id"] for h in hits}
    assert any(
        pid in hit_ids
        for pid in {
            "eu_e_evidence_regulation_2023_1543",
            "uk_laser_misuse_vehicles_act_2018",
            "psni_garda_cross_border_strategy_2025_2027",
        }
    )


def test_statutory_investigation_roadmap_uk_ni_roi() -> None:
    """7-stage statutory roadmap accurately differentiates UK-ENG, UK-NIR (PSNI), and IE (Garda) and stops public at Stage 0."""
    offences = classify_witness_description_offences(
        "Green laser pointer shone from inside vehicle speeding past school in convoy"
    )
    assert "LASER_POINTER_FROM_VEHICLE" in offences
    assert "SCHOOL_ZONE_SPEEDING" in offences
    assert "COORDINATED_STREET_RACING_OR_CONVOY" in offences

    eng = build_statutory_investigation_roadmap("UK-ENG", offence_types=offences)
    ni = build_statutory_investigation_roadmap("UK-NIR", offence_types=offences, cross_border=True)
    roi = build_statutory_investigation_roadmap("IE", offence_types=offences, cross_border=True)

    for roadmap in (eng, ni, roi):
        assert roadmap["osint_ceiling_enforced"] is True
        assert roadmap["public_citizen_stops_at_stage"] == 0
        assert len(roadmap["stages"]) == 7
        assert roadmap["stages"][0]["lawful_for_public"] is True
        assert all(s["lawful_for_public"] is False for s in roadmap["stages"][1:])

    eng_blob = " ".join(s["statutory_authority"] + " " + s["operational_mechanism"] for s in eng["stages"])
    assert "172" in eng_blob
    assert "Laser Misuse (Vehicles) Act 2018" in eng_blob
    assert "PACE 1984" in eng_blob
    assert "Overseas Production Orders" in eng_blob

    ni_blob = " ".join(s["statutory_authority"] + " " + s["operational_mechanism"] for s in ni["stages"])
    assert "177" in ni_blob
    assert "PACE (Northern Ireland) Order 1989" in ni_blob
    assert "McCullough Review" in ni_blob
    assert "Cross-Border Policing Strategy" in ni_blob

    roi_blob = " ".join(s["statutory_authority"] + " " + s["operational_mechanism"] for s in roi["stages"])
    assert "NVDF" in roi_blob
    assert "107" in roi_blob
    assert "s.13 NFOAPA" in roi_blob
    assert "Section 15" in roi_blob
    assert "2023/1543" in roi_blob


def test_adk_citizen_photo_intake_and_statutory_explain_tools(tmp_path: Path) -> None:
    """End-to-end ADK tools generalise a citizen photo + laser description and never auto-submit."""
    # Seed policy index in tmp_path so citations resolve
    ingest_official_policing_policies(vault_dir=tmp_path, live_fetch=False)

    img_path = tmp_path / "citizen_laser_evidence.jpg"
    Image.new("RGB", (640, 480), color=(30, 40, 50)).save(img_path, format="JPEG")

    intake = asyncio.run(
        ingest_citizen_photo_incident(
            photo_path=str(img_path),
            witness_description=(
                "Silver hatchback reg AAZ 1234 shone a green laser pointer from the passenger window "
                "with daytime fog lights blaring near Bangor."
            ),
            jurisdiction_override="UK-NIR",
            use_apple_vision=False,
            vault_dir_override=str(tmp_path),
        )
    )
    assert intake["auto_submitted"] is False
    assert intake["analyst_review_required"] is True
    assert intake["osint_ceiling_enforced"] is True
    assert intake["public_citizen_stops_at_stage"] == 0
    assert intake["target_police_force"] == "PSNI"
    assert intake["plate_text_normalized"] == "AAZ1234"
    assert intake["laser_pointer_involved"] is True
    assert intake["severity"] == "CRITICAL_ENDANGERMENT"
    assert Path(intake["saved_json_path"]).is_file()
    assert Path(intake["saved_markdown_path"]).is_file()

    # Verify DuckDB persistence
    con = duckdb.connect(str(tmp_path / "cianchosaint_road_lakehouse.duckdb"), read_only=True)
    try:
        row = con.execute(
            "SELECT incident_id, target_police_force, plate_text_normalized, laser_pointer_involved "
            "FROM road_safety.citizen_incident_reports WHERE incident_id = ?",
            [intake["incident_id"]],
        ).fetchone()
        assert row is not None
        assert row[1] == "PSNI"
        assert row[2] == "AAZ1234"
        assert row[3] is True
    finally:
        con.close()

    explained = asyncio.run(
        explain_statutory_investigation_chain(
            jurisdiction_code="IE",
            witness_description="Laser pointer shone from vehicle speeding down Shantalla Road school zone",
            cross_border=True,
            vault_dir_override=str(tmp_path),
        )
    )
    assert explained["jurisdiction_code"] == "IE"
    assert explained["public_citizen_stops_at_stage"] == 0
    assert len(explained["official_policy_hits"]) >= 1
