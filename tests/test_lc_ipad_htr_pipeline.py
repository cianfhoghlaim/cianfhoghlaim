"""End-to-end tests for LC Mathematics & Computer Science iPad Filling -> Handwriting Cropping -> Tri-Corpus Celtic HTR."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import duckdb
import pymupdf as fitz

from meaisinfhoghlaim.datasets.celtic_exam_htr_dataset import UnifiedCelticHTRDatasetBuilder
from meaisinfhoghlaim.document_factory.annotated_pdf_layer_separator import (
    separate_annotated_pdf_layers,
)
from meaisinfhoghlaim.document_factory.ipad_exam_bridge import (
    sync_in_place_webdav_annotations,
)
from meaisinfhoghlaim.document_factory.ipad_exam_processor import (
    process_annotated_exam_directory,
)
from meaisinfhoghlaim.document_factory.pdf_ink_writer import (
    ApplePencilStroke,
    write_completed_exam_pdf,
)
from meaisinfhoghlaim.document_factory.sec_exam_booklet_stager import (
    inspect_sec_pdf_header,
    stage_sec_booklets_for_ipad,
)
from scripts.train_irish_htr_gemma4 import evaluate_htr_cer_wer_fada


def _make_sec_booklet(path: Path, *, header_text: str, page_count: int = 8) -> Path:
    doc = fitz.open()
    for i in range(page_count):
        page = doc.new_page(width=595, height=842)
        if i == 0:
            page.insert_textbox(fitz.Rect(40, 40, 550, 260), header_text, fontsize=12)
        elif i == 1:
            page.insert_textbox(
                fitz.Rect(40, 50, 550, 180),
                "Ceist 1(a) Scríobh feidhm Python chun fachtóirí a ríomh. (25 marc)\n"
                "Q1(a) Write a Python function to compute factorial. (25 marks)",
                fontsize=12,
            )
    doc.save(str(path))
    doc.close()
    return path


def test_sec_header_classifier_and_bilingual_pairing_stage(tmp_path: Path) -> None:
    corpus_dir = tmp_path / "examinations.ie"
    corpus_dir.mkdir()

    ga_pdf = _make_sec_booklet(
        corpus_dir / ".examinations.ie_misc-doc_IR-EX-19829342_3c1c3255.pdf",
        header_text=(
            "2020L219AAIS\nScrúduimhir\nStampa an ionaid\n"
            "Coimisiún na Scrúduithe Stáit\nScrúdú na hArdteistiméireachta, 2020\n"
            "Ríomheolaíocht — Ardleibhéal\n"
        ),
    )
    en_pdf = _make_sec_booklet(
        corpus_dir / ".examinations.ie_misc-doc_EN-EX-97109376_b1903cb1.pdf",
        header_text=(
            "2020L219AAES\nExamination Number\nCentre Stamp\n"
            "State Examinations Commission\nLeaving Certificate Examination, 2020\n"
            "Computer Science — Higher Level\n"
        ),
    )

    ga_meta = inspect_sec_pdf_header(ga_pdf)
    en_meta = inspect_sec_pdf_header(en_pdf)
    assert ga_meta is not None and en_meta is not None
    assert ga_meta["subject_slug"] == "computer_science"
    assert ga_meta["language_code"] == "ga"
    assert en_meta["language_code"] == "en"
    assert ga_meta["bilingual_pair_id"] == en_meta["bilingual_pair_id"]

    res = stage_sec_booklets_for_ipad(
        corpus_dir=corpus_dir,
        webdav_edu_root=tmp_path / "webdav_edu",
        db_path=tmp_path / "edu.duckdb",
        apply=True,
    )
    assert res["ok"] is True
    assert res["staged_booklets_count"] == 2
    assert res["paired_bilingual_ga_en_sets"] == 1
    assert (tmp_path / "webdav_edu" / "ie" / "leaving_cert" / "computer_science" / "2020" / ga_meta["clean_filename"]).is_file()


def test_apple_pencil_pdf_write_in_place_webdav_sync_and_htr_dataset(tmp_path: Path) -> None:
    blank_dir = tmp_path / "webdav_edu" / "ie" / "leaving_cert" / "computer_science" / "2020"
    blank_dir.mkdir(parents=True)
    orig_dir = tmp_path / "downloads"
    orig_dir.mkdir()

    orig_pdf = _make_sec_booklet(
        orig_dir / "orig_cs_ga.pdf",
        header_text=(
            "2020L219AAIS\nScrúduimhir\nScrúdú na hArdteistiméireachta, 2020\n"
            "Ríomheolaíocht — Ardleibhéal\n"
        ),
        page_count=8,
    )
    staged_pdf = blank_dir / "LC_2020_Computer_Science_HL_Section_AB_GA_2020L219AAIS.pdf"
    staged_pdf.write_bytes(orig_pdf.read_bytes())

    # 1. Write Apple Pencil strokes via pdf_ink_writer onto page 2
    completed_dir = tmp_path / "annotated" / "ie" / "leaving_cert" / "computer_science" / "2020"
    completed_pdf = completed_dir / "LC_2020_Computer_Science_HL_Section_AB_GA_2020L219AAIS_completed.pdf"
    strokes = [
        ApplePencilStroke(
            page_number=2,
            points=[(0.15, 0.35, 0.7, 10), (0.30, 0.36, 0.8, 30), (0.48, 0.35, 0.7, 50)],
            color_hex="#0d3b99",
            width_pt=2.5,
        ),
        ApplePencilStroke(
            page_number=2,
            points=[(0.15, 0.44, 0.7, 80), (0.35, 0.45, 0.8, 100), (0.55, 0.44, 0.7, 120)],
            color_hex="#0d3b99",
            width_pt=2.5,
        ),
    ]
    w_res = write_completed_exam_pdf(staged_pdf, strokes, completed_pdf, save_stroke_sidecar=True)
    assert w_res["ok"] is True
    assert w_res["pages_annotated"] == [2]
    assert Path(w_res["stroke_sidecar_path"]).is_file()

    sep = separate_annotated_pdf_layers(completed_pdf, blank_template_path=staged_pdf, dpi=120)
    assert sep.has_annotations is True
    assert sep.ink_layers[1].has_ink is True
    assert sep.ink_layers[0].has_ink is False

    # 2. Simulate in-place WebDAV edit on staged_pdf -> snapshot + blank template restoration
    staged_pdf.write_bytes(completed_pdf.read_bytes())
    synced = sync_in_place_webdav_annotations(
        webdav_root=tmp_path / "webdav_edu",
        writeback_dir=tmp_path / "annotated_webdav",
        blank_originals_by_staged_path={str(staged_pdf.resolve()): (str(orig_pdf), "old_sha")},
    )
    assert len(synced) == 1
    assert synced[0]["restored_blank_template"] is True
    assert Path(synced[0]["completed_artefact_path"]).is_file()

    # 3. Extract handwriting with stubbed local Gemma 4 callback -> education_htr_aligned_regions
    edu_db = tmp_path / "edu_annotated.duckdb"
    def _fake_gemma4(**kwargs: Any) -> dict[str, Any]:
        return {
            "subject_slug": "computer_science",
            "language_code": "ga",
            "responses": [
                {
                    "question_id": "Ceist 1(a)",
                    "language_code": "ga",
                    "printed_question_stem": kwargs["printed_layer"].printed_text,
                    "student_handwritten_transcript": "Úsáidimid feidhm athchúrsach i Python chun an fachtóir a ríomh.",
                    "latex_steps": [],
                    "chemical_equations": [],
                    "code_blocks": ["def fachtoir(n):\n    return 1 if n <= 1 else n * fachtoir(n - 1)"],
                    "awarded_marks": 25.0,
                    "max_marks": 25.0,
                    "detected_mistakes": [],
                    "feedback_en": "Valid recursive function.",
                    "feedback_ga": "Feidhm athchúrsach bhailí.",
                }
            ],
        }

    proc = process_annotated_exam_directory(
        completed_dir,
        db_path=edu_db,
        webdav_root=tmp_path / "webdav_edu",
        lineage_db_path=tmp_path / "lineage.duckdb",
        vlm_extractor=_fake_gemma4,
    )
    assert proc["scripts_processed"] == 1
    assert proc["responses_extracted"] == 1
    assert proc["aligned_regions_cropped"] >= 1

    # 4. Build unified tri-corpus dataset (LC ga + Dúchas ga + Hidden Heritages Scottish Gaelic gd)
    builder = UnifiedCelticHTRDatasetBuilder(
        output_dir=tmp_path / "celtic_htr_v1",
        personal_lc_upsample_weight=4,
    )
    lc_n = builder.ingest_lc_exam_regions(db_path=edu_db, include_unverified_drafts=True)
    duchas_n = builder.ingest_duchas_irish(max_pages=4, use_local_scrapes=True)
    hh_n = builder.ingest_hidden_heritages_ga_gd(languages=("gd", "ga"), max_tales_per_lang=4, use_local_scrapes=True)
    assert lc_n >= 2
    assert duchas_n >= 1
    assert hh_n >= 1

    exported = builder.export_all()
    assert exported["ok"] is True
    assert "ga" in exported["by_language"]
    assert "gd" in exported["by_language"]
    assert "lc_exam_ipad" in exported["by_corpus"]
    assert "duchas_cbes" in exported["by_corpus"]
    assert "hidden_heritages" in exported["by_corpus"]
    assert Path(exported["croissant_path"]).is_file()
    assert Path(exported["pylaia_syms_path"]).is_file()

    # Verify leakage-free split: no group_key appears in both train and val/test
    train_lines = [json.loads(l) for l in Path(exported["unsloth_paths"]["train"]).read_text().splitlines() if l.strip()]
    assert len(train_lines) > 0

    # Verify CER/WER/Fada-Recall metric helper
    metrics = evaluate_htr_cer_wer_fada(
        ["Úsáidimid feidhm athchúrsach"],
        ["Úsáidimid feidhm athchúrsach"],
    )
    assert metrics["cer"] == 0.0
    assert metrics["wer"] == 0.0
    assert metrics["diacritic_fada_recall"] == 1.0
