"""Deterministic offline fixtures (`USE_LOCAL_SCRAPES=true`) for the 6 open feed families.

Contains zero personal data and zero private vault content — strictly synthetic
corridor metadata mirroring real ROI/NI/ENG official schemas.

Licence: BUSL-1.1-v2-cianchosaint (per sruth/cianchosaint/LICENSE.md)
"""
from __future__ import annotations

from typing import Any

ELEVATION_LIDAR_FIXTURES: dict[str, list[dict[str, Any]]] = {
    "gsi_lidar_1m": [
        {
            "tile_id": "ie_gsi_n59_recess_01",
            "jurisdiction": "IE",
            "native_crs_epsg": 2157,
            "resolution_m": 1.0,
            "product_format": "GeoTIFF",
            "has_paired_dsm": True,
            "lat": 53.4712,
            "lon": -9.7341,
        },
        {
            "tile_id": "ie_gsi_galway_shantalla_cookes_corner_01",
            "jurisdiction": "IE",
            "native_crs_epsg": 2157,
            "resolution_m": 1.0,
            "product_format": "GeoTIFF",
            "has_paired_dsm": True,
            "lat": 53.2768,
            "lon": -9.0698,
        },
    ],
    "osni_dtm_10m": [
        {
            "tile_id": "ni_osni_a21_conlig_sheet154",
            "jurisdiction": "NI",
            "native_crs_epsg": 29903,
            "resolution_m": 10.0,
            "product_format": "GeoTIFF",
            "has_paired_dsm": False,
            "lat": 54.6140,
            "lon": -5.6800,
        }
    ],
    "os_terrain_50_asc": [
        {
            "tile_id": "eng_os_t50_tl30_asc",
            "jurisdiction": "ENG",
            "native_crs_epsg": 27700,
            "resolution_m": 50.0,
            "product_format": "ASC",
            "has_paired_dsm": False,
            "lat": 51.7520,
            "lon": -0.2510,
        }
    ],
    "copernicus_glo30": [
        {
            "tile_id": "bi_cop_glo30_n53_w009",
            "jurisdiction": "BI_SHARED",
            "native_crs_epsg": 4326,
            "resolution_m": 30.0,
            "product_format": "GeoTIFF",
            "has_paired_dsm": False,
            "lat": 53.5000,
            "lon": -8.5000,
        }
    ],
}

ROADS_LANDUSE_FIXTURES: dict[str, list[dict[str, Any]]] = {
    "tailte_open_data": [
        {
            "link_id": "ie_n59_link_001",
            "jurisdiction": "IE",
            "highway": "primary",
            "maxspeed_kmh": 100,
            "bridge": False,
            "in_woodland_canopy": False,
            "lat": 53.4712,
            "lon": -9.7341,
        }
    ],
    "osni_50k_transport": [
        {
            "link_id": "ni_a21_conlig_001",
            "jurisdiction": "NI",
            "highway": "primary",
            "maxspeed_kmh": 96,
            "bridge": False,
            "in_woodland_canopy": False,
            "lat": 54.6140,
            "lon": -5.6800,
        }
    ],
    "os_open_roads_suite": [
        {
            "link_id": "eng_m25_j22_slip_001",
            "jurisdiction": "ENG",
            "usrn": "33501234",
            "highway": "motorway_link",
            "maxspeed_kmh": 112,
            "bridge": True,
            "in_woodland_canopy": False,
            "lat": 51.7200,
            "lon": -0.2900,
        }
    ],
}

WEATHER_RADAR_FIXTURES: dict[str, list[dict[str, Any]]] = {
    "met_eireann_open_data": [
        {
            "forecast_id": "met_ie_galway_2026_12_20T2000Z",
            "jurisdiction": "IE",
            "rainfall_mm_h": 4.2,
            "air_temp_c": 2.1,
            "warning_level": "YELLOW",
            "display_unaltered": True,
            "lat": 53.2707,
            "lon": -9.0568,
        }
    ],
    "met_office_datahub": [
        {
            "forecast_id": "met_uk_belfast_2026_12_20T2000Z",
            "jurisdiction": "NI",
            "rainfall_mm_h": 3.5,
            "air_temp_c": 1.4,
            "warning_level": "YELLOW",
            "display_unaltered": True,
            "lat": 54.5973,
            "lon": -5.9301,
        }
    ],
    "tii_open_data": [
        {
            "station_id": "tii_rwis_m1_balbriggan",
            "jurisdiction": "IE",
            "pavement_temp_c": 0.4,
            "surface_state": "WET_RISK_ICE",
            "lat": 53.6108,
            "lon": -6.1819,
        }
    ],
}

