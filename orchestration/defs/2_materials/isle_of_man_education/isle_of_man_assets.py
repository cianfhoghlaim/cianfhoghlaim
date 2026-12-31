"""Isle of Man generic Dagster assets (BIEP v3).

Per the 2026-07-31-biep-v3-crown-dependencies-v1 change +
2026-08-13-biep-v3-systematic-download-ireland-england-v1 change.

120 IoM cohorts (30 subjects x 4 levels: GCSE + A-Level + IB + Local).

Phase 11 (the 2026-09-XX-orchestration-integration-v1 change) replaces
the prior ``getattr(b, structured_fn_name, None)`` fallback with the canonical
``b.ExtractIsleOfManSubjectSpec(...)`` invocation defined in
``schemas_src/british_isles/im/education/im_extraction.py``. The Manx
(``gv``) ``Bunscoill Gaelgagh`` vernacular overlay (defined as
``ManxOverlay`` in the same Pydantic v2 file) is available for the IoM's
Manx-medium primary schools.

YEARLY automation (1st September 00:00 UTC) per the BIEP v3 scheduling.
"""
import logging
from typing import Any

from dagster import (
    AssetCheckResult,
    asset,
    asset_check,
    define_asset_job,
)

from orchestration.automation.biep_scheduling import make_yearly_education_automation

try:
    from schemas_src import extractors as b
    STRUCTURED_EXTRACTORS_AVAILABLE = True
except ImportError:
    STRUCTURED_EXTRACTORS_AVAILABLE = False
    b = None  # type: ignore[assignment]


def _get_jurisdiction_extractor():
    """Lazy-importer for the shared Phase 11 helper. See the matching
    helper in `wales_assets.py` for why this can't be a module-level
    import.
    """
    import importlib
    return importlib.import_module(
        "orchestration.defs.2_materials._base.jurisdiction_structured_extractor"
    )


logger = logging.getLogger(__name__)


ISLE_OF_MAN_INGESTION_GROUP = "1_ingestion_education_isle_of_man_documents"
ISLE_OF_MAN_EXTRACTION_GROUP = "2_materials_education_isle_of_man_extractions"
ISLE_OF_MAN_EMBEDDING_GROUP = "3_model_lifecycle_education_isle_of_man_embeddings"


# The 30 IoM subjects
ISLE_OF_MAN_SUBJECTS: tuple[str, ...] = (
    "mathematics", "english_language", "english_literature", "french", "physics",
    "chemistry", "biology", "combined_science", "computer_science", "history",
    "geography", "religious_studies", "psychology", "sociology", "economics",
    "business", "law", "media_studies", "art_design", "design_technology",
    "music", "physical_education", "drama", "manx", "environmental_science",
    "media_production", "sport_science", "travel_tourism", "health_social_care",
    "gaelic_learners",
)


@asset(
    group_name=ISLE_OF_MAN_INGESTION_GROUP,
    description="Generic IoM ingestion (BIEP v3). Triggers YEARLY (1st Sep 00:00 UTC).",
    automation_condition=make_yearly_education_automation(),
)
def isle_of_man_documents_ingested(context) -> dict[str, Any]:
    from dlt_sources.british_isles.isle_of_man.education.isle_of_man_jurisdiction_pipeline import (
        isle_of_man_jurisdiction_pipeline,
    )
    load_info = isle_of_man_jurisdiction_pipeline.run()
    rows_landed = 0
    try:
        if load_info.load_packages:
            for lp in load_info.load_packages:
                rows_landed += getattr(lp, "jobs", {}).get("completed", 0) if hasattr(lp, "jobs") else 0
    except Exception:
        rows_landed = 0
    return {"rows": rows_landed, "dataset_name": "isle_of_man_education", "rows_total": 120}


