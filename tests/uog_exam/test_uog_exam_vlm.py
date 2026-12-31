"""Tests for the VLM processing wrapper.

Reference: dlt_sources/british_isles/ireland/education/university/
            exam_papers/uog_exam_vlm.py
"""

from __future__ import annotations

from cianfhoghlaim.model_registry import model_for
from dlt_sources.british_isles.republic_of_ireland.education.university.exam_papers.uog_exam_vlm import (
    UOG_VLM_MODEL_REGISTRY,
    UoGExamVLMConfig,
    pdf_to_images,
    run_thesis_eval,
    run_vlm_eval,
)


def test_vlm_registry_lists_exactly_four_models():
    assert len(UOG_VLM_MODEL_REGISTRY) == 4
    expected_ids = {
        model_for("ocr_vision", "primary"),
        model_for("ocr_vision", "default"),
        model_for("ocr_vision", "specialist"),
        model_for("ocr_vision", "lightweight"),
    }
    model_ids = {m for m, *_ in UOG_VLM_MODEL_REGISTRY}
    assert model_ids == expected_ids


def test_vlm_config_reads_from_env(monkeypatch):
    monkeypatch.setenv("UOG_VLM_MODEL", "gemma-4-e4b")
    monkeypatch.setenv("UOG_VLM_DPI", "300")
    monkeypatch.setenv("UOG_VLM_MAX_PAGES", "12")
    cfg = UoGExamVLMConfig.from_env()
    assert cfg.model == "gemma-4-e4b"
    assert cfg.dpi == 300
    assert cfg.max_pages == 12


def test_pdf_to_images_returns_empty_when_pymupdf_missing(monkeypatch, uog_fake_pdf):
    """GIVEN PyMuPDF is NOT installed (the common CI scenario)
    WHEN pdf_to_images is called
    THEN it returns [] without raising."""
    # Force a re-import with the module absent.
    import sys

    monkeypatch.setitem(sys.modules, "pymupdf", None)
    monkeypatch.setitem(sys.modules, "fitz", None)
    try:
        images = pdf_to_images(uog_fake_pdf)
    finally:
        monkeypatch.undo()
    assert images == []


def test_run_vlm_eval_returns_skip_when_structured_extractors_missing(monkeypatch, uog_fake_pdf):
    """GIVEN schemas_src.extractors is unavailable
    WHEN run_vlm_eval is called
    THEN it returns a `structured_client_missing` row, not raise."""
    import sys

    monkeypatch.setitem(sys.modules, "schemas_src.extractors", None)
    monkeypatch.setitem(sys.modules, "schemas_src", None)
    monkeypatch.setattr(
        "dlt_sources.british_isles.republic_of_ireland.education.university.exam_papers.uog_exam_vlm.pdf_to_images",
        lambda *_, **__: [b"%PNG-fake"],
    )
    result = run_vlm_eval(uog_fake_pdf, module_code="CT516", academic_year=2023)
    assert result["status"] == "structured_client_missing"
    assert result["module_code"] == "CT516"


def test_run_thesis_eval_emits_one_row_per_model_per_paper(monkeypatch, tmp_path):
    """Given 2 papers and 4 models, the eval emits 8 rows."""
    pdf1 = tmp_path / "CT516_2023_autumn_paper.pdf"
    pdf1.write_bytes(b"%PDF-1.4\n%fake 1\n%%EOF\n")
    pdf2 = tmp_path / "MA335_2023_autumn_paper.pdf"
    pdf2.write_bytes(b"%PDF-1.4\n%fake 2\n%%EOF\n")

    module_codes = {pdf1: "CT516", pdf2: "MA335"}
    years = {pdf1: 2023, pdf2: 2023}

    monkeypatch.setattr(
        "dlt_sources.british_isles.republic_of_ireland.education.university.exam_papers.uog_exam_vlm.run_vlm_eval",
        lambda pdf, **kwargs: {
            "status": "no_images",
            "module_code": kwargs["module_code"],
            "academic_year": kwargs["academic_year"],
            "page_count": 0,
        },
    )

    rows = run_thesis_eval([pdf1, pdf2], module_codes, years)
    assert len(rows) == 8  # 2 papers x 4 models
    models_seen = {r.model for r in rows}
    assert models_seen == {m for m, *_ in UOG_VLM_MODEL_REGISTRY}
