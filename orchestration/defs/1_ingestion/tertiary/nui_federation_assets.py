"""Layer 1 Ingestion — National University of Ireland (NUI) Federation."""
from dagster import AssetExecutionContext, AssetKey, MaterializeResult, asset

_DEFAULT_DESTINATION = "local"


@asset(
    key=["nui_federation", "audit"],
    group_name="1_ingestion_education_ie_nui_federation",
    compute_kind="sensor",
    description="Stage 0 — Crawl4AI / OSS-Browser audit of nui.ie/about/ federated sitemap.",
)
def nui_federation_audit(context: AssetExecutionContext) -> MaterializeResult:
    from dlt_sources.british_isles.republic_of_ireland.education.university.official_docs import (
        nui_federation_source,
    )

    rows = list(
        nui_federation_source(destination=_DEFAULT_DESTINATION).selected_resources["nui_members"]()
    )
    n_current = sum(1 for r in rows if r.get("kind") == "CONSTITUENT_UNIVERSITY")
    n_historical = sum(1 for r in rows if r.get("kind") == "HISTORICAL_MEMBER")
    return MaterializeResult(
        metadata={
            "constituents_discovered": n_current,
            "historical_members_discovered": n_historical,
            "ducklake_table": "lake.cianfhoghlaim.nui_members",
        }
    )


@asset(
    key=["nui_federation", "constituents_scrape"],
    group_name="1_ingestion_education_ie_nui_federation",
    compute_kind="scrape",
    description="Stage 1 — bulk_scrape each NUI constituent member's home_url into DuckLake.",
    deps=[AssetKey(["nui_federation", "audit"])],
)
def nui_constituents_scrape(context: AssetExecutionContext) -> MaterializeResult:
    from dlt_sources.british_isles.republic_of_ireland.education.university.official_docs import (
        nui_federation_source,
    )

    rows = list(
        nui_federation_source(destination=_DEFAULT_DESTINATION).selected_resources["nui_members"]()
    )
    return MaterializeResult(metadata={"rows": len(rows)})


@asset(
    key=["nui_federation", "archive_ingest"],
    group_name="1_ingestion_education_ie_nui_federation",
    compute_kind="scrape",
    description="Stage 1 — scrape NUI historical archive (pre-1908 QUB, 3 Queen's Colleges, Royal University).",
    deps=[AssetKey(["nui_federation", "audit"])],
)
def nui_archive_ingest(context: AssetExecutionContext) -> MaterializeResult:
    from dlt_sources.british_isles.republic_of_ireland.education.university.official_docs import (
        nui_federation_source,
    )

    rows = list(
        nui_federation_source(destination=_DEFAULT_DESTINATION).selected_resources["nui_archive"]()
    )
    return MaterializeResult(metadata={"archive_links": len(rows)})


__all__ = [
    "nui_archive_ingest",
    "nui_constituents_scrape",
    "nui_federation_audit",
]
