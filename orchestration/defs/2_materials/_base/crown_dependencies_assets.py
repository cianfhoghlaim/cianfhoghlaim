"""Crown Dependencies jurisdiction Dagster assets — JurisdictionAssetsBase builder."""
from __future__ import annotations

from .jurisdiction_assets_base import make_jurisdiction_assets


def _pipeline_factory():
    """Lazy-imported factory for the Crown Dependencies pipeline."""
    from dlt_sources.british_isles.crown_dependencies.education.crown_dependencies_jurisdiction_pipeline import (
        crown_dependencies_jurisdiction_pipeline,
    )

    return crown_dependencies_jurisdiction_pipeline


def build_crown_dependencies_documents_ingested():
    return make_jurisdiction_assets(
        jurisdiction_name="crown_dependencies",
        pipeline_factory=_pipeline_factory,
    ).build_asset()


__all__ = ["build_crown_dependencies_documents_ingested"]
