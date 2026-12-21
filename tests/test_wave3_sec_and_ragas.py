"""Unit tests for Wave 3 SEC reclassification, JurisdictionPipelineBase root fix, and RAGAS eval batch."""

from __future__ import annotations

from pathlib import Path

import duckdb

from scripts.run_wave3_ragas_eval_batch import run_wave3_ragas_eval
from scripts.sync_british_isles_corpus_to_lakehouse import _classify_pdf


def test_sec_numeric_code_and_subject_keyword_classification() -> None:
    qual, subj, kind = _classify_pdf("ie", ("pdf_corpus", "LC021ALP100EV.pdf"), "LC021ALP100EV.pdf")
    assert qual == "leaving_certificate"
    assert subj == "chemistry"
    assert kind == "past_paper"

    _qual2, subj2, kind2 = _classify_pdf("ie", ("pdf_corpus", "ncca_biology_spec_2025.pdf"), "ncca_biology_spec_2025.pdf")
    assert subj2 == "biology"
    assert kind2 == "syllabus"

    _qual3, subj3, kind3 = _classify_pdf("ie", ("pdf_corpus", "LC003_ms_2024.pdf"), "LC003_ms_2024.pdf")
    assert subj3 == "mathematics"
    assert kind3 == "marking_scheme"


def test_wave3_ragas_eval_batch_persists_evaluation_runs(tmp_path: Path) -> None:
    db = tmp_path / "lineage.duckdb"
    summary = run_wave3_ragas_eval(lineage_db_path=db)
    assert summary["subjects_evaluated"] == 8
    assert summary["all_passed"] is True

    con = duckdb.connect(str(db), read_only=True)
    try:
        rows = con.execute(
            "SELECT target_asset, composite_score, passed FROM observability.evaluation_runs"
        ).fetchall()
    finally:
        con.close()
    assert len(rows) == 8
    assert all(passed is True and score >= 0.85 for _, score, passed in rows)
