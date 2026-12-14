"""Unit tests for Track 3: iPad Handwritten Bilingual Leaving Certificate & Academic Scripts."""
from __future__ import annotations

import inspect
import io
import json
from pathlib import Path
from typing import Any

import baml_py
import duckdb
import httpx
import pymupdf as fitz
import pytest
from PIL import Image, ImageDraw

from cianfhoghlaim.model_registry import MODEL_REGISTRY
from dlt_sources.raw_files._htr_ensemble import HTRBackend, route_htr
from meaisinfhoghlaim.backends import scanned_detector
from meaisinfhoghlaim.backends.scanned_detector import detect_pdf_kind, is_scanned_pdf
from meaisinfhoghlaim.document_factory.annotated_pdf_layer_separator import (
    has_handwritten_or_markup_annotations,
    separate_annotated_pdf_layers,
)
from meaisinfhoghlaim.document_factory.ipad_exam_bridge import (
    publish_exam_pdf_to_ipad,
    scan_annotated_education_artefacts,
)
from meaisinfhoghlaim.document_factory.ipad_exam_processor import (
    ZeroEgressEndpointError,
    process_annotated_exam_directory,
    validate_chemical_equations,
    validate_mathematics_latex_steps,
    validate_python_code_blocks,
)


def _create_blank_bilingual_exam_pdf(pdf_path: Path) -> Path:
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    stem_text = (
        "Scrúdú na hArdteistiméireachta 2024 — Matamaitic Ardleibhéal\n"
        "Ceist 1(a) Ríomh luach x sa chothromóid 2x + 4 = 10. (25 marc)\n"
        "Q1(b) Calculate the derivative and explain your answer clearly. (25 marks)\n"
    )
    page.insert_textbox(
        fitz.Rect(50, 50, 545, 240),
        stem_text,
        fontsize=12,
    )
    doc.save(str(pdf_path))
    doc.close()
    return pdf_path


def _create_ink_annotated_exam_pdf(pdf_path: Path) -> Path:
    _create_blank_bilingual_exam_pdf(pdf_path)
    doc = fitz.open(str(pdf_path))
    page = doc[0]
    # Add Apple Pencil /Ink stroke annotation in answer box area
    stroke_1 = [(90.0, 320.0), (130.0, 335.0), (175.0, 318.0), (220.0, 340.0)]
    stroke_2 = [(95.0, 380.0), (150.0, 392.0), (210.0, 378.0)]
    ink_annot = page.add_ink_annot([stroke_1, stroke_2])
    ink_annot.set_colors(stroke=(0.05, 0.25, 0.85))
    ink_annot.set_border(width=3.0)
    ink_annot.update()
    doc.saveIncr()
    doc.close()
    return pdf_path


def _create_flattened_vector_pencil_pdf(pdf_path: Path) -> Path:
    _create_blank_bilingual_exam_pdf(pdf_path)
    doc = fitz.open(str(pdf_path))
    page = doc[0]
    shape = page.new_shape()
    pts = [
        fitz.Point(100, 420),
        fitz.Point(118, 405),
        fitz.Point(137, 430),
        fitz.Point(159, 410),
        fitz.Point(182, 436),
        fitz.Point(205, 415),
    ]
    shape.draw_polyline(pts)
    shape.finish(color=(0.1, 0.2, 0.8), width=2.5)
    shape.commit()
    out_tmp = pdf_path.with_suffix(".flat.pdf")
    doc.save(str(out_tmp))
    doc.close()
    out_tmp.replace(pdf_path)
    return pdf_path


