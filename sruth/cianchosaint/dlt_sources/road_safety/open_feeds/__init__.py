"""Offline-first tri-jurisdictional open geospatial feed connectors (6 families).

Every connector enforces `licence_gate.assert_dataset_allowed()` before loading
and respects `USE_LOCAL_SCRAPES=true` with deterministic offline fixtures.

Licence: BUSL-1.1-v2-cianchosaint (per sruth/cianchosaint/LICENSE.md)
"""
from __future__ import annotations

from .connectors import (
    ALL_FEED_FAMILIES,
    FeedBatch,
    fetch_collisions_demographics,
    fetch_elevation_lidar,
    fetch_hydrology,
    fetch_roads_landuse,
    fetch_traffic_disruption,
    fetch_weather_radar,
    is_local_scrapes_enabled,
)

__all__ = [
    "ALL_FEED_FAMILIES",
    "FeedBatch",
    "fetch_collisions_demographics",
    "fetch_elevation_lidar",
    "fetch_hydrology",
    "fetch_roads_landuse",
    "fetch_traffic_disruption",
    "fetch_weather_radar",
    "is_local_scrapes_enabled",
]
