"""Tests for Photo/Plate/Civic HITL Workbench, Municipal Report Routing, NI/ROI Policing PDFs & All-Ulster Spatial Map."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import duckdb
import pytest
from observability.document_render_service import resolve_safe_document_path
from PIL import Image
from sruth.cianchosaint.dlt_sources.road_safety.catalog import build_first_pass_photo_catalog
from sruth.cianchosaint.dlt_sources.road_safety.photo_hitl_and_civic_reports import (
    generate_civic_defect_report_draft,
    list_photo_triage_queue,
    resolve_municipal_or_utility_authority,
    save_photo_human_annotation,
)
from sruth.cianchosaint.dlt_sources.road_safety.ulster_geospatial_case_study import (
    ULSTER_ADMIN_UNITS,
    build_ulster_geospatial_bundle,
)
from sruth.cianchosaint.scripts.hydrate_ulster_policing_and_civic_pdfs import (
    hydrate_ulster_policing_and_civic_pdfs,
)


def test_full_catalog_hitl_annotation_and_municipal_routing(tmp_path: Path) -> None:
    """Catalogs optical + screenshot photos, persists confirmed plates & custom civic tags, and drafts council reports."""
    src_dir = tmp_path / "iphone_sample"
    src_dir.mkdir()
    vault_dir = tmp_path / "vault"

    img_jpg = src_dir / "IMG_1001.JPG"
    img_png = src_dir / "IMG_1002.PNG"
    Image.new("RGB", (640, 480), color=(40, 60, 80)).save(img_jpg, format="JPEG")
    Image.new("RGB", (640, 480), color=(80, 40, 60)).save(img_png, format="PNG")

    cat_summary = build_first_pass_photo_catalog(
        source_dir=src_dir,
        source_library_id="test_iphone",
        vault_dir=vault_dir,
        optical_only=False,
        write_hive_parquet=False,
    )
    assert cat_summary["total_cataloged"] == 2

    queue = list_photo_triage_queue(vault_dir=vault_dir, optical_only=False)
    assert queue["total_catalog_photos"] == 2
    media_id = queue["items"][0]["media_id"]

    saved = save_photo_human_annotation(
        media_id=media_id,
        plate_text_confirmed="241-G-1234",
        plate_status="CONFIRMED",
        custom_tags=["torn_open_electricity_box", "my_custom_galway_tag"],
        drawn_bboxes=[{"label": "open_esb_box", "kind": "plate_crop", "bbox": [0.1, 0.2, 0.5, 0.6]}],
        reviewer_note="Open electricity box on Shantalla Road near school",
        vault_dir=vault_dir,
    )
    assert saved["ok"] is True
    assert saved["plate_text_confirmed"] == "241G1234"
    assert saved["plate_format_confirmed"] == "IE_ROI"
    assert "my_custom_galway_tag" in saved["custom_tags"]
    assert "TORN_OPEN_ELECTRICITY_BOX" in saved["civic_defect_types"]

    # Verify municipal/utility routing across Galway & Belfast/Bangor
    esb = resolve_municipal_or_utility_authority(
        jurisdiction_code="IE",
        city_partition="galway_city",
        defect_type="TORN_OPEN_ELECTRICITY_BOX",
    )
    assert esb["authority_id"] == "ESB_NETWORKS_DANGEROUS_PLANT"
    assert "1800 372 999" in esb["emergency_phone"]

    galway_cc = resolve_municipal_or_utility_authority(
        jurisdiction_code="IE",
        city_partition="galway_city",
        defect_type="CRASH_DAMAGED_RAILING_OR_BARRIER",
    )
    assert galway_cc["authority_id"] == "GALWAY_CITY_COUNCIL_ROADS"

    nie = resolve_municipal_or_utility_authority(
        jurisdiction_code="UK-NIR",
        city_partition="belfast_city",
        defect_type="TORN_OPEN_ELECTRICITY_BOX",
    )
    assert nie["authority_id"] == "NIE_NETWORKS_EMERGENCY"

    dfi = resolve_municipal_or_utility_authority(
        jurisdiction_code="UK-NIR",
        city_partition="bangor_co_down",
        defect_type="CRASH_DAMAGED_RAILING_OR_BARRIER",
    )
    assert dfi["authority_id"] == "DFI_ROADS_NIDIRECT"

    draft = generate_civic_defect_report_draft(
        media_id=media_id,
        defect_type="TORN_OPEN_ELECTRICITY_BOX",
        reviewer_note="Exposed street cabinet door torn off",
        jurisdiction_override="IE",
        city_override="galway_city",
        vault_dir=vault_dir,
    )
    assert draft["auto_submitted"] is False
    assert draft["authority_id"] == "ESB_NETWORKS_DANGEROUS_PLANT"
    assert Path(draft["saved_json_path"]).is_file()
    assert Path(draft["saved_markdown_path"]).is_file()


def test_public_readonly_mode_blocks_iphone_photo_render(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """PUBLIC_READONLY_MODE=true MUST block /Documents/iphone photo rendering."""
    fake_iphone = tmp_path / "Documents" / "iphone"
    fake_iphone.mkdir(parents=True)
    sample = fake_iphone / "IMG_9999.JPG"
    Image.new("RGB", (64, 64), color=(10, 20, 30)).save(sample, format="JPEG")

    monkeypatch.setenv("CIANCHOSAINT_IMAGE_CAPTURE_DIR", str(fake_iphone))
    monkeypatch.setenv("PUBLIC_READONLY_MODE", "false")
    assert resolve_safe_document_path(str(sample)) == sample.resolve()

    monkeypatch.setenv("PUBLIC_READONLY_MODE", "true")
    with pytest.raises(PermissionError, match="Blocked in PUBLIC_READONLY_MODE"):
        resolve_safe_document_path(str(sample))


def test_all_ulster_9_county_geospatial_and_a21_conlig_case_study(tmp_path: Path) -> None:
    """All-Ulster spatial bundle covers 9 counties (Donegal vs Belfast/Down) and A21 Conlig 10 Dec 2026 case study."""
    bundle = build_ulster_geospatial_bundle(
        vault_dir=tmp_path,
        corridor_id="a21_bangor_road_conlig",
        buffer_m=2000.0,
        persist_geoparquet=True,
    )
    assert bundle["ok"] is True
    assert len(bundle["ulster_9_counties_comparison"]) == len(ULSTER_ADMIN_UNITS)
    unit_ids = {u["unit_id"] for u in bundle["ulster_9_counties_comparison"]}
    assert {"ie_donegal", "ie_cavan", "ie_monaghan", "ni_belfast_city", "ni_down_ards_north_down"}.issubset(unit_ids)
    assert "1183 10/12/26" in bundle["ni_2026_context"]["conlig_case_study_log"]
    assert Path(bundle["geoparquet_path"]).is_file()
    assert len(bundle["geojson"]["historic_hotspots"]["features"]) >= 5


def test_ulster_policing_pdf_hydrator_and_dlt_sources(tmp_path: Path) -> None:
    """Wave-2 parity NI/ROI policing PDF hydrator populates DuckDB and live DLT sources yield rows."""
    res = hydrate_ulster_policing_and_civic_pdfs(vault_dir=tmp_path, live_fetch=False)
    assert res["ok"] is True
    assert res["docs_hydrated"] >= 8
    assert res["firecrawl_used"] is False

    con = duckdb.connect(str(tmp_path / "cianchosaint_road_lakehouse.duckdb"), read_only=True)
    try:
        cnt = con.execute("SELECT COUNT(*) FROM road_safety.policing_and_civic_pdf_corpus").fetchone()[0]
        assert cnt == res["docs_hydrated"]
    finally:
        con.close()

    def _load_module(rel: str, name: str):
        p = Path(__file__).resolve().parents[1] / rel
        spec = importlib.util.spec_from_file_location(name, p)
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        return mod

    ni_mod = _load_module("dlt_sources/law_enforcement/northern_ireland/sources.py", "_ni_le_sources")
    ie_mod = _load_module("dlt_sources/law_enforcement/ireland/sources.py", "_ie_le_sources")
    ni_rows = list(ni_mod.northern_ireland_policing())
    ie_rows = list(ie_mod.ireland_policing())
    assert len(ni_rows) >= 3
    assert len(ie_rows) >= 2