def test_born_digital_vs_ink_annotated_detection_and_dual_layer_separation(
    tmp_path: Path,
) -> None:
    plain_pdf = _create_blank_bilingual_exam_pdf(tmp_path / "lc_maths_2024_blank.pdf")
    annot_pdf = _create_ink_annotated_exam_pdf(tmp_path / "lc_maths_2024_student.pdf")

    assert has_handwritten_or_markup_annotations(plain_pdf) is False
    assert has_handwritten_or_markup_annotations(annot_pdf) is True

    # Ensure scanned_detector has zero hardcoded model string and routes annotated PDFs to VLM
    detector_src = inspect.getsource(scanned_detector)
    assert '"gemma-4-26b-a4b-vision"' not in detector_src

    plain_report = is_scanned_pdf(plain_pdf)
    assert plain_report.is_scanned is False
    assert plain_report.has_annotations is False
    assert detect_pdf_kind(plain_pdf) == "born_digital"

    annot_report = is_scanned_pdf(annot_pdf)
    assert annot_report.is_scanned is True
    assert annot_report.has_annotations is True
    assert detect_pdf_kind(annot_pdf) == "annotated"
    assert annot_report.recommended_backend == MODEL_REGISTRY.resolve("ocr_vision", "primary")

    # HTR ensemble checks annotations BEFORE routing >100 chars/page PDFs to PYMUPDF_TYPED
    # Use a neutral filename without "goodnotes"/"annotated" tokens to prove content-level probe!
    neutral_annot = tmp_path / "lc_paper1_2024.pdf"
    neutral_annot.write_bytes(annot_pdf.read_bytes())
    backend, conf = route_htr(neutral_annot, pymupdf_chars_per_page=350.0)
    assert backend == HTRBackend.MULTI_VLM_CONSENSUS
    assert conf == 0.5

    plain_backend, plain_conf = route_htr(plain_pdf, pymupdf_chars_per_page=350.0)
    assert plain_backend == HTRBackend.PYMUPDF_TYPED
    assert plain_conf == 0.95

    # Dual-layer separation check
    sep = separate_annotated_pdf_layers(annot_pdf, dpi=150)
    assert sep.page_count == 1
    assert sep.has_annotations is True
    assert sep.dominant_language == "bilingual"

    layer_a = sep.printed_pages[0]
    assert "Ceist 1(a)" in layer_a.question_ids
    assert "Q1(b)" in layer_a.question_ids
    assert "Ardteistiméireachta" in layer_a.printed_text

    layer_b = sep.ink_layers[0]
    assert layer_b.full_page_png[:8] == b"\x89PNG\r\n\x1a\n"
    assert layer_b.isolated_ink_png[:8] == b"\x89PNG\r\n\x1a\n"
    assert layer_b.ink_coverage_ratio > 0.0
    assert len(layer_b.bounding_boxes) >= 1
    assert "Ink" in layer_b.annotation_types


def test_flattened_vector_strokes_and_raster_overlay_detection(tmp_path: Path) -> None:
    blank_pdf = _create_blank_bilingual_exam_pdf(tmp_path / "blank_template.pdf")
    flat_pdf = _create_flattened_vector_pencil_pdf(tmp_path / "flattened_pencil.pdf")

    assert has_handwritten_or_markup_annotations(flat_pdf) is True

    # Pixel-diff against blank template AND template-free vector reconstruction both isolate ink
    sep_with_tpl = separate_annotated_pdf_layers(flat_pdf, blank_template_path=blank_pdf, dpi=144)
    assert sep_with_tpl.ink_layers[0].ink_coverage_ratio > 0.0
    assert len(sep_with_tpl.ink_layers[0].bounding_boxes) >= 1

    sep_no_tpl = separate_annotated_pdf_layers(flat_pdf, blank_template_path=None, dpi=144)
    assert sep_no_tpl.ink_layers[0].ink_coverage_ratio > 0.0
    assert len(sep_no_tpl.ink_layers[0].bounding_boxes) >= 1

    # Full-page raster overlay superimposed over born-digital text
    raster_pdf = tmp_path / "raster_overlay_exam.pdf"
    _create_blank_bilingual_exam_pdf(raster_pdf)
    overlay_img = Image.new("RGBA", (600, 800), (255, 255, 255, 0))
    draw = ImageDraw.Draw(overlay_img)
    draw.line([(50, 500), (300, 540)], fill=(20, 40, 200, 255), width=5)
    buf = io.BytesIO()
    overlay_img.save(buf, format="PNG")
    doc = fitz.open(str(raster_pdf))
    doc[0].insert_image(fitz.Rect(0, 0, 595, 842), stream=buf.getvalue())
    out_r = tmp_path / "raster_overlay_saved.pdf"
    doc.save(str(out_r))
    doc.close()
    assert has_handwritten_or_markup_annotations(out_r) is True


