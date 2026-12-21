"""Layer 1 Ingestion — University of Galway Students' Union (`su.universityofgalway.ie`)."""
from dagster import AssetExecutionContext, AssetKey, MaterializeResult, asset

_DEFAULT_DESTINATION = "local"


@asset(
    key=["uog_students_union", "stage0_audit"],
    group_name="1_ingestion_education_ie_uog_students_union",
    compute_kind="sensor",
    description="Stage 0 — Crawl4AI / OSS-Browser audit of su.universityofgalway.ie.",
)
def uog_su_stage0_audit(context: AssetExecutionContext) -> MaterializeResult:
    from dlt_sources.british_isles.republic_of_ireland.education.university.official_docs import (
        uog_students_union_source,
    )

    rows = list(
        uog_students_union_source(destination=_DEFAULT_DESTINATION).selected_resources[
            "students_union_documents"
        ]()
    )
    return MaterializeResult(
        metadata={
            "su_documents_seeded": len(rows),
            "ducklake_table": "lake.cianfhoghlaim.uog_students_union_documents",
        }
    )


@asset(
    key=["uog_students_union", "collect"],
    group_name="1_ingestion_education_ie_uog_students_union",
    compute_kind="scrape",
    description="Stage 1 — bulk_scrape SU policies + class-rep handbooks into DuckLake.",
    deps=[AssetKey(["uog_students_union", "stage0_audit"])],
)
def uog_su_collect(context: AssetExecutionContext) -> MaterializeResult:
    from dlt_sources.british_isles.republic_of_ireland.education.university.official_docs import (
        uog_students_union_source,
    )

    rows = list(
        uog_students_union_source(destination=_DEFAULT_DESTINATION).selected_resources[
            "students_union_documents"
        ]()
    )
    handbooks = list(
        uog_students_union_source(destination=_DEFAULT_DESTINATION).selected_resources[
            "class_rep_handbooks"
        ]()
    )
    return MaterializeResult(
        metadata={
            "rows_collected": len(rows),
            "class_rep_handbooks": len(handbooks),
        }
    )


__all__ = [
    "uog_su_collect",
    "uog_su_stage0_audit",
]
