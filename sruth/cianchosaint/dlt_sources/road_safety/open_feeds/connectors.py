"""Offline-first connectors for the 6 British Isles geospatial road-risk feed families.

Every connector calls `licence_gate.assert_dataset_allowed(dataset_key, url)` BEFORE
fetching or returning fixture data, ensuring quarantined non-commercial datasets
(`fabdem_v1_2`, `osni_2010_lidar`, `opw_floodinfo_ie`, `tailte_mapgenie`) fail closed.

Licence: BUSL-1.1-v2-cianchosaint (per sruth/cianchosaint/LICENSE.md)
"""
from __future__ import annotations

import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

try:
    from ..licence_gate import LicenceQuarantineError, assert_dataset_allowed
except ImportError:  # pragma: no cover — supports standalone importlib loading in unit tests
    from pathlib import Path
    import importlib.util
    import sys

    _lg_path = Path(__file__).resolve().parents[1] / "licence_gate.py"
    _spec = importlib.util.spec_from_file_location("cianchosaint_road_licence_gate", _lg_path)
    assert _spec is not None and _spec.loader is not None
    _lg_mod = sys.modules.get("cianchosaint_road_licence_gate") or importlib.util.module_from_spec(_spec)
    if "cianchosaint_road_licence_gate" not in sys.modules:
        sys.modules["cianchosaint_road_licence_gate"] = _lg_mod
        _spec.loader.exec_module(_lg_mod)
    LicenceQuarantineError = _lg_mod.LicenceQuarantineError
    assert_dataset_allowed = _lg_mod.assert_dataset_allowed

from . import fixtures as fx

ALL_FEED_FAMILIES: tuple[str, ...] = (
    "elevation_lidar",
    "roads_landuse",
    "weather_radar",
    "hydrology",
    "traffic_disruption",
    "collisions_demographics",
)


@dataclass(frozen=True)
class FeedBatch:
    family: str
    mode: str
    dataset_keys: tuple[str, ...]
    attributions: dict[str, str]
    rows: list[dict[str, Any]]


def is_local_scrapes_enabled() -> bool:
    """Return True when `USE_LOCAL_SCRAPES` is set to a truthy value (offline mode)."""
    val = os.getenv("USE_LOCAL_SCRAPES", "true").strip().lower()
    return val in {"1", "true", "yes", "on"}


def _load_family(
    family: str,
    dataset_keys: Sequence[str],
    fixture_map: Mapping[str, list[dict[str, Any]]],
    *,
    local_only: bool | None = None,
    requested_urls: Mapping[str, str] | None = None,
) -> FeedBatch:
    use_local = is_local_scrapes_enabled() if local_only is None else local_only
    attributions: dict[str, str] = {}
    rows: list[dict[str, Any]] = []

    for key in dataset_keys:
        url = (requested_urls or {}).get(key)
        # Fail-closed licence quarantine check ALWAYS runs first — even offline!
        record = assert_dataset_allowed(key, url)
        attributions[key] = record.attribution_required
        if use_local:
            for item in fixture_map.get(key, ()):
                enriched = dict(item)
                enriched["dataset_key"] = key
                enriched["licence_spdx"] = record.licence_spdx
                enriched["attribution_required"] = record.attribution_required
                enriched["feed_family"] = family
                rows.append(enriched)
        else:
            raise NotImplementedError(
                f"Live HTTP transport for '{family}/{key}' is deferred to Sprint 3; "
                "set USE_LOCAL_SCRAPES=true for deterministic offline fixture ingestion."
            )

    return FeedBatch(
        family=family,
        mode="offline_fixture" if use_local else "live",
        dataset_keys=tuple(dataset_keys),
        attributions=attributions,
        rows=rows,
    )