def test_completed_exam_script_baml_schema_compiles_in_memory() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    baml_file = (
        repo_root
        / "baml_src/british_isles/republic_of_ireland/education/marking/completed_exam_script.baml"
    )
    assert baml_file.is_file()
    content = baml_file.read_text(encoding="utf-8")
    for token in (
        "class CompletedLCQuestionResponse",
        "class CompletedLCExamScript",
        "function ExtractCompletedLCExamScript",
        "latex_steps string[]",
        "chemical_equations string[]",
        "code_blocks string[]",
        "feedback_ga string",
    ):
        assert token in content

    # Verify full BAML project AST compiles cleanly without touching generated files
    rt = baml_py.BamlRuntime.from_directory(str(repo_root / "baml_src"), {})
    assert rt is not None


def test_ipad_exam_bridge_parses_real_metadata_parent_id_and_images(tmp_path: Path) -> None:
    webdav_root = tmp_path / "webdav_education"
    blank_src = _create_blank_bilingual_exam_pdf(tmp_path / "lc_ceimic_2023_ol_ga.pdf")
    published = publish_exam_pdf_to_ipad(
        blank_src,
        jurisdiction="ie",
        exam="leaving_cert",
        subject="chemistry",
        year=2023,
        webdav_root=webdav_root,
    )
    assert published.language == "ga"
    assert published.level == "ol"

    annotated_dir = tmp_path / "annotated" / "ie" / "leaving_cert" / "chemistry"
    annotated_dir.mkdir(parents=True)
    annot_pdf = _create_ink_annotated_exam_pdf(
        annotated_dir / "lc_ceimic_2023_ol_ga_annotated.pdf"
    )

    # Also export a .png iPad page image for 2022 Computer Science HL
    cs_png = annotated_dir.parent / "computer_science" / "lc_cs_2022_hl_en_page1.png"
    cs_png.parent.mkdir(parents=True)
    Image.new("RGB", (400, 600), (255, 255, 255)).save(cs_png, format="PNG")

    found = scan_annotated_education_artefacts(tmp_path / "annotated", webdav_root=webdav_root)
    assert len(found) == 2
    by_name = {a.filename: a for a in found}

    chem_art = by_name[annot_pdf.name]
    assert chem_art.year == 2023
    assert chem_art.subject == "chemistry"
    assert chem_art.language == "ga"
    assert chem_art.level == "ol"
    assert chem_art.parent_artefact_id == published.artefact_id

    cs_art = by_name[cs_png.name]
    assert cs_art.year == 2022
    assert cs_art.subject == "computer_science"
    assert cs_art.language == "en"
    assert cs_art.level == "hl"


def test_subject_validators_math_chemistry_and_computer_science() -> None:
    # Mathematics: valid equation solving + LaTeX fraction simplification vs invalid step
    valid_eq = validate_mathematics_latex_steps(["2x + 4 = 10", "2x = 6", "x = 3"])
    assert valid_eq["all_valid"] is True

    valid_frac = validate_mathematics_latex_steps([r"\frac{x^2 - 4}{x - 2}", "x + 2"])
    assert valid_frac["all_valid"] is True

    invalid_eq = validate_mathematics_latex_steps(["2x + 4 = 10", "2x = 14", "x = 7"])
    assert invalid_eq["all_valid"] is False

    # Chemistry: balanced vs unbalanced stoichiometric atom counts
    bal = validate_chemical_equations(
        [
            "2H2 + O2 -> 2H2O",
            "Ca(OH)2(aq) + 2HCl(aq) -> CaCl2(aq) + 2H2O(l)",
        ]
    )
    assert bal["all_balanced"] is True

    unbal = validate_chemical_equations(["H2 + O2 -> H2O"])
    assert unbal["all_balanced"] is False
    assert "O" in unbal["results"][0]["imbalanced_elements"]

    # Computer Science: Python ast.parse check
    cs_ok = validate_python_code_blocks(
        ["```python\ndef fib(n: int) -> int:\n    return n if n <= 1 else fib(n - 1) + fib(n - 2)\n```"]
    )
    assert cs_ok["all_valid"] is True

    cs_bad = validate_python_code_blocks(["def broken(x)\n    return x + 1"])
    assert cs_bad["all_valid"] is False
    assert cs_bad["results"][0]["lineno"] == 1


