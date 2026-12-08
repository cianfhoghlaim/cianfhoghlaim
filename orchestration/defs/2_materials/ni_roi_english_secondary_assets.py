"""Dagster Assets for Northern Ireland (CCEA KS3/GCSE/A-Level + DENI) & Republic of Ireland (JC/TY/LC + DoE) English-Medium Secondary Lakehouse."""
from __future__ import annotations

from typing import Any

import dagster as dg


@dg.asset(
    group_name="ni_roi_english_secondary",
    tags={"biep_tier": "tier1_english", "jurisdiction": "ni_roi"},
    kinds={"dlt", "ducklake", "docling"},
    description="Live CCEA KS3, GCSE, GCE A-Level & DENI secondary PDF download + LazyPDFFactory Markdown extraction into DuckLake.",
)
def ni_ccea_secondary_corpus_ingested() -> dg.MaterializeResult:
    from scripts.deploy_ni_roi_secondary_lakehouse import run_ni_roi_deployment

    report = run_ni_roi_deployment(max_ni_pdfs_per_subject=3, skip_cocoindex=True)
    return dg.MaterializeResult(
        metadata={
            "ni_documents_hydrated": report["ni_documents_count"],
            "ni_cohorts_seeded": report["ni_cohorts_count"],
        }
    )


@dg.asset(
    deps=[ni_ccea_secondary_corpus_ingested],
    group_name="ni_roi_english_secondary",
    tags={"biep_tier": "tier1_english", "jurisdiction": "republic_of_ireland"},
    kinds={"dlt", "ducklake", "baml"},
    description="Hydrates ROI Junior Cycle, Transition Year, Senior Cycle / Leaving Certificate English-medium secondary corpus + priority English Language/Literature deep-dive tables.",
)
def roi_jc_ty_lc_english_secondary_hydrated() -> dg.MaterializeResult:
    from scripts.deploy_ni_roi_secondary_lakehouse import query_lakehouse_summary

    summary = query_lakehouse_summary()
    return dg.MaterializeResult(
        metadata={
            "roi_cohorts": summary.get("roi_cohorts", 0),
            "roi_local_files_indexed": summary.get("roi_corpus_files", 0),
            "english_deep_dive_records": summary.get("english_deep_dive_count", 0),
        }
    )


@dg.asset(
    deps=[roi_jc_ty_lc_english_secondary_hydrated],
    group_name="ni_roi_english_secondary",
    tags={"biep_tier": "tier1_english", "jurisdiction": "ni_roi"},
    kinds={"ducklake", "lancedb", "cocoindex"},
    description="Materializes the 26+ NI CCEA <-> ROI NCCA/SEC cross-border secondary subject equivalency pairs and hybrid search chunks.",
)
def ni_roi_cross_border_equivalency_materialized() -> dg.MaterializeResult:
    from scripts.deploy_ni_roi_secondary_lakehouse import query_lakehouse_summary

    summary = query_lakehouse_summary()
    return dg.MaterializeResult(
        metadata={
            "ni_roi_equivalency_pairs": summary.get("ni_roi_equivalency_count", 0),
            "search_chunks_indexed": summary.get("search_chunks_count", 0),
        }
    )
