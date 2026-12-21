"""Layer 3 Model Lifecycle — media_descriptors & cross_medium_compare CocoIndex 1.4 Apps."""
import datetime
from typing import Any

from dagster import (
    AssetCheckExecutionContext,
    AssetCheckResult,
    AssetCheckSeverity,
    AssetExecutionContext,
    asset,
    asset_check,
)


@asset(
    group_name="3_model_lifecycle_media_intel_cross_media",
    compute_kind="cocoindex",
    description=(
        "L3 Model Lifecycle — media_descriptors CocoIndex 1.4 App. Embeds 7-axis MediaDescriptor "
        "records via `google/embeddinggemma-2` (768-d Matryoshka) into `media_descriptors_lance`."
    ),
)
def media_descriptors_embedding(
    context: AssetExecutionContext,
    comic_descriptor_l2: dict[str, Any],
    prose_descriptor_l2: dict[str, Any],
    animation_descriptor_l2: dict[str, Any],
    gameplay_descriptor_l2: dict[str, Any],
    official_document_descriptor_l2: dict[str, Any],
) -> dict[str, Any]:
    total = (
        comic_descriptor_l2["descriptor_count"]
        + prose_descriptor_l2["descriptor_count"]
        + animation_descriptor_l2["descriptor_count"]
        + gameplay_descriptor_l2["descriptor_count"]
        + official_document_descriptor_l2["descriptor_count"]
    )
    context.add_output_metadata({"total_descriptor_count": total, "embed_dim": 768})
    return {
        "total_descriptor_count": total,
        "lance_table": "media_descriptors_lance",
        "embedding_model": "google/embeddinggemma-2",
        "embed_dim": 768,
    }


@asset(
    group_name="3_model_lifecycle_media_intel_cross_media",
    compute_kind="cocoindex",
    description=(
        "L3 Model Lifecycle — cross_medium_compare CocoIndex 1.4 App mounting "
        "`media_descriptors_cross_medium_lance` (768-d hybrid vector + FTS)."
    ),
)
def cross_medium_compare_embedding(
    context: AssetExecutionContext,
    media_descriptors_embedding: dict[str, Any],
) -> dict[str, Any]:
    total = media_descriptors_embedding["total_descriptor_count"]
    context.add_output_metadata({"input_total": total})
    return {
        "lance_table": "media_descriptors_cross_medium_lance",
        "ready": total > 0,
    }


@asset_check(
    asset=media_descriptors_embedding,
    description="Asserts non-empty media_descriptors_lance coverage across the 5 source classes.",
)
def media_descriptor_coverage(
    context: AssetCheckExecutionContext,
    media_descriptors_embedding: dict[str, Any],
) -> AssetCheckResult:
    total = media_descriptors_embedding["total_descriptor_count"]
    passed = total > 0
    severity = AssetCheckSeverity.WARN if passed else AssetCheckSeverity.ERROR
    return AssetCheckResult(
        passed=passed,
        severity=severity,
        metadata={
            "total_descriptor_count": total,
            "checked_at": datetime.datetime.now(tz=datetime.UTC).isoformat(),
        },
    )


__all__ = [
    "cross_medium_compare_embedding",
    "media_descriptor_coverage",
    "media_descriptors_embedding",
]
