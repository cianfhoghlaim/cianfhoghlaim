"""Layer 1 Ingestion — University of Galway official documents (Stage 0 audit, Stage 1 collect, DuckLake sink)."""
from dagster import (
    AssetExecutionContext,
    AssetKey,
    MaterializeResult,
    MetadataValue,
    asset,
)

_DEFAULT_DESTINATION = "local"


@asset(
    key=["uog_official_docs", "stage0_audit"],
    group_name="1_ingestion_education_ie_uog_official_docs",
    compute_kind="sensor",
    description="Stage 0 — Crawl4AI / OSS-Browser deep audit of the 5 UoG homepages.",
)
def uog_official_docs_stage0_audit(context: AssetExecutionContext) -> MaterializeResult:
    from dlt_sources.british_isles.republic_of_ireland.education.university.official_docs import (
        uog_official_docs_source,
    )

    rows = list(
        uog_official_docs_source(destination=_DEFAULT_DESTINATION).selected_resources[
            "url_discovery_log"
        ]()
    )
    n_discovered = sum(1 for r in rows if r.get("status") == "scraped")
    credit_used = 2 * sum(1 for r in rows if r.get("credit_used") == 2)
    return MaterializeResult(
        metadata={
            "pages_audited": len({r.get("homepage", "") for r in rows if r.get("homepage")}),
            "paths_discovered": n_discovered,
            "credit_used": credit_used,
            "discovered_urls": MetadataValue.text("lake.cianfhoghlaim.university_research_sitemap"),
        }
    )


@asset(
    key=["uog_official_docs", "stage1_collect"],
    group_name="1_ingestion_education_ie_uog_official_docs",
    compute_kind="scrape",
    description="Stage 1 — bulk_scrape every path the Stage 0 audit discovered into DuckLake.",
    deps=[AssetKey(["uog_official_docs", "stage0_audit"])],
)
def uog_official_docs_stage1_collect(context: AssetExecutionContext) -> MaterializeResult:
    from dlt_sources.british_isles.republic_of_ireland.education.university.official_docs import (
        uog_official_docs_source,
    )

    rows = list(
        uog_official_docs_source(destination=_DEFAULT_DESTINATION).selected_resources[
            "official_documents"
        ]()
    )
    n = sum(1 for r in rows if r.get("status") == "scraped")
    return MaterializeResult(
        metadata={
            "rows_collected": n,
            "ducklake_table": "lake.cianfhoghlaim.uog_official_documents",
        }
    )


@asset(
    key=["uog_official_docs", "duckdb_sink"],
    group_name="1_ingestion_education_ie_uog_official_docs",
    compute_kind="ducklake",
    description="DuckLake sink verification for UoG official documents.",
    deps=[AssetKey(["uog_official_docs", "embed_lance"])],
)
def uog_official_docs_duckdb_sink(context: AssetExecutionContext) -> MaterializeResult:
    from dlt_sources.lakehouse.destinations import get_destination

    target = get_destination(_DEFAULT_DESTINATION)
    return MaterializeResult(
        metadata={
            "sink": str(target) if hasattr(target, "__str__") else "local",
            "destination_default": _DEFAULT_DESTINATION,
        }
    )


__all__ = [
    "uog_official_docs_duckdb_sink",
    "uog_official_docs_stage0_audit",
    "uog_official_docs_stage1_collect",
]
