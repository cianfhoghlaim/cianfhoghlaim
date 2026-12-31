"""Tests for the Unified 5-Domain PDF/Image Visualiser, Diff & HITL Workbench."""

from __future__ import annotations

from pathlib import Path

import pymupdf as fitz
import pytest

from dlt_sources.local._citation_extractor import _extract_pymupdf_links
from meaisinfhoghlaim.document_factory.pdf_annotation_extractor import SUPPORTED_PDF_ANNOT_TYPES
from meaisinfhoghlaim.document_factory.region_envelope import NormalizedBBox
from observability.document_render_service import (
    compute_text_diff,
    inspect_document_meta,
    render_crop_png,
    render_page_png,
    resolve_safe_document_path,
)
from observability.hitl_ops_service import HitlReviewStore


def _make_sample_pdf(path: Path) -> Path:
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    page.insert_text((72, 100), "Leaving Certificate Chemistry — Titration Practical", fontsize=14)
    page.insert_link(
        {
            "kind": fitz.LINK_URI,
            "from": fitz.Rect(72, 120, 320, 140),
            "uri": "https://www.curriculumonline.ie/chemistry/",
        }
    )
    page.add_ink_annot([[(100, 200), (160, 220), (220, 210)]])
    doc.save(str(path))
    doc.close()
    return path


def test_canonical_bbox_normalization_from_all_legacy_formats() -> None:
    b1 = NormalizedBBox.from_legacy({"bbox_x_min": 0.1, "bbox_y_min": 0.2, "bbox_x_max": 0.8, "bbox_y_max": 0.9})
    assert b1.to_list() == [0.1, 0.2, 0.8, 0.9]

    b2 = NormalizedBBox.from_legacy({"x": 10, "y": 20, "w": 50, "h": 40})
    assert b2.to_list() == [0.1, 0.2, 0.6, 0.6]

    b3 = NormalizedBBox.from_legacy([100, 200, 500, 600], page_width=1000, page_height=1000)
    assert b3.to_list() == [0.1, 0.2, 0.5, 0.6]


def test_render_page_crop_meta_and_security_guards(tmp_path: Path) -> None:
    pdf = _make_sample_pdf(tmp_path / "sample_syllabus.pdf")
    cache_dir = tmp_path / "cache"

    png = render_page_png(str(pdf), page=1, dpi=120, cache_dir=cache_dir, allow_extra_roots=(tmp_path,))
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(list(cache_dir.glob("*.png"))) == 1

    crop = render_crop_png(str(pdf), bbox=[0.1, 0.1, 0.6, 0.3], page=1, allow_extra_roots=(tmp_path,))
    assert crop[:8] == b"\x89PNG\r\n\x1a\n"

    meta = inspect_document_meta(str(pdf), allow_extra_roots=(tmp_path,))
    assert meta["page_count"] == 1
    assert any(a["annot_type"] == "Ink" for a in meta["annotations"])
    assert any(lnk["uri"] == "https://www.curriculumonline.ie/chemistry/" for lnk in meta["links"])

    # Security: blocked identity segment must raise PermissionError
    bad = tmp_path / "identity" / "secret.pdf"
    bad.parent.mkdir(parents=True, exist_ok=True)
    bad.write_bytes(b"%PDF-1.4")
    with pytest.raises(PermissionError):
        resolve_safe_document_path(str(bad), allow_extra_roots=(tmp_path,))


def test_text_diff_cer_wer_and_upstream_ir(tmp_path: Path) -> None:
    diff = compute_text_diff("Bhí sgeul fada ⁊ oidhche", "Bhí scéal fada agus oíche")
    assert 0.0 < diff["cer"] < 1.0
    assert 0.0 < diff["wer"] < 1.0
    assert any(op["op"] != "equal" for op in diff["ops"])

    assert SUPPORTED_PDF_ANNOT_TYPES[15] == "Ink"

    pdf = _make_sample_pdf(tmp_path / "dr_report.pdf")
    links = _extract_pymupdf_links(pdf)
    assert len(links) == 1
    assert links[0].page_number == 1
    assert links[0].link_bbox is not None
    assert 0.0 <= links[0].link_bbox[0] < links[0].link_bbox[2] <= 1.0


def test_unified_hitl_store_tables_and_gold_exporters(tmp_path: Path) -> None:
    store = HitlReviewStore(db_path=tmp_path / "hitl.duckdb")

    r1 = store.save_region_annotation(
        {
            "domain": "syllabus_provenance",
            "source_path": "chemistry.pdf",
            "page_number": 12,
            "bbox": [0.1, 0.2, 0.8, 0.5],
            "region_kind": "relevant_text",
            "raw_ocr_text": "Titration of Na2CO3 with HCl",
            "edited_text": "Titration of 0.1 M Na2CO3 with HCl",
        }
    )
    assert r1["ok"] is True and r1["cer"] > 0

    c1 = store.save_model_comparison(
        {
            "domain": "syllabus_provenance",
            "model_a": "docling",
            "model_b": "gemma4_vision",
            "winner": "model_a",
        }
    )
    assert c1["ok"] is True

    p1 = store.save_photo_routing_decision(
        {
            "photo_id": "ph_test_1",
            "file_path": "/stedding/media/scan.jpg",
            "predicted_route": "paperless_ngx",
            "corrected_route": "paperless_ngx",
            "approved_for_downstream": True,
        }
    )
    assert p1["ok"] is True

    d1 = store.save_deep_research_verification(
        {
            "verification_id": "dr_test_1",
            "source_path": "report.pdf",
            "citation_url": "https://www.gov.ie/",
            "claim_status": "verified",
        }
    )
    assert d1["ok"] is True

    out_dir = tmp_path / "exports"
    for dom in ("education_structured_ragas", "deep_research_verified", "apple_photos_paperless_queue"):
        exp = store.export_gold_dataset(dom, output_dir=out_dir)
        assert exp["exported_count"] == 1
        assert Path(exp["output_path"]).exists()