def test_ipad_exam_processor_enforces_airgap_and_persists_duckdb_and_lineage(
    tmp_path: Path,
) -> None:
    # Cloud endpoint must be blocked immediately (zero cloud egress for stedding/)
    with pytest.raises(ZeroEgressEndpointError):
        process_annotated_exam_directory(
            tmp_path,
            vlm_base_url="https://generativelanguage.googleapis.com/v1beta/openai",
            dry_run=True,
        )

    annot_dir = tmp_path / "stedding_annotated" / "ie" / "leaving_cert" / "mathematics"
    annot_dir.mkdir(parents=True)
    _create_ink_annotated_exam_pdf(annot_dir / "lc_mata_2024_ardleibheal_ga_annotated.pdf")

    captured_requests: list[dict[str, Any]] = []

    def mock_unsloth_handler(request: httpx.Request) -> httpx.Response:
        captured_requests.append(
            {
                "url": str(request.url),
                "body": json.loads(request.content.decode("utf-8")),
            }
        )
        vlm_json = {
            "subject_slug": "mathematics",
            "language_code": "ga",
            "responses": [
                {
                    "question_id": "Ceist 1(a)",
                    "language_code": "ga",
                    "printed_question_stem": "Ríomh luach x sa chothromóid 2x + 4 = 10.",
                    "student_handwritten_transcript": "Réiteach an scoláire: 2x = 6 mar sin x = 3.",
                    "latex_steps": ["2x + 4 = 10", "2x = 6", "x = 3"],
                    "chemical_equations": ["2H2 + O2 -> 2H2O"],
                    "code_blocks": ["def check_x(x):\n    return 2 * x + 4 == 10"],
                    "awarded_marks": 25.0,
                    "max_marks": 25.0,
                    "detected_mistakes": [],
                    "feedback_en": "Full marks for exact algebraic derivation.",
                    "feedback_ga": "Lánmharcanna as an gcothromóid a réiteach go cruinn!",
                }
            ],
            "total_awarded_marks": 25.0,
            "total_max_marks": 25.0,
            "overall_feedback_en": "Excellent script.",
            "overall_feedback_ga": "Obair den scoth ag an scoláire!",
        }
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": json.dumps(vlm_json, ensure_ascii=False)}}],
                "usage": {"prompt_tokens": 310, "completion_tokens": 145},
            },
        )

    db_file = tmp_path / "lakehouse" / "test_annotated.duckdb"
    summary = process_annotated_exam_directory(
        tmp_path / "stedding_annotated",
        db_path=db_file,
        dry_run=False,
        vlm_base_url="http://127.0.0.1:8888/v1",
        vlm_transport=httpx.MockTransport(mock_unsloth_handler),
    )

    assert summary["scripts_processed"] == 1
    assert summary["responses_extracted"] == 1
    assert summary["total_fadas_preserved"] >= 5
    assert len(captured_requests) == 1
    assert captured_requests[0]["url"] == "http://127.0.0.1:8888/v1/chat/completions"
    assert "gemma-4" in captured_requests[0]["body"]["model"].lower()

    con = duckdb.connect(str(db_file), read_only=True)
    try:
        scripts = con.execute(
            "SELECT subject_slug, exam_year, language_code, total_awarded_marks, fada_count, overall_feedback_ga FROM education_annotated_scripts"
        ).fetchall()
        assert len(scripts) == 1
        assert scripts[0][0] == "mathematics"
        assert scripts[0][1] == 2024
        assert scripts[0][2] == "ga"
        assert scripts[0][3] == 25.0
        assert scripts[0][4] >= 5
        assert "scoláire" in scripts[0][5]

        responses = con.execute(
            "SELECT question_id, student_handwritten_transcript, math_validation_json, chemistry_validation_json, cs_validation_json FROM education_annotated_responses"
        ).fetchall()
        assert len(responses) == 1
        assert responses[0][0] == "Ceist 1(a)"
        assert "Réiteach an scoláire" in responses[0][1]
        assert json.loads(responses[0][2])["all_valid"] is True
        assert json.loads(responses[0][3])["all_balanced"] is True
        assert json.loads(responses[0][4])["all_valid"] is True

        lineage = con.execute(
            "SELECT pipeline_stage, subject_slug, converter_or_baml_fn, status, rows_emitted FROM observability.file_processing_runs"
        ).fetchall()
        assert len(lineage) == 1
        assert lineage[0] == (
            "ipad_annotated_exam_processor",
            "mathematics",
            "ExtractCompletedLCExamScript",
            "completed",
            1,
        )
    finally:
        con.close()
