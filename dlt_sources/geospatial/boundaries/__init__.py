"""Boundary download and DLT ingestion for British Isles statistical geographies."""
from __future__ import annotations

from .data_zones_scotland import download_data_zones, get_data_zones_metadata
from .lsoa_england_wales import download_lsoa_boundaries, get_lsoa_metadata
from .small_areas_ireland import download_small_areas, get_small_areas_metadata
from .soa_northern_ireland import (
    download_soa_boundaries,
    get_soa_metadata,
    nisra_soa_boundaries_source,
    soa_northern_ireland_resource,
)

__all__ = [
    "download_data_zones",
    "download_lsoa_boundaries",
    "download_small_areas",
    "download_soa_boundaries",
    "get_data_zones_metadata",
    "get_lsoa_metadata",
    "get_small_areas_metadata",
    "get_soa_metadata",
    "nisra_soa_boundaries_source",
    "soa_northern_ireland_resource",
]
