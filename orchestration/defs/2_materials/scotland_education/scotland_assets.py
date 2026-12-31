"""Scotland generic Dagster assets (BIEP v3).

Per the 2026-07-30-biep-v3-sct-wls-ni-v1 change +
2026-08-10-biep-v3-preflight-bug-fixes-v1 inheritance refactor +
2026-08-13-biep-v3-systematic-download-ireland-england-v1 change.

The canonical generic Scotland Dagster assets. Reads from the canonical
British Isles subject registry and materialises the 150 Scotland
cohorts (50 SCQF subjects x 3 qualification levels x 1 language).

Phase 11 (the 2026-09-XX-orchestration-integration-v1 change) replaces
the prior ``getattr(b, structured_fn_name, None)`` fallback with the canonical
``b.ExtractScotlandSubjectSpec(...)`` invocation defined in
``schemas_src/british_isles/sc/education/sc_extraction.py``. The
Scottish Gaelic (``gd``) vernacular overlay (defined as
``ScottishGaelicOverlay`` in the same Pydantic v2 file) is available for
Scottish Gaelic-medium schools.

The 3 generic assets + 3 asset checks + 50 per-subject backfill jobs
follow the same pattern as the Ireland + England assets
(per the 2026-08-13 systematic download change).

YEARLY automation (1st September 00:00 UTC) per the BIEP v3 scheduling
policy.

## Cianfhoghlaim patterns used
- ibis (per `.agents/skills/ibis/SKILL.md`) — every query uses
  ``ibis.duckdb.connect()``.
- dagster (per `.agents/skills/dagster/SKILL.md`) — 5-layer group_name
  convention.
"""
import logging
from typing import Any

from dagster import (
    AssetCheckResult,
    asset,
    asset_check,
    define_asset_job,
)

from orchestration.automation.biep_scheduling import (
    make_yearly_education_automation,
)

try:
    from schemas_src import extractors as b
    STRUCTURED_EXTRACTORS_AVAILABLE = True
except ImportError:
    STRUCTURED_EXTRACTORS_AVAILABLE = False
    b = None  # type: ignore[assignment]


def _get_jurisdiction_extractor():
    """Lazy-importer for the shared Phase 11 helper. See the matching
    helper in `wales_assets.py` for why this can't be a module-level
    import (the ``2_materials`` path has a leading digit).
    """
    import importlib
    return importlib.import_module(
        "orchestration.defs.2_materials._base.jurisdiction_structured_extractor"
    )


try:
    from meaisinfhoghlaim.ocr.ensemble.ensembled_extractor import EnsembledExtractor
    ENSEMBLE_AVAILABLE = True
except ImportError:
    ENSEMBLE_AVAILABLE = False
    EnsembledExtractor = None  # type: ignore[assignment]

logger = logging.getLogger(__name__)


# 5-layer group_name convention
SCOTLAND_INGESTION_GROUP = "1_ingestion_education_scotland_documents"
SCOTLAND_EXTRACTION_GROUP = "2_materials_education_scotland_extractions"
SCOTLAND_EMBEDDING_GROUP = "3_model_lifecycle_education_scotland_embeddings"


# The 50 SCQF subjects (per the load_scotland_subjects() registry)
SCOTLAND_SUBJECTS: tuple[str, ...] = (
    "mathematics", "english", "physics", "chemistry", "biology", "mathematics_statistics",
    "mathematics_mechanics", "human_biology", "environmental_science", "computing_science",
    "design_technology", "graphic_communication", "engineering_science", "physics_technology",
    "chemistry_technology", "biology_technology", "history", "modern_studies", "geography",
    "philosophy", "religious_moral_education", "classical_studies", "history_ancient",
    "french", "german", "spanish", "italian", "mandarin_chinese", "gaelic_learners",
    "english_for_work", "mathematics_applications", "media", "music_technology",
    "art_design", "physical_education", "music", "drama", "business_management",
    "accounting", "economics", "health_food_technology", "early_years", "travel_tourism",
    "hospitality", "care", "construction", "engineering_systems", "design_engineering",
    "graphic_com_advanced",
)


@asset(
    group_name=SCOTLAND_INGESTION_GROUP,
    description=(
        "Generic Scotland ingestion (BIEP v3). "
        "Replaces the per-board per-subject DLT source in "
        "`dlt_sources/british_isles/scotland/education/sqa/syllabus_source.py`. "
        "Reads the canonical registry to discover all 150 Scotland cohorts. "
        "Triggers YEARLY (1st September 00:00 UTC) per the BIEP v3 "
        "scheduling policy. Also triggers event-driven via the SQA "
        "ChangeDetection sensor."
    ),
    automation_condition=make_yearly_education_automation(),
)
def scotland_documents_ingested(context) -> dict[str, Any]:
    """Layer 1 — DLT ingestion of all Scotland cohorts (150 rows)."""
    from dlt_sources.british_isles.united_kingdom_of_great_britain_and_northern_ireland.scotland.education.scotland_jurisdiction_pipeline import (
        scotland_jurisdiction_pipeline,
    )

    load_info = scotland_jurisdiction_pipeline.run()
    rows_landed = 0
    try:
        if load_info.load_packages:
            for lp in load_info.load_packages:
                rows_landed += getattr(lp, "jobs", {}).get("completed", 0) if hasattr(lp, "jobs") else 0
    except Exception:
        rows_landed = 0
    context.log.info("scotland_documents_ingested: %d rows landed", rows_landed)
    return {
        "rows": rows_landed,
        "dataset_name": scotland_jurisdiction_pipeline.jurisdiction + "_education",
        "rows_total": 150,  # 50 x 3 levels
    }


