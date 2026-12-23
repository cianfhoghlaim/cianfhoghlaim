"""Geospatial CocoIndex 1.4 Apps backed by `FlowSpec` (boundaries, GeoParquet metadata)."""

from __future__ import annotations

from cocoindex_flows._shared._lifespan import (
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)
from cocoindex_flows._shared.unified_factory import FlowSpec, build_corpus_app

GEOSPATIAL_FLOW_SPECS: dict[str, FlowSpec] = {
    "boundaries": FlowSpec(
        app_name="geospatial_boundaries_embedding",
        table_name="cianfhoghlaim.geospatial.boundaries_chunks",
        ducklake_tables=(
            "cianfhoghlaim.geospatial.boundaries",
            "cianfhoghlaim.geospatial.small_areas_ireland",
            "cianfhoghlaim.geospatial.soa_northern_ireland",
            "cianfhoghlaim.geospatial.lsoa_england_wales",
            "cianfhoghlaim.geospatial.data_zones_scotland",
        ),
        text_columns=("area_name", "name", "jurisdiction", "description", "metadata_text"),
        jurisdiction="british_isles",
        subject="geospatial_boundaries",
        language="en",
        doc_kind="geospatial_boundary",
        sensitivity_tier="public",
        schema_version="v2",
        enable_provenance_diff=True,
    ),
    "geoparquet": FlowSpec(
        app_name="geospatial_geoparquet_embedding",
        table_name="cianfhoghlaim.geospatial.geoparquet_chunks",
        ducklake_tables=(
            "cianfhoghlaim.geospatial.geoparquet_metadata",
            "cianfhoghlaim.geospatial.hilbert_index_catalog",
        ),
        text_columns=("dataset_name", "crs", "description", "schema_summary", "content_text"),
        jurisdiction="british_isles",
        subject="geospatial_metadata",
        language="en",
        doc_kind="geoparquet_metadata",
        sensitivity_tier="public",
        schema_version="v2",
        enable_provenance_diff=True,
    ),
}

boundaries_app = build_corpus_app(GEOSPATIAL_FLOW_SPECS["boundaries"])
geoparquet_app = build_corpus_app(GEOSPATIAL_FLOW_SPECS["geoparquet"])

__all__ = [
    "EMBEDDER",
    "GEOSPATIAL_FLOW_SPECS",
    "LANCE_DB",
    "boundaries_app",
    "geoparquet_app",
    "shared_lifespan",
]
