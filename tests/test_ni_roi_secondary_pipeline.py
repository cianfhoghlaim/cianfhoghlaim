"""Unit and contract tests for Northern Ireland & Republic of Ireland English-Medium Secondary Pipelines."""
from __future__ import annotations

from pathlib import Path

import yaml


def test_valid_jurisdictions_and_stages_include_ni_roi_ty_ks3() -> None:
    from dlt_sources.british_isles._cross.jurisdiction_pipeline_base import (
        VALID_JURISDICTIONS,
        VALID_STAGES,
    )
    from dlt_sources.british_isles._cross.registry_api import _jurisdiction_aliases

    assert "republic_of_ireland" in VALID_JURISDICTIONS
    assert "ireland" in VALID_JURISDICTIONS
    assert "northern_ireland" in VALID_JURISDICTIONS
    assert "ks3" in VALID_STAGES
    assert "transition_year" in VALID_STAGES
    assert _jurisdiction_aliases("ireland") == ["republic_of_ireland", "ireland"]
    assert _jurisdiction_aliases("republic_of_ireland") == ["republic_of_ireland", "ireland"]


def test_ni_and_roi_registry_loaders_preserve_distinct_secondary_stages() -> None:
    from dlt_sources.british_isles._cross.registry_loader import (
        load_northern_ireland_subjects,
        load_republic_of_ireland_subjects,
    )
    from dlt_sources.british_isles.united_kingdom_of_great_britain_and_northern_ireland.northern_ireland.education.northern_ireland_jurisdiction_pipeline import (
        NorthernIrelandJurisdictionPipeline,
    )

    roi_rows = [r for r in load_republic_of_ireland_subjects() if r.language == "en"]
    roi_stages = {r.stage for r in roi_rows}
    assert {"junior_cycle", "transition_year", "leaving_certificate"} <= roi_stages

    ni_rows = [r for r in load_northern_ireland_subjects() if r.language == "en"]
    ni_stages = {r.stage for r in ni_rows}
    assert {"ks3", "gcse", "a_level"} <= ni_stages

    # Ensure NorthernIrelandJurisdictionPipeline.subject_to_row keeps KS3, GCSE, and A-Level distinct
    pipe = NorthernIrelandJurisdictionPipeline("northern_ireland")
    sample_by_stage = {}
    for r in ni_rows:
        if r.stage in ("ks3", "gcse", "a_level") and r.stage not in sample_by_stage:
            sample_by_stage[r.stage] = pipe.subject_to_row(r, r.stage)
    assert sample_by_stage["ks3"]["education_stage"] == "ks3"
    assert sample_by_stage["gcse"]["education_stage"] == "gcse"
    assert sample_by_stage["a_level"]["education_stage"] == "a_level"
    assert len({v["natural_key"] for v in sample_by_stage.values()}) == 3


def test_ni_departments_yaml_parses_cleanly() -> None:
    yaml_path = Path("dlt_sources/media_text/official/departments/ni/source.yaml")
    parsed = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
    sources = parsed["source"]["sources"]
    edu_ni = next(s for s in sources if s["body"] == "education_ni")
    assert edu_ni["rights_holder"] == "Department of Education (Northern Ireland)"


def test_ni_roi_cross_qualification_equivalency_pairs(tmp_path: Path) -> None:
    from meaisinfhoghlaim.alignment.cross_qualification_subject_map import (
        CrossQualificationSubjectMap,
    )

    cmap = CrossQualificationSubjectMap(root=tmp_path)
    all_pairs = cmap.all()
    ni_pairs = [
        p for p in all_pairs
        if "northern_ireland" in (p.jurisdiction_a, p.jurisdiction_b)
    ]
    assert len(ni_pairs) >= 25
    eng_lit = [
        p for p in ni_pairs
        if p.subject_a == "english" and p.subject_b == "english_literature"
    ]
    assert len(eng_lit) >= 2


def test_document_factory_converters_and_ccea_detection() -> None:
    from meaisinfhoghlaim.document_factory.base import DocumentFormat, DocumentSource
    from meaisinfhoghlaim.document_factory.format_detectors import FormatDetector, detect_format
    from meaisinfhoghlaim.document_factory.pdf_factory import LazyPDFFactory

    factory = LazyPDFFactory()
    avail = factory.list_available_converters()
    assert "pymupdf4llm" in avail

    assert detect_format(Path("sample.epub")) == DocumentFormat.EPUB
    det = FormatDetector().detect(
        "CCEA GCE A-Level English Literature Specification",
        url="https://ccea.org.uk/post-16/gce/subjects/gce-english-literature-2016",
    )
    assert det.source == DocumentSource.CCEA
    assert det.metadata_extracted.get("subject") == "English Literature"


def test_roi_english_and_transition_year_sources_resolve_local_corpus() -> None:
    from dlt_sources.british_isles.republic_of_ireland.education.subjects.english.sources import (
        _list_pdfs,
    )
    from dlt_sources.british_isles.republic_of_ireland.education.transition_year import (
        roi_transition_year_programme,
    )

    pdfs = _list_pdfs("en")
    assert len(pdfs) >= 8
    ty_rows = list(roi_transition_year_programme())
    assert len(ty_rows) >= 6
    assert any(r["module_slug"] == "english" for r in ty_rows)