def fetch_elevation_lidar(
    dataset_keys: Sequence[str] = (
        "gsi_lidar_1m",
        "osni_dtm_10m",
        "os_terrain_50_asc",
        "copernicus_glo30",
    ),
    *,
    local_only: bool | None = None,
    requested_urls: Mapping[str, str] | None = None,
) -> FeedBatch:
    """Load Elevation / LiDAR metadata (blocks `fabdem_v1_2`, `osni_2010_lidar`)."""
    return _load_family(
        "elevation_lidar",
        dataset_keys,
        fx.ELEVATION_LIDAR_FIXTURES,
        local_only=local_only,
        requested_urls=requested_urls,
    )


def fetch_roads_landuse(
    dataset_keys: Sequence[str] = (
        "tailte_open_data",
        "osni_50k_transport",
        "os_open_roads_suite",
    ),
    *,
    local_only: bool | None = None,
    requested_urls: Mapping[str, str] | None = None,
) -> FeedBatch:
    """Load Roads / Land Use links (blocks `tailte_mapgenie`)."""
    return _load_family(
        "roads_landuse",
        dataset_keys,
        fx.ROADS_LANDUSE_FIXTURES,
        local_only=local_only,
        requested_urls=requested_urls,
    )


def fetch_weather_radar(
    dataset_keys: Sequence[str] = (
        "met_eireann_open_data",
        "met_office_datahub",
        "tii_open_data",
    ),
    *,
    local_only: bool | None = None,
    requested_urls: Mapping[str, str] | None = None,
) -> FeedBatch:
    """Load Weather / Radar / RWIS observations with unaltered-warning attribution."""
    return _load_family(
        "weather_radar",
        dataset_keys,
        fx.WEATHER_RADAR_FIXTURES,
        local_only=local_only,
        requested_urls=requested_urls,
    )


def fetch_hydrology(
    dataset_keys: Sequence[str] = (
        "epa_gsi_rivers",
        "dfi_rivers_opendatani",
        "ea_flood_monitoring_api",
    ),
    *,
    local_only: bool | None = None,
    requested_urls: Mapping[str, str] | None = None,
) -> FeedBatch:
    """Load Hydrology / Flood alerts (blocks `opw_floodinfo_ie`)."""
    return _load_family(
        "hydrology",
        dataset_keys,
        fx.HYDROLOGY_FIXTURES,
        local_only=local_only,
        requested_urls=requested_urls,
    )


def fetch_traffic_disruption(
    dataset_keys: Sequence[str] = (
        "tii_open_data",
        "trafficwatch_ni",
        "nh_webtris",
        "nh_datex2_v3_4",
        "dft_aadf_street_manager_stats19",
    ),
    *,
    local_only: bool | None = None,
    requested_urls: Mapping[str, str] | None = None,
) -> FeedBatch:
    """Load Traffic flow, AADF, DATEX II closures & diversion feeds."""
    return _load_family(
        "traffic_disruption",
        dataset_keys,
        fx.TRAFFIC_DISRUPTION_FIXTURES,
        local_only=local_only,
        requested_urls=requested_urls,
    )


def fetch_collisions_demographics(
    dataset_keys: Sequence[str] = (
        "cso_rsa_pxstat",
        "opendatani_psni_rtc",
        "dft_aadf_street_manager_stats19",
        "mhclg_imd_2025",
    ),
    *,
    local_only: bool | None = None,
    requested_urls: Mapping[str, str] | None = None,
) -> FeedBatch:
    """Load aggregate Collision & Socio-Demographic feeds (CSO/RSA, PSNI, STATS19, IMD)."""
    return _load_family(
        "collisions_demographics",
        dataset_keys,
        fx.COLLISIONS_DEMOGRAPHICS_FIXTURES,
        local_only=local_only,
        requested_urls=requested_urls,
    )


__all__ = [
    "ALL_FEED_FAMILIES",
    "FeedBatch",
    "LicenceQuarantineError",
    "fetch_collisions_demographics",
    "fetch_elevation_lidar",
    "fetch_hydrology",
    "fetch_roads_landuse",
    "fetch_traffic_disruption",
    "fetch_weather_radar",
    "is_local_scrapes_enabled",
]
