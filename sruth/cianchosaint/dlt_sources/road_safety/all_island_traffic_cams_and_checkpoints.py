"""All-Island Official Traffic-Camera, Safety-Camera & Zero-PII H3 Checkpoint Alert DLT Source.

Connects verified public road-infrastructure feeds across the Republic of Ireland (`IE`)
and Northern Ireland (`NI`), gated strictly through `licence_gate.assert_dataset_allowed()`
and `risk_scoring.assert_h3_only_no_pii()`:

1. `official_traffic_and_safety_cameras`:
   - Transport Infrastructure Ireland (`tii_open_data`: CCTV/RWIS/HCL metadata)
   - An Garda Síochána published `GoSafe` safety-camera zones (`garda_gosafe_safety_cameras`)
   - DfI `TrafficWatch NI` live traffic camera nodes (`trafficwatch_ni`)
   - PSNI / NIRSP published fixed, average-speed & mobile camera zones (`nirsp_safety_cameras_ni`)
2. `cross_border_hospital_trauma_nodes`:
   - All-island acute/trauma hospitals enabling cross-border golden-hour travel-time routing
     (e.g., Altnagelvin Derry <-> Letterkenny; Daisy Hill Newry <-> Drogheda; Enniskillen <-> Cavan).
3. `public_checkpoint_alert_h3_telemetry`:
   - NPCC Level-1 / Garda overt public-broadcast checkpoint-alert velocity aggregated strictly to
     `entity_scope == "H3_HEXAGON"` (zero usernames, zero handles, zero VRMs).

Licence: BUSL-1.1-v2-cianchosaint (per sruth/cianchosaint/LICENSE.md)
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import dlt

from .crs_and_h3 import build_h3_hierarchy, get_native_crs_epsg, wgs84_to_native_metres
from .licence_gate import assert_dataset_allowed
from .risk_scoring import ENTITY_SCOPE_H3, assert_h3_only_no_pii

OFFICIAL_CAMERA_AND_ZONE_SEEDS: tuple[dict[str, Any], ...] = (
    {
        "site_id": "tii_cctv_n1_border_dundalk",
        "dataset_key": "tii_open_data",
        "source_url": "https://data.tii.ie/",
        "jurisdiction": "IE",
        "operator": "Transport Infrastructure Ireland (TII)",
        "asset_kind": "TII_TRAFFIC_CCTV_AND_RWIS",
        "corridor": "M1 / N1 Dublin-Dundalk-Newry Cross-Border Spine",
        "lat": 54.0912,
        "lon": -6.3658,
        "posted_speed_kmh": 100.0,
    },
    {
        "site_id": "garda_gosafe_n13_bridgend_donegal",
        "dataset_key": "garda_gosafe_safety_cameras",
        "source_url": "https://www.garda.ie/en/roads-policing/safety-cameras/",
        "jurisdiction": "IE",
        "operator": "An Garda Síochána / GoSafe",
        "asset_kind": "GARDA_PUBLISHED_GOSAFE_ZONE",
        "corridor": "N13 Letterkenny-Bridgend-Derry Border Approach",
        "lat": 55.0418,
        "lon": -7.3865,
        "posted_speed_kmh": 100.0,
    },
    {
        "site_id": "garda_gosafe_n2_emsworth_monaghan",
        "dataset_key": "garda_gosafe_safety_cameras",
        "source_url": "https://www.garda.ie/en/roads-policing/safety-cameras/",
        "jurisdiction": "IE",
        "operator": "An Garda Síochána / GoSafe",
        "asset_kind": "GARDA_PUBLISHED_GOSAFE_ZONE",
        "corridor": "N2 Monaghan-Moybridge-A5 Aughnacloy Haulage Spine",
        "lat": 54.3715,
        "lon": -6.9790,
        "posted_speed_kmh": 100.0,
    },
    {
        "site_id": "trafficwatch_ni_a1_newry_cloghoge",
        "dataset_key": "trafficwatch_ni",
        "source_url": "https://www.trafficwatchni.com/",
        "jurisdiction": "NI",
        "operator": "DfI TrafficwatchNI",
        "asset_kind": "TRAFFICWATCH_NI_LIVE_CCTV",
        "corridor": "A1 Cloghoge Roundabout / Moyry Pass Border Gateway",
        "lat": 54.1422,
        "lon": -6.3455,
        "posted_speed_kmh": 96.56,  # 60 mph
    },
    {
        "site_id": "trafficwatch_ni_a2_culmore_buncrana_rd_derry",
        "dataset_key": "trafficwatch_ni",
        "source_url": "https://www.trafficwatchni.com/",
        "jurisdiction": "NI",
        "operator": "DfI TrafficwatchNI",
        "asset_kind": "TRAFFICWATCH_NI_LIVE_CCTV",
        "corridor": "A2 Buncrana Road / Skeoge Link (Derry-Donegal Gateway)",
        "lat": 55.0254,
        "lon": -7.3392,
        "posted_speed_kmh": 64.37,  # 40 mph
    },
    {
        "site_id": "nirsp_avg_speed_a2_bangor_holywood",
        "dataset_key": "nirsp_safety_cameras_ni",
        "source_url": "https://www.psni.police.uk/safety-and-support/roads-and-driving/safety-cameras",
        "jurisdiction": "NI",
        "operator": "PSNI / Northern Ireland Road Safety Partnership (NIRSP)",
        "asset_kind": "NIRSP_AVERAGE_SPEED_AND_MOBILE_ZONE",
        "corridor": "A2 Holywood-Bangor & A21 Conlig Commuter Approach",
        "lat": 54.6365,
        "lon": -5.7740,
        "posted_speed_kmh": 80.47,  # 50 mph
    },
)

CROSS_BORDER_TRAUMA_HOSPITALS: tuple[dict[str, Any], ...] = (
    {
        "hospital_id": "ni_altnagelvin_derry",
        "name": "Altnagelvin Area Hospital (WHSCT)",
        "jurisdiction": "NI",
        "lat": 54.9875,
        "lon": -7.3033,
        "cross_border_catchment": "Derry, Strabane, Inishowen & East Donegal",
    },
    {
        "hospital_id": "ie_letterkenny_uh",
        "name": "Letterkenny University Hospital (HSE Saolta)",
        "jurisdiction": "IE",
        "lat": 54.9598,
        "lon": -7.7374,
        "cross_border_catchment": "Donegal & West Tyrone / Derry border",
    },
    {
        "hospital_id": "ni_daisy_hill_newry",
        "name": "Daisy Hill Hospital Newry (SHSCT)",
        "jurisdiction": "NI",
        "lat": 54.1818,
        "lon": -6.3531,
        "cross_border_catchment": "South Down, South Armagh & North Louth (A1/N1)",
    },
    {
        "hospital_id": "ie_lourdes_drogheda",
        "name": "Our Lady of Lourdes Hospital Drogheda (HSE)",
        "jurisdiction": "IE",
        "lat": 53.7225,
        "lon": -6.3539,
        "cross_border_catchment": "Louth, Meath, Monaghan & M1/N1 corridor",
    },
    {
        "hospital_id": "ni_swa_enniskillen",
        "name": "South West Acute Hospital Enniskillen (WHSCT)",
        "jurisdiction": "NI",
        "lat": 54.3711,
        "lon": -7.6305,
        "cross_border_catchment": "Fermanagh, South Tyrone, Cavan, Leitrim & South Donegal",
    },
    {
        "hospital_id": "ie_cavan_general",
        "name": "Cavan General Hospital (HSE)",
        "jurisdiction": "IE",
        "lat": 53.9997,
        "lon": -7.3694,
        "cross_border_catchment": "Cavan, Monaghan & South Fermanagh (N3/A509)",
    },
)

PUBLIC_CHECKPOINT_ALERT_SEEDS: tuple[dict[str, Any], ...] = (
    {
        "alert_window_id": "pub_h3_n13_a2_fri_2200",
        "corridor": "N13/A2 Bridgend-Derry",
        "jurisdiction": "IE",
        "lat": 55.0390,
        "lon": -7.3750,
        "public_channel_archetype": "PUBLIC_REGIONAL_CHECKPOINT_ALERT_PAGE",
        "osint_level": "NPCC_LEVEL_1_OVERT_PUBLIC",
        "alert_posts_15m": 14,
        "median_first_leak_minutes": 6.5,
        "secondary_boreen_bypass_count": 4,
    },
    {
        "alert_window_id": "pub_h3_a1_n1_sat_2315",
        "corridor": "A1/N1 Newry-Dundalk",
        "jurisdiction": "NI",
        "lat": 54.1310,
        "lon": -6.3510,
        "public_channel_archetype": "PUBLIC_TELEGRAM_TRAFFIC_BOT",
        "osint_level": "NPCC_LEVEL_1_OVERT_PUBLIC",
        "alert_posts_15m": 19,
        "median_first_leak_minutes": 5.0,
        "secondary_boreen_bypass_count": 5,
    },
    {
        "alert_window_id": "pub_h3_a21_conlig_sun_1830",
        "corridor": "A21 Bangor Rd Conlig Speed-Transition",
        "jurisdiction": "NI",
        "lat": 54.6140,
        "lon": -5.6800,
        "public_channel_archetype": "CROWD_NAVIGATION_HAZARD_FEED",
        "osint_level": "NPCC_LEVEL_1_OVERT_PUBLIC",
        "alert_posts_15m": 4,
        "median_first_leak_minutes": 18.0,
        "secondary_boreen_bypass_count": 2,
    },
)


def _enrich_spatial_record(row: dict[str, Any]) -> dict[str, Any]:
    epsg = get_native_crs_epsg(row["jurisdiction"])
    planar = wgs84_to_native_metres(row["lat"], row["lon"], epsg)
    h3_cells = build_h3_hierarchy(row["lat"], row["lon"])
    enriched = {
        **row,
        "entity_scope": ENTITY_SCOPE_H3,
        "native_crs_epsg": epsg,
        "easting_m": planar.easting_m,
        "northing_m": planar.northing_m,
        **h3_cells.as_dict(),
    }
    assert_h3_only_no_pii(enriched)
    return enriched


@dlt.resource(name="official_traffic_and_safety_cameras", write_disposition="replace")
def official_traffic_and_safety_cameras_resource(
    *, use_local_scrapes: bool = True
) -> Iterator[dict[str, Any]]:
    """Yield licence-verified TII, Garda GoSafe, TrafficWatch NI, and NIRSP camera/zone sites."""
    _ = use_local_scrapes
    now = datetime.now(UTC).isoformat()
    for seed in OFFICIAL_CAMERA_AND_ZONE_SEEDS:
        lic = assert_dataset_allowed(seed["dataset_key"], seed["source_url"])
        enriched = _enrich_spatial_record(seed)
        enriched["licence_spdx"] = lic.licence_spdx
        enriched["attribution_required"] = lic.attribution_required
        enriched["ingested_at_utc"] = now
        yield enriched


@dlt.resource(name="cross_border_hospital_trauma_nodes", write_disposition="replace")
def cross_border_hospital_trauma_nodes_resource(
    *, use_local_scrapes: bool = True
) -> Iterator[dict[str, Any]]:
    """Yield all-island acute/trauma hospitals for cross-border golden-hour travel-time calculations."""
    _ = use_local_scrapes
    now = datetime.now(UTC).isoformat()
    for seed in CROSS_BORDER_TRAUMA_HOSPITALS:
        enriched = _enrich_spatial_record(seed)
        enriched["ingested_at_utc"] = now
        yield enriched


@dlt.resource(name="public_checkpoint_alert_h3_telemetry", write_disposition="replace")
def public_checkpoint_alert_h3_telemetry_resource(
    *, use_local_scrapes: bool = True
) -> Iterator[dict[str, Any]]:
    """Yield zero-PII H3-aggregated NPCC Level-1 public checkpoint-alert velocity baselines."""
    _ = use_local_scrapes
    now = datetime.now(UTC).isoformat()
    for seed in PUBLIC_CHECKPOINT_ALERT_SEEDS:
        enriched = _enrich_spatial_record(seed)
        enriched["zero_pii_verified"] = True
        enriched["ingested_at_utc"] = now
        yield enriched


@dlt.source(name="all_island_traffic_cams_and_checkpoints")
def all_island_traffic_cams_and_checkpoints_source(*, use_local_scrapes: bool = True) -> list[Any]:
    """Combined ROI + NI official traffic-camera, trauma-hospital & zero-PII H3 checkpoint DLT source."""
    return [
        official_traffic_and_safety_cameras_resource(use_local_scrapes=use_local_scrapes),
        cross_border_hospital_trauma_nodes_resource(use_local_scrapes=use_local_scrapes),
        public_checkpoint_alert_h3_telemetry_resource(use_local_scrapes=use_local_scrapes),
    ]


__all__ = [
    "CROSS_BORDER_TRAUMA_HOSPITALS",
    "OFFICIAL_CAMERA_AND_ZONE_SEEDS",
    "PUBLIC_CHECKPOINT_ALERT_SEEDS",
    "all_island_traffic_cams_and_checkpoints_source",
    "cross_border_hospital_trauma_nodes_resource",
    "official_traffic_and_safety_cameras_resource",
    "public_checkpoint_alert_h3_telemetry_resource",
]
