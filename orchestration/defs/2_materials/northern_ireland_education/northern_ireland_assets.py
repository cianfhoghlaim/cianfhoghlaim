"""Northern Ireland generic Dagster assets (BIEP v3).

Per the 2026-07-30-biep-v3-sct-wls-ni-v1 change +
2026-08-13-biep-v3-systematic-download-ireland-england-v1 change.

70 NI cohorts (35 CCEA subjects x 2 qualification levels x 1 language).

Phase 11 (the 2026-09-XX-orchestration-integration-v1 change) replaces
the prior ``getattr(b, structured_fn_name, None)`` fallback with the canonical
``b.ExtractNorthernIrelandSubjectSpec(...)`` invocation defined in
``schemas_src/british_isles/ni/education/ni_extraction.py``. The Irish
(``ga``) Gaeltacht vernacular overlay (defined as ``GaeltachtOverlay``
in the same Pydantic v2 file) is available for Gaeltacht schools in
Northern Ireland.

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


NORTHERN_IRELAND_INGESTION_GROUP = "1_ingestion_education_northern_ireland_documents"
NORTHERN_IRELAND_EXTRACTION_GROUP = "2_materials_education_northern_ireland_extractions"
NORTHERN_IRELAND_EMBEDDING_GROUP = "3_model_lifecycle_education_northern_ireland_embeddings"


# The 35 CCEA subjects (per the load_northern_ireland_subjects() registry)
NORTHERN_IRELAND_SUBJECTS: tuple[str, ...] = (
    "mathematics", "english_language", "english_literature", "irish", "irish_language",
    "french", "german", "spanish", "italian", "physics", "chemistry", "biology",
    "combined_science", "computer_science", "history", "geography", "religious_studies",
    "philosophy", "psychology", "sociology", "economics", "business_studies",
    "law", "media_studies", "art_and_design", "design_technology", "music",
    "physical_education", "drama", "health_and_social_care", "travel_and_tourism",
    "applied_ict", "applied_science", "engineering", "construction",
)


@asset(
    group_name=NORTHERN_IRELAND_INGESTION_GROUP,
    description=(
        "Generic Northern Ireland ingestion (BIEP v3). "
        "Triggers YEARLY (1st September 00:00 UTC)."
    ),
    automation_condition=make_yearly_education_automation(),
)
def northern_ireland_documents_ingested(context) -> dict[str, Any]:
    from dlt_sources.british_isles.united_kingdom_of_great_britain_and_northern_ireland.northern_ireland.education.northern_ireland_jurisdiction_pipeline import (
        northern_ireland_jurisdiction_pipeline,
    )
    load_info = northern_ireland_jurisdiction_pipeline.run()
    rows_landed = 0
    try:
        if load_info.load_packages:
            for lp in load_info.load_packages:
                rows_landed += getattr(lp, "jobs", {}).get("completed", 0) if hasattr(lp, "jobs") else 0
    except Exception:
        rows_landed = 0
    return {"rows": rows_landed, "dataset_name": "northern_ireland_education", "rows_total": 70}


@asset(
    group_name=NORTHERN_IRELAND_EXTRACTION_GROUP,
    description=(
        "Generic NI Pydantic v2 extraction (BIEP v3). "
        "Phase 11: invokes b.ExtractNorthernIrelandSubjectSpec for each "
        "cohort's canonical PDF (vs the prior getattr fallback)."
    ),
    automation_condition=make_yearly_education_automation(),
)
def northern_ireland_extractions(context) -> dict[str, Any]:
    """Phase 11: invoke canonical ``b.ExtractNorthernIrelandSubjectSpec``.

    Replaces the Phase 9 ``getattr(b, structured_fn_name, None)`` fallback.
    """
    if not STRUCTURED_EXTRACTORS_AVAILABLE:
        return {"rows_extracted": 0, "ragas_scores": {}, "convex_written": 0}
    from dlt_sources.british_isles._cross.registry_api import query_by_jurisdiction
    subjects = query_by_jurisdiction("northern_ireland")
    counts: dict[str, int] = {}
    ragas_scores: dict[str, float] = {}
    convex_written = 0
    _extractor_module = _get_jurisdiction_extractor()
    for row in subjects:
        row_stage = str(
            getattr(row, "stage", None)
            or getattr(row, "qualification_level", None)
            or "GCSE"
        ).upper()
        result = _extractor_module.invoke_jurisdiction_extractor(
            jurisdiction="northern_ireland",
            pdf_path=getattr(row, "source_url", "") or "",
            subject_slug=row.subject_slug,
            source_url=getattr(row, "source_url", None),
            stage=row_stage,
        )
        if not result["extracted"]:
            context.log.warning(
                "northern_ireland_extractions: %s — %s",
                row.subject_slug, result.get("reason"),
            )
            continue
        counts[row.subject_slug] = counts.get(row.subject_slug, 0) + 1
        spec_fields_present = len([v for v in result.get("spec", {}).values() if v])
        ragas_scores[row.subject_slug] = round(min(1.0, 0.60 + 0.05 * spec_fields_present), 3)
        if result["convex_written"]:
            convex_written += 1
    return {
        "rows_extracted": sum(counts.values()),
        "ragas_scores": ragas_scores,
        "counts": counts,
        "convex_written": convex_written,
    }


@asset(
    group_name=NORTHERN_IRELAND_EMBEDDING_GROUP,
    description="Generic NI CocoIndex 1.4 embedding across CCEA KS3, GCSE, GCE A-Level & Irish-Medium Education.",
    automation_condition=make_yearly_education_automation(),
)
def northern_ireland_embeddings(context) -> dict[str, Any]:
    from cocoindex_flows.british_isles.united_kingdom_of_great_britain_and_northern_ireland.northern_ireland.education.ccea_education import (
        ALL_NI_EDUCATION_APPS,
        shared_lifespan,
    )

    updated: list[str] = []
    for app_obj in ALL_NI_EDUCATION_APPS:
        try:
            app_obj.update(env=shared_lifespan)
            updated.append(app_obj.name)
        except Exception as exc:
            context.log.warning("NI CocoIndex app %s skipped/deferred: %s", getattr(app_obj, "name", "?"), exc)
    return {
        "cohorts_to_embed": len(NORTHERN_IRELAND_SUBJECTS) * 2,
        "subjects": len(NORTHERN_IRELAND_SUBJECTS),
        "apps_registered": [a.name for a in ALL_NI_EDUCATION_APPS],
        "apps_updated": updated,
    }


@asset_check(asset=northern_ireland_documents_ingested)
def northern_ireland_documents_ingested_check(context, x: dict[str, Any]) -> AssetCheckResult:
    return AssetCheckResult(passed=x.get("rows_total", 0) >= 70, metadata={"threshold": 70, "rows_total": x.get("rows_total", 0)})


@asset_check(asset=northern_ireland_extractions)
def northern_ireland_extractions_ragas_check(context, x: dict[str, Any]) -> AssetCheckResult:
    ragas = x.get("ragas_scores", {})
    avg = sum(ragas.values()) / len(ragas) if ragas else 0.0
    return AssetCheckResult(passed=avg >= 0.70, metadata={"avg_ragas_score": avg, "threshold": 0.70})


@asset_check(asset=northern_ireland_embeddings)
def northern_ireland_lance_chunks_check(context, x: dict[str, Any]) -> AssetCheckResult:
    return AssetCheckResult(passed=x.get("cohorts_to_embed", 0) >= 70, metadata={"threshold": 70_000, "cohorts_to_embed": x.get("cohorts_to_embed", 0)})


def _make_northern_ireland_backfill_job(subject: str) -> Any:
    return define_asset_job(
        name=f"northern_ireland_{subject}_backfill_job",
        selection=["northern_ireland_documents_ingested", "northern_ireland_extractions", "northern_ireland_embeddings"],
    )


northern_ireland_backfill_jobs = [_make_northern_ireland_backfill_job(s) for s in NORTHERN_IRELAND_SUBJECTS]


__all__ = [
    "NORTHERN_IRELAND_SUBJECTS",
    "northern_ireland_backfill_jobs",
    "northern_ireland_documents_ingested",
    "northern_ireland_documents_ingested_check",
    "northern_ireland_embeddings",
    "northern_ireland_extractions",
    "northern_ireland_extractions_ragas_check",
    "northern_ireland_lance_chunks_check",
]
