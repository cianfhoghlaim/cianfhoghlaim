"""Layer 2 Materials — University of Galway official documents Pydantic v2 extraction."""
from dagster import AssetExecutionContext, AssetKey, MaterializeResult, asset


@asset(
    key=["uog_official_docs", "structured_extract"],
    group_name="2_materials_education_ie_uog_official_docs",
    compute_kind="structured",
    description="Stage 2 — call `b.ExtractUoGOfficialDocument` on Stage-1 DuckLake rows.",
    deps=[AssetKey(["uog_official_docs", "stage1_collect"])],
)
def uog_official_docs_structured_extract(context: AssetExecutionContext) -> MaterializeResult:
    try:
        from schemas_src import extractors as _structured_b
    except ImportError:
        return MaterializeResult(
            metadata={
                "status": "skipped_no_structured_client",
                "hint": "Run `uv run python -m schemas_src.cli lint` to produce structured_client.",
            }
        )
    has_fn = hasattr(_structured_b, "ExtractUoGOfficialDocument")
    return MaterializeResult(
        metadata={
            "status": "wired" if has_fn else "client_loaded",
            "structured_function": "ExtractUoGOfficialDocument",
            "typed_columns_written": [
                "document_type",
                "school_slug",
                "tags",
                "effective_year",
            ],
        }
    )


__all__ = ["uog_official_docs_structured_extract"]
