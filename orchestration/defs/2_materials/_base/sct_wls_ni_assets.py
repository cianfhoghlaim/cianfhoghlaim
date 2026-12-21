"""Scotland + Wales + Northern Ireland jurisdiction Dagster assets — JurisdictionAssetsBase builder."""
from __future__ import annotations

from .jurisdiction_assets_base import make_jurisdiction_assets


def _pipeline_factory():
    """Lazy-imported factory for the sct_wls_ni pipeline."""
    from dlt_sources.british_isles.sct_wls_ni.education.sct_wls_ni_jurisdiction_pipeline import (
        sct_wls_ni_jurisdiction_pipeline,
    )

    return sct_wls_ni_jurisdiction_pipeline


def build_sct_wls_ni_documents_ingested():
    return make_jurisdiction_assets(
        jurisdiction_name="sct_wls_ni",
        pipeline_factory=_pipeline_factory,
    ).build_asset()


__all__ = ["build_sct_wls_ni_documents_ingested"]
