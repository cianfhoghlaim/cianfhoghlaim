"""Unit tests for the generalised 5-tile English-first syllabus provenance engine."""

from __future__ import annotations

import pytest

from observability.syllabus_provenance_service import (
    get_syllabus_hitl_queue,
    get_syllabus_provenance,
    list_provenance_subjects,
    trace_citation,
)


def test_list_and_load_all_six_subjects() -> None:
    subjects = list_provenance_subjects()
    slugs = [s["subject"] for s in subjects]
    assert set(slugs) == {
        "chemistry",
        "mathematics",
        "computer_science",
        "geography",
        "english",
        "gaeilge",
    }

    for slug in slugs:
        bundle = get_syllabus_provenance(slug)
        assert bundle["stage_label"].startswith("Stage 1")
        regions = bundle["tile_1_source_page"]["regions"]
        kinds = {r["kind"] for r in regions}
        assert "relevant_text" in kinds
        assert "relevant_diagram" in kinds
        assert "irrelevant_filtered" in kinds
        assert bundle["tile_4_generated_artifacts"]["ragas_faithfulness"] >= 0.85
        assert bundle["tile_4_generated_artifacts"]["validator_passed"] is True
        assert bundle["tile_5_downstream_secondary"]["optional_media_inspiration"]["shippable"] is False


def test_chemistry_citation_traceability_points_to_exact_regions() -> None:
    trace = trace_citation("chemistry", "chem_art_1")
    assert trace["page_number"] == 34
    cited_ids = {r["region_id"] for r in trace["cited_regions"]}
    assert cited_ids == {"chem_lo_text", "chem_diag_apparatus"}
    assert all(r["kind"] != "irrelevant_filtered" for r in trace["cited_regions"])


def test_syllabus_hitl_queue_and_unknown_subject() -> None:
    q = get_syllabus_hitl_queue(limit=10)
    assert len(q) == 10
    assert any(item["kind"] == "relevant_diagram" for item in q)
    assert any(item["kind"] == "irrelevant_filtered" for item in q)

    with pytest.raises(ValueError, match="Unknown subject"):
        get_syllabus_provenance("astrology")