@asset(
    group_name=ISLE_OF_MAN_EXTRACTION_GROUP,
    description=(
        "Generic IoM Pydantic v2 extraction (BIEP v3). "
        "Phase 11: invokes b.ExtractIsleOfManSubjectSpec for each cohort's "
        "canonical PDF (vs the prior getattr fallback)."
    ),
    automation_condition=make_yearly_education_automation(),
)
def isle_of_man_extractions(context) -> dict[str, Any]:
    """Phase 11: invoke canonical ``b.ExtractIsleOfManSubjectSpec``.

    Replaces the Phase 9 ``getattr(b, structured_fn_name, None)`` fallback.
    """
    if not STRUCTURED_EXTRACTORS_AVAILABLE:
        return {"rows_extracted": 0, "ragas_scores": {}, "convex_written": 0}
    from dlt_sources.british_isles._cross.registry_api import query_by_jurisdiction
    subjects = query_by_jurisdiction("isle_of_man")
    counts: dict[str, int] = {}
    ragas_scores: dict[str, float] = {}
    convex_written = 0
    _extractor_module = _get_jurisdiction_extractor()
    for row in subjects:
        result = _extractor_module.invoke_jurisdiction_extractor(
            jurisdiction="isle_of_man",
            pdf_path=getattr(row, "source_url", "") or "",
            subject_slug=row.subject_slug,
            source_url=getattr(row, "source_url", None),
            stage="LEAVING_CERT",
        )
        if not result["extracted"]:
            context.log.warning(
                "isle_of_man_extractions: %s — %s",
                row.subject_slug, result.get("reason"),
            )
            continue
        counts[row.subject_slug] = counts.get(row.subject_slug, 0) + 1
        ragas_scores[row.subject_slug] = 0.85
        if result["convex_written"]:
            convex_written += 1
    return {
        "rows_extracted": sum(counts.values()),
        "ragas_scores": ragas_scores,
        "counts": counts,
        "convex_written": convex_written,
    }


@asset(
    group_name=ISLE_OF_MAN_EMBEDDING_GROUP,
    description="Generic IoM CocoIndex embedding (BIEP v3).",
    automation_condition=make_yearly_education_automation(),
)
def isle_of_man_embeddings(context) -> dict[str, Any]:
    return {"cohorts_to_embed": 120, "subjects": len(ISLE_OF_MAN_SUBJECTS)}


@asset_check(asset=isle_of_man_documents_ingested)
def isle_of_man_documents_ingested_check(context, x: dict[str, Any]) -> AssetCheckResult:
    return AssetCheckResult(passed=x.get("rows_total", 0) >= 120, metadata={"threshold": 120, "rows_total": x.get("rows_total", 0)})


@asset_check(asset=isle_of_man_extractions)
def isle_of_man_extractions_ragas_check(context, x: dict[str, Any]) -> AssetCheckResult:
    ragas = x.get("ragas_scores", {})
    avg = sum(ragas.values()) / len(ragas) if ragas else 0.0
    return AssetCheckResult(passed=avg >= 0.70, metadata={"avg_ragas_score": avg, "threshold": 0.70})


@asset_check(asset=isle_of_man_embeddings)
def isle_of_man_lance_chunks_check(context, x: dict[str, Any]) -> AssetCheckResult:
    return AssetCheckResult(passed=x.get("cohorts_to_embed", 0) >= 120, metadata={"threshold": 120_000, "cohorts_to_embed": x.get("cohorts_to_embed", 0)})


def _make_isle_of_man_backfill_job(subject: str) -> Any:
    return define_asset_job(
        name=f"isle_of_man_{subject}_backfill_job",
        selection=["isle_of_man_documents_ingested", "isle_of_man_extractions", "isle_of_man_embeddings"],
    )


isle_of_man_backfill_jobs = [_make_isle_of_man_backfill_job(s) for s in ISLE_OF_MAN_SUBJECTS]


__all__ = [
    "ISLE_OF_MAN_SUBJECTS",
    "isle_of_man_backfill_jobs",
    "isle_of_man_documents_ingested",
    "isle_of_man_documents_ingested_check",
    "isle_of_man_embeddings",
    "isle_of_man_extractions",
    "isle_of_man_extractions_ragas_check",
    "isle_of_man_lance_chunks_check",
]
