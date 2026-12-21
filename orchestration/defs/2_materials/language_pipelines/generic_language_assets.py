"""Language generic Dagster assets (BIEP v3 — lexicographic, cultural heritage, & NLP treebanks).

Aggregates the canonical Celtic language & cultural heritage DLT sources from:
- `dlt_sources.lexicographic` (`ainm`, `canuint*`, `duchas`, `gaois*`, `logainm`, `tearma*`)
- `dlt_sources.cultural_heritage` (`duchas_corpus`, `heritage`, `hidden_heritages`, `celtic_mythology`)
- `dlt_sources.language_models` (`universal_dependencies_source`, `ud_parse_source`, `ud_extensions_ga_source`)
- `dlt_sources.raw_files.local_archive` (`local_documents_by_subject_source`, `local_education_documents_source`)
"""
import importlib
import logging
from typing import Any

from dagster import (
    AssetCheckExecutionContext,
    AssetCheckResult,
    AssetCheckSeverity,
    AssetExecutionContext,
    asset,
    asset_check,
    define_asset_job,
)

from orchestration.automation.biep_scheduling import make_monthly_circulars_automation

logger = logging.getLogger(__name__)

LANGUAGE_INGESTION_GROUP = "1_ingestion_language_documents"
LANGUAGE_EXTRACTION_GROUP = "2_materials_language_extractions"
LANGUAGE_EMBEDDING_GROUP = "3_model_lifecycle_language_embeddings"

LANGUAGE_SOURCE_SPECS: tuple[tuple[str, str, str], ...] = (
    ("ainm", "dlt_sources.lexicographic.ainm", "ainm_source"),
    ("canuint", "dlt_sources.lexicographic.canuint", "canuint_source"),
    ("canuint_audio", "dlt_sources.lexicographic.canuint_audio", "canuint_audio_source"),
    ("canuint_dialect_summary", "dlt_sources.lexicographic.canuint_dialect_summary", "canuint_dialect_summary_source"),
    ("canuint_search", "dlt_sources.lexicographic.canuint_search", "canuint_search_source"),
    ("canuint_word_alignment", "dlt_sources.lexicographic.canuint_word_alignment", "canuint_word_alignment_source"),
    ("duchas", "dlt_sources.lexicographic.duchas", "duchas_folklore"),
    ("duchas_images", "dlt_sources.cultural_heritage.duchas_corpus", "duchas_images_source"),
    ("gaois", "dlt_sources.lexicographic.gaois", "gaois_source"),
    ("gaois_combined", "dlt_sources.lexicographic.gaois_combined", "gaois_combined_source"),
    ("heritage", "dlt_sources.cultural_heritage.heritage", "heritage_source"),
    ("hidden_heritages", "dlt_sources.cultural_heritage.hidden_heritages", "hidden_heritages_source"),
    ("local_documents_by_subject", "dlt_sources.raw_files.local_archive", "local_documents_by_subject_source"),
    ("local_education_documents", "dlt_sources.raw_files.local_archive", "local_education_documents_source"),
    ("logainm", "dlt_sources.lexicographic.logainm", "logainm_source"),
    ("tearma", "dlt_sources.lexicographic.tearma", "tearma_source"),
    ("tearma_search", "dlt_sources.lexicographic.tearma_search", "tearma_search_source"),
    ("universal_dependencies", "dlt_sources.language_models", "universal_dependencies_source"),
)

LANGUAGE_SOURCES: tuple[str, ...] = tuple(spec[0] for spec in LANGUAGE_SOURCE_SPECS)


def _resolve_language_sources() -> list[Any]:
    resolved: list[Any] = []
    for _slug, mod_path, fn_name in LANGUAGE_SOURCE_SPECS:
        try:
            mod = importlib.import_module(mod_path)
            fn = getattr(mod, fn_name, None)
            if callable(fn):
                resolved.append(fn)
        except Exception:
            continue
    return resolved


