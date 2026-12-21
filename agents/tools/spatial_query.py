"""Backward-compatibility re-export shim — merged into `agents.tools.geospatial`."""
from __future__ import annotations

from .geospatial import (
    AreaStatistics,
    NearbySchool,
    SpatialAggregation,
    calculate_haversine_distance,
    find_nearby_schools,
    get_area_statistics,
    get_deprivation_correlation,
    query_by_area,
)

__all__ = [
    "AreaStatistics",
    "NearbySchool",
    "SpatialAggregation",
    "calculate_haversine_distance",
    "find_nearby_schools",
    "get_area_statistics",
    "get_deprivation_correlation",
    "query_by_area",
]
