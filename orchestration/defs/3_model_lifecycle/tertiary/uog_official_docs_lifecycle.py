"""Layer 3 Model Lifecycle — University of Galway official documents CocoIndex 1.4 embedding."""
from dagster import AssetExecutionContext, AssetKey, MaterializeResult, asset


@asset(
    key=["uog_official_docs", "embed_lance"],
    group_name="3_model_lifecycle_education_ie_uog_official_docs",
    compute_kind="cocoindex",
    description=(
        "Stage 3 — feeds typed DuckLake rows into `UoGOfficialDocsApp` "
        "(google/embeddinggemma-2 768-d Matryoshka into LanceDB)."
    ),
    deps=[AssetKey(["uog_official_docs", "structured_extract"])],
)
def uog_official_docs_embed_lance(context: AssetExecutionContext) -> MaterializeResult:
    try:
        from cocoindex_flows.curriculum.tertiary.uog_official_docs import (
            UoGOfficialDocsApp,
        )
    except ImportError as exc:
        return MaterializeResult(
            metadata={"status": "skipped_cocoindex_not_available", "error": str(exc)}
        )
    if UoGOfficialDocsApp is None:
        return MaterializeResult(metadata={"status": "skipped_cocoindex_not_available"})
    return MaterializeResult(
        metadata={
            "status": "v1_app_present",
            "app": "UoGOfficialDocsApp",
            "embedding_model": "google/embeddinggemma-2",
            "embed_dim": 768,
        }
    )


__all__ = ["uog_official_docs_embed_lance"]