HYDROLOGY_FIXTURES: dict[str, list[dict[str, Any]]] = {
    "epa_gsi_rivers": [
        {
            "alert_id": "ie_epa_corrib_01",
            "jurisdiction": "IE",
            "catchment": "Corrib",
            "flood_risk_flag": False,
            "lat": 53.2742,
            "lon": -9.0695,
        }
    ],
    "dfi_rivers_opendatani": [
        {
            "alert_id": "ni_dfi_lagan_01",
            "jurisdiction": "NI",
            "catchment": "Lagan",
            "flood_risk_flag": True,
            "lat": 54.5973,
            "lon": -5.9301,
        }
    ],
    "ea_flood_monitoring_api": [
        {
            "alert_id": "eng_ea_flood_2026_001",
            "jurisdiction": "ENG",
            "severity_level": 2,
            "catchment": "Lower Lea",
            "flood_risk_flag": True,
            "lat": 51.6800,
            "lon": -0.0200,
        }
    ],
}

TRAFFIC_DISRUPTION_FIXTURES: dict[str, list[dict[str, Any]]] = {
    "tii_open_data": [
        {
            "site_id": "tii_loop_n7_001",
            "jurisdiction": "IE",
            "vehicles_15m": 412,
            "hgv_pct": 14.5,
            "avg_speed_kmh": 92.0,
            "diversion_active": False,
        }
    ],
    "trafficwatch_ni": [
        {
            "disruption_id": "ni_twni_a1_hillsborough_01",
            "jurisdiction": "NI",
            "road_name": "A1",
            "status": "LANE_CLOSURE",
            "diversion_active": True,
        }
    ],
    "nh_webtris": [
        {
            "site_id": "nh_midas_m25_102",
            "jurisdiction": "ENG",
            "vehicles_15m": 1280,
            "hgv_pct": 18.2,
            "avg_speed_kmh": 88.5,
            "diversion_active": False,
        }
    ],
    "nh_datex2_v3_4": [
        {
            "disruption_id": "eng_datex2_m25_closure_01",
            "jurisdiction": "ENG",
            "road_name": "M25",
            "status": "DIVERSION_ACTIVE",
            "diversion_active": True,
        }
    ],
    "dft_aadf_street_manager_stats19": [
        {
            "count_point_id": "dft_aadf_46754_sample",
            "jurisdiction": "ENG",
            "aadf_total": 34200,
            "hgv_pct": 11.3,
            "year": 2025,
        }
    ],
}

COLLISIONS_DEMOGRAPHICS_FIXTURES: dict[str, list[dict[str, Any]]] = {
    "cso_rsa_pxstat": [
        {
            "record_id": "ie_rsa_roa17_2025",
            "jurisdiction": "IE",
            "dataset_code": "ROA17",
            "period": "2025",
            "fatalities": 185,
        }
    ],
    "opendatani_psni_rtc": [
        {
            "record_id": "ni_psni_2026_ytd_dec13",
            "jurisdiction": "NI",
            "period": "2026-YTD-2026-12-13",
            "fatalities": 67,
        }
    ],
    "dft_aadf_street_manager_stats19": [
        {
            "record_id": "gb_stats19_2025_final",
            "jurisdiction": "ENG",
            "period": "2025",
            "fatalities": 1538,
            "ksi_total": 29918,
            "motorcyclist_fatalities": 386,
        }
    ],
    "mhclg_imd_2025": [
        {
            "area_code": "E01000001",
            "jurisdiction": "ENG",
            "index_year": 2025,
            "imd_decile": 9,
        }
    ],
}
