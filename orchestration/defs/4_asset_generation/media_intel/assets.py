"""Layer 4 Asset Generation — per-medium and cross-medium marimo explorer notebooks."""
from typing import Any

from dagster import AssetExecutionContext, asset


@asset(
    group_name="4_asset_generation_media_intel_cross_media",
    compute_kind="marimo",
    description="L4 Asset Generation — per-medium marimo explorer (`notebooks/media_intel_explorer_per_medium.py`).",
)
def media_intel_explorer_per_medium_notebook(
    context: AssetExecutionContext,
    media_descriptors_embedding: dict[str, Any],
) -> dict[str, Any]:
    total = media_descriptors_embedding["total_descriptor_count"]
    context.add_output_metadata(
        {
            "notebook": "notebooks/media_intel_explorer_per_medium.py",
            "total_descriptors": total,
        }
    )
    return {
        "notebook": "notebooks/media_intel_explorer_per_medium.py",
        "ready": total > 0,
    }


@asset(
    group_name="4_asset_generation_media_intel_cross_media",
    compute_kind="marimo",
    description="L4 Asset Generation — cross-medium marimo explorer (`notebooks/media_intel_explorer_cross_medium.py`).",
)
def media_intel_explorer_cross_medium_notebook(
    context: AssetExecutionContext,
    cross_medium_compare_embedding: dict[str, Any],
) -> dict[str, Any]:
    ready = bool(cross_medium_compare_embedding["ready"])
    context.add_output_metadata(
        {
            "notebook": "notebooks/media_intel_explorer_cross_medium.py",
            "ready": ready,
        }
    )
    return {
        "notebook": "notebooks/media_intel_explorer_cross_medium.py",
        "ready": ready,
    }


__all__ = [
    "media_intel_explorer_cross_medium_notebook",
    "media_intel_explorer_per_medium_notebook",
]
