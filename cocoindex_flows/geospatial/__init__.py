"""Geospatial CocoIndex 1.4 domain flows (boundaries, GeoParquet metadata)."""

from .flows import (
    GEOSPATIAL_FLOW_SPECS,
    boundaries_app,
    geoparquet_app,
)

__all__ = [
    "GEOSPATIAL_FLOW_SPECS",
    "boundaries_app",
    "geoparquet_app",
]