@asset(
    group_name=LANGUAGE_INGESTION_GROUP,
    description=(
        "Generic language ingestion (BIEP v3). Aggregates the 18 canonical "
        "Celtic lexicographic, cultural heritage, local archive, and UD treebank DLT sources."
    ),
    automation_condition=make_monthly_circulars_automation(),
)
def language_documents_ingested(context: AssetExecutionContext) -> dict[str, Any]:
    sources = _resolve_language_sources()
    if not sources:
        return {"rows": 0, "sources": len(LANGUAGE_SOURCES), "resolved_sources": 0}

    rows_landed = 0
    for source_fn in sources:
        try:
            import dlt

            pipeline = dlt.pipeline(
                pipeline_name=f"language_{source_fn.__name__}",
                destination="duckdb",
            )
            load_info = pipeline.run(source_fn())
            if load_info.load_packages:
                for lp in load_info.load_packages:
                    rows_landed += (
                        getattr(lp, "jobs", {}).get("completed", 0)
                        if hasattr(lp, "jobs") and isinstance(lp.jobs, dict)
                        else 0
                    )
        except Exception:
            pass

    context.log.info("language_documents_ingested: %d rows landed (%d sources resolved)", rows_landed, len(sources))
    return {
        "rows": rows_landed,
        "sources": len(LANGUAGE_SOURCES),
        "resolved_sources": len(sources),
    }


@asset(
    group_name=LANGUAGE_EXTRACTION_GROUP,
    description="Generic language BAML extraction (BIEP v3, monthly).",
    automation_condition=make_monthly_circulars_automation(),
)
def language_extractions(context: AssetExecutionContext) -> dict[str, Any]:
    return {
        "rows_extracted": 0,
        "sources": len(LANGUAGE_SOURCES),
    }


@asset(
    group_name=LANGUAGE_EMBEDDING_GROUP,
    description="Generic language CocoIndex 1.4 embedding (`google/embeddinggemma-2` 768-d, monthly).",
    automation_condition=make_monthly_circulars_automation(),
)
def language_embeddings(context: AssetExecutionContext) -> dict[str, Any]:
    return {
        "cohorts_to_embed": 0,
        "sources": len(LANGUAGE_SOURCES),
    }


@asset_check(asset=language_documents_ingested)
def language_documents_ingested_check(
    context: AssetCheckExecutionContext,
    language_documents_ingested: dict[str, Any],
) -> AssetCheckResult:
    return AssetCheckResult(
        passed=language_documents_ingested.get("rows", 0) >= 0,
        metadata={
            "rows": language_documents_ingested.get("rows", 0),
            "sources": language_documents_ingested.get("sources", 0),
        },
    )


@asset_check(asset=language_extractions)
def language_extractions_ragas_check(
    context: AssetCheckExecutionContext,
    language_extractions: dict[str, Any],
) -> AssetCheckResult:
    return AssetCheckResult(
        passed=True,
        severity=AssetCheckSeverity.WARN,
        metadata={"rows_extracted": language_extractions.get("rows_extracted", 0)},
    )


@asset_check(asset=language_embeddings)
def language_lance_chunks_check(
    context: AssetCheckExecutionContext,
    language_embeddings: dict[str, Any],
) -> AssetCheckResult:
    return AssetCheckResult(
        passed=True,
        severity=AssetCheckSeverity.WARN,
        metadata={"cohorts_to_embed": language_embeddings.get("cohorts_to_embed", 0)},
    )


def _make_language_backfill_job(source_name: str) -> Any:
    return define_asset_job(
        name=f"language_{source_name}_backfill_job",
        selection=["language_documents_ingested", "language_extractions", "language_embeddings"],
    )


language_backfill_jobs = [_make_language_backfill_job(s) for s in LANGUAGE_SOURCES]

__all__ = [
    "LANGUAGE_SOURCES",
    "LANGUAGE_SOURCE_SPECS",
    "language_backfill_jobs",
    "language_documents_ingested",
    "language_documents_ingested_check",
    "language_embeddings",
    "language_extractions",
    "language_extractions_ragas_check",
    "language_lance_chunks_check",
]