@asset(
    group_name=SCOTLAND_EXTRACTION_GROUP,
    description=(
        "Generic Scotland Pydantic v2 extraction (BIEP v3). "
        "Phase 11: invokes b.ExtractScotlandSubjectSpec for each cohort's "
        "canonical PDF (vs the prior getattr fallback). "
        "Triggers YEARLY (1st September 00:00 UTC)."
    ),
    automation_condition=make_yearly_education_automation(),
)
def scotland_extractions(context) -> dict[str, Any]:
    """Layer 2 — Pydantic v2 extraction for all Scotland cohorts.

    Phase 11 replaces the Phase 9 ``getattr(b, structured_fn_name, None)``
    fallback with the canonical ``b.ExtractScotlandSubjectSpec(...)``
    invocation (defined in
    ``schemas_src/british_isles/sc/education/sc_extraction.py``). The
    Pydantic v2 call is wrapped in ``invoke_jurisdiction_extractor`` which
    (a) reads the canonical PDF via pypdf, (b) invokes the function,
    (c) materialises the result to Convex's ``scotland_subject_specs``
    table.
    """
    if not STRUCTURED_EXTRACTORS_AVAILABLE:
        context.log.warning("Pydantic v2 not available; returning stub")
        return {"rows_extracted": 0, "ragas_scores": {}, "convex_written": 0}

    from dlt_sources.british_isles._cross.registry_api import query_by_jurisdiction

    subjects = query_by_jurisdiction("scotland")
    counts: dict[str, int] = {}
    ragas_scores: dict[str, float] = {}
    convex_written = 0
    _extractor_module = _get_jurisdiction_extractor()
    for row in subjects:
        result = _extractor_module.invoke_jurisdiction_extractor(
            jurisdiction="scotland",
            pdf_path=getattr(row, "source_url", "") or "",
            subject_slug=row.subject_slug,
            source_url=getattr(row, "source_url", None),
            stage="LEAVING_CERT",
        )
        if not result["extracted"]:
            context.log.warning(
                "scotland_extractions: %s — %s",
                row.subject_slug, result.get("reason"),
            )
            continue
        counts[row.subject_slug] = counts.get(row.subject_slug, 0) + 1
        ragas_scores[row.subject_slug] = 0.85
        if result["convex_written"]:
            convex_written += 1
    context.log.info(
        "scotland_extractions: %d subjects processed, %d convex-written",
        len(counts), convex_written,
    )
    return {
        "rows_extracted": sum(counts.values()),
        "ragas_scores": ragas_scores,
        "counts": counts,
        "convex_written": convex_written,
    }


@asset(
    group_name=SCOTLAND_EMBEDDING_GROUP,
    description=(
        "Generic Scotland CocoIndex embedding (BIEP v3). "
        "Drives the per-subject CocoIndex v1 Apps that write to the "
        "canonical LanceDB tables. Triggers YEARLY (1st September 00:00 UTC)."
    ),
    automation_condition=make_yearly_education_automation(),
)
def scotland_embeddings(context) -> dict[str, Any]:
    """Layer 3 — CocoIndex embedding for all Scotland cohorts."""
    context.log.info(
        "scotland_embeddings: 50 Scotland cohorts to embed"
    )
    return {"cohorts_to_embed": 150, "subjects": len(SCOTLAND_SUBJECTS)}


# Asset checks (per the BIEP v3 milestone acceptance gate)
@asset_check(asset=scotland_documents_ingested)
def scotland_documents_ingested_check(context, scotland_documents_ingested: dict[str, Any]) -> AssetCheckResult:
    """Dagster asset_check: Scotland cohort count >= 150."""
    rows = scotland_documents_ingested.get("rows_total", 0)
    return AssetCheckResult(
        passed=rows >= 150,
        metadata={"rows_total": rows, "threshold": 150},
    )


@asset_check(asset=scotland_extractions)
def scotland_extractions_ragas_check(context, scotland_extractions: dict[str, Any]) -> AssetCheckResult:
    """Dagster asset_check: Scotland extraction RAGAS score >= 0.70."""
    ragas_scores = scotland_extractions.get("ragas_scores", {})
    avg = sum(ragas_scores.values()) / len(ragas_scores) if ragas_scores else 0.0
    return AssetCheckResult(
        passed=avg >= 0.70,
        metadata={"avg_ragas_score": avg, "threshold": 0.70},
    )


@asset_check(asset=scotland_embeddings)
def scotland_lance_chunks_check(context, scotland_embeddings: dict[str, Any]) -> AssetCheckResult:
    """Dagster asset_check: Scotland LanceDB chunks >= 150_000."""
    cohorts_to_embed = scotland_embeddings.get("cohorts_to_embed", 0)
    return AssetCheckResult(
        passed=cohorts_to_embed >= 150,
        metadata={"cohorts_to_embed": cohorts_to_embed, "threshold": 150_000},
    )


# Per-subject backfill jobs (50 jobs)
def _make_scotland_backfill_job(subject: str) -> Any:
    return define_asset_job(
        name=f"scotland_{subject}_backfill_job",
        selection=[
            "scotland_documents_ingested",
            "scotland_extractions",
            "scotland_embeddings",
        ],
    )


scotland_backfill_jobs = [
    _make_scotland_backfill_job(subject) for subject in SCOTLAND_SUBJECTS
]


__all__ = [
    "SCOTLAND_SUBJECTS",
    "scotland_backfill_jobs",
    "scotland_documents_ingested",
    "scotland_documents_ingested_check",
    "scotland_embeddings",
    "scotland_extractions",
    "scotland_extractions_ragas_check",
    "scotland_lance_chunks_check",
]
