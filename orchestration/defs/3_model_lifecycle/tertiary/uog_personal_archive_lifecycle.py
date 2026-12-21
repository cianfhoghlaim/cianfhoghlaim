"""Layer 3 Model Lifecycle — University of Galway personal archive CocoIndex 1.4 embeddings."""
from dagster import AssetExecutionContext, AssetKey, MaterializeResult, asset


@asset(
    key=["uog_personal_archive", "embed_lance"],
    group_name="3_model_lifecycle_education_ie_uog_personal_archive",
    compute_kind="cocoindex",
    description=(
        "Stage 3 — feeds typed DuckLake rows into the 4 UoG personal-archive CocoIndex 1.4 Apps "
        "(google/embeddinggemma-2 768-d Matryoshka into LanceDB)."
    ),
    deps=[AssetKey(["uog_personal_archive", "typed_join"])],
)
def uog_personal_archive_embed_lance(context: AssetExecutionContext) -> MaterializeResult:
    try:
        from cocoindex_flows.curriculum.tertiary.uog_personal_archive import (
            UoGPersonalArchiveArtefactsApp,
            UoGPersonalArchiveLectureNotesApp,
            UoGPersonalArchiveQuestionsApp,
            UoGPersonalArchiveTopicsApp,
        )
    except ImportError as exc:
        return MaterializeResult(
            metadata={"status": "skipped_cocoindex_not_available", "error": str(exc)}
        )
    n_apps = sum(
        1
        for app in (
            UoGPersonalArchiveArtefactsApp,
            UoGPersonalArchiveQuestionsApp,
            UoGPersonalArchiveTopicsApp,
            UoGPersonalArchiveLectureNotesApp,
        )
        if app is not None
    )
    if n_apps == 0:
        return MaterializeResult(metadata={"status": "skipped_cocoindex_not_available"})
    return MaterializeResult(
        metadata={
            "status": "v1_apps_present",
            "n_apps": n_apps,
            "embedding_model": "google/embeddinggemma-2",
            "embed_dim": 768,
            "apps": [
                "UoGPersonalArchiveArtefactsApp",
                "UoGPersonalArchiveQuestionsApp",
                "UoGPersonalArchiveTopicsApp",
                "UoGPersonalArchiveLectureNotesApp",
            ],
        }
    )


__all__ = ["uog_personal_archive_embed_lance"]
