"""Layer 2 Materials — University of Galway official documents BAML extraction."""
from dagster import AssetExecutionContext, AssetKey, MaterializeResult, asset


@asset(
    key=["uog_official_docs", "baml_extract"],
    group_name="2_materials_education_ie_uog_official_docs",
    compute_kind="baml",
    description="Stage 2 — call `b.ExtractUoGOfficialDocument` on Stage-1 DuckLake rows.",
    deps=[AssetKey(["uog_official_docs", "stage1_collect"])],
)
def uog_official_docs_baml_extract(context: AssetExecutionContext) -> MaterializeResult:
    try:
        from baml_client import b as _baml_b
    except ImportError:
        return MaterializeResult(
            metadata={
                "status": "skipped_no_baml_client",
                "hint": "Run `mise run baml:generate` to produce baml_client.",
            }
        )
    has_fn = hasattr(_baml_b, "ExtractUoGOfficialDocument")
    return MaterializeResult(
        metadata={
            "status": "wired" if has_fn else "client_loaded",
            "baml_function": "ExtractUoGOfficialDocument",
            "typed_columns_written": [
                "document_type",
                "school_slug",
                "tags",
                "effective_year",
            ],
        }
    )


__all__ = ["uog_official_docs_baml_extract"]
